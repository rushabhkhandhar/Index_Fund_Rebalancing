"""
FAST S&P 500 TEST - Optimized for Speed
======================================

Test version with:
- Short time period (6 months)
- Smaller initial portfolio (top 20 companies)
- Cached price data
"""

import sys
import os
sys.path.append('.')

from sp500_phase4_final_simulation import SP500FinalSimulationEngine, create_output_directory
from sp500_phase1_data_ingestion import SP500DataIngestionEngine
import pandas as pd
from datetime import datetime

def main():
    print("🚀 FAST S&P 500 TEST SIMULATION")
    print("Optimized for speed with limited scope")
    print("=" * 50)
    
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
        
        # OPTIMIZATION 1: Use only top 20 companies by weight for initial test
        weights_df = pd.read_csv('/Users/rushabhkhandhar/Desktop/JPMC/index_fund_rebalancing/sp500_simulation/data/sp500_weights.csv')
        
        # Get top 20 by weight
        weights_df['Weight'] = weights_df['Weight'].astype(str).str.replace('%', '').astype(float)
        top_symbols = weights_df.nlargest(20, 'Weight')['Symbol'].tolist()
        
        # Filter companies to only include top 20
        top_companies = [c for c in data['sp500_companies'] if c['Symbol'] in top_symbols]
        
        print(f"\n🎯 FAST TEST MODE:")
        print(f"   Using top {len(top_companies)} companies by weight")
        print(f"   Short period: 1 year (2023)")
        print(f"   Top companies: {top_symbols[:5]}...")
        print(f"   Weights: {weights_df.head()['Weight'].tolist()[:5]}")
        
        # OPTIMIZATION 2: Short time period (6 months) starting on trading day
        engine = SP500FinalSimulationEngine(
            start_date="2023-01-03",  # First trading day of 2023 (not holiday)
            end_date="2023-06-30",   # 6-month test period
            initial_cash=1000000.0    # Smaller portfolio
        )
        
        # Load data with limited companies
        engine.load_phase1_data(
            sp500_companies=top_companies,  # Only top 20
            sp500_weights=data['sp500_weights'],
            rebalancing_events=data['rebalancing_events'],
            historical_constituents=data.get('historical_constituents')
        )
        
        # Run fast simulation
        print("\nRunning FAST S&P 500 simulation...")
        results = engine.run_final_simulation(verbose=True)
        
        # Quick results
        if engine.daily_portfolio_values:
            start_val = engine.daily_portfolio_values[0]['total_value']
            end_val = engine.daily_portfolio_values[-1]['total_value']
            return_pct = (end_val - start_val) / start_val * 100
            
            print(f"\n✅ FAST TEST COMPLETED!")
            print(f"📊 Portfolio Return: {return_pct:+.2f}%")
            print(f"💰 Final Value: ${end_val:,.2f}")
            print(f"🏦 Final Holdings: {len(engine.portfolio.holdings)} symbols")
            print(f"💰 Final Cash: ${engine.portfolio.cash:,.2f}")
            print(f"📁 Results in: {output_dir}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()