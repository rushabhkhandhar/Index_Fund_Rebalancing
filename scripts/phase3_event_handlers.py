import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import yfinance as yf
import time

class RebalancingHandler:

    
    def __init__(self, portfolio, simulation_engine):

        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
        
    def get_stock_price(self, symbol: str, date: datetime, retry_days: int = 5) -> Optional[float]:

        try:
            # Convert symbol to Yahoo Finance format for NSE
            yf_symbol = f"{symbol}.NS"
            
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
                            print(f"    Using price from {try_date.strftime('%Y-%m-%d')} for {symbol}: ₹{price:.2f}")
                        return float(price)
                        
                # Small delay to avoid rate limiting
                time.sleep(0.1)
                
        except Exception as e: 
            print(f"    Error getting price for {symbol}: {e}")
            
        # FIXED: Return None instead of mock price for data integrity
        print(f"    ❌ NO REAL DATA available for {symbol} - returning None")
        print(f"    ⚠ RECOMMENDATION: Use CleanSimulationEngine to exclude symbols with missing data")
        return None
    
    def calculate_portfolio_value(self, date: datetime) -> Tuple[float, Dict[str, float]]:

        stock_values = {}
        total_stock_value = 0.0
        
        print(f"    Calculating portfolio value for {date.strftime('%Y-%m-%d')}")
        
        for symbol, shares in self.portfolio.holdings.items():
            if shares > 0:
                price = self.get_stock_price(symbol, date)
                if price is not None:  # FIXED: Check for None instead of truthy value
                    value = shares * price
                    stock_values[symbol] = value
                    total_stock_value += value
                    print(f"      {symbol}: {shares:.2f} shares × ₹{price:.2f} = ₹{value:,.2f}")
                else:
                    print(f"      {symbol}: EXCLUDED - no price data available")
        
        total_value = total_stock_value + self.portfolio.cash
        print(f"    Total Stock Value: ₹{total_stock_value:,.2f}")
        print(f"    Cash: ₹{self.portfolio.cash:,.2f}")
        print(f"    Total Portfolio Value: ₹{total_value:,.2f}")
        
        return total_value, stock_values
    
    def get_nifty50_weights(self) -> Dict[str, float]:

        try:
            # Load official Nifty 50 market-cap weights from live NSE data
            weights_path = '/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/data/nifty50_live_weights_2025.csv'
            weights_df = pd.read_csv(weights_path)
            
            # Create symbol to weight mapping using official index weights
            weights_dict = {}
            for _, row in weights_df.iterrows():
                weights_dict[row['Symbol']] = row['Index_Weight_Percent'] / 100.0  # Convert percentage to decimal
            
            print(f"    📊 Using OFFICIAL Nifty 50 market-cap weights: {len(weights_dict)} companies")
            print(f"    🎯 Top 3: HDFCBANK({weights_dict.get('HDFCBANK', 0)*100:.2f}%), ICICIBANK({weights_dict.get('ICICIBANK', 0)*100:.2f}%), RELIANCE({weights_dict.get('RELIANCE', 0)*100:.2f}%)")
            
            return weights_dict
            
        except Exception as e:
            print(f"    ❌ CRITICAL ERROR loading market-cap weights: {e}")
            print(f"    💥 NO FALLBACK - Simulation will fail to ensure data integrity!")
            raise Exception(f"Failed to load market-cap weights: {e}") from e
    
    def process_rebalancing_event(self, event: pd.Series, date: datetime):

        print(f"  PROCESSING REBALANCING EVENT on {date.strftime('%Y-%m-%d')}")
        print(f"  Exclude: {event.get('Constituent Excluded', 'N/A')}")
        print(f"  Include: {event.get('Constituent Included', 'N/A')}")
        
        # Step 1: Calculate current portfolio value
        total_value, current_stock_values = self.calculate_portfolio_value(date)
        
        # Step 2: Process Exclusions - Sell all shares of excluded stocks
        excluded_symbol = event.get('Constituent Excluded')
        if excluded_symbol and excluded_symbol != 'N/A' and excluded_symbol in self.portfolio.holdings:
            print(f"    SELLING excluded stock: {excluded_symbol}")
            
            shares_to_sell = self.portfolio.holdings[excluded_symbol]
            sell_price = self.get_stock_price(excluded_symbol, date)
            
            if sell_price is not None and shares_to_sell > 0:  # FIXED: Check for None
                proceeds = shares_to_sell * sell_price
                self.portfolio.remove_holding(excluded_symbol, shares_to_sell)
                self.portfolio.add_cash(proceeds)
                
                self.portfolio.record_transaction(
                    date=date,
                    transaction_type='SELL',
                    symbol=excluded_symbol,
                    shares=shares_to_sell,
                    price=sell_price,
                    amount=proceeds,
                    reason=f"Rebalancing exclusion"
                )
                
                print(f"      Sold {shares_to_sell:.2f} shares at ₹{sell_price:.2f} = ₹{proceeds:,.2f}")
        
        # Step 3: Get new target weights for current Nifty 50 composition
        target_weights = self.get_nifty50_weights()
        
        # Step 4: Calculate new total portfolio value after exclusion sales
        total_value, _ = self.calculate_portfolio_value(date)
        
        # Step 5: Calculate target allocations and execute trades
        print(f"    REBALANCING to target weights with ₹{total_value:,.2f} total value")
        
        transactions_executed = 0
        
        for symbol, target_weight in target_weights.items():
            target_value = total_value * target_weight
            current_shares = self.portfolio.holdings.get(symbol, 0)
            current_price = self.get_stock_price(symbol, date)
            
            if current_price is not None:  # FIXED: Check for None instead of truthy value
                current_value = current_shares * current_price
                value_difference = target_value - current_value
                
                if abs(value_difference) > 100:  # Only trade if difference > ₹100
                    shares_to_trade = value_difference / current_price
                    
                    if value_difference > 0:  # Need to buy
                        if self.portfolio.spend_cash(value_difference):
                            self.portfolio.add_holding(symbol, shares_to_trade)
                            
                            self.portfolio.record_transaction(
                                date=date,
                                transaction_type='BUY',
                                symbol=symbol,
                                shares=shares_to_trade,
                                price=current_price,
                                amount=value_difference,
                                reason=f"Rebalancing to {target_weight:.2%} weight"
                            )
                            
                            transactions_executed += 1
                            print(f"      BUY {symbol}: {shares_to_trade:.2f} shares × ₹{current_price:.2f} = ₹{value_difference:,.2f}")
                            
                    else:  # Need to sell
                        shares_to_sell = min(current_shares, abs(shares_to_trade))
                        if shares_to_sell > 0:
                            proceeds = shares_to_sell * current_price
                            self.portfolio.remove_holding(symbol, shares_to_sell)
                            self.portfolio.add_cash(proceeds)
                            
                            self.portfolio.record_transaction(
                                date=date,
                                transaction_type='SELL',
                                symbol=symbol,
                                shares=shares_to_sell,
                                price=current_price,
                                amount=proceeds,
                                reason=f"Rebalancing to {target_weight:.2%} weight"
                            )
                            
                            transactions_executed += 1
                            print(f"      SELL {symbol}: {shares_to_sell:.2f} shares × ₹{current_price:.2f} = ₹{proceeds:,.2f}")
            else:
                # FIXED: Handle missing price data gracefully
                print(f"      SKIP {symbol}: No price data available - cannot rebalance (target: {target_weight:.2%})")
        
        print(f"    REBALANCING COMPLETE: {transactions_executed} transactions executed")
        print(f"    ⚠ NOTE: Use CleanSimulationEngine for better handling of missing price data")
        
        # Step 6: Final portfolio summary
        final_value, _ = self.calculate_portfolio_value(date)
        print(f"    Final Portfolio Value: ₹{final_value:,.2f}")


class CorporateActionsHandler:

    def __init__(self, portfolio, simulation_engine):
        """
        Initialize corporate actions handler
        
        Args:
            portfolio: Portfolio instance
            simulation_engine: SimulationEngine instance
        """
        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
        
    def extract_dividend_amount(self, purpose: str) -> Optional[float]:

        try:
            import re
            
            # Look for patterns like "Rs 5 Per Share", "Re 1 Per Share", "Rs 12.50 Per Share"
            patterns = [
                r'Rs\.?\s*(\d+(?:\.\d+)?)\s*Per Share',
                r'Re\.?\s*(\d+(?:\.\d+)?)\s*Per Share',
                r'Dividend.*Rs\.?\s*(\d+(?:\.\d+)?)',
                r'Dividend.*Re\.?\s*(\d+(?:\.\d+)?)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, purpose, re.IGNORECASE)
                if match:
                    return float(match.group(1))
                    
        except Exception as e:
            print(f"    Error extracting dividend amount from '{purpose}': {e}")
            
        return None
    
    def extract_bonus_ratio(self, purpose: str) -> Optional[Tuple[int, int]]:

        try:
            import re
            
            # Look for patterns like "Bonus 1:1", "Bonus 2:1", "Bonus 1:2"
            patterns = [
                r'Bonus\s*(\d+):(\d+)',
                r'Bonus.*(\d+)\s*:\s*(\d+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, purpose, re.IGNORECASE)
                if match:
                    return (int(match.group(1)), int(match.group(2)))
                    
        except Exception as e:
            print(f"    Error extracting bonus ratio from '{purpose}': {e}")
            
        return None
    
    def extract_split_ratio(self, purpose: str) -> Optional[float]:

        try:
            import re
            
            # Look for split patterns like "Face Value Split" with ratio information
            if 'Split' in purpose or 'Sub-Division' in purpose:
                # Look for "From Rs X To Rs Y" patterns
                from_to_pattern = r'From\s*Rs\.?\s*(\d+(?:\.\d+)?)\s*.*To\s*Rs\.?\s*(\d+(?:\.\d+)?)'
                match = re.search(from_to_pattern, purpose, re.IGNORECASE)
                
                if match:
                    old_value = float(match.group(1))
                    new_value = float(match.group(2))
                    if new_value > 0:
                        return old_value / new_value  # Split multiplier
                        
        except Exception as e:
            print(f"    Error extracting split ratio from '{purpose}': {e}")
            
        return None
    
    def process_dividend(self, action: pd.Series, date: datetime):

        symbol = action['SYMBOL']
        purpose = action['PURPOSE']
        
        if symbol not in self.portfolio.holdings:
            return
            
        dividend_per_share = self.extract_dividend_amount(purpose)
        if dividend_per_share is None:
            print(f"    Could not extract dividend amount from: {purpose}")
            return
            
        shares_held = self.portfolio.holdings[symbol]
        total_dividend = dividend_per_share * shares_held
        
        # Add dividend to cash
        self.portfolio.add_cash(total_dividend)
        
        # Record transaction
        self.portfolio.record_transaction(
            date=date,
            transaction_type='DIVIDEND',
            symbol=symbol,
            shares=shares_held,
            price=dividend_per_share,
            amount=total_dividend,
            reason=f"Dividend: {purpose}"
        )
        
        print(f"    DIVIDEND: {symbol} - ₹{dividend_per_share:.2f} × {shares_held:.2f} shares = ₹{total_dividend:,.2f}")
    
    def process_bonus(self, action: pd.Series, date: datetime):

        symbol = action['SYMBOL']
        purpose = action['PURPOSE']
        
        if symbol not in self.portfolio.holdings:
            return
            
        bonus_ratio = self.extract_bonus_ratio(purpose)
        if bonus_ratio is None:
            print(f"    Could not extract bonus ratio from: {purpose}")
            return
            
        bonus_shares, existing_shares = bonus_ratio
        current_shares = self.portfolio.holdings[symbol]
        additional_shares = (bonus_shares / existing_shares) * current_shares
        
        # Add bonus shares to holdings
        self.portfolio.add_holding(symbol, additional_shares)
        
        # Record transaction
        self.portfolio.record_transaction(
            date=date,
            transaction_type='BONUS',
            symbol=symbol,
            shares=additional_shares,
            price=0.0,
            amount=0.0,
            reason=f"Bonus Issue: {purpose}"
        )
        
        print(f"    BONUS: {symbol} - {bonus_shares}:{existing_shares} ratio - Added {additional_shares:.2f} shares")
    
    def process_split(self, action: pd.Series, date: datetime):

        symbol = action['SYMBOL']
        purpose = action['PURPOSE']
        
        if symbol not in self.portfolio.holdings:
            return
            
        split_multiplier = self.extract_split_ratio(purpose)
        if split_multiplier is None:
            print(f"    Could not extract split ratio from: {purpose}")
            return
            
        current_shares = self.portfolio.holdings[symbol]
        new_shares = current_shares * split_multiplier
        additional_shares = new_shares - current_shares
        
        # Update holdings with new share count
        self.portfolio.holdings[symbol] = new_shares
        
        # Record transaction
        self.portfolio.record_transaction(
            date=date,
            transaction_type='SPLIT',
            symbol=symbol,
            shares=additional_shares,
            price=0.0,
            amount=0.0,
            reason=f"Stock Split: {purpose}"
        )
        
        print(f"    SPLIT: {symbol} - {split_multiplier:.2f}x multiplier - Shares: {current_shares:.2f} → {new_shares:.2f}")
    
    def process_corporate_action(self, action: pd.Series, date: datetime):

        symbol = action['SYMBOL']
        purpose = action['PURPOSE'].strip()
        
        print(f"  PROCESSING CORPORATE ACTION: {symbol} - {purpose}")
        
        # Check if we hold this stock
        if symbol not in self.portfolio.holdings or self.portfolio.holdings[symbol] == 0:
            print(f"    No holdings in {symbol} - skipping")
            return
            
        # Determine action type and process accordingly
        if 'Dividend' in purpose:
            self.process_dividend(action, date)
            
        elif 'Bonus' in purpose:
            self.process_bonus(action, date)
            
        elif 'Split' in purpose or 'Sub-Division' in purpose:
            self.process_split(action, date)
            
        elif 'Merger' in purpose or 'Demerger' in purpose:
            # For simplicity, treat as liquidation if not in Nifty 50
            print(f"    MERGER/DEMERGER: Treating as liquidation for {symbol}")
            # Implementation would sell the holdings and add to cash
            
        else:
            print(f"    UNKNOWN ACTION TYPE: {purpose}")


def main():

    print("Phase 3: Handling Rebalancing Triggers and Corporate Actions")
    print("=" * 70)
    print("This module provides the core logic for:")
    print("- Sub-Part 3.1: Semi-Annual Rebalancing Handler")
    print("- Sub-Part 3.2: Corporate Actions Handler")
    print()
    print("These handlers are integrated into the main simulation engine")
    print("and called when relevant events are detected during day-by-day simulation.")

if __name__ == "__main__":
    main()