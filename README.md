# Rising Floors - Multiplayer Trading Game

A web-based multiplayer trading game built around a bonding curve protocol. Players compete in time-limited sessions using paper money to achieve the highest profit and loss (PnL).

## Game Overview

Rising Floors is a competitive trading game where players:
- Start with virtual USDC (paper money)
- Buy and sell tokens on a dynamic bonding curve
- Stake tokens to earn rewards
- Compete against other players for the best PnL
- Race against the clock in timed sessions

## How to Play

### Starting a Game
1. Enter your player name
2. Set game duration (5-120 minutes)
3. Set starting money ($100-$10,000)
4. Click "Join Game" to start or join an active session

### Game Mechanics

**Bonding Curve**: Token prices increase as more tokens are minted, creating a dynamic pricing mechanism.

**Floor Price**: A minimum price backed by the protocol treasury that provides downside protection.

**Staking**: Stake tokens to earn rewards from trading fees.

**LRE (Liquidity Rebalancing Events)**: Periodic events that may merge higher-priced tiers with the floor, potentially increasing the floor price.

### Trading Actions

- **Buy Tokens**: Purchase tokens with USDC at current market price
- **Sell Tokens**: Sell tokens back to the protocol for USDC
- **Stake Tokens**: Lock tokens to earn staking rewards
- **Unstake Tokens**: Unlock staked tokens (can be sold later)

### Winning

The player with the highest PnL (Profit and Loss) at the end of the time limit wins!

PnL = Current Portfolio Value - Starting USDC
Portfolio Value = USDC + (Tokens + Staked Tokens) × Market Price - Debt

## Technical Details

### Protocol Parameters
- **Buy Fee**: 2% fee on purchases
- **Sell Fee**: 3.5% fee on sales
- **Borrow Fee**: 1.5% for leveraged positions
- **Floor Fee Rate**: 55% of fees go to floor backing
- **Staker Fee Rate**: 40% of fees go to stakers
- **Dev Fee Rate**: 5% of fees for development

### Installation & Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the game:
```bash
python app.py
```

3. Open your browser to:
```
http://localhost:5001
```

### Features
- ✅ Real-time multiplayer gameplay
- ✅ Beautiful, responsive UI
- ✅ Live price charts
- ✅ Real-time leaderboard
- ✅ Paper money trading (no real funds)
- ✅ No artificial caps on token supply
- ✅ Time-limited sessions with automatic rewards
- ✅ No web3 components required

## Game Strategy Tips

1. **Watch the Premium**: High premiums (market price vs floor price) can indicate selling opportunities
2. **Stake Early**: Staking tokens early can provide consistent rewards from trading fees
3. **Monitor LRE Events**: These can significantly impact floor price and your holdings
4. **Timing Matters**: Last-minute trades before game end can be crucial
5. **Risk Management**: Don't put all funds into one position

## Development

Built with:
- **Backend**: Python Flask
- **Frontend**: Vanilla JavaScript, Chart.js
- **Protocol**: Custom bonding curve implementation
- **Real-time Updates**: Background threading for game state

Enjoy the game and may the best trader win! 🚀