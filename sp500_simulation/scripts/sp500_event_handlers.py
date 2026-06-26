"""
Phase 3: S&P 500 Event Handlers
Index Fund Rebalancing for S&P 500

Sub-Part 3.1: The S&P 500 Rebalancing Handler
Sub-Part 3.2: The S&P 500 Corporate Actions Handler
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import yfinance as yf
import time

class SP500RebalancingHandler:
    """
    Sub-Part 3.1: The S&P 500 Rebalancing Handler
    
    Handles complete portfolio realignment on rebalancing dates for S&P 500
    """
    
    def __init__(self, portfolio, simulation_engine):
        """
        Initialize S&P 500 rebalancing handler
        
        Args:
            portfolio: Portfolio instance
            simulation_engine: SimulationEngine instance
        """
        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
        
    def get_stock_price(self, symbol: str, date: datetime, retry_days: int = 5) -> Optional[float]:
        """
        Get stock closing price for a given date using yfinance
        
        Args:
            symbol: Stock symbol (used as-is for US market)
            date: Date to get price for
            retry_days: Number of previous days to try if price not available
            
        Returns:
            Closing price or None if not found
        """
        try:
            # Use symbol as-is for US market (no .NS suffix needed)
            yf_symbol = symbol
            
            # Try to get price for the exact date first, then previous trading days
            for i in range(retry_days + 1):
                try_date = date - timedelta(days=i)
                start_date = try_date.strftime('%Y-%m-%d')
                end_date = (try_date + timedelta(days=1)).strftime('%Y-%m-%d')
                
                ticker = yf.Ticker(yf_symbol)
                hist = ticker.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    price = hist['Close'].iloc[-1]
                    if pd.notna(price) and price > 0:
                        if i > 0:
                            print(f"    Using price from {try_date.strftime('%Y-%m-%d')} for {symbol}: ${price:.2f}")
                        return float(price)
                        
                # Small delay to avoid rate limiting
                time.sleep(0.1)
                
        except Exception as e: 
            print(f"    Error getting price for {symbol}: {e}")
            
        # Return None for data integrity - no fallbacks
        print(f"    ❌ NO REAL DATA available for {symbol} - returning None")
        print(f"    ⚠ RECOMMENDATION: Use CleanSimulationEngine to exclude symbols with missing data")
        return None
    
    def calculate_portfolio_value(self, date: datetime) -> Tuple[float, Dict[str, float]]:
        """
        Calculate total portfolio value and individual stock values
        
        Args:
            date: Date to calculate values for
            
        Returns:
            Tuple of (total_value, stock_values_dict)
        """
        stock_values = {}
        total_stock_value = 0.0
        
        print(f"    Calculating portfolio value for {date.strftime('%Y-%m-%d')}")
        
        for symbol, shares in self.portfolio.holdings.items():
            if shares > 0:
                price = self.get_stock_price(symbol, date)
                if price is not None:
                    value = shares * price
                    stock_values[symbol] = value
                    total_stock_value += value
                    print(f"      {symbol}: {shares:.2f} shares × ${price:.2f} = ${value:,.2f}")
                else:
                    print(f"      {symbol}: EXCLUDED - no price data available")
        
        total_value = total_stock_value + self.portfolio.cash
        print(f"    Total Stock Value: ${total_stock_value:,.2f}")
        print(f"    Cash: ${self.portfolio.cash:,.2f}")
        print(f"    Total Portfolio Value: ${total_value:,.2f}")
        
        return total_value, stock_values
    
    def get_sp500_weights(self) -> Dict[str, float]:
        """
        Get target weights for S&P 500 stocks using official market-cap weights
        Loads weights from data files instead of using equal weights
        
        Returns:
            Dictionary of {symbol: weight}
        """
        try:
            # Load official S&P 500 market-cap weights
            weights_path = '/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_weights.csv'
            weights_df = pd.read_csv(weights_path)
            
            # Create symbol to weight mapping using official index weights
            weights_dict = {}
            for _, row in weights_df.iterrows():
                weights_dict[row['Symbol']] = row['Weight'] / 100.0  # Convert percentage to decimal
            
            print(f"    📊 Using OFFICIAL S&P 500 market-cap weights: {len(weights_dict)} companies")
            
            # Get top 3 for verification
            top_companies = sorted(weights_dict.items(), key=lambda x: x[1], reverse=True)[:3]
            top_display = ", ".join([f"{symbol}({weight*100:.2f}%)" for symbol, weight in top_companies])
            print(f"    🎯 Top 3: {top_display}")
            
            return weights_dict
            
        except Exception as e:
            print(f"    ❌ CRITICAL ERROR loading market-cap weights: {e}")
            print(f"    💥 NO FALLBACK - Simulation will fail to ensure data integrity!")
            raise Exception(f"Failed to load market-cap weights: {e}") from e
    
    def process_rebalancing_event(self, event: pd.Series, date: datetime):
        """
        Process a single S&P 500 rebalancing event
        
        Args:
            event: Rebalancing event data
            date: Current simulation date
        """
        print(f"  PROCESSING S&P 500 REBALANCING EVENT on {date.strftime('%Y-%m-%d')}")
        print(f"  Event Type: {event.get('Event_Type', 'N/A')}")
        print(f"  Remove: {event.get('Removed_Ticker', 'N/A')} ({event.get('Removed_Company', 'N/A')})")
        print(f"  Add: {event.get('Added_Ticker', 'N/A')} ({event.get('Added_Company', 'N/A')})")
        print(f"  Action: {event.get('Action_Required', 'N/A')}")
        
        # Step 1: Calculate current portfolio value
        total_value, current_stock_values = self.calculate_portfolio_value(date)
        
        # Step 2: Process based on Action_Required
        action_required = event.get('Action_Required', '')
        
        if action_required == 'SWAP':
            # Standard swap: sell removed stock, buy added stock
            removed_ticker = event.get('Removed_Ticker')
            added_ticker = event.get('Added_Ticker')
            
            if removed_ticker and removed_ticker in self.portfolio.holdings:
                print(f"    SELLING removed stock: {removed_ticker}")
                
                shares_to_sell = self.portfolio.holdings[removed_ticker]
                sell_price = self.get_stock_price(removed_ticker, date)
                
                if sell_price is not None and shares_to_sell > 0:
                    proceeds = shares_to_sell * sell_price
                    self.portfolio.remove_holding(removed_ticker, shares_to_sell)
                    self.portfolio.add_cash(proceeds)
                    
                    self.portfolio.record_transaction(
                        date=date,
                        transaction_type='SELL',
                        symbol=removed_ticker,
                        shares=shares_to_sell,
                        price=sell_price,
                        amount=proceeds,
                        reason=f"S&P 500 removal: {event.get('Event_Type', 'SWAP')}"
                    )
                    
                    print(f"      Sold {shares_to_sell:.2f} shares at ${sell_price:.2f} = ${proceeds:,.2f}")
            
            # Buy the added stock using market-cap weight
            if added_ticker:
                target_weights = self.get_sp500_weights()
                target_weight = target_weights.get(added_ticker, 0)
                
                if target_weight > 0:
                    # Recalculate total value after sale
                    total_value, _ = self.calculate_portfolio_value(date)
                    target_value = total_value * target_weight
                    
                    buy_price = self.get_stock_price(added_ticker, date)
                    if buy_price is not None:
                        shares_to_buy = target_value / buy_price
                        cost = shares_to_buy * buy_price
                        
                        if cost <= self.portfolio.cash:
                            self.portfolio.add_holding(added_ticker, shares_to_buy)
                            self.portfolio.subtract_cash(cost)
                            
                            self.portfolio.record_transaction(
                                date=date,
                                transaction_type='BUY',
                                symbol=added_ticker,
                                shares=shares_to_buy,
                                price=buy_price,
                                amount=cost,
                                reason=f"S&P 500 addition: {event.get('Event_Type', 'SWAP')}"
                            )
                            
                            print(f"      Bought {shares_to_buy:.2f} shares of {added_ticker} at ${buy_price:.2f} = ${cost:,.2f}")
        
        elif action_required == 'SELL_TO_CASH':
            # Acquisition/delisting: sell to cash
            removed_ticker = event.get('Removed_Ticker')
            
            if removed_ticker and removed_ticker in self.portfolio.holdings:
                print(f"    LIQUIDATING stock due to acquisition: {removed_ticker}")
                
                shares_to_sell = self.portfolio.holdings[removed_ticker]
                sell_price = self.get_stock_price(removed_ticker, date)
                
                if sell_price is not None and shares_to_sell > 0:
                    proceeds = shares_to_sell * sell_price
                    self.portfolio.remove_holding(removed_ticker, shares_to_sell)
                    self.portfolio.add_cash(proceeds)
                    
                    self.portfolio.record_transaction(
                        date=date,
                        transaction_type='SELL',
                        symbol=removed_ticker,
                        shares=shares_to_sell,
                        price=sell_price,
                        amount=proceeds,
                        reason=f"Acquisition/Delisting: {event.get('Notes', 'Corporate action')}"
                    )
                    
                    print(f"      Liquidated {shares_to_sell:.2f} shares at ${sell_price:.2f} = ${proceeds:,.2f}")
        
        elif action_required == 'RECEIVE_SHARES':
            # Spinoff: receive shares of new company
            added_ticker = event.get('Added_Ticker')
            
            if added_ticker:
                print(f"    SPINOFF: Receiving shares of {added_ticker}")
                
                # For simplicity, allocate cash equivalent based on market-cap weight
                target_weights = self.get_sp500_weights()
                target_weight = target_weights.get(added_ticker, 0.001)  # Small default weight
                
                total_value, _ = self.calculate_portfolio_value(date)
                target_value = total_value * target_weight
                
                buy_price = self.get_stock_price(added_ticker, date)
                if buy_price is not None:
                    shares_to_receive = target_value / buy_price
                    
                    self.portfolio.add_holding(added_ticker, shares_to_receive)
                    
                    self.portfolio.record_transaction(
                        date=date,
                        transaction_type='SPINOFF',
                        symbol=added_ticker,
                        shares=shares_to_receive,
                        price=buy_price,
                        amount=0.0,  # No cash cost for spinoff
                        reason=f"Spinoff: {event.get('Notes', 'Corporate spinoff')}"
                    )
                    
                    print(f"      Received {shares_to_receive:.2f} shares of {added_ticker} via spinoff")
        
        else:
            print(f"    UNKNOWN ACTION: {action_required} - manual review required")


class SP500CorporateActionsHandler:
    """
    Sub-Part 3.2: The S&P 500 Corporate Actions Handler
    
    Handles dividend payments, stock splits, special actions for S&P 500
    Note: S&P 500 events are primarily additions/removals rather than traditional corporate actions
    """
    
    def __init__(self, portfolio, simulation_engine):
        """
        Initialize S&P 500 corporate actions handler
        
        Args:
            portfolio: Portfolio instance
            simulation_engine: SimulationEngine instance
        """
        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
    
    def process_market_cap_change(self, event: pd.Series, date: datetime):
        """
        Process market capitalization driven changes
        
        Args:
            event: Corporate action data
            date: Current simulation date
        """
        # This is handled by the rebalancing handler as SWAP actions
        print(f"    MARKET_CAP_CHANGE: Delegating to rebalancing handler")
    
    def process_acquisition(self, event: pd.Series, date: datetime):
        """
        Process acquisition events
        
        Args:
            event: Corporate action data
            date: Current simulation date
        """
        # This is handled by the rebalancing handler as SELL_TO_CASH actions
        print(f"    ACQUISITION: Delegating to rebalancing handler")
    
    def process_spinoff(self, event: pd.Series, date: datetime):
        """
        Process spinoff events
        
        Args:
            event: Corporate action data
            date: Current simulation date
        """
        # This is handled by the rebalancing handler as RECEIVE_SHARES actions
        print(f"    SPINOFF: Delegating to rebalancing handler")
    
    def process_bankruptcy(self, event: pd.Series, date: datetime):
        """
        Process bankruptcy events (liquidation to zero)
        
        Args:
            event: Corporate action data
            date: Current simulation date
        """
        removed_ticker = event.get('Removed_Ticker')
        
        if removed_ticker and removed_ticker in self.portfolio.holdings:
            print(f"    BANKRUPTCY: Writing off {removed_ticker} to zero")
            
            shares_lost = self.portfolio.holdings[removed_ticker]
            
            # Remove holdings without receiving cash
            self.portfolio.remove_holding(removed_ticker, shares_lost)
            
            self.portfolio.record_transaction(
                date=date,
                transaction_type='BANKRUPTCY',
                symbol=removed_ticker,
                shares=shares_lost,
                price=0.0,
                amount=0.0,
                reason=f"Bankruptcy: {event.get('Notes', 'Company bankruptcy')}"
            )
            
            print(f"      Lost {shares_lost:.2f} shares of {removed_ticker} due to bankruptcy")
    
    def process_other_action(self, event: pd.Series, date: datetime):
        """
        Process other/manual review actions
        
        Args:
            event: Corporate action data
            date: Current simulation date
        """
        print(f"    OTHER ACTION: {event.get('Notes', 'Manual review required')}")
        # These typically require manual intervention or special handling
        
    def process_corporate_action(self, event: pd.Series, date: datetime):
        """
        Process a single S&P 500 corporate action
        
        Args:
            event: Corporate action data
            date: Current simulation date
        """
        event_type = event.get('Event_Type', '').strip()
        
        print(f"  PROCESSING S&P 500 CORPORATE ACTION: {event_type}")
        
        # Route to appropriate handler based on event type
        if event_type == 'MARKET_CAP_CHANGE':
            self.process_market_cap_change(event, date)
            
        elif event_type == 'ACQUISITION':
            self.process_acquisition(event, date)
            
        elif event_type == 'SPINOFF':
            self.process_spinoff(event, date)
            
        elif event_type == 'BANKRUPTCY':
            self.process_bankruptcy(event, date)
            
        elif event_type == 'OTHER':
            self.process_other_action(event, date)
            
        else:
            print(f"    UNKNOWN EVENT TYPE: {event_type}")


def main():
    """
    Demonstration of S&P 500 Phase 3 handlers
    """
    print("Phase 3: S&P 500 Event Handlers")
    print("=" * 70)
    print("This module provides the core logic for:")
    print("- Sub-Part 3.1: S&P 500 Rebalancing Handler")
    print("- Sub-Part 3.2: S&P 500 Corporate Actions Handler")
    print()
    print("These handlers are integrated into the main simulation engine")
    print("and called when relevant events are detected during day-by-day simulation.")
    print()
    print("Key differences from Nifty 50:")
    print("- Uses USD currency instead of INR")
    print("- No .NS suffix for stock symbols")
    print("- Focus on additions/removals rather than traditional corporate actions")
    print("- Market-cap driven rebalancing events")

if __name__ == "__main__":
    main()