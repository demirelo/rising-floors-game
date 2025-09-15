# Article #2: Anatomy of Floors — How Permanent Price Support Actually Works

> **Important:** This article explains experimental, unaudited smart-contract mechanisms. It is **not** investment, legal, tax, or accounting advice, **nor** an offer or solicitation for any token, security, or financial product. **Nothing here guarantees performance, profit, yield, principal protection, or liquidity.** Outcomes depend on smart-contract code, external integrations (oracles/bridges), network conditions, and governance. Access to any product or distribution may be **restricted by law or eligibility** (e.g., sanctions, KYC/AML, or geographic limitations). **Past or simulated results are illustrative only.** You could lose all value. Review with your own advisors.

---

*In Article #1, [Floors: A Design for Floor-Backed Tokens](https://hackmd.io/j2JdoNrZTJe6hACBKPqSew), we introduced the concept of tokens with monotonically increasing floor prices and previewed the core mathematical invariant. This piece opens the engine room—with clear rules, simple mental models, and detailed exploration of how the mechanism achieves its guardrails.*

**Previously covered:** The fundamental problem of value leakage in traditional tokens and the philosophical approach of Floors to transform trading activity into permanent backing. We introduced the core invariant $P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}}$ where $A_f = L_f - D$.

**TL;DR:** Floors creates tokens with a programmatic minimum price that only goes up by transforming market activity and token demand into permanent onchain backing through a carefully orchestrated dual-pool architecture.

## Core Invariant and Notation

### Key Mathematical Symbols and Notation
- $P_f^*$ = Published floor price (onchain redemption floor computed from reserves and supply, effective at execution time, subject to contract performance)
- $P_f$ = Calculated floor price before tick-rounding
- $L_f$ = Floor reserves (protocol's cash holdings)
- $D$ = Outstanding debt (loans against locked tokens)
- $A_f = L_f - D$ = Spendable floor backing
- $S_f^*$ = Redeemable supply (excludes locked tokens; staked tokens remain inside)

### The Core Mathematical Invariant

$$P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}} \quad \text{where} \quad A_f = L_f - D$$

Floor price equals spendable assets divided by redeemable tokens, rounded down to tick. This price can only increase, never decrease.

### Token States: Clear Distinctions

Understanding how different token states affect the protocol is crucial. Here's the complete picture:

| State | In $S_f^*$? | Can Trade? | Earns Fees? | Can Borrow? | Notes |
|-------|------------|------------|-------------|-------------|-------|
| **Unstaked** | Yes | Yes | No | No | Default state, full liquidity |
| **Staked** | Yes | Yes | Yes | No | Earns time-weighted fee distributions |
| **Locked** | No | No | No | Yes | Removed from supply, enables borrowing |

This separation is fundamental to the protocol's design:
- **Locking** tokens (for borrowing) **decreases** $S_f^*$ while the position is encumbered and **does not** accrue staking distributions
- **Staking** leaves tokens **inside** $S_f^*$ and earns time-weighted fee distributions
- Operationally: locking changes supply composition; staking changes fee routing

### Technical Assumptions and Constraints
The floor guardrail depends on:
- Smart contract correctness (no bugs or exploits)
- Protocol solvency ($A_f \geq P_f^* \cdot S_f^*$)
- Primary market operations (secondary markets may deviate temporarily)
- Network liveness and redemption execution capacity

### Key Terms Glossary

* **Spendable reserves $A_f$**: assets the contract can pay out **immediately** (cash/instant swaps).
* **Redeemable supply $S_f^*$**: circulating supply **excluding** tokens locked as collateral.
* **Published floor $P_f^*$**: tick-rounded floor computed from $A_f$ and $S_f^*$; **non-decreasing**.
* **Snapshot at acceptance**: the redemption price is fixed when your request is accepted, then settled FIFO.
* **Pari passu**: equal seniority (same claim priority as floor liabilities).
* **Primary market (PIM)**: the contract redemption interface at the published floor.

## From Philosophy to Mechanism

Imagine holding a token where the minimum redemption price can only increase, never decrease. Not a promise or a target, but a contract-enforced mechanism verified by smart contracts.

Important to understand: Floors does not create demand or make tokens moon—it transforms trading activity into permanent price support. If a token lacks utility or demand, Floors cannot magically make it go up. What it does do is ensure your downside is capped and shrinking over time.

Floors achieves this through four carefully orchestrated components:

1. **A rising floor with reserves** that computes a minimum redemption price
2. **A stepwise bonding curve** above it (discrete tiers) for predictable trading
3. **Two liquidity sources** that continuously push the floor higher
4. **Debt-aware accounting** that is designed to ensure calculations are backed by real, spendable assets

Let us walk you through how these pieces fit together, starting with a mental model that makes everything click.

**The key insight in three lines:**
- Floor reserves ($L_f$) compute a floor price $P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}}$ that never decreases
- Stepwise tiers above the floor create predictable trading with zero slippage within each tier
- External liquidity (via revenue injection) and internal liquidity (via liquidity reallocation) continuously push the floor up, gradually absorbing tiers into the calculation

## The Mental Model: A Rising Floor with a Staircase Above

Picture a landscape where a computed floor price forms the bedrock foundation. This floor represents the minimum price at which any token holder can redeem on the primary market, but it is more than just a safety net—it is an active price level where trading can and does occur. Above this floor, a [stepwise bonding curve](https://medium.com/@demirelo/piecewise-constant-bonding-curves-fcc826449acd) rises like a staircase, creating distinct price tiers for trading.

![Diagram showing the floor area as smart-contract enforced redemption zone with stepwise bonding curve tiers rising above it](https://hackmd.io/_uploads/HyjsURWtxl.png)

The Floor Area, backed by reserves, is designed to ensure that tokens can always be redeemed at the floor price on the primary market. When market demand is low, trading might happen right at this floor level. The protocol will always honor sells at this price, drawing from floor reserves if necessary.

The Active Curve Area above represents tiers available for trading when demand pushes prices higher. Each tier has a fixed price and capacity—think of them as massive limit orders that are designed to be persistent. No slippage within a tier; price is discrete across tiers. You know exactly what price you will get.

![Animated diagram showing the floor price rising to absorb trading tiers over time](https://hackmd.io/_uploads/BJ_tR6WKex.gif)

As fees accumulate and flow into floor reserves, the floor rises and begins absorbing the lower tiers of the bonding curve. When the floor reaches a tier's price level and has sufficient reserves to honor that entire tier, the tier merges into the floor. What was once a higher trading tier becomes the new programmatically targeted minimum. This is how volatile value transforms into permanent backing.

## Redemptions: The Floor Guardrail in Practice

The floor price represents a contract-enforced **minimum redemption price** on the primary market. We compute and publish it from **spendable reserves** only: $P_f^*=\lfloor (L_f - D)/S_f^* \rfloor$, where $L_f$ is liquid assets, $D$ is any senior/pari-passu liability that reduces what is immediately spendable, and $S_f^*$ is redeemable supply.

**Every accepted redemption is designed to be fully covered** by these spendable reserves. The protocol is designed to maintain sufficient backing to honor all redemptions at the published floor price. When you redeem tokens at the floor, you receive the floor price worth of reserve assets (USDC, ETH, etc.) minus any applicable fees.

**Redemptions — throughput, not solvency.** The primary market is designed to prevent redemptions **below** the published floor price **when processed**, but **not** to guarantee instantaneous execution. During bursts, requests may queue FIFO; redemption price is **snapshotted on acceptance**. Temporary shortfalls can occur if reserves are in yield instruments and must be unwrapped. Smart-contract and network risks can still result in loss.

## Coverage Check: Solvency Guardrails

The protocol enforces a critical coverage check before any operation that could affect solvency:

$$A_f - \Delta D \geq P_f^* \cdot S_{f,\text{post}}^* + \text{buffer}$$

Where:
- $\Delta D$ = New debt being created
- $S_{f,\text{post}}^*$ = Redeemable supply after the operation
- $\text{buffer}$ = Safety margin (set by governance)

This check is designed to ensure that after accounting for any new loans, the remaining floor backing still covers all redeemable tokens at the published floor price plus a safety buffer.

## The Core Equation: One Formula, Total Transparency

The entire protocol's guardrail reduces to one line that anyone can verify onchain:

$$P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}}, \quad A_f = L_f - D$$

We compute the floor from **spendable reserves only** (cash and instantly usable assets). Yield-bearing wrappers are **excluded or haircutted** until unwrapped, so the published floor is always **payable**.

**Tick floor:** round down to the market's tick. (Absolute tick $\delta$: $\lfloor x \rfloor_{\delta} := \delta \,\big\lfloor x/\delta \big\rfloor$. Relative tick $\varepsilon$ (e.g., 1 bp): $\lfloor x \rfloor_{\varepsilon}$ is the greatest price on the geometric ladder $p_0(1+\varepsilon)^k$ not exceeding $x$.)

Your floor price $P_f^*$ equals your spendable assets $A_f$ divided by the redeemable supply $S_f^*$, rounded down to the tick. The spendable assets are the cash in your floor reserves $L_f$ minus any outstanding loans $D$. We only count actual spendable reserves, not IOUs from borrowers, keeping the guardrail conservative and trustworthy.

**Proof that redemptions cannot decrease the floor:**

If $x$ tokens redeem at the floor $P_f^*$:

$$A_f' = A_f - xP_f^*,\; S_f^{*'} = S_f^* - x$$

Then:

$$\frac{A_f'}{S_f^{*'}}=\frac{A_f-xP_f^*}{S_f^*-x}=P_f^*$$

With tick rounding, $\lfloor A_f'/S_f^{*'}\rfloor_{\text{tick}} = P_f^*$ (never lower).

*Why?* Because $A_f = P_f^* \cdot S_f^*$ (by definition), so $A_f - xP_f^* = P_f^*(S_f^* - x)$.

**Conclusion:** Redemptions at the floor leave the floor unchanged. Combined with revenue injection, the floor can only rise.

## Two Liquidity Sources

The protocol employs two liquidity sources to push the floor higher, each contributing in different market conditions:

### 1. Revenue Injection (External Liquidity)
Provides the most consistent upward pressure. Every trade generates fees, and a portion flows directly to floor reserves. With $10 million daily volume at 30 basis points fees and 50% going to the floor, that is $15,000 per day added to permanent backing—about $5.5 million annually that can never be withdrawn except through redemptions.

The annual floor elevation from fees follows:
$$\text{Annual Floor Lift} \approx V \cdot f \cdot \alpha \cdot 365$$

Where $V$ = daily volume, $f$ = fee rate, $\alpha$ = floor allocation percentage. Here $V$ is **average daily** volume.

Example: $10M daily volume × 0.3% fees × 50% to floor × 365 days = $5.475M annual floor injection.

Revenue injection also includes passive yield sources that keep the floor rising even during quiet periods. Floor reserves can be held in yield-bearing forms like aUSDC or sAVAX. As yield accrues, it adds to floor reserves, creating steady upward pressure. For wrapped reserves (aUSDC/sAVAX), $A_f$ uses redeemable value minus any protocol-specified haircut **(excluded or haircutted until unwrapped)**; wrapper/oracle/depeg risk is borne by the floor.

### 2. Liquidity Reallocation (Internal Liquidity)
Lets governance lock in gains during good times. When markets trade well above the floor and conditions are calm, excess liquidity can migrate from trading tiers down into floor reserves. The LRE follows strict but customizable, and governance-driven activation rules: only when market price exceeds floor by ≥X%, implied volatility ≤Y%, and ≥Z hours since last reallocation. These guardrails prevent manipulation and ensure stable conditions for value capture. All these conditions could be randomized to prevent frontruns.

Both liquidity sources feed into the same process: increase floor reserves → recalculate floor price → attempt to merge tiers if conditions allow.

## When Do Tiers Merge?

The floor price rises continuously with each revenue injection, but tier merging happens at specific moments when two conditions align:

$$\text{Merge next tier at }P_{\text{tier}}\text{ only if } P_f \ge P_{\text{tier}} \;\land\; A_f \ge P_{\text{tier}} \cdot S_{f,\text{post}}^{*}$$

where $S_{f,\text{post}}^{*}$ is the redeemable supply after the merge if any locks/unlocks are triggered by the merge. Merges are atomic; no partial merges.

This creates two rhythms of value accrual. You have the steady drumbeat of small floor elevations from daily fees—perhaps raising the floor by fractions of a percent. Then come the transformative moments when accumulated reserves enable a tier merge, potentially jumping the targeted price several percent at once.

## Credit Without Liquidations

Floors enables something counterintuitive: borrow against your tokens designed without protocol-triggered liquidations. You can lock tokens and borrow up to the Loan-to-Value (LTV, %) of the locked position's floor value. Since the floor can only increase, your loan cannot become under-collateralized with respect to $P_f^*.

Here is how it works safely: When you lock tokens for borrowing, they are removed from $S_f^*$. The protocol tracks all debt in $D$, which reduces the spendable reserves ($A_f = L_f - D$). You pay a one-time origination fee instead of ongoing interest, and part of that fee flows to floor reserves, raising the floor for everyone.

![Diagram showing debt accounting with floor reserves](https://hackmd.io/_uploads/SyrDM2Ztee.png)

**Coverage requirement:**
Before any loan draw, the protocol enforces:
$$A_f - \Delta D \geq P_f^* \cdot S_{f,\text{post}}^* + \text{buffer}$$

This is designed to ensure loans never compromise the published floor guardrail. If coverage fails, the transaction reverts.

The beauty is in the simplicity: no monitoring positions, no margin calls, no liquidation bots. You can borrow and forget about it until you are ready to repay.

## Market Alignment Through Profitable Arbitrage

The relationship between Floors and external markets creates a fascinating dynamic where arbitrage strengthens rather than extracts value.

### Simple Arbitrage Example: Floor Enforcement in Action

Let's say the floor price is $1.00, but due to temporary market conditions, a token is trading on Uniswap at $0.95. Here's what happens:

1. **Arbitrageur spots the opportunity**: Buy at $0.95 on Uniswap, redeem at $1.00 on Floors
2. **Execute the trade**: Purchase 10,000 tokens for $9,500 on Uniswap
3. **Redeem through Floors**: Sell those tokens to the protocol at the floor price of $1.00
4. **Profit**: Receive $10,000 from redemption, net profit of $500 minus gas fees

This arbitrage has two effects:
- **Immediate**: Buying pressure on Uniswap pushes the secondary market price back toward the floor
- **Long-term**: Each redemption reduces $S_f^*$, making future floor elevations more impactful per unit of fees

The protocol doesn't need to intervene—market forces naturally maintain price alignment. Arbitrageurs act as a distributed enforcement mechanism, ensuring secondary prices converge toward primary market values over time.

When external prices exceed bonding curve prices, the opposite arbitrage occurs: buy from the curve, sell externally. Each purchase generates revenue that permanently raises the floor. The stepwise curve makes these opportunities predictable, attracting sophisticated capital that keeps prices aligned while continuously feeding the liquidity sources.

## What This Enables: New Financial Primitives

The monotonically increasing floor unlocks financial products that were previously impossible. We envision a rich ecosystem of applications built on top of Floors, each leveraging the unique property that the floor can only rise.

Consider **options designed to retain some intrinsic value relative to future floor changes** (if any), **subject to** parameter settings, liquidity, oracle/bridge function, and smart-contract performance. Not an offer; availability may be restricted.

**Lending without liquidations** transforms DeFi borrowing from a high-stress activity into reduced-stress finance. No monitoring, no top-ups, no cascade liquidations that have caused significant losses across DeFi.

**Protocol reserves intended to accumulate** give DAOs certainty impossible with volatile holdings. Every transaction adds permanent backing. A DAO could issue time-locked positions knowing collateral value will be higher at maturity than issuance.

The possibilities extend further: structured products with capital-preservation goals, protocols intended to accumulate reserves, prediction markets with appreciating collateral. Each application leverages the same guarantee but solves different problems.

## Why This Feels Different

Traditional token markets operate on zero-sum competition. Early holders need later buyers to exit profitably, creating adversarial dynamics and boom-bust cycles.

Floors creates positive-sum cooperation. Every participant's activity strengthens everyone else's position. Early participants benefit from appreciation and fee accumulation. Later participants enter with stronger guarantees. Stakers earn from protocol activity. Borrowers pay origination fees that raise the floor. Even arbitrageurs contribute through their trading activity.

The designed rising floor transforms the emotional experience from anxiety to anticipation. Instead of watching charts with dread, holders watch fee accumulation with satisfaction. Each transaction adds another brick to the foundation. The cognitive burden of constant decision-making disappears when your downside is bounded and shrinking.

## Safety Through Simplicity

The protocol maintains straightforward invariants: spendable assets must always cover the floor price times redeemable supply. The floor price never decreases. Sustained undercuts are arbitraged away; transient dislocations can occur. Tiers only merge when fully backed. These are not complex mechanisms—they are simple rules that compound into robust guardrails.

## Key Considerations

**Floors amplifies good tokens, not bad ones.** The protocol transforms trading activity into permanent backing, but it needs actual activity to work. A token with genuine utility and active trading might see its floor rise steadily from fees. A token nobody uses will see minimal floor growth—just passive yield trickling in. Think of Floors as infrastructure that makes good tokens better, not magic that fixes broken ones.

**The floor price is your safety net on the primary market, not necessarily your market price.** The protocol is designed to ensure you can always redeem at the floor on the primary market, but most trading happens above it on the bonding curve. Secondary markets may temporarily trade below the floor but are arbitraged toward convergence. During bear markets, prices might consolidate at the floor. During bull runs, they could trade multiples above it. The floor keeps rising either way, turning volatility into permanent value over time.

**Growth follows activity.** High-volume tokens generate substantial fees that compound into floor elevation. Low-volume tokens grow slowly, primarily from yield on reserves. This is by design—the protocol rewards actual usage, not just holding. The more a token is traded and used, the faster its targeted minimum rises.

**Like all DeFi, this is experimental technology.** Smart contracts can have bugs. Yield strategies carry risks. Governance decisions matter. The regulatory landscape is evolving. But the core mechanism is simple and verifiable onchain—you can always check the math yourself. The protocol prioritizes transparency and simplicity over complexity.

**The beauty is in the alignment.** Every trade, every arbitrage, every loan origination—they all push the floor higher. Even in quiet periods, yield accumulates. The protocol does not promise overnight riches. It is designed to target that today's floor will be higher than yesterday's, and tomorrow's will be higher still. For tokens with real utility and active communities, that is a powerful foundation to build on.

## The Path Forward

Floors represents more than a new token mechanism. It is a new relationship between protocols and participants built on accumulation rather than extraction, contract-enforced mechanics rather than probabilistic hope, and aligned incentives rather than adversarial competition.

**Next:** [Article #3: Presales & Leverage—Reimagining Token Launch](https://hackmd.io/@vksMWRQiRKCBQRaQsZwL-w/floors-presale) explores how flat-price presales and liquidation-free leverage work within the Floors framework, introducing supply-based vesting and spot leverage through the credit facility while preserving the monotonic floor that makes it all possible.

**The floor mechanism offers a new approach to token economics worth understanding.**

---
#### Jurisdiction & Eligibility

> **Access & eligibility.** Any future deployments may be **unavailable** to persons in certain jurisdictions (for example, **U.S., UK retail, EU retail**), to sanctioned persons, or to users who cannot complete any required verification. Nothing here is a public offering. Features and parameters may change without notice.

#### Banking/Insurance Clarity

> **No bank/insurance.** The protocol is **not** a bank, broker, dealer, fund, or insurer, and provides **no** deposit accounts or insurance. Assets are subject to loss from smart-contract failures, market conditions, or operational risks.

> Certain statements are **forward-looking** and involve risks and uncertainties. Actual results may differ materially due to technical failures, market conditions, governance changes, or regulatory developments. Any future features are **subject to change** and **may not be available** in some jurisdictions or to certain persons (e.g., **U.S. persons, UK retail, EU retail, sanctioned persons**). No banking, deposit-taking, or insurance services are provided; funds are **not** FDIC/FSCS/FINMA insured.