"""
S&P 500 Index Fund Simulation (2020-2025)
=========================================

This script simulates an S&P 500 index fund using:
- Market-cap weighted initial portfolio
- Individual stock swaps for rebalancing events
- Corporate actions handling (acquisitions, spin-offs, etc.)
- USD currency and US market patterns
"""

import sys
import os
sys.path.append('.')

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class SP500Portfolio:
    """Portfolio management for S&P 500 index fund simulation"""
    
    def __init__(self, initial_cash: float):
        self.cash = initial_cash
        self.holdings = {}  # {symbol: shares}
        self.transaction_history = []
        
    def spend_cash(self, amount: float) -> bool:
        """Spend cash if available"""
        if self.cash >= amount:
            self.cash -= amount
            return True
        return False
    
    def record_transaction(self, date: datetime, transaction_type: str, symbol: str, 
                          shares: float, price: float, amount: float, reason: str):
        """Record a transaction"""
        self.transaction_history.append({
            'date': date,
            'type': transaction_type,
            'symbol': symbol,
            'shares': shares,
            'price': price,
            'amount': amount,
            'reason': reason
        })

class SP500RebalancingHandler:
    """Handles S&P 500 rebalancing events and corporate actions"""
    
    def __init__(self, portfolio: SP500Portfolio, simulation_engine):
        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
        self.sp500_weights = {}
        self.load_sp500_weights()
        
    def load_sp500_weights(self):
        """Load S&P 500 official market-cap weights"""
        try:
            weights_path = "/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_weights.csv"
            df = pd.read_csv(weights_path)
            
            # Convert weight percentages to decimals
            for _, row in df.iterrows():
                symbol = row['Symbol']
                weight_str = row['Weight'].replace('%', '')
                weight = float(weight_str) / 100.0
                self.sp500_weights[symbol] = weight
                
            print(f"✅ Loaded {len(self.sp500_weights)} S&P 500 weights")
            print(f"   Top weights: NVDA {self.sp500_weights.get('NVDA', 0)*100:.2f}%, MSFT {self.sp500_weights.get('MSFT', 0)*100:.2f}%, AAPL {self.sp500_weights.get('AAPL', 0)*100:.2f}%")
            
        except Exception as e:
            print(f"❌ Error loading S&P 500 weights: {e}")
            self.sp500_weights = {}
    
    def get_stock_price(self, symbol: str, date: datetime) -> Optional[float]:
        """Get stock price for given symbol and date"""
        try:
            stock = yf.Ticker(symbol)
            end_date = date + timedelta(days=5)  # Wider window for historical data
            start_date = date - timedelta(days=10)
            
            hist = stock.history(start=start_date, end=end_date)
            
            if not hist.empty:
                # Find the closest date to our target
                hist.index = hist.index.tz_localize(None)
                target_date = date.date()
                
                # Look for exact date first
                for idx in hist.index:
                    if idx.date() == target_date:
                        return hist.loc[idx, 'Close']
                
                # If no exact match, find closest prior date
                prior_dates = [idx for idx in hist.index if idx.date() <= target_date]
                if prior_dates:
                    closest_date = max(prior_dates)
                    return hist.loc[closest_date, 'Close']
                
                # Otherwise use the first available price
                return hist['Close'].iloc[0]
            else:
                return None
                
        except Exception as e:
            # Suppress detailed error messages for cleaner output
            return None
    
    def calculate_market_cap_allocations(self, symbols: List[str], total_value: float) -> Dict[str, float]:
        """Calculate market-cap weighted allocations for given symbols"""
        allocations = {}
        
        # Get weights for available symbols
        available_weights = {}
        total_weight = 0
        
        for symbol in symbols:
            weight = self.sp500_weights.get(symbol, 0)
            if weight > 0:
                available_weights[symbol] = weight
                total_weight += weight
        
        # Normalize weights and calculate allocations
        if total_weight > 0:
            for symbol in symbols:
                weight = available_weights.get(symbol, 0)
                normalized_weight = weight / total_weight
                allocations[symbol] = total_value * normalized_weight
        else:
            # Fallback to equal weights if no market-cap weights available
            equal_allocation = total_value / len(symbols)
            for symbol in symbols:
                allocations[symbol] = equal_allocation
        
        return allocations
    
    def execute_initial_portfolio(self, symbols: List[str], date: datetime):
        """Create initial market-cap weighted S&P 500 portfolio"""
        print(f"\\n🏗️ CREATING INITIAL S&P 500 PORTFOLIO")
        print(f"   Date: {date.strftime('%Y-%m-%d')}")
        print(f"   Symbols: {len(symbols)}")
        print(f"   Total Cash: ${self.portfolio.cash:,.2f}")
        
        # Calculate market-cap weighted allocations
        allocations = self.calculate_market_cap_allocations(symbols, self.portfolio.cash)
        
        successful_investments = 0
        total_invested = 0
        
        for symbol in symbols:
            allocation = allocations.get(symbol, 0)
            if allocation < 100:  # Skip very small allocations
                continue
                
            price = self.get_stock_price(symbol, date)
            if price is None:
                print(f"   ⚠ No price for {symbol} - skipping")
                continue
            
            shares = allocation / price
            
            if self.portfolio.spend_cash(allocation):
                # Add to holdings
                self.portfolio.holdings[symbol] = shares
                
                # Record transaction
                self.portfolio.record_transaction(
                    date=date,
                    transaction_type='BUY',
                    symbol=symbol,
                    shares=shares,
                    price=price,
                    amount=allocation,
                    reason=f"Initial portfolio - {self.sp500_weights.get(symbol, 0)*100:.2f}% weight"
                )
                
                successful_investments += 1
                total_invested += allocation
                
                weight_pct = self.sp500_weights.get(symbol, 0) * 100
                if weight_pct >= 1.0:  # Only show significant holdings
                    print(f"   ✅ {symbol}: ${allocation:,.0f} ({weight_pct:.2f}%)")
        
        print(f"\\n   📊 Initial Portfolio Created:")
        print(f"      Successful investments: {successful_investments}")
        print(f"      Total invested: ${total_invested:,.2f}")
        print(f"      Remaining cash: ${self.portfolio.cash:,.2f}")
        print(f"      Cash percentage: {(self.portfolio.cash / (total_invested + self.portfolio.cash) * 100):.1f}%")
    
    def process_individual_stock_swap(self, event: Dict, date: datetime):
        """Process individual stock swap for S&P 500 rebalancing"""
        added_symbol = event.get('Added_Ticker', '')
        removed_symbol = event.get('Removed_Ticker', '')
        event_type = event.get('Event_Type', '')
        action = event.get('Action_Required', '')
        
        print(f"\\n🔄 S&P 500 REBALANCING EVENT on {date.strftime('%Y-%m-%d')}")
        print(f"   Type: {event_type}")
        print(f"   OUT: {removed_symbol} ({event.get('Removed_Company', '')})")
        print(f"   IN:  {added_symbol} ({event.get('Added_Company', '')})")
        print(f"   Action: {action}")
        print("   " + "=" * 60)
        
        # Handle different types of events
        if action == 'SWAP' and removed_symbol and added_symbol:
            self._execute_stock_swap(removed_symbol, added_symbol, date, event.get('Notes', ''))
            
        elif action == 'SELL_TO_CASH' and removed_symbol:
            self._execute_sell_to_cash(removed_symbol, date, event.get('Notes', ''))
            
        elif action == 'RECEIVE_SHARES' and added_symbol:
            self._execute_receive_shares(added_symbol, date, event.get('Notes', ''))
            
        elif action == 'TOTAL_LOSS' and removed_symbol:
            self._execute_total_loss(removed_symbol, date, event.get('Notes', ''))
            
        else:
            print(f"   ⚠ Unsupported action: {action}")
    
    def _execute_stock_swap(self, removed_symbol: str, added_symbol: str, date: datetime, notes: str):
        """Execute a simple stock swap"""
        # Check if we have holdings in the removed symbol
        if removed_symbol not in self.portfolio.holdings:
            print(f"   ⚠ No holdings in {removed_symbol} - cannot swap")
            return
        
        removed_shares = self.portfolio.holdings[removed_symbol]
        removed_price = self.get_stock_price(removed_symbol, date)
        
        if removed_price is None:
            print(f"   ❌ Cannot get price for {removed_symbol}")
            return
        
        # Calculate sale proceeds
        sale_proceeds = removed_shares * removed_price
        
        # Remove from portfolio
        del self.portfolio.holdings[removed_symbol]
        
        # Record sale
        self.portfolio.record_transaction(
            date=date,
            transaction_type='SELL',
            symbol=removed_symbol,
            shares=removed_shares,
            price=removed_price,
            amount=sale_proceeds,
            reason=f"S&P 500 removal: {notes}"
        )
        
        # Add to cash
        self.portfolio.cash += sale_proceeds
        
        # Buy replacement stock
        added_price = self.get_stock_price(added_symbol, date)
        if added_price is None:
            print(f"   ❌ Cannot get price for {added_symbol} - keeping as cash")
            return
        
        added_shares = sale_proceeds / added_price
        
        if self.portfolio.spend_cash(sale_proceeds):
            # Add to holdings
            if added_symbol in self.portfolio.holdings:
                self.portfolio.holdings[added_symbol] += added_shares
            else:
                self.portfolio.holdings[added_symbol] = added_shares
            
            # Record purchase
            self.portfolio.record_transaction(
                date=date,
                transaction_type='BUY',
                symbol=added_symbol,
                shares=added_shares,
                price=added_price,
                amount=sale_proceeds,
                reason=f"S&P 500 addition: {notes}"
            )
            
            print(f"   ✅ SWAP COMPLETE:")
            print(f"      SOLD: {removed_shares:.4f} shares of {removed_symbol} @ ${removed_price:.2f}")
            print(f"      BOUGHT: {added_shares:.4f} shares of {added_symbol} @ ${added_price:.2f}")
            print(f"      Value preserved: ${sale_proceeds:,.2f}")
    
    def _execute_sell_to_cash(self, removed_symbol: str, date: datetime, notes: str):
        """Execute sell to cash (for acquisitions, mergers)"""
        if removed_symbol not in self.portfolio.holdings:
            print(f"   ⚠ No holdings in {removed_symbol}")
            return
        
        removed_shares = self.portfolio.holdings[removed_symbol]
        removed_price = self.get_stock_price(removed_symbol, date)
        
        if removed_price is None:
            print(f"   ❌ Cannot get price for {removed_symbol}")
            return
        
        sale_proceeds = removed_shares * removed_price
        
        # Remove from portfolio
        del self.portfolio.holdings[removed_symbol]
        
        # Add to cash
        self.portfolio.cash += sale_proceeds
        
        # Record transaction
        self.portfolio.record_transaction(
            date=date,
            transaction_type='SELL',
            symbol=removed_symbol,
            shares=removed_shares,
            price=removed_price,
            amount=sale_proceeds,
            reason=f"Corporate action: {notes}"
        )
        
        print(f"   ✅ SOLD TO CASH: {removed_shares:.4f} shares of {removed_symbol} @ ${removed_price:.2f}")
        print(f"   💰 Cash proceeds: ${sale_proceeds:,.2f}")
    
    def _execute_receive_shares(self, added_symbol: str, date: datetime, notes: str):
        """Execute receive shares (for spin-offs)"""
        # For spin-offs, we typically receive shares proportional to existing holdings
        # This is a simplified implementation
        added_price = self.get_stock_price(added_symbol, date)
        if added_price is None:
            print(f"   ❌ Cannot get price for {added_symbol}")
            return
        
        # Use some cash to buy shares (simplified spin-off handling)
        if self.portfolio.cash > 10000:  # If we have cash available
            investment = min(self.portfolio.cash * 0.05, 50000)  # Invest 5% of cash or $50k max
            shares = investment / added_price
            
            if self.portfolio.spend_cash(investment):
                self.portfolio.holdings[added_symbol] = shares
                
                self.portfolio.record_transaction(
                    date=date,
                    transaction_type='BUY',
                    symbol=added_symbol,
                    shares=shares,
                    price=added_price,
                    amount=investment,
                    reason=f"Spin-off: {notes}"
                )
                
                print(f"   ✅ RECEIVED: {shares:.4f} shares of {added_symbol} @ ${added_price:.2f}")
                print(f"   💰 Investment: ${investment:,.2f}")
    
    def _execute_total_loss(self, removed_symbol: str, date: datetime, notes: str):
        """Execute total loss (for bankruptcies)"""
        if removed_symbol not in self.portfolio.holdings:
            print(f"   ⚠ No holdings in {removed_symbol}")
            return
        
        removed_shares = self.portfolio.holdings[removed_symbol]
        
        # Remove from portfolio (total loss)
        del self.portfolio.holdings[removed_symbol]
        
        # Record transaction
        self.portfolio.record_transaction(
            date=date,
            transaction_type='LOSS',
            symbol=removed_symbol,
            shares=removed_shares,
            price=0.0,
            amount=0.0,
            reason=f"Total loss: {notes}"
        )
        
        print(f"   ❌ TOTAL LOSS: {removed_shares:.4f} shares of {removed_symbol}")
        print(f"   💀 Reason: {notes}")

class SP500SimulationEngine:
    """Main S&P 500 index fund simulation engine"""
    
    def __init__(self, start_date: str, end_date: str, initial_cash: float = 1000000.0):
        self.start_date = datetime.strptime(start_date, '%Y-%m-%d')
        self.end_date = datetime.strptime(end_date, '%Y-%m-%d')
        self.current_date = self.start_date
        
        # Initialize portfolio
        self.portfolio = SP500Portfolio(initial_cash)
        
        # Initialize handlers
        self.rebalancing_handler = SP500RebalancingHandler(self.portfolio, self)
        
        # Load data
        self.sp500_companies = []
        self.rebalancing_events = pd.DataFrame()
        
        # Tracking
        self.daily_portfolio_values = []
        self.initial_portfolio_created = False
        self.sp500_benchmark_data = None
        
    def load_data(self):
        """Load S&P 500 data files"""
        try:
            # Load S&P 500 weights (companies)
            weights_path = "/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_weights.csv"
            weights_df = pd.read_csv(weights_path)
            self.sp500_companies = weights_df['Symbol'].tolist()
            print(f"✅ Loaded {len(self.sp500_companies)} S&P 500 companies")
            
            # Load rebalancing events
            events_path = "/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_rebalancing_events.csv"
            self.rebalancing_events = pd.read_csv(events_path)
            self.rebalancing_events['Date'] = pd.to_datetime(self.rebalancing_events['Date'])
            print(f"✅ Loaded {len(self.rebalancing_events)} rebalancing events")
            
            return True
            
        except Exception as e:
            print(f"❌ Error loading data: {e}")
            return False
    
    def download_benchmark_data(self):
        """Download S&P 500 benchmark data"""
        print("📈 Downloading S&P 500 benchmark data...")
        
        try:
            spy = yf.Ticker("SPY")  # SPDR S&P 500 ETF Trust
            start_buffer = self.start_date - timedelta(days=10)
            end_buffer = self.end_date + timedelta(days=10)
            
            hist = spy.history(start=start_buffer, end=end_buffer)
            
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
    
    def get_available_symbols_for_date(self, date: datetime) -> List[str]:
        """Get S&P 500 symbols that were available for trading on the given date"""
        available_symbols = []
        
        print(f"   🔍 Checking availability of {len(self.sp500_companies)} S&P 500 companies for {date.strftime('%Y-%m-%d')}...")
        
        # Companies that didn't exist or weren't public in 2020
        companies_not_in_2020 = {
            'PLTR',  # Palantir - IPO September 2020
            'APP',   # AppLovin - IPO April 2021
            'GEV',   # GE Vernova - Spin-off April 2024
            'HOOD',  # Robinhood - IPO July 2021
            'CEG',   # Constellation Energy - Spin-off February 2022
            'DASH',  # DoorDash - IPO December 2020
            'COIN',  # Coinbase - IPO April 2021
            'MRNA',  # Moderna - Added July 2021
            'UBER',  # Uber - Added December 2023
            'ABNB',  # Airbnb - Added September 2023
            'CRWD',  # CrowdStrike - Added June 2024
            'PANW',  # Palo Alto Networks - Added June 2023
            'DDOG',  # Datadog - Added July 2025
            'TTD',   # Trade Desk - Added July 2025
            'SMCI',  # Supermicro - Added March 2024
            'AXON',  # Axon Enterprise - Added May 2023
            'KVUE',  # Kenvue - Added August 2023
            'SOLV',  # Solventum - Spin-off April 2024
            'GEHC',  # GE HealthCare - Spin-off January 2023
            'TPL',   # Texas Pacific Land - Added November 2024
            'VLTO',  # Veralto - Spin-off October 2023
            'TRGP',  # Targa Resources - Added October 2022
            'ACGL',  # Arch Capital Group - Added November 2022
        }
        
        # Filter out companies that weren't public in 2020
        if date.year == 2020:
            candidate_symbols = [s for s in self.sp500_companies if s not in companies_not_in_2020]
        else:
            candidate_symbols = self.sp500_companies
        
        # Test a smaller sample first to speed up
        for symbol in candidate_symbols:
            try:
                price = self.rebalancing_handler.get_stock_price(symbol, date)
                if price is not None:
                    available_symbols.append(symbol)
                    if len(available_symbols) >= 400:  # Limit for performance
                        break
            except Exception:
                continue
        
        print(f"   ✅ Found {len(available_symbols)} available symbols for trading")
        return available_symbols

    def is_trading_day(self, date: datetime) -> bool:
        """Check if date is a US trading day (simplified)"""
        # Skip weekends
        if date.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Skip major US holidays (simplified)
        major_holidays = [
            # New Year's Day
            f"{date.year}-01-01",
            # Independence Day
            f"{date.year}-07-04",
            # Christmas
            f"{date.year}-12-25",
        ]
        
        date_str = date.strftime('%Y-%m-%d')
        return date_str not in major_holidays
    
    def check_rebalancing_events(self) -> List[Dict]:
        """Check for rebalancing events on current date"""
        events = []
        
        # Filter events for current date
        current_events = self.rebalancing_events[
            self.rebalancing_events['Date'].dt.date == self.current_date.date()
        ]
        
        for _, event in current_events.iterrows():
            events.append(event.to_dict())
        
        return events
    
    def calculate_portfolio_value(self, date: datetime) -> Dict:
        """Calculate portfolio value on given date"""
        cash_value = self.portfolio.cash
        holdings_value = 0.0
        successful_valuations = 0
        
        # Calculate value of all holdings
        for symbol, shares in self.portfolio.holdings.items():
            price = self.rebalancing_handler.get_stock_price(symbol, date)
            if price is not None:
                holdings_value += shares * price
                successful_valuations += 1
        
        total_value = cash_value + holdings_value
        
        return {
            'date': date,
            'total_value': total_value,
            'cash': cash_value,
            'holdings_value': holdings_value,
            'cash_percentage': (cash_value / total_value * 100) if total_value > 0 else 0,
            'successful_valuations': successful_valuations,
            'total_holdings': len(self.portfolio.holdings)
        }
    
    def simulate_day(self):
        """Simulate one trading day"""
        daily_activities = []
        
        if not self.is_trading_day(self.current_date):
            return daily_activities
        
        # Check for rebalancing events
        rebalancing_events = self.check_rebalancing_events()
        
        if rebalancing_events:
            for event in rebalancing_events:
                # If this is the first event and we have no holdings, create initial portfolio
                if not self.initial_portfolio_created and len(self.portfolio.holdings) == 0:
                    print(f"\\n🎯 INITIAL S&P 500 PORTFOLIO CREATION on {self.current_date.strftime('%Y-%m-%d')}")
                    print("Creating market-cap weighted S&P 500 portfolio")
                    print("=" * 80)
                    
                    # Get available symbols for initial portfolio - try all S&P 500 companies
                    available_symbols = self.get_available_symbols_for_date(self.current_date)
                    
                    if available_symbols:
                        self.rebalancing_handler.execute_initial_portfolio(
                            available_symbols, self.current_date
                        )
                        self.initial_portfolio_created = True
                        daily_activities.append(('INITIAL_PORTFOLIO', event))
                
                else:
                    # Process individual rebalancing event
                    self.rebalancing_handler.process_individual_stock_swap(
                        event, self.current_date
                    )
                    daily_activities.append(('REBALANCING', event))
        
        # Calculate daily portfolio value
        portfolio_data = self.calculate_portfolio_value(self.current_date)
        self.daily_portfolio_values.append(portfolio_data)
        
        return daily_activities
    
    def run_simulation(self, verbose: bool = True):
        """Run the complete S&P 500 simulation"""
        print("=" * 80)
        print("S&P 500 INDEX FUND SIMULATION (2020-2025)")
        print("=" * 80)
        print("Features:")
        print("✅ Market-cap weighted initial portfolio")
        print("✅ Individual stock swaps for rebalancing")
        print("✅ Corporate actions handling")
        print("✅ USD currency")
        print()
        print(f"Period: {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}")
        print(f"Initial Cash: ${self.portfolio.cash:,.2f}")
        print()
        
        # Load data
        if not self.load_data():
            print("❌ Failed to load data")
            return None
        
        # Download benchmark
        self.download_benchmark_data()
        
        # Main simulation loop
        days_processed = 0
        
        while self.current_date <= self.end_date:
            daily_activities = self.simulate_day()
            
            days_processed += 1
            if verbose and days_processed % 60 == 0:  # Every 2 months
                if self.daily_portfolio_values:
                    latest = self.daily_portfolio_values[-1]
                    print(f"📅 {self.current_date.strftime('%Y-%m-%d')}: Portfolio ${latest['total_value']:,.0f}, Cash {latest['cash_percentage']:.1f}%")
            
            self.current_date += timedelta(days=1)
        
        print("\\n" + "=" * 80)
        print("S&P 500 SIMULATION COMPLETED")
        print("=" * 80)
        
        return self.get_results()
    
    def get_results(self) -> Dict:
        """Get simulation results"""
        if not self.daily_portfolio_values:
            return {}
        
        start_value = self.daily_portfolio_values[0]['total_value']
        end_value = self.daily_portfolio_values[-1]['total_value']
        total_return = (end_value - start_value) / start_value * 100
        
        days = len(self.daily_portfolio_values)
        years = days / 365.25
        annualized_return = ((end_value / start_value) ** (1/years) - 1) * 100 if years > 0 else 0
        
        return {
            'start_value': start_value,
            'end_value': end_value,
            'total_return': total_return,
            'annualized_return': annualized_return,
            'total_transactions': len(self.portfolio.transaction_history),
            'final_holdings': len(self.portfolio.holdings),
            'days_simulated': days
        }

def create_output_directory():
    """Create output directory for S&P 500 results"""
    output_dir = "/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    return output_dir

def save_results(engine: SP500SimulationEngine, output_dir: str):
    """Save simulation results to files"""
    print("\\n💾 Saving S&P 500 simulation results...")
    
    # Daily portfolio values
    if engine.daily_portfolio_values:
        daily_df = pd.DataFrame(engine.daily_portfolio_values)
        daily_csv = os.path.join(output_dir, 'sp500_daily_values.csv')
        daily_df.to_csv(daily_csv, index=False)
        print(f"✅ Daily values: {daily_csv}")
    
    # Transaction history
    if engine.portfolio.transaction_history:
        trans_df = pd.DataFrame(engine.portfolio.transaction_history)
        trans_csv = os.path.join(output_dir, 'sp500_transactions.csv')
        trans_df.to_csv(trans_csv, index=False)
        print(f"✅ Transactions: {trans_csv}")
    
    # Benchmark data
    if engine.sp500_benchmark_data is not None:
        benchmark_df = pd.DataFrame({
            'date': engine.sp500_benchmark_data.index,
            'sp500_close': engine.sp500_benchmark_data.values
        })
        benchmark_csv = os.path.join(output_dir, 'sp500_benchmark.csv')
        benchmark_df.to_csv(benchmark_csv, index=False)
        print(f"✅ Benchmark: {benchmark_csv}")

def create_visualizations(engine: SP500SimulationEngine, output_dir: str):
    """Create performance visualizations"""
    print("\\n📊 Creating S&P 500 visualizations...")
    
    if not engine.daily_portfolio_values:
        print("No data for visualizations")
        return
    
    # Prepare data
    daily_df = pd.DataFrame(engine.daily_portfolio_values)
    daily_df['date'] = pd.to_datetime(daily_df['date'])
    
    # Portfolio Growth Chart
    plt.figure(figsize=(15, 8))
    plt.plot(daily_df['date'], daily_df['total_value'], linewidth=2, color='#1f77b4', label='S&P 500 Index Fund')
    
    # Add benchmark if available
    if engine.sp500_benchmark_data is not None:
        benchmark_dates = pd.to_datetime(engine.sp500_benchmark_data.index)
        benchmark_values = engine.sp500_benchmark_data.values
        
        # Filter to match portfolio dates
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
            
            plt.plot(benchmark_dates, normalized_benchmark, linewidth=2, color='#ff7f0e', 
                    label='S&P 500 (SPY)', linestyle='--', alpha=0.8)
    
    plt.title('S&P 500 Index Fund vs Benchmark Performance', fontsize=16, fontweight='bold')
    plt.xlabel('Date')
    plt.ylabel('Portfolio Value ($)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Format y-axis
    plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x/1000000:.1f}M'))
    
    plt.tight_layout()
    growth_chart = os.path.join(output_dir, 'sp500_portfolio_growth.png')
    plt.savefig(growth_chart, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"✅ Portfolio growth chart: {growth_chart}")

def generate_report(engine: SP500SimulationEngine, output_dir: str):
    """Generate performance report"""
    if not engine.daily_portfolio_values:
        return
    
    results = engine.get_results()
    daily_df = pd.DataFrame(engine.daily_portfolio_values)
    
    report = f"""
S&P 500 INDEX FUND SIMULATION (2020-2025)
=========================================

SIMULATION SUMMARY
------------------
• Period: {daily_df['date'].iloc[0].strftime('%Y-%m-%d')} to {daily_df['date'].iloc[-1].strftime('%Y-%m-%d')}
• Total Days: {results['days_simulated']}
• Duration: {results['days_simulated']/365.25:.2f} years
• Strategy: Market-cap weighted S&P 500 index tracking

PORTFOLIO PERFORMANCE
---------------------
• Starting Value: ${results['start_value']:,.2f}
• Ending Value: ${results['end_value']:,.2f}
• Total Return: {results['total_return']:+.2f}%
• Annualized Return: {results['annualized_return']:+.2f}%
• Final Holdings: {results['final_holdings']} symbols

TRANSACTION SUMMARY
-------------------
• Total Transactions: {results['total_transactions']}
• Initial Portfolio Created: {'YES' if engine.initial_portfolio_created else 'NO'}

REBALANCING APPROACH
--------------------
✅ First Event: Market-cap weighted portfolio creation
✅ Subsequent Events: Individual stock swaps
✅ Corporate Actions: Acquisitions, spin-offs, mergers handled
✅ Currency: USD
✅ Market: US equities

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: S&P 500 INDEX FUND SIMULATION COMPLETE
"""
    
    report_path = os.path.join(output_dir, 'sp500_simulation_report.txt')
    with open(report_path, 'w') as f:
        f.write(report)
    
    print(f"✅ Report: {report_path}")

def main():
    """Run S&P 500 simulation"""
    print("🎯 S&P 500 INDEX FUND SIMULATION")
    print("Market-cap weighted S&P 500 tracking simulation")
    print("=" * 60)
    
    # Create output directory
    output_dir = create_output_directory()
    
    try:
        # Initialize simulation engine
        engine = SP500SimulationEngine(
            start_date="2020-01-01",
            end_date="2025-10-10",
            initial_cash=1000000.0  # $1M initial capital
        )
        
        # Run simulation
        results = engine.run_simulation(verbose=True)
        
        if results:
            # Save results
            save_results(engine, output_dir)
            
            # Create visualizations
            create_visualizations(engine, output_dir)
            
            # Generate report
            generate_report(engine, output_dir)
            
            # Final summary
            print(f"\\n🎉 S&P 500 SIMULATION COMPLETED!")
            print(f"📊 Total Return: {results['total_return']:+.2f}%")
            print(f"📈 Annualized Return: {results['annualized_return']:+.2f}%")
            print(f"💰 Final Value: ${results['end_value']:,.2f}")
            print(f"🏦 Final Holdings: {results['final_holdings']} symbols")
            print(f"📁 All outputs in: {output_dir}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()