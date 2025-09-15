# DeFi Primer & Glossary

If you're new to DeFi, here's a quick primer on key concepts used throughout these articles:

## Core DeFi Concepts
* **AMM (Automated Market Maker)**: Smart contracts that enable decentralized token trading without traditional order books. Examples: Uniswap, SushiSwap, Curve.
* **LP (Liquidity Provider)**: Users who deposit token pairs into AMMs to facilitate trading and earn fees.
* **Impermanent Loss**: Temporary loss LPs experience when token prices change relative to when they deposited.
* **Slippage**: The difference between expected and actual trade prices due to low liquidity or large order sizes.

## Lending & Borrowing
* **LTV (Loan-to-Value)**: Maximum percentage of collateral value that can be borrowed (e.g., 75% LTV means borrowing up to 75% of collateral value).
* **Health Factor**: Ratio showing how close a position is to liquidation (below 1.0 triggers liquidation in traditional protocols).
* **Liquidation**: Automatic sale of collateral when a position becomes under-collateralized to protect lenders.
* **Origination Fee**: One-time fee paid when borrowing, typically a percentage of the loan amount.

## Trading & MEV
* **MEV (Maximal Extractable Value)**: Profit frontrunners and arbitrageurs extract from reordering transactions.
* **Sandwich Attack**: MEV strategy where a trade is "sandwiched" between two frontrunner transactions.
* **CEX (Centralized Exchange)**: Traditional crypto exchanges like Binance, Coinbase (vs DEX = decentralized).
* **DEX (Decentralized Exchange)**: Permissionless trading platforms built on blockchain.

## Advanced Concepts
* **Bonding Curve**: Mathematical relationship between token price and supply that enables dynamic pricing.
* **Arbitrage**: Buying and selling the same asset across different markets to profit from price differences.
* **Oracle**: External data feeds providing real-world information (prices, rates) to smart contracts.
* **Utilization Rate**: Percentage of available liquidity currently being used in a protocol.

## Risk Terms
* **Smart Contract Risk**: Vulnerabilities or bugs in code that could lead to loss of funds.
* **Counterparty Risk**: Risk that a protocol or user fails to fulfill their obligations.
* **Depeg**: When a stablecoin loses its peg to the intended value (e.g., USDC dropping below $1).
* **Volatility**: Price fluctuation magnitude over time.

This primer covers the essential concepts—refer to the glossary at each article's end for protocol-specific terms.