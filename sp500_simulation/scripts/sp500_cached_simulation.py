"""
S&P 500 SIMULATION WITH PRICE CACHING
====================================

Optimized version that caches price data to avoid repeated API calls.
This should run much faster for the full 4-year simulation.
"""

import sys
import os
sys.path.append('.')

from sp500_phase4_final_simulation import SP500FinalSimulationEngine, SP500CorporateActionsHandler, create_output_directory, save_results_to_csv, create_final_visualizations, generate_final_report
from sp500_phase1_data_ingestion import SP500DataIngestionEngine
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
import pickle
import time

class CachedPriceEngine:
    """
    Engine for caching and retrieving stock prices to speed up simulation
    """
    
    def __init__(self, cache_file="sp500_price_cache.pkl"):
        self.cache_file = cache_file
        self.price_cache = {}
        self.load_cache()
    
    def load_cache(self):
        """Load existing price cache"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'rb') as f:
                    self.price_cache = pickle.load(f)
                print(f"✅ Loaded price cache: {len(self.price_cache)} symbols")
            except Exception as e:
                print(f"⚠ Could not load cache: {e}")
                self.price_cache = {}
        else:
            print("📊 Creating new price cache")
            self.price_cache = {}
    
    def save_cache(self):
        """Save price cache to disk"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.price_cache, f)
            print(f"✅ Saved price cache: {len(self.price_cache)} symbols")
        except Exception as e:
            print(f"⚠ Could not save cache: {e}")
    
    def download_batch_prices(self, symbols, start_date, end_date):
        """Download price data for multiple symbols at once"""
        print(f"📈 Downloading price data for {len(symbols)} symbols...")
        print(f"   Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
        
        # Filter symbols that need downloading
        symbols_to_download = []
        for symbol in symbols:
            if symbol not in self.price_cache:
                symbols_to_download.append(symbol)
        
        if not symbols_to_download:
            print("   ✅ All symbols already cached")
            return
        
        print(f"   Downloading {len(symbols_to_download)} new symbols...")
        
        # Download in batches of 50 to avoid API limits
        batch_size = 50
        for i in range(0, len(symbols_to_download), batch_size):
            batch = symbols_to_download[i:i+batch_size]
            batch_str = " ".join(batch)
            
            try:
                # Download batch data
                data = yf.download(
                    batch_str,
                    start=start_date - timedelta(days=10),  # Buffer for weekends
                    end=end_date + timedelta(days=10),
                    progress=False,
                    threads=True
                )
                
                # Store in cache
                if len(batch) == 1:
                    # Single symbol
                    symbol = batch[0]
                    if not data.empty:
                        self.price_cache[symbol] = data['Close'].dropna()
                        print(f"      ✅ {symbol}: {len(self.price_cache[symbol])} days")
                else:
                    # Multiple symbols
                    for symbol in batch:
                        try:
                            if ('Close', symbol) in data.columns:
                                symbol_data = data['Close'][symbol].dropna()
                                if not symbol_data.empty:
                                    self.price_cache[symbol] = symbol_data
                                    print(f"      ✅ {symbol}: {len(symbol_data)} days")
                        except Exception as e:
                            print(f"      ❌ {symbol}: {e}")
                
                # Small delay to be respectful to API
                time.sleep(0.5)
                
            except Exception as e:
                print(f"   ❌ Batch download error: {e}")
        
        # Save cache after downloading
        self.save_cache()
    
    def get_price(self, symbol, date):
        """Get price for symbol on specific date from cache"""
        if symbol not in self.price_cache:
            return None
        
        prices = self.price_cache[symbol]
        
        # Try exact date first
        try:
            if date in prices.index:
                return float(prices.loc[date])
        except:
            pass
        
        # Try nearby dates (within 5 days)
        for offset in range(1, 6):
            for direction in [-1, 1]:
                try_date = date + timedelta(days=direction * offset)
                try:
                    if try_date in prices.index:
                        return float(prices.loc[try_date])
                except:
                    continue
        
        return None


class SP500CachedSimulationEngine(SP500FinalSimulationEngine):
    """
    S&P 500 simulation engine with price caching for speed
    """
    
    def __init__(self, start_date: str, end_date: str, initial_cash: float = 1000000.0):
        super().__init__(start_date, end_date, initial_cash)
        self.price_engine = CachedPriceEngine()
    
    def pre_download_all_prices(self):
        """Pre-download all price data before simulation starts"""
        print("\n🚀 PRE-DOWNLOADING ALL PRICE DATA")
        print("=" * 60)
        
        # Get all symbols we'll need
        all_symbols = set()
        
        # Add symbols from weights (primary source)
        if hasattr(self, 'sp500_weights') and self.sp500_weights:
            for symbol in self.sp500_weights.keys():
                all_symbols.add(symbol)
        
        # Add current portfolio symbols if available
        if hasattr(self, 'sp500_companies') and self.sp500_companies:
            for company in self.sp500_companies:
                all_symbols.add(company['Symbol'])
        
        # Add symbols from rebalancing events
        if hasattr(self, 'rebalancing_events') and self.rebalancing_events is not None:
            for _, event in self.rebalancing_events.iterrows():
                if pd.notna(event.get('Constituent Excluded')):
                    all_symbols.add(event['Constituent Excluded'])
                if pd.notna(event.get('Constituent Included')):
                    all_symbols.add(event['Constituent Included'])
        
        all_symbols = list(all_symbols)
        print(f"📊 Total symbols to cache: {len(all_symbols)}")
        
        # Download all data
        self.price_engine.download_batch_prices(
            all_symbols, 
            self.start_date, 
            self.end_date
        )
        
        print("✅ Price data pre-loading completed!")
    
    def initialize_individual_swap_handlers(self):
        """Initialize handlers with cached price engine"""
        print("S&P 500 Individual Swap Handlers Initialized:")
        
        # Individual swap rebalancing handler with cached price engine
        self.individual_swap_handler = SP500CachedIndividualSwapHandler(self.portfolio, self, self.price_engine)
        
        # CRITICAL: Load the weights data into the handler
        if hasattr(self, 'sp500_weights') and self.sp500_weights:
            self.individual_swap_handler.load_sp500_weights(self.sp500_weights)
            print(f"  ✅ S&P 500 Individual Swap Handler (503 weights + price cache)")
        else:
            print("  ❌ No weights data available for handler")
        
        # Corporate actions handler
        if hasattr(self, 'rebalancing_events') and self.rebalancing_events is not None:
            self.corporate_actions_handler = SP500CorporateActionsHandler(self.portfolio, self)
            print("  ✅ S&P 500 Corporate Actions Handler")
        else:
            print("  ⚠ No rebalancing events data")
            
        print("  ⚠ Note: Only individual stock swaps, not complete rebalancing")


class SP500CachedIndividualSwapHandler:
    """
    Cached version of individual swap handler for speed
    """
    
    def __init__(self, portfolio, simulation_engine, price_engine):
        self.portfolio = portfolio
        self.simulation_engine = simulation_engine
        self.price_engine = price_engine
        self.sp500_weights = {}
    
    def load_sp500_weights(self, weights_dict):
        """Load S&P 500 weights"""
        self.sp500_weights = weights_dict.copy()
    
    def get_stock_price(self, symbol: str, date: datetime) -> float:
        """Get stock price using cached engine"""
        return self.price_engine.get_price(symbol, date)
    
    def get_available_symbols(self, symbols, date):
        """Check which symbols have price data available"""
        available = []
        excluded = []
        
        for symbol in symbols:
            price = self.get_stock_price(symbol, date)
            if price is not None and price > 0:
                available.append(symbol)
            else:
                excluded.append(symbol)
        
        return available, excluded
    
    def calculate_market_cap_allocations(self, symbols: list, total_value: float) -> dict:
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
    
    def execute_clean_rebalancing_with_weights(self, symbols: list, allocations: dict, date: datetime):
        """Execute clean rebalancing using provided allocations"""
        print(f"\n🎯 EXECUTING MARKET-CAP WEIGHTED REBALANCING")
        print(f"   Date: {date.strftime('%Y-%m-%d')}")
        print(f"   Symbols: {len(symbols)}")
        print(f"   Target allocations: {len(allocations)}")
        
        successful_investments = 0
        total_invested = 0
        
        for symbol, allocation in allocations.items():
            price = self.get_stock_price(symbol, date)
            if price and price > 0:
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
                    
                    weight_pct = self.sp500_weights.get(symbol, 0) * 100
                    print(f"   ✅ {symbol}: ${allocation:,.0f} ({weight_pct:.2f}%)")
                    
                    successful_investments += 1
                    total_invested += allocation
        
        print(f"\n   📊 Rebalancing completed:")
        print(f"      Successful investments: {successful_investments}")
        print(f"      Total invested: ${total_invested:,.2f}")
        print(f"      Remaining cash: ${self.portfolio.cash:,.2f}")
    
    def process_individual_stock_swap(self, event, current_date):
        """Process individual stock swap using cached prices"""
        excluded_symbol = event.get('Constituent Excluded', '')
        included_symbol = event.get('Constituent Included', '')
        
        print(f"\n🔄 S&P 500 INDIVIDUAL STOCK SWAP on {current_date.strftime('%Y-%m-%d')}")
        print(f"   OUT: {excluded_symbol}")
        print(f"   IN:  {included_symbol}")
        print("   " + "=" * 50)
        
        # Check if we have holdings in the excluded symbol
        if excluded_symbol not in self.portfolio.holdings:
            print(f"   ⚠ No holdings in {excluded_symbol} - nothing to swap")
            return
            
        # Get current holdings of excluded symbol
        excluded_shares = self.portfolio.holdings[excluded_symbol]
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
        del self.portfolio.holdings[excluded_symbol]
        
        # Record sale transaction
        self.portfolio.record_transaction(
            date=current_date,
            transaction_type='SELL',
            symbol=excluded_symbol,
            shares=excluded_shares,
            price=excluded_price,
            amount=sale_proceeds,
            reason=f"S&P 500 rebalancing: Excluded from index"
        )
        
        # Add sale proceeds to cash
        self.portfolio.cash += sale_proceeds
        
        # Get price for included symbol (buying)
        included_price = self.get_stock_price(included_symbol, current_date)
        if included_price is None:
            print(f"   ❌ Cannot get price for {included_symbol} - keeping as cash")
            return
            
        # Calculate how many shares we can buy
        included_shares = sale_proceeds / included_price
        
        # Buy included symbol
        if self.portfolio.spend_cash(sale_proceeds):
            # Add to holdings
            if included_symbol in self.portfolio.holdings:
                self.portfolio.holdings[included_symbol] += included_shares
            else:
                self.portfolio.holdings[included_symbol] = included_shares
                
            # Record purchase transaction
            self.portfolio.record_transaction(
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


def main():
    """Run S&P 500 simulation with price caching for 2023-2025"""
    print("🚀 S&P 500 SIMULATION WITH PRICE CACHING (2023-2025)")
    print("Replicating Nifty 50 methodology for maximum performance")
    print("=" * 70)
    
    start_time = time.time()
    
    # Create output directory
    output_dir = create_output_directory()
    
    try:
        # Load data
        print("\nLoading S&P 500 data...")
        phase1_engine = SP500DataIngestionEngine()
        phase1_engine.setup_environment()
        data = phase1_engine.load_all_data()
        
        # Convert the data format to match expected format
        formatted_data = {
            'sp500_companies': None,  # We don't have this separate list
            'sp500_weights': data['sp500_weights'],
            'rebalancing_events': data['rebalancing_events']
        }
        
        if not all([formatted_data['sp500_weights'] is not None,
                   formatted_data['rebalancing_events'] is not None]):
            print("❌ Data loading failed")
            return
        
        # Initialize CACHED S&P 500 simulation engine
        print("\nInitializing CACHED S&P 500 simulation...")
        engine = SP500CachedSimulationEngine(
            start_date="2023-01-01",  # Shorter 2-year period for faster results
            end_date="2025-01-01", 
            initial_cash=10000000.0   # $10M like original
        )
        
        # Load data with historical constituents for survivorship bias elimination
        engine.load_phase1_data(
            sp500_companies=formatted_data['sp500_companies'],
            sp500_weights=formatted_data['sp500_weights'],
            rebalancing_events=formatted_data['rebalancing_events'],
            historical_constituents=formatted_data.get('historical_constituents')
        )
        
        # Pre-download all price data (this takes time upfront but saves much more later)
        engine.pre_download_all_prices()
        
        # Run the simulation
        print("\nRunning FULL S&P 500 simulation...")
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
            
            elapsed_time = time.time() - start_time
            
            print(f"\n🎉 FULL S&P 500 SIMULATION COMPLETED!")
            print(f"⏱ Total Runtime: {elapsed_time/60:.1f} minutes")
            print(f"📊 Portfolio Return: {return_pct:+.2f}%")
            print(f"📈 Annualized Return: {annualized_return:+.2f}%")
            print(f"💰 Final Value: ${end_val:,.2f}")
            print(f"🏦 Final Holdings: {len(engine.portfolio.holdings)} symbols")
            print(f"💰 Final Cash: ${engine.portfolio.cash:,.2f} ({(engine.portfolio.cash/end_val)*100:.1f}%)")
            print(f"💡 Initial Portfolio Created: {'YES' if engine.initial_portfolio_created else 'NO'}")
            print(f"📁 All outputs in: {output_dir}")
            
            # Compare to Nifty 50 performance
            print(f"\n📊 COMPARISON TO NIFTY 50:")
            print(f"   Nifty 50 (2020-2024): +161.74% (+37.29% annualized)")
            print(f"   S&P 500 (2020-2024):  {return_pct:+.2f}% ({annualized_return:+.2f}% annualized)")
            
            if return_pct > 50:
                print(f"   🎯 SUCCESS: Significant improvement over original +5.90%!")
            elif return_pct > 20:
                print(f"   ✅ GOOD: Much better than original +5.90%")
            else:
                print(f"   ⚠ NEEDS INVESTIGATION: Still below expected performance")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()