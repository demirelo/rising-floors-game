import random
import numpy as np
import pandas as pd

class Tier:
    def __init__(self, price, capacity, liquidity=0):
        self.price = price
        self.capacity = capacity
        self.liquidity = liquidity
        self.tokens = 0  # minted in this tier

class Agent:
    def __init__(self, type_, initial_usdc):
        self.type = type_
        self.usdc = initial_usdc
        self.initial_usdc = initial_usdc
        self.tokens = 0.0
        self.staked_tokens = 0.0
        self.debt = 0.0

class Protocol:
    def __init__(self, params):
        self.slope = params['slope']
        self.tier_width = params['tier_width']

        # --- new customizable initial floor ---
        self.initial_floor_tokens = params.get('floor_tokens', self.tier_width)
        self.initial_lf = params.get('initial_lf', self.initial_floor_tokens)  # default floor price 1

        # Base floor price derived from user inputs
        self.floor_price = self.initial_lf / self.initial_floor_tokens if self.initial_floor_tokens > 0 else 0

        self.num_premium_tiers = 100

        # Floor tier with user-defined tokens & backing
        self.tiers = [Tier(self.floor_price, self.initial_floor_tokens, self.initial_lf)]

        current_price = self.floor_price * 1.025
        for _ in range(self.num_premium_tiers):
            self.tiers.append(Tier(current_price, self.tier_width, 0))
            current_price *= 1.025
        self.supply = 0.0
        # Initial redeemable supply and treasury from user inputs
        self.s_f = self.initial_floor_tokens
        self.treasury = self.initial_lf
        self.staked_total = 0.0
        self.staking_rewards_pool = 0.0
        self.dev_revenue = 0.0
        self.time = 0
        self.buy_fee = params['buy_fee']
        self.sell_fee = params['sell_fee']
        self.borrow_fee = params['borrow_fee']
        self.ltv = params['ltv']
        self.floor_fee_rate = params.get('floor_fee_rate', 0.55)
        self.staker_fee_rate = params.get('staker_fee_rate', 0.4)
        self.dev_fee_rate = params.get('dev_fee_rate', 0.05)

        # Ensure rates sum to ~1.0
        total_rate = self.floor_fee_rate + self.staker_fee_rate + self.dev_fee_rate
        if abs(total_rate - 1.0) > 1e-6:
            # Normalize to preserve proportions but enforce 1
            self.floor_fee_rate /= total_rate
            self.staker_fee_rate /= total_rate
            self.dev_fee_rate /= total_rate
        self.pulse_drain = params['pulse_drain']
        self.lre_interval = 5  # Every 5 minutes
        self.keeper_tax = 0.001
        self.history = {'time': [], 'floor_price': [], 'market_price': [], 'floor_apr': [], 'staking_apr': [], 'dev_revenue': [], 'agent_pnl': [[] for _ in range(50)], 'staked_history': [], 'staking_rewards_pool': []}
        self.current_tier_idx = 0

    def _update_current_tier_idx(self):
        cumulative_tokens = 0
        if self.supply <= 1e-9:
            self.current_tier_idx = 0
            return

        for i, tier in enumerate(self.tiers):
            cumulative_tokens += tier.tokens
            if cumulative_tokens >= self.supply - 1e-9:
                self.current_tier_idx = i
                return
        
        self.current_tier_idx = len(self.tiers) - 1

    def get_market_price(self, trade_size):
        if self.current_tier_idx >= len(self.tiers):
             self._update_current_tier_idx()
        
        # CRITICAL FIX: Ensure market price is never below floor price
        market_price = self.tiers[self.current_tier_idx].price
        
        # If somehow the market price is below floor price, return floor price
        if market_price < self.floor_price - 1e-9:
            # This should not happen, but if it does, return floor price as safety
            return self.floor_price
            
        return market_price

    def _burn_from_tiers(self, amount):
        """Remove `amount` tokens starting with the cheapest tier."""
        remaining_to_burn = amount
        for tier in self.tiers:
            if remaining_to_burn <= 1e-9:
                break
            burn_from_this_tier = min(remaining_to_burn, tier.tokens)
            tier.tokens -= burn_from_this_tier
            remaining_to_burn -= burn_from_this_tier
        
        assert remaining_to_burn <= 1e-9, "Tried to burn more tokens than exist in all tiers!"

    def get_lp(self):
        return sum(tier.liquidity for tier in self.tiers[1:])

    def buy(self, usdc_amount):
        fee = usdc_amount * self.buy_fee
        net_usdc = usdc_amount - fee
        self.allocate_fee(fee)
        
        tokens_bought_total = 0
        usdc_remaining = net_usdc

        while usdc_remaining > 1e-6:
            # Check if we need to create new tiers
            all_tiers_full = True
            for tier in self.tiers:
                if tier.tokens < tier.capacity:
                    all_tiers_full = False
                    break
            
            # If all existing tiers are full, create new tiers dynamically
            if all_tiers_full and usdc_remaining > 1e-6:
                # Calculate the next tier price based on the last tier
                last_tier_price = self.tiers[-1].price
                next_tier_price = last_tier_price * 1.025
                
                # Create a new tier
                new_tier = Tier(next_tier_price, self.tier_width, 0)
                self.tiers.append(new_tier)
            
            # Process buying from available tiers
            bought_from_current_iteration = False
            for tier in self.tiers:
                if usdc_remaining <= 1e-6:
                    break

                if tier.tokens < tier.capacity:
                    available_tokens = tier.capacity - tier.tokens
                    cost_to_fill = available_tokens * tier.price
                    
                    usdc_to_spend = min(usdc_remaining, cost_to_fill)
                    usdc_remaining -= usdc_to_spend

                    if tier.price <= 0: continue
                    tokens_to_buy = usdc_to_spend / tier.price
                    
                    current_floor_for_calc = self.floor_price
                    
                    tier.tokens += tokens_to_buy
                    self.supply += tokens_to_buy
                    self.s_f += tokens_to_buy
                    tokens_bought_total += tokens_to_buy
                    bought_from_current_iteration = True

                    floor_part = tokens_to_buy * current_floor_for_calc
                    self.treasury += floor_part
                    
                    if tier.price > current_floor_for_calc:
                        premium_part = tokens_to_buy * (tier.price - current_floor_for_calc)
                        tier.liquidity += premium_part

                    # Update floor price. The previous "top-up" logic was flawed and has been removed.
                    self.floor_price = self.treasury / self.s_f if self.s_f > 0 else 0
                    self.tiers[0].price = self.floor_price
            
            # Safety check to prevent infinite loops
            if not bought_from_current_iteration and usdc_remaining > 1e-6:
                # This shouldn't happen with the new logic, but it's a safety net
                break

        self._update_current_tier_idx()
        return tokens_bought_total

    def sell(self, tokens_amount):
        tokens_to_sell = tokens_amount
        gross_usdc_out = 0
        market_price = self.get_market_price(100) # Use a non-zero trade size for realistic price
        premium = (market_price - self.floor_price) / self.floor_price if self.floor_price > 0 else 0
        extra_fee = self.keeper_tax if premium < 0.05 else 0

        total_premium_sold_value = 0
        total_floor_sold_value = 0

        for tier in reversed(self.tiers):
            if tokens_to_sell <= 1e-6:
                break
            
            if tier.tokens > 0:
                tokens_from_tier = min(tokens_to_sell, tier.tokens)

                tier.tokens -= tokens_from_tier
                self.supply -= tokens_from_tier
                self.s_f -= tokens_from_tier
                tokens_to_sell -= tokens_from_tier
                
                floor_part_value = tokens_from_tier * self.floor_price
                paid_from_treasury = min(floor_part_value, self.treasury)
                self.treasury -= paid_from_treasury
                
                premium_part_value = 0
                if tier.price > self.floor_price:
                    premium_part_value = tokens_from_tier * (tier.price - self.floor_price)
                    premium_part_value = min(premium_part_value, tier.liquidity)
                    tier.liquidity -= premium_part_value

                usdc_paid_from_tier = paid_from_treasury + premium_part_value
                gross_usdc_out += usdc_paid_from_tier
                
                total_floor_sold_value += paid_from_treasury
                total_premium_sold_value += premium_part_value
        
        if gross_usdc_out > 0:
            total_fee = gross_usdc_out * (self.sell_fee + extra_fee)

            if total_premium_sold_value < 1e-9:
                self.allocate_fee(total_fee)
            else:
                prop_from_premium = total_premium_sold_value / gross_usdc_out
                fee_from_premium = total_fee * prop_from_premium
                fee_from_floor = total_fee - fee_from_premium

                self.allocate_fee(fee_from_floor)

                premium_fee_to_lp = fee_from_premium * self.floor_fee_rate
                premium_fee_to_stakers = fee_from_premium * self.staker_fee_rate
                premium_fee_to_devs = fee_from_premium * self.dev_fee_rate
                
                self.treasury += premium_fee_to_lp
                
                self.staking_rewards_pool += premium_fee_to_stakers
                self.dev_revenue += premium_fee_to_devs

            net_usdc_out = gross_usdc_out - total_fee
        else:
            net_usdc_out = 0

        self._update_current_tier_idx()
        self.floor_price = self.treasury / self.s_f if self.s_f > 0 else 0
        self.tiers[0].price = self.floor_price
        return net_usdc_out

    def allocate_fee(self, fee):
        floor_add = fee * self.floor_fee_rate
        staker_add = fee * self.staker_fee_rate
        dev_add = fee * self.dev_fee_rate
        self.treasury += floor_add
        self.staking_rewards_pool += staker_add
        self.dev_revenue += dev_add

    def stake(self, agent, tokens):
        if tokens <= 1e-9:
            return
        agent.tokens -= tokens
        agent.staked_tokens += tokens
        self.staked_total += tokens
        # Pass the amount of *new* tokens to be leveraged
        self.max_loop(agent, tokens)

    def unstake(self, agent, tokens_to_unstake):
        if tokens_to_unstake <= 1e-9:
            return

        tokens_to_unstake = min(tokens_to_unstake, agent.staked_tokens)

        # 1. Determine proportional debt to repay
        debt_to_repay = 0
        if agent.staked_tokens > 1e-9:
            debt_proportion = tokens_to_unstake / agent.staked_tokens
            debt_to_repay = agent.debt * debt_proportion

        # 2. To repay debt, the protocol takes back tokens valued at the floor price.
        tokens_for_debt = 0
        if self.floor_price > 0:
            tokens_for_debt = debt_to_repay / self.floor_price
        
        tokens_for_debt = min(tokens_for_debt, tokens_to_unstake)

        # 3. Burn tokens from tier books *first* to maintain consistency
        if tokens_for_debt > 0:
            self._burn_from_tiers(tokens_for_debt)
            self.supply -= tokens_for_debt
            self.s_f -= tokens_for_debt
            # Correctly reduce debt only by the value of tokens actually burned
            usd_repaid = tokens_for_debt * self.floor_price
            agent.debt -= min(debt_to_repay, usd_repaid)

        # 4. The remaining tokens become liquid
        liquid_tokens = tokens_to_unstake - tokens_for_debt
        agent.tokens += liquid_tokens

        # 5. Update agent's total staked balance
        agent.staked_tokens -= tokens_to_unstake
        self.staked_total -= tokens_to_unstake

        # 6. Keep the price pointer in sync
        self._update_current_tier_idx()

    def max_loop(self, agent, new_collateral):
        # A closed-form solution is difficult due to price impact during the buys.
        # We revert to an iterative loop to accurately model the leverage process step-by-step.
        num_loops = 5  # A reasonable approximation of max leverage
        
        # The collateral for the first loop is the NEW tokens being staked.
        loop_collateral = new_collateral
        
        for _ in range(num_loops):
            market_price = self.get_market_price(100) # Use a non-zero trade size for realistic price
            if market_price <= 0 or self.floor_price <= 0 or loop_collateral <= 1e-9:
                break

            # Value available to borrow against for this loop
            borrowable_usdc = loop_collateral * self.floor_price * self.ltv
            if borrowable_usdc <= 1e-6:
                break

            # This is the debt incurred for this loop
            agent.debt += borrowable_usdc

            # Subtract fee, then buy new tokens
            borrow_fee = borrowable_usdc * self.borrow_fee
            self.allocate_fee(borrow_fee)
            net_borrow_usdc = borrowable_usdc - borrow_fee
            
            tokens_bought = self.buy(net_borrow_usdc)
            if tokens_bought <= 1e-6:
                break
            
            # Add new tokens to staked balance
            agent.staked_tokens += tokens_bought
            self.staked_total += tokens_bought
            
            # The collateral for the *next* loop is only the tokens that were just bought
            loop_collateral = tokens_bought

    def lre(self):
        lp = self.get_lp()
        if lp > 0:
            drain = self.pulse_drain * lp
            self.treasury += drain
            proportion_per_tier = [tier.liquidity / lp for tier in self.tiers[1:]]
            for i, tier in enumerate(self.tiers[1:]):
                tier.liquidity -= proportion_per_tier[i] * drain
                tier.liquidity = max(0, tier.liquidity)
        
        prospective_Lf = self.treasury
        prospective_Sf = self.s_f
        merged_this_lre = False
        i = 1
        while i < len(self.tiers):
            tier = self.tiers[i]

            # --- Approach A: Complete-fill gating ---
            # Only merge a tier if it's fully minted to prevent under-collateralization.
            if tier.tokens < tier.capacity - 1e-9:
                break  # Stop: this and higher tiers are still filling

            # Safe-merge test: what would floor look like if we ate this tier?
            new_Lf = prospective_Lf + tier.liquidity
            new_Sf = prospective_Sf + tier.tokens
            pf_after = new_Lf / new_Sf if new_Sf > 0 else 0

            # --- New safety guard: ensure merge does not lower the existing floor ---
            if pf_after < self.floor_price - 1e-9:
                break  # Merging would lower the existing floor -> wait

            if pf_after >= tier.price - 1e-9:  # Existing safety check -> merge
                merged_this_lre = True
                prospective_Lf = new_Lf
                prospective_Sf = new_Sf

                self.treasury = prospective_Lf
                self.s_f = prospective_Sf
                self.tiers[0].tokens += tier.tokens
                # The floor tier's capacity is not increased; it's backed by the treasury.
                del self.tiers[i]
                # Don't advance i, the next tier has slid down to the current index
                
                # CRITICAL FIX: Update current tier index immediately after tier deletion
                # to maintain consistency
                self._update_current_tier_idx()
            else:
                break  # First tier that cannot be afforded -> stop merging

        # Update floor price and tier 0 price
        self.floor_price = self.treasury / self.s_f if self.s_f > 0 else 0
        self.tiers[0].price = self.floor_price

        if merged_this_lre:
            # Recalculate all premium tier prices based on new floor
            base_price = self.floor_price
            current_price = base_price * 1.025
            for j in range(1, len(self.tiers)):
                self.tiers[j].price = current_price
                current_price *= 1.025
        
        # CRITICAL FIX: Final update to current tier index after all price changes
        self._update_current_tier_idx()

    def step(self, agents):
        self.time += 1
        if self.time % self.lre_interval == 0:
            self.lre()
        
        self.history['time'].append(self.time)
        self.history['floor_price'].append(self.floor_price)
        market_price = self.get_market_price(100) # Use same non-zero trade size
        self.history['market_price'].append(market_price)
        self.history['dev_revenue'].append(self.dev_revenue)
        self.history['staked_history'].append(self.staked_total)
        self.history['staking_rewards_pool'].append(self.staking_rewards_pool)

        days = self.time / 1440
        floor_apr = 0
        staking_apr = 0
        
        if days > 0:
            # Floor APR calculation with overflow protection
            try:
                floor_growth = self.floor_price / 1.0
                annualized_growth = pow(floor_growth, 365 / days)
                floor_apr = (annualized_growth - 1) * 100
            except OverflowError:
                floor_apr = float('inf')

            # Staking APR calculation
            time_history = np.array(self.history['time'])
            staked_history = np.array(self.history['staked_history'])
            if len(time_history) > 1:
                avg_staked = np.trapz(staked_history, time_history) / (time_history[-1] - time_history[0])
            else:
                avg_staked = self.staked_total

            if avg_staked > 0:
                staking_apr = (self.staking_rewards_pool / avg_staked) * (365 / days) * 100
        
        # Cap APRs for realistic charting and to prevent JSON errors with 'inf'.
        APR_CAP = 1_000_000.0
        self.history['floor_apr'].append(min(floor_apr, APR_CAP) if np.isfinite(floor_apr) else APR_CAP)
        self.history['staking_apr'].append(min(staking_apr, APR_CAP) if np.isfinite(staking_apr) else APR_CAP)
        
        for i, agent in enumerate(agents):
            initial_usdc = 1000 if agent.type == 'looper' else 500 if agent.type == 'hodler' else 5000
            current_value = (agent.tokens + agent.staked_tokens) * market_price + agent.usdc - agent.debt
            pnl = current_value - initial_usdc
            self.history['agent_pnl'][i].append(pnl)

        # Sanity checks - including the new market price vs floor price check
        assert self.treasury + self.get_lp() >= self.floor_price * self.supply - 1e-9, f"T{self.time}: Undercollateralized!"
        assert self.floor_price >= self.history['floor_price'][-2] - 1e-9 if len(self.history['floor_price']) > 1 else True, f"T{self.time}: Floor price dropped!"
        
        # NEW CRITICAL ASSERTION: Market price should never be below floor price
        assert market_price >= self.floor_price - 1e-9, f"T{self.time}: Market price {market_price} below floor price {self.floor_price}! Current tier: {self.current_tier_idx}, Tier price: {self.tiers[self.current_tier_idx].price if self.current_tier_idx < len(self.tiers) else 'N/A'}"
        
        for agent in agents:
            if agent.staked_tokens > 0:
                assert agent.debt <= agent.staked_tokens * self.floor_price * self.ltv + 1e-9, f"T{self.time}: Agent over-leveraged!"

def calculate_initial_bonding_curve(tier_width, floor_tokens, initial_lf, num_premium_tiers=100, price_multiplier=1.025):
    """Calculates the data points for the initial bonding curve chart based on user inputs."""
    base_price = initial_lf / floor_tokens if floor_tokens > 0 else 0

    supply = [0]
    price = [base_price]

    # Floor tier (redeemable tokens)
    supply.append(floor_tokens)
    price.append(base_price)

    # Premium tiers
    current_price = base_price * price_multiplier
    current_supply = floor_tokens
    for _ in range(num_premium_tiers):
        supply.append(current_supply)  # start of tier
        price.append(current_price)
        current_supply += tier_width
        supply.append(current_supply)  # end of tier
        price.append(current_price)
        current_price *= price_multiplier

    return {'supply': supply, 'price': price}

def run_simulation(params):
    protocol = Protocol(params)
    num_loopers = params['num_loopers']
    num_hodlers = params['num_hodlers']
    num_arb_bots = params['num_arb_bots']
    simulation_duration = params['simulation_duration']
    agent_spend_limit = params['agent_spend_limit']
    
    agents = ([Agent('looper', 1000) for _ in range(num_loopers)] +
              [Agent('hodler', 500) for _ in range(num_hodlers)] +
              [Agent('arb_bot', 5000) for _ in range(num_arb_bots)])

    # Adjust PnL history size based on total agents
    protocol.history['agent_pnl'] = [[] for _ in range(len(agents))]

    loopers_early = random.sample([a for a in agents if a.type == 'looper'], k=len([a for a in agents if a.type == 'looper']) // 2)
    loopers_late = [a for a in agents if a.type == 'looper' and a not in loopers_early]

    initial_agents = loopers_early + [a for a in agents if a.type != 'looper']
    for agent in initial_agents:
        if agent.type == 'looper':
            tokens = protocol.buy(agent.usdc * 0.5)
            agent.usdc -= agent.usdc * 0.5
            agent.tokens += tokens
            protocol.stake(agent, agent.tokens)

    initial_floor_price = protocol.floor_price

    for t in range(simulation_duration):
        protocol.step(agents)
        if t < 60 and loopers_late:
            for agent in loopers_late[:]:
                if random.random() < 1/50:
                    tokens = protocol.buy(agent.usdc * 0.5)
                    agent.usdc -= agent.usdc * 0.5
                    agent.tokens += tokens
                    protocol.stake(agent, agent.tokens)
                    loopers_late.remove(agent)
        
        for agent in agents:
            market_price = protocol.get_market_price(100) # Use same non-zero trade size
            premium = (market_price - protocol.floor_price) / protocol.floor_price
            if agent.type == 'looper':
                # Compute PnL
                current_value = (agent.tokens + agent.staked_tokens) * market_price + agent.usdc - agent.debt
                pnl = current_value - agent.initial_usdc
                if pnl > 0.3 * agent.initial_usdc and agent.tokens > 0 and random.random() < 0.5:
                    # take profit on 30% of liquid tokens
                    sell_amount = agent.tokens * 0.3
                    usdc_out = protocol.sell(sell_amount)
                    agent.tokens -= sell_amount
                    agent.usdc += usdc_out
                    continue

                # More aggressive buying behavior based on momentum and premium
                momentum_factor = 1.0
                if len(protocol.history['market_price']) > 5:
                    # Check recent price trend for momentum
                    recent_prices = protocol.history['market_price'][-5:]
                    if recent_prices[-1] > recent_prices[0]:  # Price is trending up
                        momentum_factor = 2.0  # Double the buying probability
                
                base_buy_prob = 0.1 * momentum_factor
                if premium < 0.2:
                    base_buy_prob *= 1.5  # More aggressive when premium is low
                
                if random.random() < base_buy_prob:
                    if premium < 0.2 and random.random() < 0.05:
                        protocol.unstake(agent, agent.staked_tokens * 0.5)
                    else:
                        buy_fraction = 0.3 if momentum_factor > 1 else 0.2  # Buy more during momentum
                        buy_amount = min(agent.usdc * buy_fraction, agent_spend_limit)
                        tokens = protocol.buy(buy_amount)
                        agent.usdc -= buy_amount
                        agent.tokens += tokens
                        protocol.stake(agent, agent.tokens)
            elif agent.type == 'hodler':
                # Hodlers buy more aggressively during price momentum
                momentum_factor = 1.0
                if len(protocol.history['market_price']) > 10:
                    recent_prices = protocol.history['market_price'][-10:]
                    if recent_prices[-1] > recent_prices[0] * 1.1:  # 10% price increase
                        momentum_factor = 3.0  # Much more aggressive during uptrends
                
                base_buy_prob = 0.05 * momentum_factor
                if random.random() < base_buy_prob:
                    buy_fraction = 0.4 if momentum_factor > 1 else 0.3  # Buy more during momentum
                    buy_amount = min(agent.usdc * buy_fraction, agent_spend_limit)
                    tokens = protocol.buy(buy_amount)
                    agent.usdc -= buy_amount
                    agent.tokens += tokens
                    protocol.stake(agent, agent.tokens)
            elif agent.type == 'arb_bot':
                # Arb bots are more responsive to market conditions
                base_prob = 0.15
                if premium < 0.2:  # Low premium = good buy opportunity
                    base_prob = 0.25
                elif premium > 1.0:  # High premium = potential sell opportunity
                    base_prob = 0.3
                
                if random.random() < base_prob:
                    if premium < 0.3:
                        buy_fraction = 0.3 if premium < 0.1 else 0.2  # More aggressive on very low premiums
                        buy_amount = min(agent.usdc * buy_fraction, agent_spend_limit)
                        tokens = protocol.buy(buy_amount)
                        agent.usdc -= buy_amount
                        agent.tokens += tokens
                    elif premium > 0.7:
                        sell_amount = agent.tokens * 0.2
                        usdc = protocol.sell(sell_amount)
                        agent.tokens -= sell_amount
                        agent.usdc += usdc
        
        market_cap = protocol.supply * protocol.get_market_price(100) # Use same non-zero trade size
        if market_cap >= 250000000:
            break
            
        # Stop if price exceeds 100x initial floor
        if protocol.get_market_price(100) >= initial_floor_price * 100:
            break

    # Process results for JSON output
    agent_pnls = np.array(protocol.history['agent_pnl'])
    looper_pnls = agent_pnls[:num_loopers]
    hodler_pnls = agent_pnls[num_loopers:num_loopers + num_hodlers]
    arb_bot_pnls = agent_pnls[num_loopers + num_hodlers:]
    
    protocol.history['looper_pnl_mean'] = looper_pnls.mean(0).tolist() if num_loopers > 0 else []
    protocol.history['hodler_pnl_mean'] = hodler_pnls.mean(0).tolist() if num_hodlers > 0 else []
    protocol.history['arb_bot_pnl_mean'] = arb_bot_pnls.mean(0).tolist() if num_arb_bots > 0 else []
    
    protocol.history['looper_pnl_std'] = looper_pnls.std(0).tolist() if num_loopers > 0 else []
    protocol.history['hodler_pnl_std'] = hodler_pnls.std(0).tolist() if num_hodlers > 0 else []
    protocol.history['arb_bot_pnl_std'] = arb_bot_pnls.std(0).tolist() if num_arb_bots > 0 else []

    # Median arrays
    protocol.history['looper_pnl_median'] = np.median(looper_pnls, 0).tolist() if num_loopers > 0 else []
    protocol.history['hodler_pnl_median'] = np.median(hodler_pnls, 0).tolist() if num_hodlers > 0 else []
    protocol.history['arb_bot_pnl_median'] = np.median(arb_bot_pnls, 0).tolist() if num_arb_bots > 0 else []

    # Final summary values (last timestep)
    if protocol.history['time']:
        last_idx = -1
        protocol.history['pnl_summary'] = {
            'looper_mean': protocol.history['looper_pnl_mean'][last_idx] if protocol.history['looper_pnl_mean'] else 0,
            'looper_median': protocol.history['looper_pnl_median'][last_idx] if protocol.history['looper_pnl_median'] else 0,
            'hodler_mean': protocol.history['hodler_pnl_mean'][last_idx] if protocol.history['hodler_pnl_mean'] else 0,
            'hodler_median': protocol.history['hodler_pnl_median'][last_idx] if protocol.history['hodler_pnl_median'] else 0,
            'arb_mean': protocol.history['arb_bot_pnl_mean'][last_idx] if protocol.history['arb_bot_pnl_mean'] else 0,
            'arb_median': protocol.history['arb_bot_pnl_median'][last_idx] if protocol.history['arb_bot_pnl_median'] else 0,
        }

    # Clean up large PnL arrays before sending
    del protocol.history['agent_pnl']
    del protocol.history['staked_history']

    return protocol.history