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
    """End the current game and calculate final rankings"""
    game_state['active'] = False
    
    # Calculate final PnL for all players
    market_price = game_state['protocol'].get_market_price(100)
    
    for player_id, player in game_state['players'].items():
        total_value = player['usdc'] + (player['tokens'] + player['staked_tokens']) * market_price - player['debt']
        player['final_pnl'] = total_value - player['initial_usdc']
        player['final_value'] = total_value
    
    # Sort players by PnL
    rankings = sorted(game_state['players'].items(), key=lambda x: x[1]['final_pnl'], reverse=True)
    
    # Store final rankings
    game_state['final_rankings'] = rankings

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
    game_state['active'] = True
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
    
    if not game_state['active'] or not game_state['protocol']:
        return jsonify({
            'active': False,
            'message': 'No active game',
            'lobby': game_state.get('lobby', {})
        })
    
    if player_id not in game_state['players']:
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
        'final_rankings': game_state.get('final_rankings', [])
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
    
    # Create temporary agent for unstaking
    temp_agent = Agent('player', 0)
    temp_agent.staked_tokens = token_amount
    
    # Execute unstake through protocol
    game_state['protocol'].unstake(temp_agent, token_amount)
    
    # Update player balance
    player['staked_tokens'] -= token_amount
    player['tokens'] += token_amount
    
    return jsonify({
        'success': True,
        'unstaked_amount': token_amount,
        'new_token_balance': player['tokens'],
        'new_staked_balance': player['staked_tokens']
    })

@app.route('/create_lobby', methods=['POST'])
def create_lobby():
    """Create a new game lobby with custom parameters"""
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