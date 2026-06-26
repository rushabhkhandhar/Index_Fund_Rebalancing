import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import warnings
warnings.filterwarnings('ignore')

class NiftyRebalancingEngine:

    
    def __init__(self, data_path="data"):

        self.data_path = data_path
        self.rebalancing_events = None
        self.corporate_actions = None
        self.nifty50_companies = None
        
        print("=== Nifty 50 Index Fund Rebalancing Engine ===")
        print("Phase 1: Project Setup and Data Ingestion")
        print()
        
    def setup_environment(self):

        print("Sub-Part 1.1: Environment and Libraries Setup")
        print("-" * 50)
        
        # Check if required libraries are available
        required_libraries = ['pandas', 'numpy', 'datetime']
        for lib in required_libraries:
            try:
                __import__(lib)
                print(f"✓ {lib} library available")
            except ImportError:
                print(f"✗ {lib} library not found - please install")
                
        # Check data directory structure
        print(f"\nChecking data directory: {self.data_path}")
        if os.path.exists(self.data_path):
            print("✓ Data directory found")
            
            # List available files
            for root, dirs, files in os.walk(self.data_path):
                level = root.replace(self.data_path, '').count(os.sep)
                indent = ' ' * 2 * level
                print(f"{indent}{os.path.basename(root)}/")
                subindent = ' ' * 2 * (level + 1)
                for file in files:
                    print(f"{subindent}{file}")
        else:
            print("✗ Data directory not found")
            
        print("\nEnvironment setup completed!")
        print("=" * 70)
        print()
        
    def load_rebalancing_events(self):

        print("Sub-Part 1.2a: Loading Rebalancing Events")
        print("-" * 50)
        
        try:
            # Load rebalancing events file
            rebalancing_file = os.path.join(self.data_path, "listing", "rebalancing_events.csv.xlsx")
            
            if os.path.exists(rebalancing_file):
                # Try reading as Excel first (since filename has .xlsx)
                try:
                    self.rebalancing_events = pd.read_excel(rebalancing_file)
                    print(f"✓ Loaded rebalancing events from Excel file")
                except:
                    # If Excel fails, try CSV
                    self.rebalancing_events = pd.read_csv(rebalancing_file)
                    print(f"✓ Loaded rebalancing events from CSV file")
                    
                print(f"  - Shape: {self.rebalancing_events.shape}")
                print(f"  - Columns: {list(self.rebalancing_events.columns)}")
                
                # Display first few rows
                print("\nFirst 5 records:")
                print(self.rebalancing_events.head().to_string(index=False))
                
                # Parse Effective_Date column if it exists
                date_columns = [col for col in self.rebalancing_events.columns 
                              if 'date' in col.lower() or 'effective' in col.lower()]
                
                if date_columns:
                    for date_col in date_columns:
                        try:
                            self.rebalancing_events[date_col] = pd.to_datetime(
                                self.rebalancing_events[date_col], 
                                errors='coerce'
                            )
                            print(f"✓ Parsed {date_col} as datetime")
                        except Exception as e:
                            print(f"⚠ Could not parse {date_col} as datetime: {e}")
                            
                    # Show date range if successfully parsed
                    for date_col in date_columns:
                        if self.rebalancing_events[date_col].notna().any():
                            min_date = self.rebalancing_events[date_col].min()
                            max_date = self.rebalancing_events[date_col].max()
                            print(f"  - {date_col} range: {min_date} to {max_date}")
                            
            else:
                print(f"✗ Rebalancing events file not found: {rebalancing_file}")
                
        except Exception as e:
            print(f"✗ Error loading rebalancing events: {e}")
            
        print()
        
    def load_corporate_actions(self):

        print("Sub-Part 1.2b: Loading Corporate Actions")
        print("-" * 50)
        
        try:
            # Load the merged corporate actions file
            ca_file = "nifty50_symbols_corporate_actions.csv"
            
            if os.path.exists(ca_file):
                self.corporate_actions = pd.read_csv(ca_file)
                print(f"✓ Loaded corporate actions from merged file")
                print(f"  - Shape: {self.corporate_actions.shape}")
                print(f"  - Columns: {list(self.corporate_actions.columns)}")
                print(f"  - Unique symbols: {self.corporate_actions['SYMBOL'].nunique()}")
                print(f"  - Date range: {self.corporate_actions['FILE_START_DATE'].min()} to {self.corporate_actions['FILE_END_DATE'].max()}")
                
                # Parse EX-DATE column
                try:
                    self.corporate_actions['EX_DATE_PARSED'] = pd.to_datetime(
                        self.corporate_actions['EX-DATE'], 
                        format='%d-%b-%Y', 
                        errors='coerce'
                    )
                    print("✓ Parsed EX-DATE column as datetime")
                    
                    # Show actual date range from parsed dates
                    valid_dates = self.corporate_actions['EX_DATE_PARSED'].dropna()
                    if len(valid_dates) > 0:
                        print(f"  - Actual EX-DATE range: {valid_dates.min()} to {valid_dates.max()}")
                        
                except Exception as e:
                    print(f"⚠ Could not parse EX-DATE: {e}")
                
                # Show breakdown by action type
                print("\nTop corporate action types:")
                purpose_counts = self.corporate_actions['PURPOSE'].value_counts().head(10)
                for purpose, count in purpose_counts.items():
                    print(f"  - {purpose.strip()}: {count}")
                    
                # Show breakdown by symbol
                print(f"\nTop 10 most active symbols:")
                symbol_counts = self.corporate_actions['SYMBOL'].value_counts().head(10)
                for symbol, count in symbol_counts.items():
                    print(f"  - {symbol}: {count} actions")
                    
            else:
                print(f"✗ Corporate actions file not found: {ca_file}")
                
        except Exception as e:
            print(f"✗ Error loading corporate actions: {e}")
            
        print()
        
    def load_nifty50_list(self):

        print("Loading Nifty 50 Companies List")
        print("-" * 50)
        
        try:
            nifty_file = os.path.join(self.data_path, "ind_nifty50list.csv")
            
            if os.path.exists(nifty_file):
                self.nifty50_companies = pd.read_csv(nifty_file)
                print(f"✓ Loaded Nifty 50 companies list")
                print(f"  - Shape: {self.nifty50_companies.shape}")
                print(f"  - Companies: {len(self.nifty50_companies)}")
                
                # Show first few companies
                print("\nFirst 10 companies:")
                display_cols = ['Company Name', 'Symbol', 'Industry']
                available_cols = [col for col in display_cols if col in self.nifty50_companies.columns]
                print(self.nifty50_companies[available_cols].head(10).to_string(index=False))
                
            else:
                print(f"✗ Nifty 50 companies file not found: {nifty_file}")
                
        except Exception as e:
            print(f"✗ Error loading Nifty 50 companies: {e}")
            
        print()
        
    def run_phase1_setup(self):
        """
        Execute complete Phase 1 setup
        """
        print("Starting Phase 1: Project Setup and Data Ingestion")
        print("=" * 70)
        print()
        
        # Sub-Part 1.1: Environment Setup
        self.setup_environment()
        
        # Sub-Part 1.2: Load Static Data
        print("Sub-Part 1.2: Loading and Pre-processing Static Data")
        print("=" * 70)
        
        self.load_nifty50_list()
        self.load_rebalancing_events()
        self.load_corporate_actions()
        
        print("Phase 1 Completion Summary")
        print("=" * 70)
        print(f"✓ Nifty 50 Companies: {'Loaded' if self.nifty50_companies is not None else 'Failed'}")
        print(f"✓ Rebalancing Events: {'Loaded' if self.rebalancing_events is not None else 'Failed'}")
        print(f"✓ Corporate Actions: {'Loaded' if self.corporate_actions is not None else 'Failed'}")
        
        if all([self.nifty50_companies is not None, 
                self.rebalancing_events is not None, 
                self.corporate_actions is not None]):
            print("\n🎉 Phase 1 completed successfully! Ready for Phase 2.")
        else:
            print("\n⚠ Phase 1 completed with some issues. Please check the data files.")
            
        return {
            'nifty50_companies': self.nifty50_companies,
            'rebalancing_events': self.rebalancing_events,
            'corporate_actions': self.corporate_actions
        }

def main():
    """
    Main function to run Phase 1
    """
    # Initialize the rebalancing engine
    engine = NiftyRebalancingEngine()
    
    # Run Phase 1 setup
    data = engine.run_phase1_setup()
    
    return engine, data

if __name__ == "__main__":
    engine, data = main()