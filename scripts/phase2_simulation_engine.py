
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import copy

class Portfolio:

    
    def __init__(self, initial_cash: float = 1000000.0):
 
        self.holdings: Dict[str, float] = {}  # symbol -> number of shares
        self.cash: float = initial_cash       # uninvested cash
        self.initial_cash = initial_cash
        self.transaction_history = []         # track all transactions
        
    def add_holding(self, symbol: str, shares: float):
        """Add shares to portfolio holdings"""
        if symbol in self.holdings:
            self.holdings[symbol] += shares
        else:
            self.holdings[symbol] = shares
            
    def remove_holding(self, symbol: str, shares: float):
        """Remove shares from portfolio holdings"""
        if symbol in self.holdings:
            self.holdings[symbol] = max(0, self.holdings[symbol] - shares)
            if self.holdings[symbol] == 0:
                del self.holdings[symbol]
                
    def get_total_shares(self) -> float:
        """Get total number of shares across all holdings"""
        return sum(self.holdings.values())
    
    def get_holding_symbols(self) -> list:
        """Get list of all symbols currently held"""
        return list(self.holdings.keys())
    
    def add_cash(self, amount: float):
        """Add cash to portfolio"""
        self.cash += amount
        
    def spend_cash(self, amount: float) -> bool:
        """Spend cash from portfolio, return True if successful"""
        if self.cash >= amount:
            self.cash -= amount
            return True
        return False
    
    def record_transaction(self, date: datetime, transaction_type: str, 
                          symbol: str, shares: float, price: float, 
                          amount: float, reason: str = ""):
        """Record a transaction in the history"""
        self.transaction_history.append({
            'date': date,
            'type': transaction_type,  # 'BUY', 'SELL', 'DIVIDEND', 'BONUS', etc.
            'symbol': symbol,
            'shares': shares,
            'price': price,
            'amount': amount,
            'reason': reason,
            'cash_after': self.cash,
            'total_holdings': self.get_total_shares()
        })
    
    def get_portfolio_summary(self) -> dict:
        """Get current portfolio summary"""
        return {
            'cash': self.cash,
            'holdings': copy.deepcopy(self.holdings),
            'total_shares': self.get_total_shares(),
            'symbols_count': len(self.holdings),
            'transaction_count': len(self.transaction_history)
        }
    
    def __str__(self):
        """String representation of portfolio"""
        return f"Portfolio(Cash: ₹{self.cash:,.2f}, Holdings: {len(self.holdings)} symbols, Total Shares: {self.get_total_shares():,.0f})"


class SimulationEngine:

    def __init__(self, start_date: str, end_date: str, initial_cash: float = 1000000.0):

        self.start_date = datetime.strptime(start_date, "%Y-%m-%d")
        self.end_date = datetime.strptime(end_date, "%Y-%m-%d")
        self.current_date = self.start_date
        self.initial_cash = initial_cash
        
        # Initialize portfolio
        self.portfolio = Portfolio(initial_cash)
        
        # Simulation state tracking
        self.simulation_log = []
        self.daily_portfolio_values = []
        self.rebalancing_events_processed = []
        self.corporate_actions_processed = []
        
        # Data holders (to be loaded from Phase 1)
        self.nifty50_companies = None
        self.rebalancing_events = None
        self.corporate_actions = None
        
        print(f"Simulation Engine Initialized")
        print(f"Period: {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}")
        print(f"Duration: {(self.end_date - self.start_date).days} days")
        print(f"Starting Cash: ₹{initial_cash:,.2f}")
        print(f"Portfolio: {self.portfolio}")
        print()
        
    def load_phase1_data(self, nifty50_companies: pd.DataFrame, 
                        rebalancing_events: pd.DataFrame, 
                        corporate_actions: pd.DataFrame):

        self.nifty50_companies = nifty50_companies
        self.rebalancing_events = rebalancing_events
        self.corporate_actions = corporate_actions
        
        print("Phase 1 Data Loaded into Simulation Engine:")
        print(f"  - Nifty 50 Companies: {len(nifty50_companies)} records")
        print(f"  - Rebalancing Events: {len(rebalancing_events)} records")
        print(f"  - Corporate Actions: {len(corporate_actions)} records")
        print()
        
    def log_daily_activity(self, activity_type: str, details: str, 
                          affected_symbols: list = None):
        """Log daily simulation activities"""
        log_entry = {
            'date': self.current_date,
            'activity_type': activity_type,
            'details': details,
            'affected_symbols': affected_symbols or [],
            'portfolio_snapshot': self.portfolio.get_portfolio_summary()
        }
        self.simulation_log.append(log_entry)
        
    def advance_date(self, days: int = 1):
        """Advance the simulation date by specified days"""
        self.current_date += timedelta(days=days)
        
    def is_trading_day(self, date: datetime) -> bool:
        """
        Check if a given date is a trading day
        Simple implementation: exclude weekends (can be enhanced with holiday calendar)
        """
        return date.weekday() < 5  # Monday=0, Sunday=6
    
    def check_rebalancing_events(self) -> list:
        """
        Check if current date matches any rebalancing events
        Returns list of rebalancing events for current date
        """
        if self.rebalancing_events is None:
            return []
            
        # Find rebalancing events for current date
        events_today = []
        for _, event in self.rebalancing_events.iterrows():
            event_date = event.get('Date of Replacement')
            if pd.notna(event_date) and event_date.date() == self.current_date.date():
                events_today.append(event)
                
        return events_today
    
    def check_corporate_actions(self) -> list:
        """
        Check if current date has any corporate actions
        Returns list of corporate actions for current date
        """
        if self.corporate_actions is None:
            return []
            
        # Find corporate actions for current date
        actions_today = []
        for _, action in self.corporate_actions.iterrows():
            if 'EX_DATE_PARSED' in action and pd.notna(action['EX_DATE_PARSED']):
                if action['EX_DATE_PARSED'].date() == self.current_date.date():
                    actions_today.append(action)
                    
        return actions_today
    
    def simulate_single_day(self):
        """
        Simulate a single day's activities
        This is where Phase 3 and 4 logic will be executed
        """
        daily_activities = []
        
        # Check if it's a trading day
        if not self.is_trading_day(self.current_date):
            self.log_daily_activity("NON_TRADING_DAY", "Market closed - weekend")
            return daily_activities
            
        # Check for rebalancing events
        rebalancing_events = self.check_rebalancing_events()
        if rebalancing_events:
            for event in rebalancing_events:
                details = f"Rebalancing: Exclude {event.get('Constituent Excluded', 'N/A')}, Include {event.get('Constituent Included', 'N/A')}"
                self.log_daily_activity("REBALANCING_EVENT", details)
                daily_activities.append(('REBALANCING', event))
                
        # Check for corporate actions
        corporate_actions = self.check_corporate_actions()
        if corporate_actions:
            for action in corporate_actions:
                details = f"Corporate Action: {action['SYMBOL']} - {action['PURPOSE']}"
                self.log_daily_activity("CORPORATE_ACTION", details, [action['SYMBOL']])
                daily_activities.append(('CORPORATE_ACTION', action))
                
        # If no special events, log regular trading day
        if not daily_activities:
            self.log_daily_activity("REGULAR_TRADING", "Regular trading day - no events")
            
        return daily_activities
    
    def run_simulation(self, verbose: bool = True):
        """
        Sub-Part 2.2: Main Simulation Loop
        
        Execute the complete simulation from start_date to end_date
        """
        print("=" * 70)
        print("STARTING SIMULATION ENGINE")
        print("=" * 70)
        print(f"Simulation Period: {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}")
        print(f"Total Days: {(self.end_date - self.start_date).days}")
        print(f"Initial Portfolio: {self.portfolio}")
        print()
        
        # Reset current date to start
        self.current_date = self.start_date
        days_processed = 0
        trading_days = 0
        
        # Main simulation loop - iterate day by day
        while self.current_date <= self.end_date:
            
            # Simulate single day
            daily_activities = self.simulate_single_day()
            
            if self.is_trading_day(self.current_date):
                trading_days += 1
                
            # Progress reporting
            days_processed += 1
            if verbose and days_processed % 100 == 0:
                print(f"Processed {days_processed} days ({trading_days} trading days) - Current: {self.current_date.strftime('%Y-%m-%d')}")
                
            # Store daily portfolio value for tracking
            self.daily_portfolio_values.append({
                'date': self.current_date,
                'cash': self.portfolio.cash,
                'holdings_count': len(self.portfolio.holdings),
                'total_shares': self.portfolio.get_total_shares()
            })
            
            # Advance to next day
            self.advance_date(1)
            
        print()
        print("=" * 70)
        print("SIMULATION COMPLETED")
        print("=" * 70)
        print(f"Days Processed: {days_processed}")
        print(f"Trading Days: {trading_days}")
        print(f"Final Portfolio: {self.portfolio}")
        print(f"Total Transactions: {len(self.portfolio.transaction_history)}")
        print(f"Activity Log Entries: {len(self.simulation_log)}")
        
        return self.get_simulation_results()
    
    def get_simulation_results(self) -> dict:
        """Get comprehensive simulation results"""
        return {
            'portfolio': self.portfolio,
            'simulation_log': self.simulation_log,
            'daily_values': self.daily_portfolio_values,
            'transaction_history': self.portfolio.transaction_history,
            'summary': {
                'start_date': self.start_date,
                'end_date': self.end_date,
                'days_simulated': len(self.daily_portfolio_values),
                'final_cash': self.portfolio.cash,
                'initial_cash': self.initial_cash,
                'holdings_count': len(self.portfolio.holdings),
                'total_transactions': len(self.portfolio.transaction_history)
            }
        }
    
    def get_activity_summary(self) -> pd.DataFrame:
        """Get summary of all simulation activities"""
        if not self.simulation_log:
            return pd.DataFrame()
            
        activity_data = []
        for log in self.simulation_log:
            activity_data.append({
                'date': log['date'],
                'activity_type': log['activity_type'],
                'details': log['details'],
                'affected_symbols_count': len(log['affected_symbols']),
                'cash': log['portfolio_snapshot']['cash'],
                'holdings_count': log['portfolio_snapshot']['symbols_count']
            })
            
        return pd.DataFrame(activity_data)


def main():
    """
    Main function to demonstrate Phase 2 implementation
    """
    print("Phase 2: The Simulation Engine and Portfolio Core")
    print("=" * 70)
    
    # Initialize simulation for a test period
    engine = SimulationEngine(
        start_date="2020-01-01",
        end_date="2020-01-31",  # Test with one month first
        initial_cash=1000000.0
    )
    
    # For demonstration, we'll run without Phase 1 data first
    print("Running test simulation without Phase 1 data...")
    results = engine.run_simulation(verbose=True)
    
    print("\nSimulation Results Summary:")
    print(f"Final Cash: ₹{results['summary']['final_cash']:,.2f}")
    print(f"Holdings: {results['summary']['holdings_count']} symbols")
    print(f"Total Transactions: {results['summary']['total_transactions']}")
    
    # Show activity summary
    activity_df = engine.get_activity_summary()
    if not activity_df.empty:
        print(f"\nActivity Summary:")
        print(activity_df.head().to_string(index=False))
    
    return engine, results

if __name__ == "__main__":
    engine, results = main()