# Article #3: Presales & Leverage — Reimagining Token Distribution

> **Important:** This article explains experimental, unaudited smart-contract mechanisms. It is **not** investment, legal, tax, or accounting advice, **nor** an offer or solicitation for any token, security, or financial product. **Nothing here guarantees performance, profit, yield, principal protection, or liquidity.** Outcomes depend on smart-contract code, external integrations (oracles/bridges), network conditions, and governance. Access to any product or distribution may be **restricted by law or eligibility** (e.g., sanctions, KYC/AML, or geographic limitations). **Past or simulated results are illustrative only.** You could lose all value. Review with your own advisors.

*How Floors transforms token launches from zero-sum speculation into leveraged accumulation with liquidation-free credit.*

---

**Previously covered:** In Article #1, we introduced the concept of tokens with monotonically increasing floor prices. Article #2 revealed the dual-pool architecture where trading fees flow to permanent reserves, establishing a one-way ratchet. We explored the core invariant $P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}}$ where $A_f = L_f - D$, the two liquidity sources (revenue injection, liquidity reallocation), and the coverage check that is designed to ensure solvency. This foundation enables borrowing designed without protocol-triggered liquidations.

## Core Invariant and Mechanics Recap

### The Core Invariant

$$P_f^* = \Big\lfloor \frac{A_f}{S_f^*} \Big\rfloor_{\text{tick}} \quad \text{where} \quad A_f = L_f - D$$

Where:
- $P_f^*$ = Published floor price (onchain redemption floor computed from reserves and supply, effective at execution time, subject to contract performance)
- $A_f$ = Spendable floor backing (net assets spendable for redemptions)
- $L_f$ = Floor reserves (protocol's cash holdings)
- $D$ = Outstanding debt (loans against locked tokens)
- $S_f^*$ = Redeemable supply (excludes locked tokens; staked tokens remain inside)

### Coverage Check (from Article #2)

$$A_f - \Delta D \geq P_f^* \cdot S_{f,\text{post}}^* + \text{buffer}$$

This is designed to ensure that after accounting for new loans, the remaining floor backing covers all redeemable tokens at the published floor price plus a safety buffer.

### Technical Assumptions
The floor guardrail depends on:
- Smart contract correctness (no bugs or exploits)
- Protocol solvency ($A_f \geq P_f^* \cdot S_f^*$)
- Primary market operations (secondary markets may deviate temporarily)
- Network liveness and redemption execution capacity

## TL;DR

Floors presales offer flat pricing where everyone enters at the contract-enforced floor. Participants can loop up to ~10x gross leverage (~7-8x net after fees) by locking tokens and borrowing against floor value. Credit designed without protocol-triggered liquidations—loans are open-term with one-time origination fees. Dynamic fees scale with market premiums and external rates, bounded by governance rails. Supply-based vesting prevents manipulation. Team allocation scales inversely with community leverage (from 3.7% to 27.5% in typical scenarios), aligning all participants. The multi-day presale period largely neutralizes presale-phase MEV while giving everyone fair access. Worst-case primary outcome is redeeming at $P_f^*$ net of fees; secondary markets can print below floor temporarily but are arbitraged to parity.

## Key Parameters (Per Market)
- Floor tick $\Delta P$
- LTV $g$ and max loop count
- Fee schedule $\phi(M)$ vs premium $M = P_{spot}/P_f^*$ with min/max rails
- Utilization cap $U_{max} = D/L_{f,\text{cash}}$ 
- Vesting multiplier $\lambda$ (+ optional floor milestones)
- Team commission $c$
- Fee splits (floor/stakers/treasury)
- Safety buffers (for coverage)

---

Traditional token launches create predictable extraction patterns. Early investors secure massive discounts only to dump on later participants. This model persists because alternatives seemed impossible—until now.

Floors reimagines token distribution through **flat-price presales** where everyone buys at the floor price. No tiered rounds. No preferential allocations. No ability to redeem below the published floor on the primary market. Just pure price discovery starting from a contract-enforced minimum that only rises. Add leverage designed without protocol liquidations through the credit facility, and you create a launch mechanism that aligns rather than divides participants.

## The Presale: Everyone Starts at the Floor

> **Any distribution mechanics described are conceptual; if executed, participation would be subject to eligibility, transfer restrictions, and applicable law.**

Traditional presales create cascading cliffs. Seed investors at $0.20, Series A at $0.50, public at $1.00. Each tier exists to dump on the next. The result is predictable: massive day-one unlocks trigger death spirals as early investors race to lock in gains before others exit.

Floors presales work differently. **Everyone buys at the same initial floor price $P_0$**—whether you commit $100 or $10 million. This price becomes the permanent floor on the primary market. No participant can redeem below their entry through the protocol. Primary-market downside caps at the floor; upside is unbounded by the mechanism.

Consider a new token launching at a $1.00 floor price. During the presale period—typically lasting several days to ensure broad participation and largely neutralize presale-phase MEV by removing timing edges—participants commit reserve assets (USDC, ETH, etc.) to mint tokens at exactly $1.00. These tokens remain locked until the presale ends. Once the period closes, the bonding curve activates with the floor permanently set at $1.00. The curve trading typically begins at an elevated price point above the floor, creating immediate price discovery opportunity. From that moment forward, the token can trade at $1.01, $10, or $1000 on the primary curve—but redemptions on the primary market cannot settle below $P_f^*$.

![Figure 1: Post-presale price dynamics showing floor support and upward-only movement](https://hackmd.io/_uploads/Hku86nXFge.png)
*Following the presale, the floor might start at a higher price if a percentage of collected fees during the presale period flows to floor reserves. The floor provides permanent price support while allowing unlimited upside through the bonding curve.*

The multi-day presale window serves a critical function: **it eliminates presale-phase sandwich/front-run MEV** by removing timing edges. Everyone has time to analyze, decide, and participate at their chosen leverage level without racing against bots or insiders during initial distribution. This deliberate pacing transforms what is usually a frantic scramble into a thoughtful distribution process. During presale, orders are *commit-and-lock*; there is no price-time priority to frontrun, so **presale-phase sandwich and latency-arb MEV are structurally eliminated**.

However, once the bonding curve activates for post-presale trading, standard MEV vectors re-emerge. Bots can front-run large purchases, execute sandwich attacks around trades, and compete for early positions as the curve begins price discovery above the floor. Floors provides downside protection designed without protocol liquidations, but it does not inherently prevent MEV extraction during ongoing trading operations. Projects launching through Floors should consider implementing additional MEV mitigation strategies—such as batch auctions, private mempools, or MEV-resistant infrastructure—to maintain fair trading conditions beyond the initial presale period.

## Leverage Without Liquidation: The Credit Facility

> ### Two distinct actions
>
> **Locking (to borrow)** is not staking. When you lock:
>
> * Your tokens are **removed from** the redeemable supply $S_f^*$.
> * You can borrow up to $g \cdot P_f^*$ per token.
> * You pay a one-time origination fee; **you do not earn staking distributions while locked**.
> * Position stays encumbered until repayment.
>
> **Staking (to earn fees)** keeps tokens **inside** $S_f^*$ and earns time-weighted fee distributions in reserve assets. You can sell anytime on the curve (weight resets on exit).
>
> **Implication for leverage examples:** Looping calculations should **not** assume staking rewards on locked collateral. Fees paid during loops are costs; staking yield applies only to staked (unlocked) balances.

Here is where Floors breaks from every DeFi lending protocol before it. Traditional leverage means constant anxiety: monitor your health factor, add collateral during downturns, pray you do not get liquidated in a flash crash. One bad wick and your position evaporates.

The Floors credit facility is designed without protocol-triggered liquidations. **Borrowing capacity is issued against floor value, not spot price**. With loan-to-value ratio $g$, a holder locking $S$ tokens at floor $P_f^*$ can draw up to $g \cdot P_f^* \cdot S$ in reserves (subject to the coverage check introduced in Article #2). Loans are open-term with a one-time origination fee (redraws incur new origination)—no periodic interest accrues. When the floor rises, borrowing capacity increases proportionally without adding collateral.

The math is elegantly simple. Lock 1000 tokens with a $1.00 floor price. If the LTV is set at 90%, you can borrow up to $900 in reserve assets. Use those reserves however you like—buy more tokens, deploy to other protocols, or hold stable assets. Your debt remains fixed at $900, and your collateral cannot be liquidated by the protocol because the floor price only rises on the primary market.

When the floor rises to $1.10, your borrowing capacity increases to $990 (at 90% LTV) without adding collateral. The same locked tokens now support more credit. This reflexive mechanism rewards patient participants—the longer you wait, the more the protocol works in your favor.

**Coverage implementation:** Recalling the coverage check from Article #2, with $S_{f,\text{post}}^*$ denoting redeemable supply after applying any new locks in the draw bundle, a new draw $\Delta D$ is permitted only if:

$$A_f - \Delta D \geq P_f^* \cdot S_{f,\text{post}}^* + \text{buffer}$$

Here, **`buffer`** is a fixed or function-of-size safety margin (e.g., bps of notional) set by governance. If the inequality fails, **new borrows pause** until floor elevation through fees/yield/LRE raises $A_f$ or redemptions reduce $S_f^*$.

It is important to understand that **locking tokens for borrowing is different from staking** (covered in Article #4). Locked tokens cannot be sold or transferred until the debt is repaid and they do not accrue staking rewards. This creates a commitment mechanism where leverage users signal long-term alignment by temporarily removing their tokens from circulation.

## Looping: Recursive Leverage at the Floor

The true innovation emerges when you combine presales with the credit facility through **looping strategies**. Instead of committing $1000 to buy 1000 tokens, you can amplify your position through recursive borrowing and buying—all at the targeted floor price. Users seeking maximum theoretical leverage may choose to pay fees additively on top of their position to achieve the highest possible amplification.

### The Mathematics of Looping

Let us formalize the leverage calculation that investors will scrutinize:

- $g$ = LTV ratio (e.g., 0.90)
- $\phi$ = effective per-loop fee rate (origination + trading fees, net of non-reinvestable splits)
- $\eta = g(1-\phi)$ = reinvestment fraction per loop

Net leverage follows a geometric series:
$$L_{\text{net}} = 1 + \eta + \eta^2 + ... = \frac{1}{1-\eta}$$

**Leverage sensitivity to parameters:**

| LTV $g$ | Fee $\phi$ | $\eta=g(1-\phi)$ | Net leverage $L_{\text{net}}=1/(1-\eta)$ |
|---------|------------|------------------|-------------------------------------------|
| 0.90    | 3%         | 0.873            | 7.87×                                    |
| 0.90    | 4%         | 0.864            | 7.35×                                    |
| 0.85    | 3%         | 0.825            | 5.71×                                    |

This table demonstrates how our ~7-8x net leverage claim holds across reasonable parameter ranges.

* "No staking rewards accrue on locked balances; illustrative yield example applies only to unstaked/staked tokens (not guaranteed; may be zero or negative)."

### Presale Transaction Flow

The entire loop executes atomically in a single transaction or bounded batch:

1. User commits reserve → mints at $P_0$
2. Contract locks minted tokens
3. Borrow at LTV $g$ against floor value (not spot)
4. Recycle borrow proceeds into more mints at $P_0$
5. Repeat steps 2-4 up to the loop cap; apply per-loop fee schedule
6. Non-leveraged mints unlock at launch; leveraged mints vest per supply milestones

This atomic bundling, combined with the multi-day presale window, largely neutralizes front-running and MEV extraction during the presale phase.

![Figure 2: Presale leverage metrics showing net position vs fees paid](https://hackmd.io/_uploads/rJS3o3mYxe.png)
*Higher leverage amplifies positions but requires proportionally higher fee commitments upfront. Primary-market downside is bounded by the floor; **net of fees**, your worst case at redemption is the fees you paid. **Redemptions — throughput, not solvency.** The primary market is designed to prevent redemptions **below** the published floor price **when processed**, but **not** to guarantee instantaneous execution. During bursts, requests may queue FIFO; redemption price is **snapshotted on acceptance**. Temporary shortfalls can occur if reserves are in yield instruments and must be unwrapped. Smart-contract and network risks can still result in loss.*

## Canonical End-to-End Example: Alex's Leveraged Launch Journey

Let's follow Alex, a DeFi user, through a complete Floors token launch journey. We'll track how $A_f$, $S_f^*$, and $P_f^*$ evolve, and see the mechanics in action.

### Setup & Parameters
- **Initial floor price**: $P_0 = $1.00
- **LTV**: $g = 0.85$ (85%)
- **Per-loop fee**: $\phi = 3\%$
- **Initial reserves**: $L_f = $100,000 (cash-like assets)
- **Initial redeemable supply**: $S_f^* = 50,000$ tokens
- **Coverage buffer**: $buffer = $500
- **Tick size**: $\Delta P = $0.01

**Starting state**: $A_f = L_f - D = $100,000 - $0 = $100,000; $P_f^* = $100,000/50,000 = $2.00

### Phase 1: Presale Purchase & Looping (Day 0)

Alex commits $10,000 to the presale and chooses to leverage up through looping:

1. **Initial purchase**: $10,000 → mints 10,000 tokens at $1.00 floor
2. **First loop**:
   - Locks 10,000 tokens as collateral (removed from $S_f^*$)
   - Borrows: 10,000 × 0.85 = $8,500
   - Origination fee (3%): $8,500 × 0.03 = $255
   - Net proceeds after fee: $8,500 - $255 = $8,245
   - Mints 8,245 additional tokens at $1.00
   - Running total: 18,245 tokens (10,000 locked + 8,245 new)

3. **Second loop**:
   - Locks additional 8,245 tokens
   - Borrows: 8,245 × 0.85 = $7,008
   - Origination fee: $7,008 × 0.03 = $210
   - Net proceeds: $7,008 - $210 = $6,798
   - Mints 6,798 additional tokens
   - Running total: 25,043 tokens

4. **Third loop**:
   - Locks additional 6,798 tokens
   - Borrows: 6,798 × 0.85 = $5,778
   - Origination fee: $5,778 × 0.03 = $173
   - Net proceeds: $5,778 - $173 = $5,605
   - Mints 5,605 additional tokens
   - Running total: 30,648 tokens

5. **Fourth loop**:
   - Locks additional 5,605 tokens
   - Borrows: 5,605 × 0.85 = $4,764
   - Origination fee: $4,764 × 0.03 = $143
   - Net proceeds: $4,764 - $143 = $4,621
   - Mints 4,621 additional tokens
   - Final total: 35,269 tokens

**Summary after looping**: 
- Alex holds 35,269 locked tokens
- Total fees paid: $255 + $210 + $173 + $143 = $781
- Total borrowed: $8,500 + $7,008 + $5,778 + $4,764 = $26,050
- Effective leverage: 35,269 / 10,000 = 3.53x

**State changes**: 
- $S_f^*$ decreases by 35,269 locked tokens
- $D$ increases by $26,050
- $A_f = L_f - D$ adjusts accordingly

### Phase 2: Post-Launch Trading (Days 1-30)

The token launches with the floor at $1.00. Trading begins at $1.25 (25% premium). Over 30 days:
- Daily volume: $50,000
- Trading fees (0.5%): $250/day
- 60% of fees to floor reserves: $150/day
- Total floor elevation from fees: $150 × 30 = $4,500
- New floor reserves: $L_f = $100,000 + $4,500 = $104,500
- New floor calculation: $P_f^* = ($104,500 - $26,050) / (50,000 - 35,269) = $78,450 / 14,731 = $5.32 (before tick rounding)

**Alex's position**: Still locked, no staking rewards earned on locked tokens, but borrowing capacity increased based on new floor value

### Phase 3: Partial Repayment & Strategic Repositioning (Day 31)

The floor has risen. Alex decides to:
1. **Repay $10,000** of the $26,050 debt
2. **This unlocks proportionally**: ($10,000 / $26,050) × 35,269 = 13,534 tokens
3. **Stake 10,000 tokens** of the unlocked amount for fee participation
4. **Keep 3,534 tokens** liquid for potential trading

**New state**: 
- Remaining debt: $16,050
- Remaining locked: 21,735 tokens
- Staked: 10,000 tokens (earning fee distributions)
- Liquid: 3,534 tokens

### Phase 4: Long-term Value Accrual (Days 32-90)

Over the next 60 days with continued activity:
- Floor rises through fee accumulation
- Alex's staked tokens earn fee distributions in reserve assets
- Locked position's borrowing capacity increases with floor elevation
- No liquidation risk despite market volatility

### Key Lessons From Alex's Journey

* **Leverage amplifies exposure** — Alex turned $10,000 into 35,269 tokens (3.53x leverage)
* **Fees are the cost of leverage** — $781 in origination fees for the amplified position
* **Locking ≠ staking** — Locked tokens don't earn staking rewards but enable borrowing
* **Time rewards patience** — Floor elevation increases borrowing capacity over time
* **Flexible unwinding** — Partial repayments allow strategic repositioning
* **No liquidation anxiety** — Position remains safe regardless of market volatility

This example demonstrates how Floors transforms speculation into structured value accumulation, with mechanics that reward patient, strategic participation over gambling.

## Dynamic Fees: Capitalizing on Market Premiums

The protocol implements sophisticated fee mechanisms that scale with market conditions, ensuring value capture during high-activity periods while remaining competitive during normal operations.

**External rate anchoring** pulls reserve asset borrowing rates from multiple venues (TWAP median-of-medians) through oracle feeds. When USDC rates rise on Aave, Compound, and other majors, the protocol's origination fees adjust accordingly. This is designed to ensure competitive pricing while capturing appropriate value for credit designed without protocol liquidations.

**Premium-responsive scaling** increases fees based on $M = P_{\text{spot}}/P_f^*$. Base fees might sit at 0.5-1.0%, adding 0-400 basis points when $M$ is high. This mechanism captures value during speculative frenzies while keeping costs low during accumulation phases.

**Failure mode handling** ensures robustness: Fees are bounded by governance-set **min/max rails** (e.g., 0.5–5.0% per loop). If oracles fail or become stale, the system **reverts to base fees** and may restrict new borrowing until data integrity returns.

The market creator determines presale parameters including fee structures and distribution splits. This flexibility allows each launch to optimize for its specific community while maintaining the core design that floors only rise.

## Team Allocation: Aligning Founders Through Leverage

One of the most innovative aspects of Floors presales is how project team allocations scale inversely with community participation. The mechanism creates fascinating game theory that aligns founders with their community's risk appetite.

### The Allocation Formula

Let us formalize the mechanism:
- Presale raises $R$ at price $P_0$
- Commission to team: $cR$ (e.g., $c=5\%$)
- Community net leverage: $L_c$
- Team net leverage on commission: $L_t$

Initial supply components:
$$S_c = (R/P_0) \cdot L_c, \quad S_t = (cR/P_0) \cdot L_t$$

Team share of initial supply:
$$\text{Team %} = \frac{S_t}{S_c + S_t} = \frac{c \cdot L_t}{L_c + c \cdot L_t}$$

### Concrete Example

With $c=5\%$ commission and team achieving $L_t=7.6\times$ through max looping:

- **Conservative community** ($L_c=1$): Team gets 27.5% of initial supply
- **Moderate community** ($L_c=5$): Team gets 7.1% of initial supply  
- **Aggressive community** ($L_c=10$): Team gets 3.7% of initial supply

This creates beautiful alignment. Teams benefit when their community is conservative (through higher relative allocation) but also benefit when their community is aggressive (through higher absolute token prices from increased demand and fee generation that raises the floor faster). Either way, teams hold leveraged positions just like their community, sharing the same upside potential and downside protection.

## Supply-Based and KPI-Based Vesting: Protecting the Commons

Leverage without limits would destabilize any system. Floors implements **supply-based vesting** to ensure sustainable growth while preserving the benefits of amplified positions. Moreover, the protocol can extend this to **KPI-based vesting** where floor price growth serves as a more robust metric for unlocking tokens.

### The Supply-Based Vesting Function

**Notation:** 
$S_0$ = total supply at TGE; 
$S(t)$ = total supply now (all tranches);
$S_f^*$ = redeemable supply used in the floor calculation.

Define vesting tied to supply growth with cliff protection:
- Choose cliff multiplier $\alpha$ (e.g., 1.5×) for minimum growth before any unlocks
- Choose target multiplier $\lambda$ (e.g., 3×) for full vesting completion
- $S_{\text{cliff}} = \alpha \cdot S_0$ and $S_1 = \lambda \cdot S_0$

$$\text{Claimable fraction} = \begin{cases}
0 & \text{if } S(t) < S_{\text{cliff}} \\
\min\left(1, \frac{S(t) - S_{\text{cliff}}}{S_1 - S_{\text{cliff}}}\right) & \text{if } S(t) \geq S_{\text{cliff}}
\end{cases}$$

**Concrete Example:** Imagine a token launches with $S_0 = 1$ million tokens after the presale ends. The protocol sets $\alpha = 1.5$ (cliff) and $\lambda = 3$ (full vesting), creating these dynamics:

- **At launch to 1.49M supply**: Claimable = 0%. All leveraged tokens remain completely locked
- **At 1.5M supply** (cliff reached): Claimable = 0%. Vesting threshold achieved but no unlock yet
- **At 2M supply**: Claimable = (2M - 1.5M)/(3M - 1.5M) = 33%. First meaningful unlock after substantial growth  
- **At 2.25M supply**: Claimable = (2.25M - 1.5M)/(3M - 1.5M) = 50%. Half unlocked
- **At 3M supply or beyond**: Claimable = 100%. Your entire leveraged position is freely tradeable

### KPI-Based Vesting: Floor Price as the North Star

Supply expansion can sometimes be gamed through wash trading or inorganic issuance. **Floor price growth** presents a more robust KPI because it directly reflects real economic value flowing into the protocol through fees, yield, and genuine trading activity. The floor only rises when actual value accumulates—it cannot be manipulated through circular trades or artificial volume.

The protocol can implement **floor-price-gated vesting** that creates even stronger alignment:

$$\text{Claimable fraction} = \begin{cases}
0 & \text{if } P_f^* < P_{\text{cliff}} \\
\min\left(1, \frac{P_f^* - P_{\text{cliff}}}{P_{\text{target}} - P_{\text{cliff}}}\right) & \text{if } P_f^* \geq P_{\text{cliff}}
\end{cases}$$

Where:
- $P_{\text{cliff}} = \beta \cdot P_0$ (e.g., $\beta = 1.2$ means 20% floor growth before cliff ends)
- $P_{\text{target}} = \gamma \cdot P_0$ (e.g., $\gamma = 2.0$ means 100% floor growth for full vesting)

**Hybrid approach:** Combine both metrics for maximum robustness. Tokens unlock based on whichever metric is more conservative: 

$$\text{Claimable} = \min(\text{Supply-based fraction}, \text{Floor-based fraction})$$

This dual-gating ensures that leveraged participants only unlock when the protocol achieves both genuine growth (supply expansion) and real value accrual (floor elevation). Only healthy protocols with both metrics advancing unlock leveraged positions.

Non-leveraged presale tokens unlock immediately when the presale ends. You bought 1000 tokens with cash? They are yours to trade, stake, or hold from day one. But leveraged positions vest gradually as the protocol proves its economic viability through floor elevation, aligning long-term incentives with sustainable value creation.

## Real-World Applications: Beyond Simple Launches

The combination of flat presales and liquidation-free leverage enables entirely new token distribution models:

**Highly-speculative tokens** like memecoins or experimental protocols can offer presales where participants leverage up to capture massive upside while knowing their downside is limited to the floor value. The credit facility transforms speculation from pure gambling into calculated risk-taking with defined boundaries.

**DeFi protocols** can launch with presale participants immediately able to borrow against their tokens to provide liquidity elsewhere. The floor design makes these tokens superior collateral compared to traditional volatile assets.

**NFT projects** can fractionalize collections with floor tokens, letting collectors leverage their positions designed without protocol liquidations. Blue chip NFT exposure becomes accessible to smaller participants through looped positions.

**RWA tokens** gain immediate utility as borrowing collateral, with the credit facility providing bridge liquidity while real-world assets settle. The floor price reflects minimum asset value while markets discover appropriate premiums.

**DAO treasuries** can diversify through leveraged positions in other floor tokens, knowing their maximum downside is limited to fees paid rather than total capital loss. Credit facilities enable sophisticated treasury strategies without existential risk.

## Secondary Markets and Arbitrage

The primary market (Floors bonding curve) defines the redeemable floor, but secondary venues like DEXs or CEXs may temporarily quote below it. This creates arbitrage opportunities: buy on secondary markets below floor, redeem through the primary curve at the floor price. Because supply is only minted or burned via the primary curve, it always maintains the balance sheet to support floor redemptions.

The protocol does not market-buy; **arbitrageurs** buy discounted tokens on secondary venues and redeem against the primary curve, which always has balance-sheet capacity because mint/burn is restricted **to the curve**. This dual-market dynamic actually strengthens the floor guardrail. Arbitrageurs act as a distributed enforcement mechanism, ensuring secondary prices converge toward primary market values. Market forces naturally maintain the floor across all venues over time.

## Network Effects and Aligned Incentives

The genius of Floors presales lies not just in individual mechanisms but in how they create self-reinforcing growth dynamics. Supply-based vesting transforms every leveraged participant into an active promoter—the faster the protocol grows and supply expands, the faster their tokens unlock. Floor-based vesting adds another layer: only real value accrual through fees and yield can unlock positions, ensuring participants focus on sustainable growth rather than empty metrics.

Meanwhile, higher leverage participation generates more fees that raise the floor, which attracts more participants seeking that guaranteed minimum, which drives more activity that unlocks vesting tokens faster. The team allocation mechanism adds another layer: whether the community chooses conservative positions (giving teams higher allocation) or aggressive leverage (driving token prices higher through fee generation), both paths lead to sustainable growth. 

Even the credit facility contributes to network effects—as the floor rises, existing loans become more capital efficient, demonstrating the model's superiority and attracting more sophisticated capital. Every participant, from day-one leveragers to patient holders to active traders, benefits from the success of others, creating a positive-sum game where individual incentives perfectly align with collective growth.

## The Builder's Perspective

For projects launching tokens, Floors presales solve multiple problems simultaneously:

**No more discount drama.** Everyone buying at the same price eliminates resentment over insider deals. Your community starts unified rather than divided into tiers.

**Immediate utility through credit.** Token holders can borrow against positions from day one, creating actual use cases beyond speculation. This utility drives genuine demand rather than pure price speculation.

**Sustainable growth mechanics.** Supply-based and floor-based vesting create long-term alignment. Quick flippers get filtered out early while believers benefit from patient participation and real value creation.

**Flexible parameter control.** Teams determine presale parameters including fees, LTV ratios, vesting metrics, and distribution splits. This customization ensures each launch can optimize for its specific goals while maintaining core floor guardrails.

**VC compatibility.** Structured conversion mechanisms and enhanced leverage access allow projects with existing investors to participate without compromising presale fairness or early investor rights.

## The Participant's Edge

For individuals participating in launches, the benefits compound:

**Downside protection** through the floor means your worst case on the primary market is the fees you paid. Traditional launches can go to zero; floor tokens maintain their redeemable minimum value net of any fees incurred.

**Leverage designed without protocol liquidations** lets you amplify upside without existential risk. Market crashes do not trigger forced unwinding—you control your exit timeline.

**Time arbitrage** becomes your friend. The longer you wait, the higher the floor rises from accumulated fees and yield. Patience literally pays.

**Transparent mechanics** mean everyone sees the same rules. No hidden unlocks, no surprise dumps, no insider games. The smart contracts enforce fairness programmatically.

**Composable positions** let you use credit facility borrows throughout DeFi. Your floor tokens become productive collateral from day one rather than locked capital.

## Legal and Regulatory Considerations

The protocol operates within established DeFi frameworks, with all mechanisms executed through transparent smart contracts. Participants maintain full custody of their assets. No promises of returns are made—the floor mechanism simply is designed to target a mathematical minimum based on protocol reserves, subject to smart contract correctness and the coverage invariant. The "floor" is **mechanical** and not an insured guardrail; redemptions depend on onchain solvency and network liveness.

Loans carry no periodic interest (only a one-time origination fee at draw or loop). While the floor provides downside protection on the primary market, token values above the floor remain subject to market forces and can decline to the floor. Secondary market prices may trade below the floor temporarily. All fees and parameters are disclosed upfront and enforced programmatically. 

Participants should understand the risks: smart contract vulnerabilities, oracle failures, parameter misconfiguration, and the amplification of losses through leverage relative to fees paid. The experimental nature of these mechanisms requires careful consideration before participation.

## The Path Forward

Floors presales and leverage represent more than incremental improvements—they are fundamental reimaginings of how tokens launch and how leverage works in DeFi. By computing entries at the contract-enforced floor, designing without protocol-triggered liquidations, and aligning all participants through fees that raise everyone's minimum value, the protocol creates dynamics where cooperation beats competition.

This is experimental technology with real risks. Smart contracts can have bugs. Leverage amplifies both gains and losses relative to fees paid. Market dynamics might differ from models. But the core innovation—everyone starts equal, nobody gets liquidated by the protocol, all activity raises the floor—offers a compelling alternative to extractive launch models that have dominated crypto since the beginning.

**Next:** [Article #4: The Stakers—Patient Capital and Its Rewards](link-here) explores how staking in Floors creates a new asset class that captures fee flows, enables credit access, and compounds value through time—all while maintaining liquidity through the bonding curve.

**The revolution is not just rising floors. It is rising together.**

---

#### Jurisdiction & Eligibility

> **Access & eligibility.** Any future deployments may be **unavailable** to persons in certain jurisdictions (for example, **U.S., UK retail, EU retail**), to sanctioned persons, or to users who cannot complete any required verification. Nothing here is a public offering. Features and parameters may change without notice.

#### Banking/Insurance Clarity

> **No bank/insurance.** The protocol is **not** a bank, broker, dealer, fund, or insurer, and provides **no** deposit accounts or insurance. Assets are subject to loss from smart-contract failures, market conditions, or operational risks.

> Certain statements are **forward-looking** and involve risks and uncertainties. Actual results may differ materially due to technical failures, market conditions, governance changes, or regulatory developments. Any future features are **subject to change** and **may not be available** in some jurisdictions or to certain persons (e.g., **U.S. persons, UK retail, EU retail, sanctioned persons**). No banking, deposit-taking, or insurance services are provided; funds are **not** FDIC/FSCS/FINMA insured.

---

## Parameter Glossary

| Symbol | Description |
|--------|-------------|
| $A_f$ | Spendable floor backing (floor reserves minus debt) |
| $L_f$ | Floor reserves (protocol's cash holdings) |
| $L_{f,\text{cash}}$ | Spendable (cash-like) portion of $L_f$ |
| $D$ | All outstanding debt (senior/pari passu to redemptions) |
| $S_f^*$ | Redeemable supply (excludes locked collateral) |
| $S_{f,\text{post}}^*$ | Redeemable supply **after** applying new locks in current bundle |
| $P_f^*$ | Published floor price (tick-rounded, latched) |
| $P_0$ | Initial floor price at presale |
| $g$ | Loan-to-value ratio |
| $\phi$ | Per-loop fee rate |
| $\eta$ | Reinvestment fraction ($g(1-\phi)$) |
| $M$ | Market premium ratio ($P_{\text{spot}}/P_f^*$) |
| $U_{\text{max}}$ | Maximum utilization cap |
| $\alpha$ | Supply cliff multiplier |
| $\lambda$ | Supply target multiplier for full vesting |
| $\beta$ | Floor price cliff multiplier |
| $\gamma$ | Floor price target multiplier |
| $c$ | Team commission percentage |
| $\Delta P$ | Floor tick size |
| `buffer` | Safety margin in coverage check |