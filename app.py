from flask import Flask, render_template, request, jsonify, session
from simulation import Protocol, Agent
import json
import time
import uuid
from datetime import datetime, timedelta
import threading

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'  # Change this in production

# Global game state
game_state = {
    'active': False,
    'start_time': None,
    'duration': 30 * 60,  # 30 minutes default
    'protocol': None,
    'players': {},  # {player_id: player_data}
    'game_history': [],
    'lobby': {
        'active': False,
        'creator': None,
        'game_params': {},
        'min_players': 2,
        'current_players': 0,
        'players_joined': []
    }
}

# Marketplace for available games
marketplace = {
    'available_games': {},  # {game_id: game_info}
    'next_game_id': 1
}

# Game update thread
def update_game_loop():
    while True:
        time.sleep(1)  # Update every second
        if game_state['active'] and game_state['protocol']:
            # Check if game should end
            elapsed = time.time() - game_state['start_time']
            if elapsed >= game_state['duration']:
                end_game()
            else:
                # Update game state (LRE, etc.)
                game_state['protocol'].time += 1
                if game_state['protocol'].time % game_state['protocol'].lre_interval == 0:
                    game_state['protocol'].lre()
                
                # Record history
                market_price = game_state['protocol'].get_market_price(100)
                game_state['game_history'].append({
                    'time': game_state['protocol'].time,
                    'floor_price': game_state['protocol'].floor_price,
                    'market_price': market_price,
                    'timestamp': time.time()
                })

# Start the background thread
game_thread = threading.Thread(target=update_game_loop, daemon=True)
game_thread.start()

def end_game():
    """End the current game and calculate final rankings with proper liquidation"""
    game_state['active'] = False
    
    # Step 1: Calculate total remaining liquidity in bonding curve
    total_remaining_liquidity = game_state['protocol'].treasury
    for tier in game_state['protocol'].tiers[1:]:  # Skip floor tier
        total_remaining_liquidity += tier.liquidity
    
    # Step 2: Calculate total token holdings across all players
    total_tokens = 0
    for player in game_state['players'].values():
        total_tokens += player['tokens'] + player['staked_tokens']
    
    # Step 3: Distribute remaining liquidity pro rata to token holders
    liquidation_value_per_token = total_remaining_liquidity / total_tokens if total_tokens > 0 else 0
    
    for player_id, player in game_state['players'].items():
        # Liquidate tokens at pro rata value
        player_total_tokens = player['tokens'] + player['staked_tokens']
        liquidation_payout = player_total_tokens * liquidation_value_per_token
        
        # Calculate final realized value
        final_usdc = player['usdc'] + liquidation_payout - player['debt']
        player['final_realized_pnl'] = final_usdc - player['initial_usdc']
        player['final_value'] = final_usdc
        player['liquidation_payout'] = liquidation_payout
        
        # Also keep unrealized PnL for comparison
        market_price = game_state['protocol'].get_market_price(100) if total_tokens > 0 else 0
        unrealized_value = player['usdc'] + player_total_tokens * market_price - player['debt']
        player['unrealized_pnl'] = unrealized_value - player['initial_usdc']
    
    # Sort players by realized PnL
    rankings = sorted(game_state['players'].items(), key=lambda x: x[1]['final_realized_pnl'], reverse=True)
    
    # Store final rankings and liquidation info
    game_state['final_rankings'] = rankings
    game_state['liquidation_info'] = {
        'total_liquidity_distributed': total_remaining_liquidity,
        'liquidation_value_per_token': liquidation_value_per_token,
        'total_tokens': total_tokens
    }

def create_new_game(duration_minutes=30, initial_usdc=1000, custom_params=None):
    """Create a new game instance"""
    # Default protocol parameters for a balanced game
    if custom_params:
        params = custom_params.copy()
    else:
        params = {
            'slope': 2e-5,
            'tier_width': 10000,
            'buy_fee': 0.02,
            'sell_fee': 0.035,
            'borrow_fee': 0.015,
            'ltv': 0.99,
            'pulse_drain': 0.04,
            'floor_tokens': 10000,
            'initial_lf': 10000,
            'floor_fee_rate': 0.55,
            'staker_fee_rate': 0.4,
            'dev_fee_rate': 0.05,
        }
    
    game_state['protocol'] = Protocol(params)
    game_state['players'] = {}
    game_state['active'] = False  # Keep inactive until players are added
    game_state['start_time'] = time.time()
    game_state['duration'] = duration_minutes * 60
    game_state['initial_usdc'] = initial_usdc
    game_state['game_history'] = []
    game_state['final_rankings'] = []

@app.route('/')
def index():
    return render_template('game.html')

@app.route('/join_game', methods=['POST'])
def join_game():
    """Join the current game or create a new one"""
    data = request.get_json()
    player_name = data.get('name', f'Player{len(game_state["players"]) + 1}')
    
    # Get player ID from client or create new one
    player_id = data.get('player_id') or str(uuid.uuid4())
    
    # Check if there's an active lobby
    if game_state['lobby']['active']:
        # Add player to lobby
        if player_id not in game_state['lobby']['players_joined']:
            game_state['lobby']['players_joined'].append({
                'id': player_id,
                'name': player_name,
                'join_time': time.time()
            })
            game_state['lobby']['current_players'] = len(game_state['lobby']['players_joined'])
        
        # Check if we have enough players to start
        if game_state['lobby']['current_players'] >= game_state['lobby']['min_players']:
            # Start the game with lobby parameters
            lobby_params = game_state['lobby']['game_params']
            create_new_game(
                lobby_params['duration'], 
                lobby_params['initial_usdc'],
                lobby_params  # Pass all the custom parameters
            )
            
            # Add all lobby players to the game
            for lobby_player in game_state['lobby']['players_joined']:
                game_state['players'][lobby_player['id']] = {
                    'name': lobby_player['name'],
                    'usdc': game_state['initial_usdc'],
                    'initial_usdc': game_state['initial_usdc'],
                    'tokens': 0.0,
                    'staked_tokens': 0.0,
                    'debt': 0.0,
                    'join_time': lobby_player['join_time'],
                    'final_pnl': 0,
                    'final_value': 0
                }
            
            # Deactivate lobby
            game_state['lobby']['active'] = False
    else:
        # If no active game and no lobby, create one
        if not game_state['active']:
            duration = data.get('duration', 30)  # Default 30 minutes
            initial_usdc = data.get('initial_usdc', 1000)  # Default $1000
            create_new_game(duration, initial_usdc)
        
        # Add player to game
        game_state['players'][player_id] = {
            'name': player_name,
            'usdc': game_state['initial_usdc'],
            'initial_usdc': game_state['initial_usdc'],
            'tokens': 0.0,
            'staked_tokens': 0.0,
            'debt': 0.0,
            'join_time': time.time(),
            'final_pnl': 0,
            'final_value': 0
        }
    
    return jsonify({
        'success': True,
        'player_id': player_id,
        'game_active': game_state['active'],
        'time_remaining': game_state['duration'] - (time.time() - game_state['start_time']) if game_state['active'] else 0
    })

@app.route('/game_status')
def game_status():
    """Get current game status"""
    # Accept player_id from query parameter or fallback to session
    player_id = request.args.get('player_id') or session.get('player_id')
    
    print(f"GAME_STATUS DEBUG: Checking status for player_id: '{player_id}'")
    print(f"GAME_STATUS DEBUG: Game active: {game_state['active']}")
    print(f"GAME_STATUS DEBUG: Protocol exists: {game_state['protocol'] is not None}")
    print(f"GAME_STATUS DEBUG: All active players: {list(game_state.get('players', {}).keys())}")
    
    if not game_state['active'] or not game_state['protocol']:
        print(f"No active game for player {player_id}")
        return jsonify({
            'active': False,
            'message': 'No active game',
            'lobby': game_state.get('lobby', {})
        })
    
    if player_id not in game_state['players']:
        print(f"PLAYER NOT FOUND DEBUG:")
        print(f"  - Requested player_id: '{player_id}' (type: {type(player_id)})")
        print(f"  - Active players: {list(game_state['players'].keys())}")
        print(f"  - Player data: {game_state['players']}")
        for active_id in game_state['players'].keys():
            print(f"  - Comparing '{player_id}' == '{active_id}': {player_id == active_id}")
        return jsonify({
            'active': False,
            'message': 'Player not in game',
            'lobby': game_state.get('lobby', {})
        })
    
    elapsed = time.time() - game_state['start_time']
    time_remaining = max(0, game_state['duration'] - elapsed)
    
    market_price = game_state['protocol'].get_market_price(100)
    player = game_state['players'][player_id]
    
    current_value = player['usdc'] + (player['tokens'] + player['staked_tokens']) * market_price - player['debt']
    current_pnl = current_value - player['initial_usdc']
    
    # Calculate current rankings
    player_rankings = []
    for pid, p in game_state['players'].items():
        p_value = p['usdc'] + (p['tokens'] + p['staked_tokens']) * market_price - p['debt']
        p_pnl = p_value - p['initial_usdc']
        player_rankings.append({
            'name': p['name'],
            'pnl': p_pnl,
            'value': p_value,
            'is_you': pid == player_id
        })
    
    player_rankings.sort(key=lambda x: x['pnl'], reverse=True)
    
    return jsonify({
        'active': game_state['active'],
        'time_remaining': time_remaining,
        'protocol': {
            'floor_price': game_state['protocol'].floor_price,
            'market_price': market_price,
            'total_supply': game_state['protocol'].supply,
            'treasury': game_state['protocol'].treasury,
            'staked_total': game_state['protocol'].staked_total,
            'staking_rewards_pool': game_state['protocol'].staking_rewards_pool,
            'floor_accumulation': game_state['protocol'].treasury,  # Money backing the floor
            'staker_accumulation': game_state['protocol'].staking_rewards_pool,  # Money for stakers
            'current_time': game_state['protocol'].time,
            'lre_interval': game_state['protocol'].lre_interval,
            'time_until_lre': game_state['protocol'].lre_interval - (game_state['protocol'].time % game_state['protocol'].lre_interval),
            'last_lre_time': (game_state['protocol'].time // game_state['protocol'].lre_interval) * game_state['protocol'].lre_interval
        },
        'player': {
            'usdc': player['usdc'],
            'tokens': player['tokens'],
            'staked_tokens': player['staked_tokens'],
            'debt': player['debt'],
            'current_value': current_value,
            'current_pnl': current_pnl,
            'pnl_percentage': (current_pnl / player['initial_usdc']) * 100
        },
        'rankings': player_rankings,
        'history': game_state['game_history'][-100:],  # Last 100 data points
        'final_rankings': game_state.get('final_rankings', []),
        'liquidation_info': game_state.get('liquidation_info', {})
    })

@app.route('/buy_tokens', methods=['POST'])
def buy_tokens():
    """Buy tokens with USDC"""
    if not game_state['active'] or not game_state['protocol']:
        return jsonify({'error': 'No active game'}), 400
    
    data = request.get_json()
    player_id = data.get('player_id') or session.get('player_id')
    if player_id not in game_state['players']:
        return jsonify({'error': 'Player not in game'}), 400
    
    usdc_amount = float(data.get('amount', 0))
    
    player = game_state['players'][player_id]
    
    if usdc_amount <= 0 or usdc_amount > player['usdc']:
        return jsonify({'error': 'Invalid amount'}), 400
    
    # Execute buy through protocol
    tokens_received = game_state['protocol'].buy(usdc_amount)
    
    # Update player balance
    player['usdc'] -= usdc_amount
    player['tokens'] += tokens_received
    
    return jsonify({
        'success': True,
        'tokens_received': tokens_received,
        'new_usdc_balance': player['usdc'],
        'new_token_balance': player['tokens']
    })

@app.route('/sell_tokens', methods=['POST'])
def sell_tokens():
    """Sell tokens for USDC"""
    if not game_state['active'] or not game_state['protocol']:
        return jsonify({'error': 'No active game'}), 400
    
    data = request.get_json()
    player_id = data.get('player_id') or session.get('player_id')
    if player_id not in game_state['players']:
        return jsonify({'error': 'Player not in game'}), 400
    
    token_amount = float(data.get('amount', 0))
    
    player = game_state['players'][player_id]
    
    if token_amount <= 0 or token_amount > player['tokens']:
        return jsonify({'error': 'Invalid amount'}), 400
    
    # Execute sell through protocol
    usdc_received = game_state['protocol'].sell(token_amount)
    
    # Update player balance
    player['tokens'] -= token_amount
    player['usdc'] += usdc_received
    
    return jsonify({
        'success': True,
        'usdc_received': usdc_received,
        'new_usdc_balance': player['usdc'],
        'new_token_balance': player['tokens']
    })

@app.route('/stake_tokens', methods=['POST'])
def stake_tokens():
    """Stake tokens for rewards"""
    if not game_state['active'] or not game_state['protocol']:
        return jsonify({'error': 'No active game'}), 400
    
    data = request.get_json()
    player_id = data.get('player_id') or session.get('player_id')
    if player_id not in game_state['players']:
        return jsonify({'error': 'Player not in game'}), 400
    
    token_amount = float(data.get('amount', 0))
    
    player = game_state['players'][player_id]
    
    if token_amount <= 0 or token_amount > player['tokens']:
        return jsonify({'error': 'Invalid amount'}), 400
    
    # Create temporary agent for staking
    temp_agent = Agent('player', 0)
    temp_agent.tokens = token_amount
    
    # Execute stake through protocol
    game_state['protocol'].stake(temp_agent, token_amount)
    
    # Update player balance
    player['tokens'] -= token_amount
    player['staked_tokens'] += token_amount
    
    return jsonify({
        'success': True,
        'staked_amount': token_amount,
        'new_token_balance': player['tokens'],
        'new_staked_balance': player['staked_tokens']
    })

@app.route('/unstake_tokens', methods=['POST'])
def unstake_tokens():
    """Unstake tokens"""
    if not game_state['active'] or not game_state['protocol']:
        return jsonify({'error': 'No active game'}), 400
    
    data = request.get_json()
    player_id = data.get('player_id') or session.get('player_id')
    if player_id not in game_state['players']:
        return jsonify({'error': 'Player not in game'}), 400
    
    token_amount = float(data.get('amount', 0))
    
    player = game_state['players'][player_id]
    
    if token_amount <= 0 or token_amount > player['staked_tokens']:
        return jsonify({'error': 'Invalid amount'}), 400
    
    # Create temporary agent for unstaking with player's current state
    temp_agent = Agent('player', player['usdc'])
    temp_agent.tokens = player['tokens']
    temp_agent.staked_tokens = player['staked_tokens']
    temp_agent.debt = player['debt']
    
    # Execute unstake through protocol (this will sell liquid tokens and update agent)
    game_state['protocol'].unstake(temp_agent, token_amount)
    
    # Update player balances from the agent
    player['usdc'] = temp_agent.usdc
    player['tokens'] = temp_agent.tokens
    player['staked_tokens'] = temp_agent.staked_tokens
    player['debt'] = temp_agent.debt
    
    return jsonify({
        'success': True,
        'unstaked_amount': token_amount,
        'new_token_balance': player['tokens'],
        'new_staked_balance': player['staked_tokens']
    })

@app.route('/create_game_marketplace', methods=['POST'])
def create_game_marketplace():
    """Create a new game in the marketplace"""
    data = request.get_json()
    
    print(f"CREATE_GAME_MARKETPLACE DEBUG: Received data: {data}")
    
    # Game parameters
    game_params = {
        'duration': data.get('duration', 30),
        'initial_usdc': data.get('initial_usdc', 1000),
        'min_players': data.get('min_players', 2),
        'max_players': data.get('max_players', 8),
        'slope': data.get('slope', 2e-5),
        'tier_width': data.get('tier_width', 10000),
        'buy_fee': data.get('buy_fee', 0.02),
        'sell_fee': data.get('sell_fee', 0.035),
        'borrow_fee': data.get('borrow_fee', 0.015),
        'ltv': data.get('ltv', 0.99),
        'pulse_drain': data.get('pulse_drain', 0.04),
        'floor_tokens': data.get('floor_tokens', 10000),
        'initial_lf': data.get('initial_lf', 10000),
        'floor_fee_rate': data.get('floor_fee_rate', 0.55),
        'staker_fee_rate': data.get('staker_fee_rate', 0.4),
        'dev_fee_rate': data.get('dev_fee_rate', 0.05)
    }
    
    player_id = data.get('player_id') or str(uuid.uuid4())
    creator_name = data.get('creator_name', 'Anonymous')
    
    print(f"CREATE_GAME_MARKETPLACE DEBUG: Creator player_id: '{player_id}' (type: {type(player_id)})")
    print(f"CREATE_GAME_MARKETPLACE DEBUG: Creator name: '{creator_name}'")
    
    # Create game in marketplace
    game_id = marketplace['next_game_id']
    marketplace['next_game_id'] += 1
    
    marketplace['available_games'][game_id] = {
        'id': game_id,
        'creator': player_id,
        'creator_name': creator_name,
        'params': game_params,
        'players_joined': [{'id': player_id, 'name': creator_name}],
        'current_players': 1,
        'status': 'waiting',
        'created_at': time.time()
    }
    
    print(f"CREATE_GAME_MARKETPLACE DEBUG: Added creator to marketplace game {game_id}")
    
    return jsonify({
        'success': True,
        'game_id': game_id,
        'message': 'Game created in marketplace'
    })

@app.route('/get_marketplace', methods=['GET'])
def get_marketplace():
    """Get list of available games in marketplace"""
    # Clean up old games (older than 1 hour)
    current_time = time.time()
    expired_games = []
    for game_id, game_info in marketplace['available_games'].items():
        if current_time - game_info['created_at'] > 3600:  # 1 hour
            expired_games.append(game_id)
    
    for game_id in expired_games:
        del marketplace['available_games'][game_id]
    
    return jsonify({
        'available_games': list(marketplace['available_games'].values()),
        'total_games': len(marketplace['available_games'])
    })

@app.route('/join_marketplace_game', methods=['POST'])
def join_marketplace_game():
    """Join a specific game from the marketplace"""
    data = request.get_json()
    game_id = int(data.get('game_id'))
    player_id = data.get('player_id') or str(uuid.uuid4())
    player_name = data.get('player_name', f'Player{game_id}')
    
    if game_id not in marketplace['available_games']:
        return jsonify({'error': 'Game not found'}), 404
    
    game_info = marketplace['available_games'][game_id]
    
    # Check if game is full
    if game_info['current_players'] >= game_info['params']['max_players']:
        return jsonify({'error': 'Game is full'}), 400
    
    # Check if player already joined
    if any(p['id'] == player_id for p in game_info['players_joined']):
        return jsonify({'error': 'Already joined this game'}), 400
    
    # Add player to game
    game_info['players_joined'].append({'id': player_id, 'name': player_name})
    game_info['current_players'] += 1
    
    # Check if we have enough players to start
    if game_info['current_players'] >= game_info['params']['min_players']:
        # Start the game
        game_params = game_info['params']
        print(f"BEFORE CREATE_NEW_GAME: Current game_state players: {list(game_state.get('players', {}).keys())}")
        create_new_game(game_params['duration'], game_params['initial_usdc'], game_params)
        print(f"AFTER CREATE_NEW_GAME: Game_state players cleared: {list(game_state.get('players', {}).keys())}")
        
        # Add all players to the active game
        print(f"MARKETPLACE TO ACTIVE DEBUG: Starting game with {len(game_info['players_joined'])} players")
        print(f"MARKETPLACE TO ACTIVE DEBUG: Players to transfer: {game_info['players_joined']}")
        
        for player in game_info['players_joined']:
            print(f"MARKETPLACE TO ACTIVE DEBUG: Adding player '{player['id']}' (type: {type(player['id'])}) name: '{player['name']}' to active game")
            game_state['players'][player['id']] = {
                'name': player['name'],
                'usdc': game_state['initial_usdc'],
                'initial_usdc': game_state['initial_usdc'],
                'tokens': 0.0,
                'staked_tokens': 0.0,
                'debt': 0.0,
                'join_time': time.time(),
                'final_pnl': 0,
                'final_value': 0
            }
            print(f"MARKETPLACE TO ACTIVE DEBUG: Successfully added player '{player['id']}' to game_state['players']")
        
        print(f"MARKETPLACE TO ACTIVE DEBUG: Final active game players: {list(game_state['players'].keys())}")
        
        # NOW activate the game after all players are transferred
        game_state['active'] = True
        print(f"MARKETPLACE TO ACTIVE DEBUG: Game state activated: {game_state['active']}")
        
        # Remove game from marketplace
        del marketplace['available_games'][game_id]
        
        return jsonify({
            'success': True,
            'game_started': True,
            'message': 'Game started successfully'
        })
    else:
        return jsonify({
            'success': True,
            'game_started': False,
            'message': f'Joined game. Waiting for {game_info["params"]["min_players"] - game_info["current_players"]} more players.'
        })

@app.route('/create_lobby', methods=['POST'])
def create_lobby():
    """Create a new game lobby with custom parameters (legacy endpoint)"""
    data = request.get_json()
    
    # Game parameters
    game_params = {
        'duration': data.get('duration', 30),
        'initial_usdc': data.get('initial_usdc', 1000),
        'min_players': data.get('min_players', 2),
        'slope': data.get('slope', 2e-5),
        'tier_width': data.get('tier_width', 10000),
        'buy_fee': data.get('buy_fee', 0.02),
        'sell_fee': data.get('sell_fee', 0.035),
        'borrow_fee': data.get('borrow_fee', 0.015),
        'ltv': data.get('ltv', 0.99),
        'pulse_drain': data.get('pulse_drain', 0.04),
        'floor_tokens': data.get('floor_tokens', 10000),
        'initial_lf': data.get('initial_lf', 10000),
        'floor_fee_rate': data.get('floor_fee_rate', 0.55),
        'staker_fee_rate': data.get('staker_fee_rate', 0.4),
        'dev_fee_rate': data.get('dev_fee_rate', 0.05)
    }
    
    player_id = data.get('player_id') or str(uuid.uuid4())
    
    # Reset any existing lobby/game
    game_state['lobby'] = {
        'active': True,
        'creator': player_id,
        'game_params': game_params,
        'min_players': game_params['min_players'],
        'current_players': 0,
        'players_joined': []
    }
    game_state['active'] = False
    game_state['players'] = {}
    
    return jsonify({
        'success': True,
        'lobby_id': player_id,
        'message': 'Lobby created successfully'
    })

@app.route('/start_new_game', methods=['POST'])
def start_new_game():
    """Start a new game (admin function)"""
    data = request.get_json()
    duration = data.get('duration', 30)
    initial_usdc = data.get('initial_usdc', 1000)
    
    create_new_game(duration, initial_usdc)
    
    return jsonify({
        'success': True,
        'message': 'New game started'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True) 