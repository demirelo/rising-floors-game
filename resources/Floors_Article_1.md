# Floors: A Design for Floor-Backed Tokens

> **Important:** This article explains experimental, unaudited smart-contract mechanisms. It is **not** investment, legal, tax, or accounting advice, **nor** an offer or solicitation for any token, security, or financial product. **Nothing here guarantees performance, profit, yield, principal protection, or liquidity.** Outcomes depend on smart-contract code, external integrations (oracles/bridges), network conditions, and governance. Access to any product or distribution may be **restricted by law or eligibility** (e.g., sanctions, KYC/AML, or geographic limitations). **Past or simulated results are illustrative only.** You could lose all value. Review with your own advisors.

## TL;DR

Traditional tokens lose value through spreads, slippage, and extraction by centralized entities. Floors creates tokens with rising floor prices by transforming market activity into permanent onchain backing. A dual-pool architecture with a stepwise bonding curve is designed to ensure minimum prices that only increase, providing downside protection designed to improve with activity while enabling unlimited upside potential.

*Consider reviewing [this primer](https://hackmd.io/LPkRsLQrTLyud-womC3HLQ) if you are new to DeFi.*
 

## The Problem: Value Leakage in Traditional Tokens

Most tokens leak value. 

Spreads, slippage, and market-maker incentives siphon capital *directly* out of the community, and very little of that activity turns into lasting support for the token itself. After witnessing this pattern for over a decade, where many tokens suffer from **drawdowns of more than 90%** from all-time highs, it is time to address this fundamental problem from first principles with some DeFi engineering.

### Why do token prices fall?

* **Thinning liquidity when it matters most.** Liquidity providers (LPs) and market makers (MMs) widen spreads or pull inventory in drawdowns, causing sell orders to hit air pockets and price gaps to lower.

* **Reflexive deleveraging.** Collateral is marked to market, funding costs bite, and cascading liquidations push prices further down.

* **External rent extraction.** A large share of trading economics accrues to CEXs/MMs, not to the token's own balance sheet or community.

* **Supply overhangs.** Emissions and unlocked cliffs create predictable sell pressure that the market must absorb.

What if tokens had a **minimum price that rose with market activity**?
What if tokens had **built-in leverage designed without protocol-triggered liquidations**?
What if **fees and time spent by the community accrued to permanent onchain backing** rather than leaking out?

These principles converge in a mechanism that fundamentally restructures how value accrues to token holders—a mechanism we have been refining through years of work on bonding curves and market microstructure.

Our thesis:

* Primary-market redemptions are designed not to execute below the published floor price; secondary markets may deviate temporarily.

* Move **away from spreadsheet tokenomics** toward **dynamic issuance** that responds to real usage.
* Move **away from time-based vesting** toward **supply- and KPI-based vesting** that rewards outcomes.
* Move **away from fixed team/insider allocations** toward **community- and governance-decided allocations** over time.

* And give holders confidence that **time spent in an active market** translates into **better conditions and reduced downside risk**.

### **Enter Floors:** Tokens with **rising floor prices**

![Diagram showing the Floors protocol architecture with rising floor prices supported by trading activity and reserves](https://hackmd.io/_uploads/SySlU9tYxx.png)

Floors implements a tiered bonding curve with a dual-pool architecture where every trade contributes to a permanent reserve pool that acts as an onchain price floor. When tokens are purchased, a percentage of the purchase amount is allocated to this backing reserve. When tokens are sold, they cannot trade below the published floor price computed from this reserve. As trading volume increases, so does the floor. **Redemptions — throughput, not solvency.** The primary market is designed to prevent redemptions **below** the published floor price **when processed**, but **not** to guarantee instantaneous execution. During bursts, requests may queue FIFO; redemption price is **snapshotted on acceptance**. Temporary shortfalls can occur if reserves are in yield instruments and must be unwrapped. Smart-contract and network risks can still result in loss. It creates a one-way ratchet that captures value from speculation and converts it into permanent price support. 

Unlike traditional AMMs, where LPs can withdraw liquidity at any time, or unlike buyback-and-burn mechanisms that merely reduce supply while leaving price discovery entirely to market forces, Floors create a programmatic price floor backed by locked collateral, creating a monotonically increasing minimum value that benefits all holders.

This is not just theory. Early explorations, such as Baseline (YES) and Nirvana (ANA), demonstrated market appetite for floor-style designs; however, each faced unique challenges that informed our approach. 

Floors reframes this floor token model as a platform. By standardizing the rising floor as a primitive, it enables the creation of entirely new financial products. Imagine options that can never expire worthless because the floor provides minimum value, or lending protocols where Floors tokens serve as self-appreciating collateral that reduces liquidation risk over time, or new token sales mechanisms where the public can buy tokens at the absolute minimum price designed to limit downside to the floor level.

## Technical Preview: Core Notation and Invariant

To prepare you for the detailed mechanics in subsequent articles, here is the fundamental mathematical framework that governs the Floors protocol:

### Core Invariant

$$P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}} \quad \text{where} \quad A_f = L_f - D$$

Where:
- $P_f^*$ = Published floor price (on-chain redemption floor computed from reserves and supply, effective at execution time, subject to contract performance)
- $A_f$ = Spendable floor backing (net assets spendable for redemptions)
- $L_f$ = Floor reserves (protocol's cash holdings)
- $D$ = Outstanding debt (loans against locked tokens)
- $S_f^*$ = Redeemable supply (excludes locked tokens; staked tokens remain inside)
- $\lfloor \cdot \rfloor_{\text{tick}}$ = Rounding down to the nearest market tick

This invariant is designed to ensure that the floor price can only increase, never decrease, creating the monotonic floor elevation that defines the protocol.

### Key Terminology

Throughout this series, we will use consistent terminology:
- **Floor reserves** ($L_f$): The actual assets backing the floor price
- **Redeemable supply** ($S_f^*$): Tokens that can be sold or redeemed
- **Floor elevation**: The process of the floor price increasing
- **Primary market**: The Floors bonding curve where the floor guardrail is enforced
- **Secondary markets**: External DEXs/CEXs that may temporarily trade below floor

### Technical Assumptions

The floor guardrail depends on:
- Smart contract correctness (no bugs or exploits)
- Protocol solvency ($A_f \geq P_f^* \cdot S_f^*$)
- Primary market operations (secondary markets may deviate temporarily)
- Network liveness and redemption execution capacity

### Regulatory Considerations

This article describes experimental DeFi mechanisms that are not investment advice or a solicitation to buy tokens. The protocol operates within established smart contract frameworks but regulatory classification may vary by jurisdiction. The mechanisms described are protocol features that may not function as intended, and all participants should:

- Conduct their own legal and financial research
- Understand that token values may be zero
- Recognize that regulatory treatment remains uncertain and may change
- Consult qualified legal and financial advisors before participation
- Acknowledge that the "floor" represents a mechanical guardrail subject to onchain conditions

The protocol does not provide any warranties and maintains non-custodial design with full user control of assets. Governance mechanisms allow protocol evolution but do not constitute legal agreements or assurances.

## Article Series Overview

This is the first in a series exploring the Floors **architecture**:

* **#2: [Anatomy of Floors](https://hackmd.io/C7tmdG3SQ2qXhta2AUfpCw)** - How permanent price support actually works  
* **#3: [Presale & Leverage Reimagined](https://hackmd.io/SBBEHeNST3mbuziJPVSWEw)** - Spot leverage and credit without liquidations  
* **#4: [The Stakers](https://hackmd.io/nUwmsSqwRmi5hphHLzV5tg)** - Patient capital and its rewards 

Join us as we transition from vision to implementation, from philosophy to practice. Each article will include opportunities to engage, question, and shape what we are building together through governance discussions and community feedback channels.

We look forward to welcoming you onchain soon.

## Jurisdiction & Eligibility

> **Access & eligibility.** Any future deployments may be **unavailable** to persons in certain jurisdictions (for example, **U.S., UK retail, EU retail**), to sanctioned persons, or to users who cannot complete any required verification. Nothing here is a public offering. Features and parameters may change without notice.

## Banking/Insurance Clarity

> **No bank/insurance.** The protocol is **not** a bank, broker, dealer, fund, or insurer, and provides **no** deposit accounts or insurance. Assets are subject to loss from smart-contract failures, market conditions, or operational risks.

> Certain statements are **forward-looking** and involve risks and uncertainties. Actual results may differ materially due to technical failures, market conditions, governance changes, or regulatory developments. Any future features are **subject to change** and **may not be available** in some jurisdictions or to certain persons (e.g., **U.S. persons, UK retail, EU retail, sanctioned persons**). No banking, deposit-taking, or insurance services are provided; funds are **not** FDIC/FSCS/FINMA insured.