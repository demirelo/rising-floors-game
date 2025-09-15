# Article #4: The Stakers—Patient Capital and Its Rewards

> **Important:** This article explains experimental, unaudited smart-contract mechanisms. It is **not** investment, legal, tax, or accounting advice, **nor** an offer or solicitation for any token, security, or financial product. **Nothing here guarantees performance, profit, yield, principal protection, or liquidity.** Outcomes depend on smart-contract code, external integrations (oracles/bridges), network conditions, and governance. Access to any product or distribution may be **restricted by law or eligibility** (e.g., sanctions, KYC/AML, or geographic limitations). **Past or simulated results are illustrative only.** You could lose all value. Review with your own advisors.

*How Floors transforms staking from dilutive farming into sustainable revenue sharing, while the rising floor redefines risk-adjusted returns.*

---

**Previously covered:** Article #1 introduced the concept of tokens with monotonically increasing floor prices. Article #2 revealed the dual-pool architecture, the core invariant $P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}}$, and the two liquidity sources. Article #3 explored how Floors presales create equal entry points with liquidation-free leverage, where participants can loop up to ~10× leverage by locking tokens as collateral. This creates two distinct participant classes: leveraged speculators who lock tokens to borrow, and patient stakers who capture protocol fees while the floor rises beneath them.

## Core Invariant (From Articles #1-2)

### The Core Invariant

$$P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}} \quad \text{where} \quad A_f = L_f - D$$

Where:
- $P_f^*$ = Published floor price (on-chain redemption floor computed from reserves and supply, effective at execution time, subject to contract performance)
- $A_f$ = Spendable floor backing (net assets spendable for redemptions)
- $L_f$ = Floor reserves (protocol's cash holdings)
- $D$ = Outstanding debt (loans against locked tokens)
- $S_f^*$ = Redeemable supply (excludes locked tokens; staked tokens remain inside)

### Technical Assumptions
The floor guardrail depends on:
- Smart contract correctness (no bugs or exploits)
- Protocol solvency ($A_f \geq P_f^* \cdot S_f^*$)
- Primary market operations (secondary markets may deviate temporarily)
- Network liveness and redemption execution capacity

## TL;DR

Staking on Floors routes a share of protocol fees (trading, origination, integrations, conservative treasury yield) to stakers in reserve assets while the **debt-aware floor** $P_f^* = \lfloor A_f / S_f^* \rfloor_{\text{tick}}$ (where $A_f = L_f - D$) remains non-decreasing. Staking stays liquid via the bonding-curve market; borrowing is enabled by **locking** (tokens exit $S_f^*$ during the loan period). Net result: real fee flow plus an improving downside bound over time.

## The Fundamental Distinction: Locking vs. Staking

Traditional DeFi conflates these concepts, but Floors separates them cleanly:

**Locking (to borrow):**
* Moves tokens out of $S_f^*$ (redeemable supply)
* Enables borrowing up to $g \cdot P_f^*$ per token
* Pays a one-time origination fee
* **No staking rewards while locked**
* Position remains encumbered until loan repayment

**Staking (to earn fees):**
* Tokens remain in $S_f^*$
* Earn fee distributions in reserve assets
* Time-weighted participation
* Can be sold on the curve at any time (weight resets on exit)
* Maintains full liquidity through the bonding curve

This separation matters. A leveraged participant who locks tokens to loop pays fees that flow to stakers and forfeits staking rewards during the lock period. They speculate on price appreciation above the floor. Stakers collect fees from protocol activity while the floor rises beneath them—fundamentally different risk profiles.

## Revenue Streams: Real Yield in Reserve Assets

Unlike inflationary staking that dilutes token value, Floors staking captures real economic activity and pays rewards in reserve assets (USDC, ETH, etc.), not in more tokens. You earn actual revenue, not dilutive emissions.

**Critical design:** All staker distributions are paid from the fee share routed to the staking module; the floor share is separately routed to $L_f$ so the debt-aware floor is designed to remain non-decreasing. This separation ensures that floor elevation continues regardless of staking dynamics.

> **Fee-flow framing.** Any fee flows are **protocol-level mechanics** requiring user action to participate/claim, and **do not represent dividends, interest, profit sharing, or rights in any entity**. Eligibility and access may be **restricted** by jurisdiction/verification. **No expectation of profit** should be formed from the efforts of a specific promoter or team.

### Revenue Split Architecture

Let daily trading fees be $F_{\text{trade}}=\phi_{\text{trade}} \cdot V$. Governance sets splits $\beta_{\text{floor}}$ to floor and $\beta_{\text{stake}}$ to stakers (with $\beta_{\text{floor}}+\beta_{\text{stake}} \le 1$):

$$
R_{\text{to floor}}=\beta_{\text{floor}} \cdot F_{\text{trade}},\quad
R_{\text{to stakers}}=\beta_{\text{stake}} \cdot F_{\text{trade}}
$$

*(Origination and other fees follow their own $\beta$ splits; governance sets each explicitly.)*

### One-Week Worked Example

**Assumptions (illustrative):**
- Weekly volume $V = \$5,000,000$; trading fee $\phi_{\text{trade}} = 0.40\% \Rightarrow F_{\text{trade}} = \$20,000$
- Splits: $\beta_{\text{floor}} = 60\%$, $\beta_{\text{stake}} = 30\%$ (10% elsewhere)
- New borrowing this week: \$1,200,000$ at origination rate $\phi(M) = 1.5\% \Rightarrow F_{\text{orig}} =$ \$18,000
- Origination splits: 50% to floor, 50% to stakers
- Redeemable supply $S_f^* = 1,000,000$ tokens; tick ignored for simplicity

**Flows (computed):**
- Trading fees to floor: $0.60 × 20,000 = \$12,000
- Trading fees to stakers: $0.30 × 20,000 = \$6,000
- Origination fees to floor: $0.50 × 18,000 = \$9,000
- Origination fees to stakers: $0.50 × 18,000 = \$9,000

**Totals:**
- Stakers receive: $\$6,000 + \$9,000 = \$15,000$
- Floor backing increases: $\Delta A_f =$ \$12,000 + \$9,000 = \$21,000
- Floor elevation (pre-tick): $\Delta P_f^* = \Delta A_f / S_f^* =$ \$21,000 / 1,000,000 = \$0.021

If the tick size is $0.001$, that represents 21 ticks of floor elevation this week.

### 1) Trading Fee Distribution

Every buy and sell on the bonding curve generates fees. A percentage $\beta_{\text{stake}}$ flows to stakers:

$$
R_{\text{trading}}=\phi_{\text{trade}} \cdot V_{\text{daily}} \cdot \beta_{\text{stake}}
$$

Where $\phi_{\text{trade}}$ is the trading fee rate (typically 0.3–1%) and $V_{\text{daily}}$ is daily volume. During volatile periods, volume spikes—stakers benefit from the chaos without taking directional risk.

### 2) Borrowing Origination Fees

The credit facility charges one-time fees when participants lock tokens to borrow (as described in Article #3):

$$
R_{\text{borrowing}}=\sum_i C_i \cdot g \cdot \phi(M_i)
$$

where $C_i$ is the borrower's collateral value at the floor, $g$ is LTV, and $\phi(M_i)$ is a premium-sensitive origination rate. Hot markets (high $M = P_{\text{spot}}/P_f^*$) trigger higher fees—patient capital profits.

### 3) Arbitrage Capture (Optional)

Price dislocations between primary and secondary markets can be partially internalized via:
* Tier-gap liquidity provisions
* JIT (Just-In-Time) vaults for cross-tier arbitrage
* Configurable priority hooks for rapid round-trips

These are governance-configurable options. Capture is bounded by fee tiers/limits, may be adjusted, or disabled. When enabled, stakers receive their allocated share without active participation.

### 4) Cross-Market Operations

As Floors expands across chains and markets:
* Bridge fees from cross-chain transfers
* Market-making spreads from inter-market arbitrage
* Integration fees from partner protocols

Each new market multiplies revenue streams for existing stakers.

### 5) Treasury Yield

Deployed reserves can generate baseline returns:

$$
R_{\text{yield}}=L_f \cdot r_{\text{safe}}
$$

Conservative deployment (e.g., lending markets, LSTs) aims to preserve liquidity while earning steady yield, subject to the haircut mechanism described in Article #2 for non-cash assets.

## Time-Weighted Distribution: Rewarding Commitment

Not all stakers are equal. The protocol rewards patience through a **saturating boost**:

$$
w(T)=1-e^{-kT},\qquad
\text{Share}_{\text{user}}=\frac{S_{\text{user}} \cdot w(T_{\text{user}})}{\sum_j S_j \cdot w(T_j)}
$$

with $w(T)$ capped at $w_{\text{max}}$ to prevent concentration. A 100-day staker earns materially more per token than a 10-day staker, reducing mercenary rotation and stabilizing the pool. Early stakers in new markets may receive additional multipliers.

## Floor Growth as Deterministic Downside Improvement

Floors introduce a third category of return driver: systematic appreciation via a **non-decreasing floor**—a state variable that improves your worst-case outcome over time.

$$
P_f^*(t+1) \ge P_f^*(t)
$$

In high-activity periods the floor rises through the two liquidity sources (revenue injection, liquidity reallocation) described in Article #2; in quiet periods it latches until new revenue accrues or policy reallocations occur. From a portfolio lens it's downside protection that strengthens with time. Example: at 2× floor, a 10% floor elevation compresses max drawdown by 5 percentage points.

## Risk-Adjusted Returns: Rewriting the Metrics

**Sharpe Ratio.** The numerator (fee flow + expected floor accretion) improves as the denominator (volatility) tends to compress when spot drifts toward the floor—yielding structurally better risk-adjusted returns, conditional on activity.

**Sortino Ratio.** Downside deviation can become very small as the floor narrows left-tail outcomes; upside remains uncapped—favorable asymmetry.

**Maximum Drawdown (bound).**

$$
\text{MDD}_{\text{max}}=\frac{P_{\text{entry}}-P_f^*}{P_{\text{entry}}}
$$

Buying at 2× floor implies a 50% protocol-enforced bound that shrinks as the floor rises. Buying at the floor yields a 0% bound (market prints can deviate intraday; on-chain redemptions settle at $P_f^*$ per contract rules on the primary market).

**VaR with a floor.** Define the deterministic loss bound:

$$
L_{\text{min}}(t)=\max\{0,\;P_{\text{entry}}-P_f^*(t)\}
$$

Compute return-based VaR on the empirical distribution but **truncate the left tail** at $-L_{\text{min}}(t)/P_{\text{entry}}$. The worst-case improves every time the floor elevates.

## The Staker's Advantage: Strategic Capital Deployment

Many users operate two sleeves:

* **Staking sleeve:** tokens earn fee distributions
* **Locking sleeve:** separate tokens are locked to access zero-interest borrowing

$$
\text{Effective_Yield}=R_{\text{staking}}+R_{\text{borrowed_deployment}}-\phi_{\text{origination}}
$$

Example: stake 600 tokens for income; lock 400 tokens to borrow at 50% LTV and deploy elsewhere. **Locked tokens forfeit staking rewards during the loan,** but still benefit from floor elevation. After repayment, they can rejoin the staking pool.

## Core Mechanism Parameters

* $L_f$: Floor reserves (reserve assets)
* $D$: Outstanding debt (all loans)
* $A_f=L_f-D$: Spendable floor backing
* $S_f^*$: Redeemable supply (excludes locked tokens; staked tokens remain inside)
* $P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}}$: Published floor (tick-rounded, where $A_f = L_f - D$)
* $g$: Loan-to-value ratio (typ. 70–95%)
* $\phi$: Fee rates (trading, origination)
* $\beta_{\text{floor}},\beta_{\text{stake}}$: Fee allocation splits
* $w(T)=1-e^{-kT}$: Time-weight; $k$ time constant; cap $w_{\text{max}}$
* $\Delta P$: Floor tick size

## Dynamic Yield Distribution: How Participation Affects Returns

Locking reduces the set of tokens competing for staking fees, boosting per-token distributions for active stakers and creating equilibria between staking and borrowing.

### Protocol Fee Distribution Scenarios

*Assume 1,000,000 total tokens, fees allocated to stakers = \$100k/year after splits, and floor growth of 5%/year from accumulated reserves.*

| Scenario             | Staked % | Locked (Borrowing) % | Unstaked & Unlocked % | Fees per Staked Token\* | Floor Growth | Effective APR\*\* |
| -------------------- | -------: | -------------------: | --------------------: | ----------------------: | -----------: | ----------------: |
| **Low Activity**     |      20% |                   5% |                   75% |               0.50 USDC |           5% |            10–15% |
| **Balanced**         |      40% |                  20% |                   40% |               0.25 USDC |           5% |         7.5–12.5% |
| **High Staking**     |      60% |                  10% |                   30% |              0.167 USDC |           5% |       6.67–11.67% |
| **Leverage Mania**   |      25% |                  50% |                   25% |               0.40 USDC |           5% |             9–14% |
| **Optimal Yield**    |      30% |                  40% |                   30% |              0.333 USDC |           5% |       8.33–13.33% |
| **Staking Dominant** |      70% |                   5% |                   25% |              0.143 USDC |           5% |       6.43–11.43% |

\* If total fees are \$X and the staker share is $\beta_{\text{stake}}$, replace \$100k with $\beta_{\text{stake}} \cdot X$.
\*\* Effective APR assumes token price between 1–2× floor value and is illustrative only.

**Observations:**
* **Staker's advantage:** More locking → fewer tokens share the fee pool → higher per-token fees for stakers (e.g., "Leverage Mania" vs "Balanced")
* **Participation paradox:** System security rises with staking rate, but individual APR can peak at moderate staking—natural equilibria emerge
* **Floor growth independence:** The 5% floor growth benefits all holders; stakers capture additional fee streams

## The Borrower—Staker Dynamic

```
Borrowers:
- Lock tokens as collateral (removed from S_f*)
- Pay one-time origination fees (flow to stakers per splits)
- Generate trading volume through leverage (trading fees)
- Indirectly drive floor growth via activity
- No staking rewards while tokens are locked

Stakers:
- Receive fees from borrower activity
- Benefit from reduced competition when tokens are locked
- Capture value from increased trading volumes
- Maintain liquidity while earning
- Tokens remain in S_f* and can be sold on curve
```

This dynamic self-regulates: excessive borrowing reduces staking competition (raising staker yields), while excessive staking compresses yields (nudging some participants to borrow instead).

## Risk Considerations and Legal Disclaimers

**No Guaranteed Returns.** All figures are illustrative. Returns depend on adoption, market conditions, smart-contract performance, and regulation. Tokens may lose all value.

**Regulatory Classification.** Tokens do not represent equity or debt claims. Classification varies by jurisdiction and may change. Staking rewards redistribute protocol fees based on participation; they are not dividends or guaranteed income.

**Protocol/Technical Risk.** Contracts can fail or be exploited; networks/bridges can halt, fork, or be attacked; oracles can fail. The coverage check described in Article #2 mitigates some risks but does not eliminate them.

**Market Risk.** Secondary prices can print below the floor during dislocations. Arbitrage mechanisms may fail. Liquidity for redemptions can be rate-limited. The primary market enforces the floor guardrail; secondary markets may deviate.

## The Staker's Paradox: Liquidity Through Commitment

Floors staking maintains liquidity via the bonding curve while enabling fee participation—a seeming paradox resolved by mechanism design. Stakers can exit by selling on the curve; doing so **resets time-weight to zero.** Redemptions at the floor price are processed through the primary market per contract rules. **Redemptions — throughput, not solvency.** The primary market is designed to prevent redemptions **below** the published floor price **when processed**, but **not** to guarantee instantaneous execution. During bursts, requests may queue FIFO; redemption price is **snapshotted on acceptance**. Temporary shortfalls can occur if reserves are in yield instruments and must be unwrapped. Smart-contract and network risks can still result in loss.

$$
\text{Value}_{\text{staking}}=\text{PV}(\text{Fee Distribution})+\text{Value}_{\text{floor elevation}}+\text{Value}_{\text{exit option}}
$$

## Case Study: Staking Through Market Cycles (Illustrative)

Assume splits $\beta_{\text{stake}}$ and $\beta_{\text{floor}}$ remain stable.

**Bull (Months 1–6).** Price runs to 5× floor; volume high → strong revenue; borrowing surges → origination fees; floor rises from \$1.00 to \$1.50 through the liquidity sources.

**Correction (Months 7–12).** Price retraces to 1.33× floor; fees moderate; borrowing cools; floor continues to \$1.80 as fees still flow.

**Accumulation (Months 13–18).** Price stabilizes ~1.4× floor; steady fees; moderate borrowing; floor reaches \$2.20 through consistent liquidity injection.

After 18 months (illustrative): entry \$1.00, floor \$2.20 (+120%); max protocol-enforced drawdown = 0% (floor never declined).

## The Efficient Frontier: Where Floors Staking Sits

```
Traditional:
- Bonds: low risk, low return
- Stocks: moderate risk/return
- Options: high risk/high return
- DeFi farming: extreme risk, unsustainable return

Floors Staking:
- Risk: decreases over time (rising floor)
- Return: moderate, sustainable (real revenue)
- Correlation: low (distinct mechanism)
- Liquidity: maintained (bonding curve)
```

A differentiator and potential portfolio diversifier: improving risk characteristics with time through monotonic floor elevation.

## Key Considerations for Stakers

* **Revenue depends on activity.** Floors amplifies healthy ecosystems, not zombie tokens. The two liquidity sources require genuine usage.
* **Time horizons matter.** The mechanism rewards patience through time-weighting and compounding floor elevation.
* **Premiums fluctuate.** Staking at 5× floor carries more risk than near-floor entries, though both benefit from floor elevation.
* **Governance.** Stakers may vote on fee parameters ($\beta$ splits), treasury policy, and protocol upgrades.
* **Taxes.** Fee distributions may be taxable income; floor elevation may be unrealized. Seek professional advice.

## The New Asset Class

Floors staking is neither traditional staking nor LPing. The bonding-curve contract itself provides two-sided liquidity with discrete tiers (as described in Article #2); participants stake a single asset, avoid impermanent loss, keep exit liquidity, and receive fee distributions in reserve assets. The rising, debt-aware floor provides programmatic downside improvement. Whether value accrues depends on usage, adoption, and regulatory acceptance—**nothing is guaranteed.**

**The future belongs to those who stake it.**

#### Jurisdiction & Eligibility

> **Access & eligibility.** Any future deployments may be **unavailable** to persons in certain jurisdictions (for example, **U.S., UK retail, EU retail**), to sanctioned persons, or to users who cannot complete any required verification. Nothing here is a public offering. Features and parameters may change without notice.

#### Banking/Insurance Clarity

> **No bank/insurance.** The protocol is **not** a bank, broker, dealer, fund, or insurer, and provides **no** deposit accounts or insurance. Assets are subject to loss from smart-contract failures, market conditions, or operational risks.

> Certain statements are **forward-looking** and involve risks and uncertainties. Actual results may differ materially due to technical failures, market conditions, governance changes, or regulatory developments. Any future features are **subject to change** and **may not be available** in some jurisdictions or to certain persons (e.g., **U.S. persons, UK retail, EU retail, sanctioned persons**). No banking, deposit-taking, or insurance services are provided; funds are **not** FDIC/FSCS/FINMA insured.

---

## Staking Parameter Glossary

| Symbol           | Description                                        |
| ---------------- | -------------------------------------------------- |
| $R_{\text{staking}}$    | Total revenue distributed to stakers               |
| $\beta_{\text{stake}}$  | Percentage of protocol fees allocated to stakers   |
| $\beta_{\text{floor}}$  | Percentage of protocol fees allocated to floor reserves |
| $S_{\text{user}}$       | Amount of tokens staked by user                    |
| $T_{\text{user}}$       | Staking duration (blocks or time)                  |
| $w(T)=1-e^{-kT}$ | Time-weighting function (capped at $w_{\text{max}}$)      |
| $k, w_{\text{max}}$     | Time constant and max weight cap                   |
| $\phi_{\text{trade}}$   | Trading fee rate                                   |
| $V_{\text{daily}}$      | Daily trading volume                               |
| $C_i$            | Collateral value at floor for borrower $i$         |
| $r_{\text{safe}}$       | Safe yield rate on treasury deployment             |
| $\sigma_d$       | Downside deviation (Sortino)                       |
| $\text{MDD}_{\text{max}}$      | Maximum drawdown from entry price                  |
| $L_{\text{min}}(t)$     | Deterministic loss bound at time $t$               |
| $\text{VaR}$            | Value at Risk at a confidence level                |
| $\text{PV}$             | Present value of future cash flows                 |
| $M$              | Market premium ratio $(P_{\text{spot}}/P_f^*)$            |
| $U$              | Utilization rate $(D/L_f)$                         |
| $\sigma$         | Market volatility measure                          |
| $g$              | Loan-to-value ratio                                |
| $\Delta P$       | Floor tick size                                    |