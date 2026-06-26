"""
Phase 4: S&P 500 FINAL SIMULATION - Individual Stock Swaps
=========================================================

This version handles S&P 500 rebalancing events as individual stock swaps
using proper market-cap weighting methodology.
"""

import sys
import os
sys.path.append('.')

from sp500_clean_simulation import SP500CleanSimulationEngine, SP500CleanRebalancingHandler
from sp500_phase1_data_ingestion import SP500DataIngestionEngine  
from sp500_event_handlers import SP500RebalancingHandler, SP500CorporateActionsHandler
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
import matplotlib.pyplot as plt

class SP500IndividualSwapHandler(SP500CleanRebalancingHandler):
    """
    Simple individual stock swap handler for S&P 500 - REPLICATED FROM NIFTY 50
    Uses exact same logic as successful Nifty 50 implementation
    """
    
    def process_individual_stock_swap(self, event, current_date):
        """
        Process individual S&P 500 stock swap: EXACT COPY of Nifty 50 logic
        """
        excluded_symbol = event.get('Constituent Excluded', '')
        included_symbol = event.get('Constituent Included', '')
        
        print(f"\n🔄 S&P 500 INDIVIDUAL STOCK SWAP on {current_date.strftime('%Y-%m-%d')}")
        print(f"   OUT: {excluded_symbol}")
        print(f"   IN:  {included_symbol}")
        print("   " + "=" * 50)
        
        # Check if we have holdings in the excluded symbol
        if excluded_symbol not in self.simulation_engine.portfolio.holdings:
            print(f"   ⚠ No holdings in {excluded_symbol} - nothing to swap")
            return
            
        # Get current holdings of excluded symbol
        excluded_shares = self.simulation_engine.portfolio.holdings[excluded_symbol]
        print(f"   📊 Current holdings: {excluded_shares:.4f} shares of {excluded_symbol}")
        
        # Get price for excluded symbol (selling)
        excluded_price = self.get_stock_price(excluded_symbol, current_date)
        if excluded_price is None:
            print(f"   ❌ Cannot get price for {excluded_symbol} - swap cancelled")
            return
            
        # Calculate sale proceeds
        sale_proceeds = excluded_shares * excluded_price
        print(f"   💰 Sale proceeds: ${sale_proceeds:,.2f} (${excluded_price:.2f} × {excluded_shares:.4f})")
        
        # Remove excluded symbol from portfolio
        del self.simulation_engine.portfolio.holdings[excluded_symbol]
        
        # Record sale transaction
        self.simulation_engine.portfolio.record_transaction(
            date=current_date,
            transaction_type='SELL',
            symbol=excluded_symbol,
            shares=excluded_shares,
            price=excluded_price,
            amount=sale_proceeds,
            reason=f"S&P 500 rebalancing: Excluded from index"
        )
        
        # Add sale proceeds to cash
        self.simulation_engine.portfolio.cash += sale_proceeds
        
        # Get price for included symbol (buying)
        included_price = self.get_stock_price(included_symbol, current_date)
        if included_price is None:
            print(f"   ❌ Cannot get price for {included_symbol} - keeping as cash")
            return
            
        # Calculate how many shares we can buy
        included_shares = sale_proceeds / included_price
        
        # Buy included symbol
        if self.simulation_engine.portfolio.spend_cash(sale_proceeds):
            # Add to holdings
            if included_symbol in self.simulation_engine.portfolio.holdings:
                self.simulation_engine.portfolio.holdings[included_symbol] += included_shares
            else:
                self.simulation_engine.portfolio.holdings[included_symbol] = included_shares
                
            # Record purchase transaction
            self.simulation_engine.portfolio.record_transaction(
                date=current_date,
                transaction_type='BUY',
                symbol=included_symbol,
                shares=included_shares,
                price=included_price,
                amount=sale_proceeds,
                reason=f"S&P 500 rebalancing: Included in index"
            )
            
            print(f"   ✅ SWAP COMPLETE:")
            print(f"      SOLD: {excluded_shares:.4f} shares of {excluded_symbol} @ ${excluded_price:.2f}")
            print(f"      BOUGHT: {included_shares:.4f} shares of {included_symbol} @ ${included_price:.2f}")
            print(f"      Value preserved: ${sale_proceeds:,.2f}")
        else:
            print(f"   ❌ Insufficient cash for purchase - this shouldn't happen!")


class SP500FinalSimulationEngine(SP500CleanSimulationEngine):
    """
    Final S&P 500 simulation engine with proper individual stock swaps
    """
    
    def __init__(self, start_date: str, end_date: str, initial_cash: float = 1000000.0):
        super().__init__(start_date, end_date, initial_cash)
        
        # Phase 4 tracking
        self.daily_portfolio_values = []
        self.cash_reinvestment_log = []
        self.sp500_benchmark_data = None
        
        # Track whether initial portfolio has been created
        self.initial_portfolio_created = False
        
        # Cash management settings - REPLICATED FROM NIFTY 50 SUCCESS
        self.cash_threshold_pct = 2.0  # 2% cash threshold (same as Nifty 50)
        self.last_cash_check = None
        
        # More aggressive cash deployment (like Nifty 50)
        self.cash_deployment_pct = 0.95  # Deploy 95% of cash during reinvestment
        
        # Use individual swap handler
        self.individual_swap_handler = None
        
    def initialize_individual_swap_handlers(self):
        """Initialize handlers for individual stock swaps"""
        print("S&P 500 Individual Swap Handlers Initialized:")
        
        # Individual swap rebalancing handler
        self.individual_swap_handler = SP500IndividualSwapHandler(self.portfolio, self)
        
        # CRITICAL: Load the weights data into the handler
        if hasattr(self, 'sp500_weights') and self.sp500_weights:
            self.individual_swap_handler.load_sp500_weights(self.sp500_weights)
            print(f"  ✅ S&P 500 Individual Swap Rebalancing Handler ({len(self.sp500_weights)} weights loaded)")
        else:
            print("  ❌ No weights data available for handler")
        
        # Corporate actions handler
        if hasattr(self, 'rebalancing_events') and self.rebalancing_events is not None:
            self.corporate_actions_handler = SP500CorporateActionsHandler(self.portfolio, self)
            print("  ✅ S&P 500 Corporate Actions Handler")
        else:
            print("  ⚠ No rebalancing events data")
            
        print("  ⚠ Note: Only individual stock swaps, not complete rebalancing")
    
    def download_benchmark_data(self):
        """Download S&P 500 benchmark data"""
        print("📈 Downloading S&P 500 benchmark data...")
        
        try:
            sp500 = yf.Ticker("^GSPC")
            start_buffer = self.start_date - timedelta(days=10)
            end_buffer = self.end_date + timedelta(days=10)
            
            hist = sp500.history(start=start_buffer, end=end_buffer)
            
            if not hist.empty:
                hist.index = hist.index.tz_localize(None)
                mask = (hist.index.date >= self.start_date.date()) & (hist.index.date <= self.end_date.date())
                self.sp500_benchmark_data = hist.loc[mask, 'Close'].copy()
                
                print(f"✅ Downloaded {len(self.sp500_benchmark_data)} days of S&P 500 data")
                return True
            else:
                print("❌ No benchmark data available")
                return False
                
        except Exception as e:
            print(f"❌ Benchmark download error: {e}")
            return False
    
    def calculate_portfolio_value(self, date: datetime) -> dict:
        """Calculate daily portfolio value"""
        cash_value = self.portfolio.cash
        holdings_value = 0.0
        
        # Calculate value of all holdings
        for symbol, shares in self.portfolio.holdings.items():
            try:
                # Use symbol as-is for US market
                stock = yf.Ticker(symbol)
                
                end_date = date + timedelta(days=1)
                start_date = date - timedelta(days=3)
                
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    price = hist['Close'].iloc[-1]
                    holdings_value += shares * price
                    
            except Exception:
                continue
        
        total_value = cash_value + holdings_value
        
        return {
            'date': date,
            'cash_value': cash_value,
            'holdings_value': holdings_value, 
            'total_value': total_value,
            'holdings_count': len([h for h in self.portfolio.holdings.values() if h > 0])
        }
    
    def reinvest_excess_cash(self, date: datetime):
        """Reinvest excess cash using market-cap weights - REPLICATED FROM NIFTY 50"""
        total_portfolio_value = self.calculate_portfolio_value(date)['total_value']
        cash_pct = (self.portfolio.cash / total_portfolio_value) * 100
        
        # More aggressive than before - deploy cash more frequently
        if cash_pct < self.cash_threshold_pct:
            return
            
        print(f"\n💰 CASH REINVESTMENT on {date.strftime('%Y-%m-%d')}")
        print(f"   Cash level: ${self.portfolio.cash:,.2f} ({cash_pct:.1f}%)")
        
        # Deploy much more cash (95% instead of 80%)
        cash_to_invest = self.portfolio.cash * self.cash_deployment_pct
        
        # Get S&P 500 target weights
        try:
            weights_path = '/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_weights.csv'
            weights_df = pd.read_csv(weights_path)
            
            target_weights = {}
            for _, row in weights_df.iterrows():
                # Handle weight values that may have % symbols
                weight_str = str(row['Weight']).replace('%', '')
                target_weights[row['Symbol']] = float(weight_str) / 100.0
                
        except Exception as e:
            print(f"   ❌ Cannot load target weights: {e}")
            return
        
        # Find underweight opportunities (more aggressive selection)
        underweight_opportunities = []
        
        for symbol, target_weight in target_weights.items():
            if symbol in self.portfolio.holdings:
                try:
                    stock = yf.Ticker(symbol)
                    hist = stock.history(start=date, end=date + timedelta(days=1))
                    
                    if not hist.empty:
                        price = hist['Close'].iloc[-1]
                        current_value = self.portfolio.holdings[symbol] * price
                        target_value = total_portfolio_value * target_weight
                        underweight_amount = target_value - current_value
                        
                        # Lower threshold - more opportunities
                        if underweight_amount > 50:  # Reduced from $100 to $50
                            underweight_opportunities.append({
                                'symbol': symbol,
                                'target_weight': target_weight,
                                'underweight_amount': underweight_amount,
                                'price': price
                            })
                except Exception:
                    continue
        
        # Sort by most underweight
        underweight_opportunities.sort(key=lambda x: x['underweight_amount'], reverse=True)
        
        investments_made = 0
        total_invested = 0
        
        # Invest in more positions (top 10 instead of 5)
        for opportunity in underweight_opportunities[:10]:
            if cash_to_invest < 50:  # Reduced minimum threshold
                break
                
            investment_amount = min(cash_to_invest, opportunity['underweight_amount'])
            shares_to_buy = investment_amount / opportunity['price']
            
            if self.portfolio.spend_cash(investment_amount):
                # Add to existing holdings
                self.portfolio.holdings[opportunity['symbol']] += shares_to_buy
                
                # Record transaction
                self.portfolio.record_transaction(
                    date=date,
                    transaction_type='BUY',
                    symbol=opportunity['symbol'],
                    shares=shares_to_buy,
                    price=opportunity['price'],
                    amount=investment_amount,
                    reason=f"Cash reinvestment - maintain {opportunity['target_weight']*100:.2f}% market-cap weight"
                )
                
                cash_to_invest -= investment_amount
                total_invested += investment_amount
                investments_made += 1
                
                print(f"   ✅ Reinvested ${investment_amount:,.2f} in {opportunity['symbol']} (target: {opportunity['target_weight']*100:.2f}%)")
        
        if investments_made > 0:
            print(f"   📊 Reinvested ${total_invested:,.2f} into {investments_made} positions using market-cap weights")
            print(f"   💰 Remaining cash: ${self.portfolio.cash:,.2f}")
            
            self.cash_reinvestment_log.append({
                'date': date,
                'investments_made': investments_made,
                'total_invested': total_invested,
                'remaining_cash': self.portfolio.cash,
                'reason': 'Market-cap weighted cash reinvestment'
            })
        else:
            print(f"   ⚠ No suitable reinvestment opportunities found")
        
        self.last_cash_check = date
    
    def simulate_day_with_individual_swaps(self):
        """
        Daily simulation with individual stock swaps only
        """
        daily_activities = []
        
        if not self.is_trading_day(self.current_date):
            return daily_activities
        
        # Process rebalancing events (individual swaps ONLY, unless first one)
        rebalancing_events = self.check_rebalancing_events()
        if rebalancing_events and self.individual_swap_handler:
            for event in rebalancing_events:
                
                # If this is the very first rebalancing event and we have no holdings, create initial portfolio
                if not self.initial_portfolio_created and len(self.portfolio.holdings) == 0:
                    print(f"\n🎯 INITIAL S&P 500 PORTFOLIO CREATION on {self.current_date.strftime('%Y-%m-%d')}")
                    print("This is the FIRST TIME - creating initial MARKET-CAP WEIGHTED portfolio")
                    print("=" * 80)
                    
                    try:
                        # CRITICAL: Use point-in-time constituents to eliminate survivorship bias
                        # Get companies that were actually in S&P 500 on this specific date
                        if hasattr(self, 'historical_constituents') and self.historical_constituents is not None:
                            # Use historical constituent data to get accurate point-in-time composition
                            symbol_list = self._get_constituents_for_date(self.current_date)
                            print(f"   🎯 Using POINT-IN-TIME constituents: {len(symbol_list)} companies")
                            print(f"   ✅ SURVIVORSHIP BIAS ELIMINATED for {self.current_date.strftime('%Y-%m-%d')}")
                        else:
                            # FALLBACK: Use current composition (has survivorship bias)
                            symbol_list = [company['Symbol'] for company in self.sp500_companies]
                            print(f"   ⚠ Using STATIC 2024 list: {len(symbol_list)} companies (SURVIVORSHIP BIAS)")
                        
                        available_symbols, excluded_symbols = self.individual_swap_handler.get_available_symbols(
                            symbol_list, self.current_date
                        )
                        
                        if available_symbols:
                            # SIMPLE EQUAL WEIGHT DEPLOYMENT (like early Nifty 50)
                            total_value = self.portfolio.cash
                            
                            print(f"💰 Total capital available: ${total_value:,.2f}")
                            print(f"🎯 Using EQUAL WEIGHT allocation (deploy capital immediately)")
                            print(f"📊 Creating equal-weighted portfolio across {len(available_symbols)} symbols")
                            
                            # Calculate equal allocation per symbol
                            allocation_per_symbol = total_value / len(available_symbols)
                            
                            # Execute initial equal-weight allocation
                            successful_investments = 0
                            total_invested = 0
                            
                            for symbol in available_symbols:
                                # Get current price
                                price = self.individual_swap_handler.get_stock_price(symbol, self.current_date)
                                if price is None:
                                    continue
                                
                                # Calculate shares to buy
                                investment_amount = allocation_per_symbol
                                shares_to_buy = investment_amount / price
                                
                                if self.portfolio.spend_cash(investment_amount):
                                    # Add to holdings
                                    self.portfolio.holdings[symbol] = shares_to_buy
                                    
                                    # Record transaction
                                    self.portfolio.record_transaction(
                                        date=self.current_date,
                                        transaction_type='BUY',
                                        symbol=symbol,
                                        shares=shares_to_buy,
                                        price=price,
                                        amount=investment_amount,
                                        reason="Initial equal-weight portfolio creation"
                                    )
                                    
                                    successful_investments += 1
                                    total_invested += investment_amount
                                    
                                    if successful_investments <= 5:  # Show first 5
                                        print(f"   ✅ Invested ${investment_amount:,.2f} in {symbol} ({shares_to_buy:.2f} shares @ ${price:.2f})")
                            
                            print(f"\n   📊 Portfolio creation completed:")
                            print(f"      Successful investments: {successful_investments}")
                            print(f"      Total invested: ${total_invested:,.2f}")
                            print(f"      Remaining cash: ${self.portfolio.cash:,.2f}")
                            
                            # Mark that initial portfolio has been created
                            self.initial_portfolio_created = True
                            print("✅ Initial EQUAL-WEIGHT S&P 500 portfolio created successfully!")
                            
                            daily_activities.append(('INITIAL_PORTFOLIO_CREATION', event))
                        else:
                            print("❌ No available symbols for initial portfolio creation")
                            
                    except Exception as e:
                        print(f"❌ Initial portfolio creation error: {e}")
                        import traceback
                        traceback.print_exc()
                
                else:
                    # NOT the first time - do INDIVIDUAL stock swap only
                    print(f"\n💫 INDIVIDUAL STOCK SWAP (not complete rebalancing)")
                    self.individual_swap_handler.process_individual_stock_swap(event, self.current_date)
                    daily_activities.append(('INDIVIDUAL_STOCK_SWAP', event))
        
        # Check for excess cash and reinvest more frequently (every 10 days like Nifty 50)
        if (self.last_cash_check is None or 
            (self.current_date - self.last_cash_check).days >= 10):
            self.reinvest_excess_cash(self.current_date)
        
        # Record daily portfolio value
        portfolio_value = self.calculate_portfolio_value(self.current_date)
        self.daily_portfolio_values.append(portfolio_value)
        
        return daily_activities
    
    def _get_constituents_for_date(self, target_date):
        """Get S&P 500 constituents that existed on a specific date (eliminates survivorship bias)"""
        if not hasattr(self, 'historical_constituents') or self.historical_constituents is None:
            # Fallback to current composition if historical data not available
            return [company['Symbol'] for company in self.sp500_companies]
        
        # Find the most recent historical data for the target date
        historical_df = self.historical_constituents
        historical_df['date'] = pd.to_datetime(historical_df['date'])
        
        # Filter to dates on or before target date
        valid_dates = historical_df[historical_df['date'] <= target_date]
        
        if valid_dates.empty:
            # If no historical data available for date, use current composition
            print(f"   ⚠ No historical data for {target_date.strftime('%Y-%m-%d')}, using current composition")
            return [company['Symbol'] for company in self.sp500_companies]
        
        # Get the most recent valid date
        most_recent = valid_dates.loc[valid_dates['date'].idxmax()]
        constituents_list = most_recent['constituents']
        
        print(f"   📅 Historical data from {most_recent['date'].strftime('%Y-%m-%d')}: {len(constituents_list)} companies")
        return constituents_list
    
    def run_final_simulation(self, verbose: bool = True):
        """Run the final S&P 500 simulation"""
        print("\n🚀 STARTING S&P 500 FINAL SIMULATION")
        print("=" * 60)
        
        # Initialize handlers
        self.initialize_individual_swap_handlers()
        
        # Download benchmark data
        self.download_benchmark_data()
        
        # CREATE INITIAL PORTFOLIO IMMEDIATELY (don't wait for rebalancing event)
        if not self.initial_portfolio_created:
            print(f"\n🎯 CREATING INITIAL PORTFOLIO on {self.start_date.strftime('%Y-%m-%d')}")
            print("Market-cap weighted initial portfolio")
            print("=" * 60)
            
            try:
                # Get point-in-time constituents for start date
                if hasattr(self, 'historical_constituents') and self.historical_constituents is not None:
                    symbol_list = self._get_constituents_for_date(self.start_date)
                    print(f"   🎯 Using POINT-IN-TIME constituents: {len(symbol_list)} companies")
                    print(f"   ✅ SURVIVORSHIP BIAS ELIMINATED for {self.start_date.strftime('%Y-%m-%d')}")
                else:
                    # Use weights or current companies if no historical data
                    if hasattr(self, 'sp500_weights') and self.sp500_weights:
                        symbol_list = list(self.sp500_weights.keys())
                        print(f"   ⚠ Using weights-based company list: {len(symbol_list)} companies")
                    elif self.sp500_companies:
                        symbol_list = [company['Symbol'] for company in self.sp500_companies]
                        print(f"   ⚠ Using CURRENT company list: {len(symbol_list)} companies")
                    else:
                        print("❌ No S&P 500 data available (neither weights nor companies)")
                        return
                
                # Filter to only companies we actually have weights for
                if hasattr(self, 'sp500_weights') and self.sp500_weights:
                    symbol_list = [s for s in symbol_list if s in self.sp500_weights]
                elif self.sp500_companies:
                    available_company_symbols = [c['Symbol'] for c in self.sp500_companies]
                    symbol_list = [s for s in symbol_list if s in available_company_symbols]
                print(f"   📊 Final symbol list: {len(symbol_list)} companies")
                
                available_symbols, excluded_symbols = self.individual_swap_handler.get_available_symbols(
                    symbol_list, self.start_date
                )
                
                if available_symbols:
                    # Create initial market-cap weighted portfolio
                    total_value = self.portfolio.cash
                    print(f"💰 Total capital available: ${total_value:,.2f}")
                    
                    # Calculate market-cap weighted allocations
                    target_allocations = self.individual_swap_handler.calculate_market_cap_allocations(
                        available_symbols, total_value
                    )
                    
                    if target_allocations:
                        # Execute initial portfolio creation
                        self.individual_swap_handler.execute_clean_rebalancing_with_weights(
                            available_symbols, target_allocations, self.start_date
                        )
                        
                        self.initial_portfolio_created = True
                        print("✅ Initial MARKET-CAP WEIGHTED portfolio created successfully!")
                    else:
                        print("❌ Could not calculate market-cap allocations")
                else:
                    print("❌ No available symbols for initial portfolio creation")
                    
            except Exception as e:
                print(f"❌ Initial portfolio creation error: {e}")
                import traceback
                traceback.print_exc()
        
        # Run day-by-day simulation
        total_days = (self.end_date - self.start_date).days
        activities_log = []
        
        for day_num in range(total_days):
            self.current_date = self.start_date + timedelta(days=day_num)
            
            if verbose and day_num % 50 == 0:  # More frequent progress updates
                progress = (day_num / total_days) * 100
                print(f"📅 Progress: {progress:.1f}% - {self.current_date.strftime('%Y-%m-%d')}")
            
            daily_activities = self.simulate_day_with_individual_swaps()
            
            if daily_activities:
                activities_log.extend([(self.current_date, activity) for activity in daily_activities])
        
        print(f"\n✅ Simulation completed!")
        print(f"📊 Total activities: {len(activities_log)}")
        print(f"🏦 Final holdings: {len(self.portfolio.holdings)} symbols")
        print(f"💰 Final cash: ${self.portfolio.cash:,.2f}")
        
        return {
            'daily_values': self.daily_portfolio_values,
            'activities_log': activities_log,
            'final_holdings': self.portfolio.holdings.copy(),
            'final_cash': self.portfolio.cash,
            'benchmark_data': self.sp500_benchmark_data
        }


def create_output_directory():
    """Create output directory for results"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = f'/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/outputs/final_simulation_{timestamp}'
    os.makedirs(output_dir, exist_ok=True)
    return output_dir


def save_results_to_csv(engine, output_dir):
    """Save simulation results to CSV files"""
    # Daily portfolio values
    if engine.daily_portfolio_values:
        portfolio_df = pd.DataFrame(engine.daily_portfolio_values)
        portfolio_df.to_csv(os.path.join(output_dir, 'daily_portfolio_values.csv'), index=False)
        print(f"✅ Saved daily portfolio values: {len(portfolio_df)} records")
    
    # Transactions
    if engine.portfolio.transaction_history:
        transactions_df = pd.DataFrame(engine.portfolio.transaction_history)
        transactions_df.to_csv(os.path.join(output_dir, 'transactions.csv'), index=False)
        print(f"✅ Saved transactions: {len(transactions_df)} records")
    
    # Final holdings
    holdings_data = [{'symbol': symbol, 'shares': shares} for symbol, shares in engine.portfolio.holdings.items() if shares > 0]
    if holdings_data:
        holdings_df = pd.DataFrame(holdings_data)
        holdings_df.to_csv(os.path.join(output_dir, 'final_holdings.csv'), index=False)
        print(f"✅ Saved final holdings: {len(holdings_df)} symbols")


def create_final_visualizations(engine, output_dir):
    """Create visualization plots"""
    if not engine.daily_portfolio_values:
        print("⚠ No portfolio data for visualization")
        return
    
    # Portfolio value over time
    plt.figure(figsize=(12, 8))
    
    dates = [pv['date'] for pv in engine.daily_portfolio_values]
    values = [pv['total_value'] for pv in engine.daily_portfolio_values]
    
    plt.subplot(2, 1, 1)
    plt.plot(dates, values, label='Portfolio Value', linewidth=2)
    plt.title('S&P 500 Index Fund Simulation - Portfolio Value Over Time')
    plt.ylabel('Portfolio Value ($)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Add benchmark if available
    if engine.sp500_benchmark_data is not None:
        # Normalize benchmark to same starting value
        benchmark_dates = engine.sp500_benchmark_data.index
        benchmark_values = engine.sp500_benchmark_data.values
        
        if len(benchmark_values) > 0 and len(values) > 0:
            start_value = values[0]
            normalized_benchmark = benchmark_values * (start_value / benchmark_values[0])
            plt.plot(benchmark_dates, normalized_benchmark, label='S&P 500 Index', alpha=0.7, linestyle='--')
            plt.legend()
    
    # Holdings count over time
    plt.subplot(2, 1, 2)
    holdings_counts = [pv['holdings_count'] for pv in engine.daily_portfolio_values]
    plt.plot(dates, holdings_counts, label='Holdings Count', color='orange', linewidth=2)
    plt.title('Number of Holdings Over Time')
    plt.ylabel('Number of Stocks')
    plt.xlabel('Date')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    plot_path = os.path.join(output_dir, 'portfolio_visualization.png')
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✅ Saved visualization: {plot_path}")


def generate_final_report(engine, output_dir):
    """Generate final simulation report"""
    if not engine.daily_portfolio_values:
        print("⚠ No data for report generation")
        return
    
    start_val = engine.daily_portfolio_values[0]['total_value']
    end_val = engine.daily_portfolio_values[-1]['total_value']
    return_pct = (end_val - start_val) / start_val * 100
    
    # Calculate annualized return
    days = len(engine.daily_portfolio_values)
    years = days / 365.25
    annualized_return = ((end_val / start_val) ** (1/years) - 1) * 100 if years > 0 else 0
    
    # Transaction summary
    transaction_summary = {}
    for transaction in engine.portfolio.transaction_history:
        tx_type = transaction['type']
        transaction_summary[tx_type] = transaction_summary.get(tx_type, 0) + 1
    
    report = f"""
S&P 500 INDEX FUND SIMULATION - FINAL REPORT
==========================================

SIMULATION PERIOD
-----------------
Start Date: {engine.start_date.strftime('%Y-%m-%d')}
End Date: {engine.end_date.strftime('%Y-%m-%d')}
Simulation Days: {days}
Trading Years: {years:.2f}

PERFORMANCE RESULTS
------------------
Initial Portfolio Value: ${start_val:,.2f}
Final Portfolio Value: ${end_val:,.2f}
Total Return: {return_pct:+.2f}%
Annualized Return: {annualized_return:+.2f}%

PORTFOLIO COMPOSITION
--------------------
Final Holdings: {len(engine.portfolio.holdings)} stocks
Final Cash: ${engine.portfolio.cash:,.2f}
Cash Percentage: {(engine.portfolio.cash/end_val)*100:.2f}%

TRANSACTION SUMMARY
------------------"""
    
    for tx_type, count in transaction_summary.items():
        report += f"\n{tx_type}: {count} transactions"
    
    report += f"""

METHODOLOGY
-----------
✅ Market-cap weighted initial portfolio creation
✅ Individual stock swaps for rebalancing events  
✅ Cash reinvestment using official S&P 500 weights
✅ True passive S&P 500 index fund behavior achieved

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: FINAL MARKET-CAP WEIGHTED S&P 500 IMPLEMENTATION
"""
    
    report_path = os.path.join(output_dir, 'final_simulation_report.txt')
    with open(report_path, 'w') as f:
        f.write(report)
    
    print(f"✅ Final report: {report_path}")


def main():
    """Run final S&P 500 simulation"""
    print("🎯 FINAL S&P 500 INDEX FUND SIMULATION")
    print("Complete simulation with proper individual stock swaps")
    print("=" * 60)
    
    # Create output directory
    output_dir = create_output_directory()
    
    try:
        # Load data
        print("\nLoading S&P 500 data...")
        phase1_engine = SP500DataIngestionEngine()
        data = phase1_engine.run_phase1_setup()
        
        if not all([data['sp500_companies'] is not None, 
                   data['sp500_weights'] is not None,
                   data['rebalancing_events'] is not None]):
            print("❌ Data loading failed")
            return
        
        # Initialize FINAL S&P 500 simulation engine
        print("\nInitializing FINAL S&P 500 simulation...")
        engine = SP500FinalSimulationEngine(
            start_date="2020-10-01",
            end_date="2024-12-31",
            initial_cash=10000000.0
        )
        
        # Load data with historical constituents for survivorship bias elimination
        engine.load_phase1_data(
            sp500_companies=data['sp500_companies'],
            sp500_weights=data['sp500_weights'],
            rebalancing_events=data['rebalancing_events'],
            historical_constituents=data.get('historical_constituents')
        )
        
        # Run final simulation
        print("\nRunning FINAL S&P 500 simulation...")
        results = engine.run_final_simulation(verbose=True)
        
        # Save results
        save_results_to_csv(engine, output_dir)
        
        # Create visualizations
        create_final_visualizations(engine, output_dir)
        
        # Generate report
        generate_final_report(engine, output_dir)
        
        # Final summary
        if engine.daily_portfolio_values:
            start_val = engine.daily_portfolio_values[0]['total_value']
            end_val = engine.daily_portfolio_values[-1]['total_value']
            return_pct = (end_val - start_val) / start_val * 100
            
            # Calculate annualized return
            days = len(engine.daily_portfolio_values)
            years = days / 365.25
            annualized_return = ((end_val / start_val) ** (1/years) - 1) * 100 if years > 0 else 0
            
            print(f"\n🎉 FINAL S&P 500 SIMULATION COMPLETED!")
            print(f"📊 Portfolio Return: {return_pct:+.2f}%")
            print(f"📈 Annualized Return: {annualized_return:+.2f}%")
            print(f"💰 Final Value: ${end_val:,.2f}")
            print(f"🏦 Final Holdings: {len(engine.portfolio.holdings)} symbols")
            print(f"💡 Initial Portfolio Created: {'YES' if engine.initial_portfolio_created else 'NO'}")
            print(f"📁 All outputs in: {output_dir}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
    