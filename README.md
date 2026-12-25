# Rising Floors Game

A web page that simulates a token with a rising floor price. Loopers, holders and
arbitrage bots trade on a tiered bonding curve. The page shows the price, the floor,
the revenue and the profit of each group.

```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5001
```

`DEBUG=1 python app.py` starts the Flask debugger. Use it only on your own computer.

Tests: `pip install pytest && pytest`
