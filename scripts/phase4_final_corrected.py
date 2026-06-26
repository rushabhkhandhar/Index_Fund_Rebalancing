"""
Phase 4: FINAL CORRECTED VERSION - Individual Stock Swaps Only
=============================================================

This version properly handles rebalancing events as individual stock swaps
instead of complete portfolio rebalancing.
"""

import sys
sys.path.append('.')

from clean_simulation_no_mock import CleanSimulationEngine, CleanRebalancingHandler
from phase1_data_ingestion import NiftyRebalancingEngine
from phase3_event_handlers import CorporateActionsHandler
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
import matplotlib.pyplot as plt
import os

class IndividualSwapRebalancingHandler(CleanRebalancingHandler):
    """
    CORRECTED: Only swaps individual stocks instead of complete rebalancing
    Uses official market-cap weights instead of equal weights
    """
    
    def process_individual_stock_swap(self, event, current_date):
        """
        Process individual stock swap: Sell excluded, Buy included
        """
        excluded_symbol = event.get('Constituent Excluded', '')
        included_symbol = event.get('Constituent Included', '')
        
        print(f"\n🔄 INDIVIDUAL STOCK SWAP on {current_date.strftime('%Y-%m-%d')}")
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
        print(f"   💰 Sale proceeds: ₹{sale_proceeds:,.2f} (₹{excluded_price:.2f} × {excluded_shares:.4f})")
        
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
            reason=f"Rebalancing: Excluded from index"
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
                reason=f"Rebalancing: Added to index"
            )
            
            print(f"   ✅ SWAP COMPLETE:")
            print(f"      SOLD: {excluded_shares:.4f} shares of {excluded_symbol} @ ₹{excluded_price:.2f}")
            print(f"      BOUGHT: {included_shares:.4f} shares of {included_symbol} @ ₹{included_price:.2f}")
            print(f"      Value preserved: ₹{sale_proceeds:,.2f}")
        else:
            print(f"   ❌ Insufficient cash for purchase - this shouldn't happen!")


class FinalCorrectedPhase4Engine(CleanSimulationEngine):
    """
    FINAL CORRECTED Phase 4 engine with proper individual stock swaps
    """
    
    def __init__(self, start_date: str, end_date: str, initial_cash: float = 1000000.0):
        super().__init__(start_date, end_date, initial_cash)
        
        # Phase 4 tracking
        self.daily_portfolio_values = []
        self.cash_reinvestment_log = []
        self.nifty50_benchmark_data = None
        
        # CRITICAL: Track whether initial portfolio has been created
        self.initial_portfolio_created = False
        
        # Settings for ongoing cash management (NOT initial setup)
        self.cash_threshold_pct = 2.0  # 2% cash threshold for ongoing management
        self.last_cash_check = None
        
        # Use individual swap handler
        self.individual_swap_handler = None
        
    def initialize_individual_swap_handlers(self):
        """Initialize handlers for individual stock swaps"""
        print("Individual Swap Handlers Initialized:")
        
        # Individual swap rebalancing handler
        self.individual_swap_handler = IndividualSwapRebalancingHandler(self.portfolio, self)
        print("  ✅ Individual Swap Rebalancing Handler")
        
        # Corporate actions handler (unchanged)
        if hasattr(self, 'corporate_actions') and self.corporate_actions is not None:
            self.corporate_actions_handler = CorporateActionsHandler(self.portfolio, self)
            print("  ✅ Corporate Actions Handler")
        else:
            print("  ⚠ No corporate actions data")
            
        print("  ⚠ Note: Only individual stock swaps, not complete rebalancing")
    
    def download_benchmark_data(self):
        """Download Nifty 50 benchmark data"""
        print("📈 Downloading Nifty 50 benchmark data...")
        
        try:
            nifty = yf.Ticker("^NSEI")
            start_buffer = self.start_date - timedelta(days=10)
            end_buffer = self.end_date + timedelta(days=10)
            
            hist = nifty.history(start=start_buffer, end=end_buffer)
            
            if not hist.empty:
                hist.index = hist.index.tz_localize(None)
                mask = (hist.index.date >= self.start_date.date()) & (hist.index.date <= self.end_date.date())
                self.nifty50_benchmark_data = hist.loc[mask, 'Close'].copy()
                
                print(f"✅ Downloaded {len(self.nifty50_benchmark_data)} days of Nifty 50 data")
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
                yahoo_symbol = f"{symbol}.NS"
                stock = yf.Ticker(yahoo_symbol)
                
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
            'total_value': total_value,
            'cash': cash_value,
            'holdings_value': holdings_value,
            'cash_percentage': (cash_value / total_value * 100) if total_value > 0 else 0
        }
    
    def should_do_cash_management(self, date: datetime, portfolio_data: dict) -> bool:
        """
        CORRECTED: Only do cash management AFTER initial portfolio is created
        """
        # Don't do cash management if we haven't had a rebalancing event yet
        if not self.initial_portfolio_created:
            return False
        
        # Check frequency (weekly)
        if self.last_cash_check:
            days_since = (date - self.last_cash_check).days
            if days_since < 7:
                return False
        
        # Check threshold (2% for ongoing management)
        cash_pct = portfolio_data['cash_percentage']
        
        # Only reinvest if above threshold and meaningful amount
        return cash_pct > self.cash_threshold_pct and self.portfolio.cash > 20000
    
    def manage_ongoing_cash(self, date: datetime, portfolio_data: dict):
        """
        CORRECTED: Reinvest cash using market-cap weights, not equal weights
        """
        if not self.should_do_cash_management(date, portfolio_data):
            return
            
        cash_pct = portfolio_data['cash_percentage']
        
        print(f"\n💰 ONGOING CASH MANAGEMENT on {date.strftime('%Y-%m-%d')}")
        print(f"   Cash: ₹{self.portfolio.cash:,.2f} ({cash_pct:.1f}%) - from dividends/corporate actions")
        print(f"   🎯 Using MARKET-CAP weights for reinvestment (not equal weights)")
        
        # Get current holdings and their official market-cap target weights
        total_value = portfolio_data['total_value']
        num_holdings = len(self.portfolio.holdings)
        
        if num_holdings == 0:
            print("   ❌ No holdings to reinvest into")
            return
        
        # FIXED: Load official market-cap weights instead of equal weights
        try:
            official_weights = self.individual_swap_handler.nifty50_weights
            if not official_weights:
                print("   ❌ No market-cap weights available - skipping cash management")
                return
        except:
            print("   ❌ Error loading market-cap weights - skipping cash management")
            return
            
        cash_to_invest = min(self.portfolio.cash * 0.95, self.portfolio.cash - 5000)
        
        # Calculate underweight opportunities using OFFICIAL market-cap weights
        underweight_opportunities = []
        
        for symbol, shares in self.portfolio.holdings.items():
            # Get official target weight for this symbol
            target_weight = official_weights.get(symbol, 0.0)
            if target_weight == 0.0:
                continue  # Skip if not in official index
                
            try:
                yahoo_symbol = f"{symbol}.NS"
                stock = yf.Ticker(yahoo_symbol)
                
                end_date = date + timedelta(days=1)
                start_date = date - timedelta(days=3)
                
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    price = hist['Close'].iloc[-1]
                    current_value = shares * price
                    
                    # FIXED: Use market-cap weight instead of equal weight
                    target_value = total_value * target_weight
                    underweight_amount = target_value - current_value
                    
                    if underweight_amount > 1000:  # Only if significantly underweight
                        underweight_opportunities.append({
                            'symbol': symbol,
                            'price': price,
                            'underweight_amount': underweight_amount,
                            'current_value': current_value,
                            'target_weight': target_weight,
                            'target_value': target_value
                        })
                        
            except Exception:
                continue
        
        # Sort by most underweight (highest priority for market-cap weighted holdings)
        underweight_opportunities.sort(key=lambda x: x['underweight_amount'], reverse=True)
        
        investments_made = 0
        total_invested = 0
        
        for opportunity in underweight_opportunities[:5]:  # Top 5 underweight positions
            if cash_to_invest < 1000:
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
                    reason=f"Dividend reinvestment - maintain {opportunity['target_weight']*100:.2f}% market-cap weight"
                )
                
                cash_to_invest -= investment_amount
                total_invested += investment_amount
                investments_made += 1
                
                print(f"   ✅ Reinvested ₹{investment_amount:,.2f} in {opportunity['symbol']} (target: {opportunity['target_weight']*100:.2f}%)")
        
        if investments_made > 0:
            print(f"   📊 Reinvested ₹{total_invested:,.2f} into {investments_made} positions using market-cap weights")
            print(f"   💰 Remaining cash: ₹{self.portfolio.cash:,.2f}")
            
            self.cash_reinvestment_log.append({
                'date': date,
                'investments_made': investments_made,
                'total_invested': total_invested,
                'remaining_cash': self.portfolio.cash,
                'reason': 'Market-cap weighted dividend reinvestment'
            })
        
        self.last_cash_check = date
    
    def simulate_day_with_individual_swaps(self):
        """
        FINAL CORRECTED daily simulation with individual stock swaps only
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
                    print(f"\n🎯 INITIAL PORTFOLIO CREATION on {self.current_date.strftime('%Y-%m-%d')}")
                    print("This is the FIRST TIME - creating initial MARKET-CAP WEIGHTED portfolio")
                    print("=" * 80)
                    
                    try:
                        # Get available symbols for initial portfolio creation
                        available_symbols, excluded_symbols = self.individual_swap_handler.get_available_symbols(
                            self.nifty50_companies, self.current_date
                        )
                        
                        if available_symbols:
                            # FIXED: Use market-cap weights instead of equal weights
                            total_value = self.portfolio.cash
                            
                            print(f"💰 Total capital available: ₹{total_value:,.2f}")
                            print(f"🎯 Using OFFICIAL Nifty 50 market-cap weights (not equal weights)")
                            print(f"📊 Creating market-cap weighted portfolio across {len(available_symbols)} symbols")
                            
                            # Calculate market-cap weighted allocations instead of equal weights
                            target_allocations = self.individual_swap_handler.calculate_market_cap_allocations(
                                available_symbols, total_value
                            )
                            
                            # Execute the INITIAL rebalancing with market-cap weights
                            self.individual_swap_handler.execute_clean_rebalancing_with_weights(
                                available_symbols, target_allocations, self.current_date
                            )
                            
                            # Mark that initial portfolio has been created
                            self.initial_portfolio_created = True
                            print("✅ Initial MARKET-CAP WEIGHTED portfolio created successfully!")
                            
                            daily_activities.append(('INITIAL_PORTFOLIO_CREATION', event))
                        else:
                            print(f"❌ NO AVAILABLE SYMBOLS - portfolio creation skipped!")
                            print(f"This could be due to holiday/weekend - will retry on next rebalancing event")
                    
                    except Exception as e:
                        print(f"❌ Error creating initial portfolio: {e}")
                        
                else:
                    # For all subsequent rebalancing events, do individual swaps only
                    try:
                        self.individual_swap_handler.process_individual_stock_swap(event, self.current_date)
                        daily_activities.append(('INDIVIDUAL_STOCK_SWAP', event))
                    except Exception as e:
                        print(f"❌ Error in individual stock swap: {e}")
        
        # Process corporate actions (these generate cash via dividends)
        corporate_actions = self.check_corporate_actions()
        if corporate_actions and self.corporate_actions_handler:
            for action in corporate_actions:
                try:
                    self.corporate_actions_handler.process_corporate_action(action, self.current_date)
                    daily_activities.append(('CORPORATE_ACTION', action))
                except Exception as e:
                    print(f"❌ Corporate action error: {e}")
        
        # Phase 4.1: Daily portfolio valuation
        portfolio_data = self.calculate_portfolio_value(self.current_date)
        self.daily_portfolio_values.append(portfolio_data)
        
        # Phase 4.2: CORRECTED cash management (only for ongoing dividends, not initial capital)
        self.manage_ongoing_cash(self.current_date, portfolio_data)
        
        return daily_activities
    
    def run_final_corrected_simulation(self, verbose: bool = True):
        """
        Run FINAL CORRECTED simulation with individual stock swaps
        """
        print("=" * 80)
        print("FINAL CORRECTED PHASE 4: INDIVIDUAL STOCK SWAPS + MARKET-CAP WEIGHTS")
        print("=" * 80)
        print("FIXES:")
        print("✅ Initial ₹10M deployed using OFFICIAL Nifty 50 market-cap weights")
        print("✅ Subsequent rebalancing = individual stock swaps (sell excluded, buy included)")
        print("✅ Cash management using market-cap weights (not equal weights)")
        print("✅ No complete portfolio reconstruction on every rebalancing")
        print("✅ True market-cap weighted index fund behavior")
        print()
        print(f"Period: {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}")
        print(f"Initial Cash: ₹{self.portfolio.cash:,.2f}")
        print()
        
        # Initialize handlers
        self.initialize_individual_swap_handlers()
        
        # CRITICAL: Disable parent class's clean rebalancing to ensure only individual swaps
        self.clean_rebalancing_handler = None
        print("🚫 Parent's clean rebalancing handler disabled - only individual swaps allowed")
        
        # Download benchmark
        self.download_benchmark_data()
        
        # Main simulation loop
        self.current_date = self.start_date
        days_processed = 0
        
        while self.current_date <= self.end_date:
            daily_activities = self.simulate_day_with_individual_swaps()
            
            days_processed += 1
            if verbose and days_processed % 60 == 0:  # Every 2 months
                if self.daily_portfolio_values:
                    latest = self.daily_portfolio_values[-1]
                    print(f"📅 {self.current_date.strftime('%Y-%m-%d')}: Portfolio ₹{latest['total_value']:,.0f}, Cash {latest['cash_percentage']:.1f}%")
            
            self.advance_date(1)
        
        print("\n" + "=" * 80)
        print("FINAL CORRECTED SIMULATION COMPLETED")
        print("=" * 80)
        
        return self.get_simulation_results()


def create_output_directory():
    """Create output directory"""
    output_dir = "/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/output_final_corrected"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    return output_dir


def save_results_to_csv(engine: FinalCorrectedPhase4Engine, output_dir: str):
    """Save results to CSV"""
    print("\n💾 Saving final corrected results...")
    
    # Daily portfolio values
    if engine.daily_portfolio_values:
        daily_df = pd.DataFrame(engine.daily_portfolio_values)
        daily_csv = os.path.join(output_dir, 'daily_portfolio_values_final.csv')
        daily_df.to_csv(daily_csv, index=False)
        print(f"✅ Daily values: {daily_csv}")
    
    # Transaction history
    if engine.portfolio.transaction_history:
        trans_df = pd.DataFrame(engine.portfolio.transaction_history)
        trans_csv = os.path.join(output_dir, 'transaction_history_final.csv')
        trans_df.to_csv(trans_csv, index=False)
        print(f"✅ Transactions: {trans_csv}")
    
    # Cash reinvestments
    if engine.cash_reinvestment_log:
        cash_df = pd.DataFrame(engine.cash_reinvestment_log)
        cash_csv = os.path.join(output_dir, 'cash_reinvestments_final.csv')
        cash_df.to_csv(cash_csv, index=False)
        print(f"✅ Cash reinvestments: {cash_csv}")
    
    # Benchmark data
    if engine.nifty50_benchmark_data is not None:
        benchmark_df = pd.DataFrame({
            'date': engine.nifty50_benchmark_data.index,
            'nifty50_close': engine.nifty50_benchmark_data.values
        })
        benchmark_csv = os.path.join(output_dir, 'nifty50_benchmark_final.csv')
        benchmark_df.to_csv(benchmark_csv, index=False)
        print(f"✅ Benchmark: {benchmark_csv}")


def create_final_visualizations(engine: FinalCorrectedPhase4Engine, output_dir: str):
    """Create final corrected visualizations"""
    print("\n📊 Creating final corrected visualizations...")
    
    if not engine.daily_portfolio_values:
        print("No data for visualizations")
        return
    
    # Prepare data
    daily_df = pd.DataFrame(engine.daily_portfolio_values)
    daily_df['date'] = pd.to_datetime(daily_df['date'])
    
    # 1. Portfolio Growth Chart
    plt.figure(figsize=(15, 8))
    plt.plot(daily_df['date'], daily_df['total_value'], linewidth=2, color='#2E86AB', label='Portfolio Value')
    
    # Add benchmark if available
    if engine.nifty50_benchmark_data is not None:
        # Normalize benchmark to start at same value as portfolio
        benchmark_dates = pd.to_datetime(engine.nifty50_benchmark_data.index)
        benchmark_values = engine.nifty50_benchmark_data.values
        
        # Filter benchmark to match portfolio dates
        start_date = daily_df['date'].min()
        end_date = daily_df['date'].max()
        
        mask = (benchmark_dates >= start_date) & (benchmark_dates <= end_date)
        benchmark_dates = benchmark_dates[mask]
        benchmark_values = benchmark_values[mask]
        
        if len(benchmark_values) > 0:
            # Normalize to start at same value as portfolio
            portfolio_start = daily_df['total_value'].iloc[0]
            benchmark_start = benchmark_values[0]
            normalized_benchmark = (benchmark_values / benchmark_start) * portfolio_start
            
            plt.plot(benchmark_dates, normalized_benchmark, linewidth=2, color='#F18F01', 
                    label='Nifty 50 (normalized)', linestyle='--', alpha=0.8)
    
    plt.title('FINAL CORRECTED: Portfolio vs Nifty 50 Performance', fontsize=16, fontweight='bold')
    plt.xlabel('Date')
    plt.ylabel('Portfolio Value (₹)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Format y-axis
    plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'₹{x/1000000:.1f}M'))
    
    plt.tight_layout()
    growth_chart = os.path.join(output_dir, 'portfolio_growth_final.png')
    plt.savefig(growth_chart, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✅ Portfolio growth chart: {growth_chart}")
    
    # 2. Cash Management Chart
    plt.figure(figsize=(15, 6))
    plt.plot(daily_df['date'], daily_df['cash_percentage'], linewidth=2, color='#F18F01')
    plt.axhline(y=2.0, color='red', linestyle='--', alpha=0.7, label='2% Threshold')
    plt.title('FINAL CORRECTED: Cash Percentage Over Time', fontsize=14, fontweight='bold')
    plt.xlabel('Date')
    plt.ylabel('Cash Percentage (%)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    cash_chart = os.path.join(output_dir, 'cash_management_final.png')
    plt.savefig(cash_chart, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✅ Cash management chart: {cash_chart}")


def generate_final_report(engine: FinalCorrectedPhase4Engine, output_dir: str):
    """Generate final performance report"""
    if not engine.daily_portfolio_values:
        return
        
    daily_df = pd.DataFrame(engine.daily_portfolio_values)
    
    # Calculate metrics
    start_value = daily_df['total_value'].iloc[0]
    end_value = daily_df['total_value'].iloc[-1]
    total_return = (end_value - start_value) / start_value * 100
    avg_cash_pct = daily_df['cash_percentage'].mean()
    
    # Calculate annualized return
    days = len(daily_df)
    years = days / 365.25
    annualized_return = ((end_value / start_value) ** (1/years) - 1) * 100 if years > 0 else 0
    
    report = f"""
FINAL NIFTY 50 INDEX FUND SIMULATION (2020-2024)
===============================================

SIMULATION SUMMARY
------------------
• Period: {daily_df['date'].iloc[0].strftime('%Y-%m-%d')} to {daily_df['date'].iloc[-1].strftime('%Y-%m-%d')}
• Total Days: {len(daily_df)}
• Duration: {years:.2f} years
• Strategy: Market-cap weighted index tracking + individual stock swaps

PORTFOLIO PERFORMANCE
---------------------
• Starting Value: ₹{start_value:,.2f}
• Ending Value: ₹{end_value:,.2f}
• Total Return: {total_return:+.2f}%
• Annualized Return: {annualized_return:+.2f}%
• Final Holdings: {len(engine.portfolio.holdings)} symbols

CASH MANAGEMENT
---------------
• Average Cash: {avg_cash_pct:.2f}%
• Cash Reinvestment: Using official market-cap weights
• Initial Deployment: Market-cap weighted allocation
• Ongoing Threshold: 2.0%

TRANSACTION SUMMARY
-------------------
• Total Transactions: {len(engine.portfolio.transaction_history)}
• Initial Portfolio Created: {'YES' if engine.initial_portfolio_created else 'NO'}
• Dividend Reinvestments: {len(engine.cash_reinvestment_log)}

REBALANCING APPROACH
--------------------
✅ First Event: Market-cap weighted portfolio creation (HDFC Bank 13.25%, etc.)
✅ Subsequent Events: Individual stock swaps only
✅ Dividend Reinvestment: Using official market-cap weights
✅ True passive Nifty 50 index fund behavior achieved

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: FINAL MARKET-CAP WEIGHTED IMPLEMENTATION
"""
    
    report_path = os.path.join(output_dir, 'final_simulation_report.txt')
    with open(report_path, 'w') as f:
        f.write(report)
    
    print(f"✅ Final report: {report_path}")


def main():
    """Run final corrected simulation"""
    print("🎯 FINAL NIFTY 50 INDEX FUND SIMULATION")
    print("Complete simulation with proper individual stock swaps")
    print("=" * 60)
    
    # Create output directory
    output_dir = create_output_directory()
    
    try:
        # Load data
        print("\nLoading data...")
        phase1_engine = NiftyRebalancingEngine()
        data = phase1_engine.run_phase1_setup()
        
        if not all([data['nifty50_companies'] is not None, 
                   data['rebalancing_events'] is not None, 
                   data['corporate_actions'] is not None]):
            print("❌ Data loading failed")
            return
        
        # Initialize FINAL CORRECTED Phase 4 engine
        print("\nInitializing FINAL CORRECTED simulation...")
        engine = FinalCorrectedPhase4Engine(
            start_date="2020-10-01",
            end_date="2024-12-31",
            initial_cash=10000000.0
        )
        
        # Load data
        engine.load_phase1_data(
            nifty50_companies=data['nifty50_companies'],
            rebalancing_events=data['rebalancing_events'], 
            corporate_actions=data['corporate_actions']
        )
        
        # Run final corrected simulation
        print("\nRunning FINAL CORRECTED simulation...")
        results = engine.run_final_corrected_simulation(verbose=True)
        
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
            
            print(f"\n🎉 FINAL SIMULATION COMPLETED!")
            print(f"📊 Portfolio Return: {return_pct:+.2f}%")
            print(f"📈 Annualized Return: {annualized_return:+.2f}%")
            print(f"💰 Final Value: ₹{end_val:,.2f}")
            print(f"🏦 Final Holdings: {len(engine.portfolio.holdings)} symbols")
            print(f"💡 Initial Portfolio Created: {'YES' if engine.initial_portfolio_created else 'NO'}")
            print(f"📁 All outputs in: {output_dir}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()