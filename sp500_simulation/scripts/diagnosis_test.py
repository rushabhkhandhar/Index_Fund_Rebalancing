"""
SIMPLE DIAGNOSIS TEST
===================
Test the core components one by one
"""

import sys
import os
sys.path.append('.')

from sp500_phase1_data_ingestion import SP500DataIngestionEngine
import pandas as pd

def test_weights_loading():
    print("🔍 DIAGNOSING S&P 500 WEIGHTS LOADING")
    print("=" * 50)
    
    # Test 1: Check weights file
    weights_file = "/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_weights.csv"
    
    if os.path.exists(weights_file):
        print("✅ Weights file exists")
        df = pd.read_csv(weights_file)
        print(f"   Shape: {df.shape}")
        print(f"   Columns: {list(df.columns)}")
        print(f"   Sample data:")
        print(df.head())
        
        # Convert to dictionary format
        weights_dict = {}
        for _, row in df.iterrows():
            symbol = row['Symbol']
            weight_str = str(row['Weight']).replace('%', '')
            weight = float(weight_str) / 100.0
            weights_dict[symbol] = weight
        
        print(f"\\n✅ Converted to dictionary: {len(weights_dict)} entries")
        print(f"   Sample weights: {dict(list(weights_dict.items())[:5])}")
        
        # Test specific symbols
        test_symbols = ['NVDA', 'MSFT', 'AAPL', 'AMZN', 'META']
        print(f"\\n🎯 Testing specific symbols:")
        for symbol in test_symbols:
            weight = weights_dict.get(symbol, 0)
            print(f"   {symbol}: {weight:.4f} ({weight*100:.2f}%)")
            
        return weights_dict
    else:
        print("❌ Weights file not found")
        return {}

def test_market_allocation(weights_dict):
    print("\\n🔍 TESTING MARKET CAP ALLOCATION LOGIC")
    print("=" * 50)
    
    # Test with top 5 symbols
    test_symbols = ['NVDA', 'MSFT', 'AAPL', 'AMZN', 'META']
    total_value = 1000000.0
    
    print(f"Testing with: {test_symbols}")
    print(f"Total value: ${total_value:,.2f}")
    
    # Manual calculation
    available_weights = {}
    total_weight = 0
    
    for symbol in test_symbols:
        weight = weights_dict.get(symbol, 0)
        if weight > 0:
            available_weights[symbol] = weight
            total_weight += weight
            print(f"   {symbol}: {weight:.4f} weight")
    
    print(f"\\nTotal weight: {total_weight:.4f}")
    
    # Calculate allocations
    allocations = {}
    if total_weight > 0:
        for symbol in test_symbols:
            weight = available_weights.get(symbol, 0)
            normalized_weight = weight / total_weight
            allocation = total_value * normalized_weight
            
            if allocation >= 100:
                allocations[symbol] = allocation
                print(f"   {symbol}: ${allocation:,.2f} ({normalized_weight*100:.2f}%)")
    
    print(f"\\n✅ Final allocations: {len(allocations)} symbols")
    total_allocated = sum(allocations.values())
    print(f"   Total allocated: ${total_allocated:,.2f}")
    print(f"   Remaining cash: ${total_value - total_allocated:,.2f}")
    
    return allocations

if __name__ == "__main__":
    weights_dict = test_weights_loading()
    if weights_dict:
        allocations = test_market_allocation(weights_dict)