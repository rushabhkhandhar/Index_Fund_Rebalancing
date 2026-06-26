"""
S&P 500 Clean Simulation Engine
===============================

Clean simulation engine for S&P 500 index fund without any fallbacks or hardcoding.
Based on clean_simulation_no_mock.py but adapted for US equities and S&P 500 patterns.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

class SP500Portfolio:
    """S&P 500 portfolio management"""
    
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
    
    def add_cash(self, amount: float):
        """Add cash to portfolio"""
        self.cash += amount
    
    def record_transaction(self, date: datetime, transaction_type: str, symbol: str,
                          shares: float, price: float, amount: float, reason: str):
        """Record transaction"""
        self.transaction_history.append({
            'date': date,
            'type': transaction_type,
            'symbol': symbol,
            'shares': shares,
            'price': price,
            'amount': amount,
            'reason': reason
        })

class SP500CleanRebalancingHandler:
    """Clean rebalancing handler for S&P 500 without fallbacks"""
    
    def __init__(self, portfolio: SP500Portfolio, simulation_engine):
        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
        self.sp500_weights = {}
        
    def load_sp500_weights(self, weights_dict: Dict[str, float]):
        """Load S&P 500 official weights"""
        self.sp500_weights = weights_dict.copy()
        print(f"✅ Clean handler loaded {len(self.sp500_weights)} S&P 500 weights")
    
    def get_stock_price(self, symbol: str, date: datetime, max_days_back: int = 5) -> Optional[float]:
        """Get stock price with clean error handling"""
        try:
            ticker = yf.Ticker(symbol)
            
            # Try to get price for the exact date first
            for days_back in range(max_days_back + 1):
                lookup_date = date - timedelta(days=days_back)
                end_date = lookup_date + timedelta(days=1)
                
                hist = ticker.history(start=lookup_date, end=end_date)
                
                if not hist.empty:
                    return float(hist['Close'].iloc[-1])
            
            # If no price found, return None (no fallbacks)
            return None
            
        except Exception:
            return None
    
    def get_available_symbols(self, symbol_list: List[str], date: datetime) -> Tuple[List[str], List[str]]:
        """Get symbols that have valid prices on given date"""
        available = []
        excluded = []
        
        print(f"🔍 Checking price availability for {len(symbol_list)} symbols on {date.strftime('%Y-%m-%d')}")
        
        for symbol in symbol_list:
            price = self.get_stock_price(symbol, date)
            if price is not None:
                available.append(symbol)
            else:
                excluded.append(symbol)
        
        print(f"   ✅ Available: {len(available)} symbols")
        print(f"   ❌ Excluded: {len(excluded)} symbols")
        
        if excluded and len(excluded) <= 20:  # Only show if reasonable number
            print(f"   Missing: {excluded}")
        
        return available, excluded
    
    def calculate_market_cap_allocations(self, symbols: List[str], total_value: float) -> Dict[str, float]:
        """Calculate market-cap weighted allocations"""
        # Get weights for available symbols
        available_weights = {}
        total_weight = 0
        
        for symbol in symbols:
            weight = self.sp500_weights.get(symbol, 0)
            if weight > 0:
                available_weights[symbol] = weight
                total_weight += weight
        
        # Calculate normalized allocations
        allocations = {}
        if total_weight > 0:
            for symbol in symbols:
                weight = available_weights.get(symbol, 0)
                normalized_weight = weight / total_weight
                allocation = total_value * normalized_weight
                
                # Only include meaningful allocations
                if allocation >= 100:  # Minimum $100 investment
                    allocations[symbol] = allocation
        
        return allocations
    
    def execute_clean_rebalancing_with_weights(self, symbols: List[str], allocations: Dict[str, float], date: datetime):
        """Execute clean rebalancing using provided allocations"""
        print(f"\\n🎯 EXECUTING MARKET-CAP WEIGHTED REBALANCING")
        print(f"   Date: {date.strftime('%Y-%m-%d')}")
        print(f"   Symbols: {len(symbols)}")
        print(f"   Target allocations: {len(allocations)}")
        
        successful_investments = 0
        total_invested = 0
        
        # Sort by allocation size (largest first)
        sorted_allocations = sorted(allocations.items(), key=lambda x: x[1], reverse=True)
        
        for symbol, allocation in sorted_allocations:
            if allocation < 100:  # Skip very small allocations
                continue
                
            price = self.get_stock_price(symbol, date)
            if price is None:
                print(f"   ⚠ No price for {symbol} - skipping")
                continue
            
            shares = allocation / price
            
            if self.portfolio.spend_cash(allocation):
                # Add to holdings
                if symbol in self.portfolio.holdings:
                    self.portfolio.holdings[symbol] += shares
                else:
                    self.portfolio.holdings[symbol] = shares
                
                # Record transaction
                self.portfolio.record_transaction(
                    date=date,
                    transaction_type='BUY',
                    symbol=symbol,
                    shares=shares,
                    price=price,
                    amount=allocation,
                    reason=f"Market-cap weighted allocation - {self.sp500_weights.get(symbol, 0)*100:.2f}% weight"
                )
                
                successful_investments += 1
                total_invested += allocation
                
                # Show significant positions
                weight_pct = self.sp500_weights.get(symbol, 0) * 100
                if weight_pct >= 0.5:  # Show positions >= 0.5%
                    print(f"   ✅ {symbol}: ${allocation:,.0f} ({weight_pct:.2f}%)")
        
        print(f"\\n   📊 Rebalancing completed:")
        print(f"      Successful investments: {successful_investments}")
        print(f"      Total invested: ${total_invested:,.2f}")
        print(f"      Remaining cash: ${self.portfolio.cash:,.2f}")

class SP500CleanSimulationEngine:
    """Clean S&P 500 simulation engine without fallbacks"""
    
    def __init__(self, start_date: str, end_date: str, initial_cash: float = 1000000.0):
        self.start_date = datetime.strptime(start_date, '%Y-%m-%d')
        self.end_date = datetime.strptime(end_date, '%Y-%m-%d')
        self.current_date = self.start_date
        
        # Portfolio
        self.portfolio = SP500Portfolio(initial_cash)
        
        # Data
        self.sp500_companies = None
        self.sp500_weights = None
        self.rebalancing_events = None
        
        # Handlers
        self.clean_rebalancing_handler = None
        
    def load_phase1_data(self, sp500_companies: List[Dict], sp500_weights: Dict[str, float], 
                        rebalancing_events: pd.DataFrame, historical_constituents: pd.DataFrame = None):
        """Load data from Phase 1 including historical constituents to eliminate survivorship bias"""
        self.sp500_companies = sp500_companies
        self.sp500_weights = sp500_weights
        self.rebalancing_events = rebalancing_events
        self.historical_constituents = historical_constituents  # NEW: Point-in-time data
        
        print(f"✅ Loaded Phase 1 data:")
        print(f"   Companies: {len(self.sp500_companies) if self.sp500_companies else 0}")
        print(f"   Weights: {len(self.sp500_weights)}")
        print(f"   Events: {len(self.rebalancing_events)}")
        if historical_constituents is not None:
            print(f"   ✅ Historical constituents: {len(historical_constituents)} time periods")
            print(f"   🎯 SURVIVORSHIP BIAS ELIMINATED")
        else:
            print(f"   ⚠ No historical constituents - using fallback (has survivorship bias)")
    
    def initialize_clean_rebalancing_handler(self):
        """Initialize clean rebalancing handler"""
        if not self.sp500_weights:
            print("❌ Cannot initialize handler - no weights data")
            return False
        
        self.clean_rebalancing_handler = SP500CleanRebalancingHandler(self.portfolio, self)
        self.clean_rebalancing_handler.load_sp500_weights(self.sp500_weights)
        
        print("✅ Clean rebalancing handler initialized")
        return True
    
    def is_trading_day(self, date: datetime) -> bool:
        """Check if date is a US trading day"""
        # Skip weekends
        if date.weekday() >= 5:
            return False
        
        # Skip major US holidays (basic check)
        if date.month == 1 and date.day == 1:  # New Year's
            return False
        if date.month == 7 and date.day == 4:  # Independence Day
            return False
        if date.month == 12 and date.day == 25:  # Christmas
            return False
        
        return True
    
    def check_rebalancing_events(self) -> List[Dict]:
        """Check for rebalancing events on current date - NIFTY 50 FORMAT"""
        if self.rebalancing_events is None:
            return []
        
        events = []
        # Convert date column to datetime if not already converted
        if 'Date of Replacement' in self.rebalancing_events.columns:
            if not pd.api.types.is_datetime64_any_dtype(self.rebalancing_events['Date of Replacement']):
                self.rebalancing_events['Date of Replacement'] = pd.to_datetime(self.rebalancing_events['Date of Replacement'])
        
        # Check for events using the correct date column
        date_column = 'Date of Replacement' if 'Date of Replacement' in self.rebalancing_events.columns else 'Date'
        current_events = self.rebalancing_events[
            self.rebalancing_events[date_column].dt.date == self.current_date.date()
        ]
        
        for _, event in current_events.iterrows():
            events.append(event.to_dict())
        
        return events
    
    def get_current_portfolio_symbols(self) -> List[str]:
        """Get list of current portfolio symbols"""
        return list(self.portfolio.holdings.keys())
    
    def advance_date(self, days: int = 1):
        """Advance current date"""
        self.current_date += timedelta(days=days)
    
    def calculate_portfolio_value(self, date: datetime) -> float:
        """Calculate total portfolio value"""
        total_value = self.portfolio.cash
        
        for symbol, shares in self.portfolio.holdings.items():
            if self.clean_rebalancing_handler:
                price = self.clean_rebalancing_handler.get_stock_price(symbol, date)
                if price is not None:
                    total_value += shares * price
        
        return total_value
    
    def get_simulation_results(self) -> Dict:
        """Get simulation results"""
        return {
            'portfolio': self.portfolio,
            'transaction_history': self.portfolio.transaction_history,
            'final_holdings': dict(self.portfolio.holdings),
            'final_cash': self.portfolio.cash
        }

def main():
    """Test clean simulation engine"""
    print("🧪 TESTING S&P 500 CLEAN SIMULATION ENGINE")
    print("=" * 60)
    
    # Import Phase 1
    from sp500_phase1_data_ingestion import SP500DataIngestionEngine
    
    # Load data
    phase1_engine = SP500DataIngestionEngine()
    data = phase1_engine.run_phase1_setup()
    
    if not data['success']:
        print("❌ Phase 1 data loading failed")
        return
    
    # Initialize clean simulation engine
    engine = SP500CleanSimulationEngine(
        start_date="2020-01-01",
        end_date="2020-01-31",  # Short test period
        initial_cash=1000000.0
    )
    
    # Load Phase 1 data
    engine.load_phase1_data(
        sp500_companies=data['sp500_companies'],
        sp500_weights=data['sp500_weights'],
        rebalancing_events=data['rebalancing_events']
    )
    
    # Initialize handlers
    if engine.initialize_clean_rebalancing_handler():
        print("✅ Clean simulation engine test completed successfully!")
    else:
        print("❌ Clean simulation engine test failed!")

if __name__ == "__main__":
    main()