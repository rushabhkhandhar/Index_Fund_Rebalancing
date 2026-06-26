"""
Phase 1: Project Setup and Data Ingestion
S&P 500 Index Fund Simulation

Sub-Part 1.1: Environment and Libraries
Sub-Part 1.2: Loading and Pre-processing Static Data
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import warnings
warnings.filterwarnings('ignore')

class SP500DataIngestionEngine:
    """
    Core engine for S&P 500 index fund simulation data ingestion
    """
    
    def __init__(self, data_path="../data"):
        """
        Initialize the data ingestion engine
        
        Args:
            data_path (str): Path to the data directory
        """
        self.data_path = data_path
        self.rebalancing_events = None
        self.sp500_companies = None
        self.sp500_weights = {}
        
        print("=== S&P 500 Index Fund Simulation Engine ===")
        print("Phase 1: Project Setup and Data Ingestion")
        print()
        
    def setup_environment(self):
        """
        Sub-Part 1.1: Environment and Libraries Setup
        
        Verify all required libraries are available and data paths exist
        """
        print("Sub-Part 1.1: Environment and Libraries Setup")
        print("-" * 50)
        
        # Check if required libraries are available
        required_libraries = ['pandas', 'numpy', 'datetime', 'yfinance']
        for lib in required_libraries:
            try:
                __import__(lib)
                print(f"✓ {lib}")
            except ImportError:
                print(f"✗ {lib} - Not available")
                
        # Check data directory exists
        if os.path.exists(self.data_path):
            print(f"✓ Data directory: {self.data_path}")
        else:
            print(f"✗ Data directory not found: {self.data_path}")
            
        print()
    
    def load_sp500_weights(self):
        """
        Load S&P 500 market capitalization weights
        """
        print("Loading S&P 500 Market Cap Weights...")
        print("-" * 40)
        
        # This is our hardcoded S&P 500 weights based on market cap
        # In a real implementation, this would come from an external data source
        weights_data = {
            'AAPL': 0.0619, 'NVDA': 0.0770, 'MSFT': 0.0638, 'AMZN': 0.0399, 'META': 0.0303,
            'GOOGL': 0.0253, 'GOOG': 0.0219, 'BRK.B': 0.0172, 'LLY': 0.0168, 'AVGO': 0.0167,
            'TSLA': 0.0143, 'WMT': 0.0120, 'JPM': 0.0114, 'UNH': 0.0109, 'XOM': 0.0108,
            'ORCL': 0.0098, 'MA': 0.0094, 'PG': 0.0085, 'COST': 0.0081, 'HD': 0.0077,
            'NFLX': 0.0076, 'JNJ': 0.0074, 'BAC': 0.0072, 'ABBV': 0.0071, 'CRM': 0.0069,
            'CVX': 0.0065, 'KO': 0.0064, 'AMD': 0.0064, 'ADBE': 0.0063, 'ASML': 0.0059,
            'MRK': 0.0059, 'PEP': 0.0058, 'TMUS': 0.0057, 'TMO': 0.0056, 'ACN': 0.0055,
            'AZN': 0.0055, 'LIN': 0.0054, 'CSCO': 0.0054, 'ABT': 0.0053, 'INTU': 0.0051,
            'WFC': 0.0051, 'TXN': 0.0050, 'IBM': 0.0049, 'DIS': 0.0049, 'PM': 0.0048,
            'CAT': 0.0047, 'VZ': 0.0047, 'GE': 0.0046, 'NOW': 0.0046, 'SPGI': 0.0045,
            'UPS': 0.0045, 'NEE': 0.0044, 'RTX': 0.0044, 'LOW': 0.0043, 'MS': 0.0043,
            'QCOM': 0.0042, 'HON': 0.0042, 'ELV': 0.0041, 'AMAT': 0.0041, 'SYK': 0.0040,
            'GS': 0.0040, 'T': 0.0040, 'AMGN': 0.0039, 'PGR': 0.0039, 'SCHW': 0.0038,
            'BMY': 0.0038, 'BSX': 0.0037, 'AXP': 0.0037, 'BLK': 0.0037, 'MDT': 0.0037,
            'ETN': 0.0036, 'LRCX': 0.0036, 'CB': 0.0036, 'ADI': 0.0035, 'VRTX': 0.0035,
            'C': 0.0035, 'MMC': 0.0035, 'FI': 0.0034, 'DE': 0.0034, 'UBER': 0.0034,
            'SO': 0.0033, 'SHW': 0.0033, 'MU': 0.0033, 'GILD': 0.0033, 'PLD': 0.0032,
            'TJX': 0.0032, 'ZTS': 0.0032, 'CMG': 0.0032, 'CI': 0.0031, 'ICE': 0.0031,
            'MCO': 0.0031, 'USB': 0.0030, 'MDLZ': 0.0030, 'DUK': 0.0030, 'TFC': 0.0030,
            'CL': 0.0029, 'KLAC': 0.0029, 'PNC': 0.0029, 'APD': 0.0029, 'AON': 0.0029,
            'CME': 0.0028, 'EMR': 0.0028, 'WM': 0.0028, 'ITW': 0.0028, 'COF': 0.0028,
            'ECL': 0.0027, 'EQIX': 0.0027, 'FCX': 0.0027, 'SLB': 0.0027, 'FDX': 0.0027,
            'NOC': 0.0027, 'NSC': 0.0026, 'HCA': 0.0026, 'WELL': 0.0026, 'NKE': 0.0026,
            'MCK': 0.0026, 'GM': 0.0026, 'BDX': 0.0026, 'CSX': 0.0026, 'APH': 0.0025,
            'TT': 0.0025, 'AJG': 0.0025, 'PSA': 0.0025, 'CNC': 0.0025, 'CARR': 0.0025,
            'EOG': 0.0025, 'MAR': 0.0025, 'OXY': 0.0025, 'ADP': 0.0024, 'ORLY': 0.0024,
            'NXPI': 0.0024, 'COP': 0.0024, 'AFL': 0.0024, 'ALL': 0.0024, 'D': 0.0024,
            'PCAR': 0.0024, 'TRV': 0.0024, 'MSI': 0.0024, 'SRE': 0.0024, 'PAYX': 0.0023,
            'CMI': 0.0023, 'CTAS': 0.0023, 'MPC': 0.0023, 'MSCI': 0.0023, 'JCI': 0.0023,
            'FAST': 0.0023, 'AEP': 0.0023, 'ROP': 0.0023, 'KMB': 0.0023, 'ROST': 0.0023,
            'ADSK': 0.0022, 'CDNS': 0.0022, 'MNST': 0.0022, 'ODFL': 0.0022, 'EXC': 0.0022,
            'AMT': 0.0022, 'GWW': 0.0022, 'VRSK': 0.0022, 'PRU': 0.0022, 'KHC': 0.0022,
            'EW': 0.0021, 'GD': 0.0021, 'O': 0.0021, 'A': 0.0021, 'PSX': 0.0021,
            'IT': 0.0021, 'RSG': 0.0021, 'MLM': 0.0021, 'FANG': 0.0021, 'FITB': 0.0021,
            'AIG': 0.0020, 'YUM': 0.0020, 'MCHP': 0.0020, 'SPG': 0.0020, 'TEL': 0.0020,
            'NEM': 0.0020, 'HLT': 0.0020, 'DXCM': 0.0020, 'HSY': 0.0020, 'KR': 0.0020,
            'GEHC': 0.0020, 'CTSH': 0.0020, 'EL': 0.0020, 'XEL': 0.0020, 'ED': 0.0020,
            'HES': 0.0020, 'DVN': 0.0019, 'IQV': 0.0019, 'CHD': 0.0019, 'HIG': 0.0019,
            'BIIB': 0.0019, 'WEC': 0.0019, 'FTNT': 0.0019, 'EXR': 0.0019, 'ADM': 0.0019,
            'VMC': 0.0019, 'RCL': 0.0019, 'TTWO': 0.0019, 'PPG': 0.0019, 'KEYS': 0.0019,
            'AWK': 0.0018, 'STZ': 0.0018, 'DOW': 0.0018, 'CSGP': 0.0018, 'WMB': 0.0018,
            'AVB': 0.0018, 'CPRT': 0.0018, 'SBUX': 0.0018, 'URI': 0.0018, 'PH': 0.0018,
            'VICI': 0.0018, 'EQR': 0.0018, 'GLW': 0.0018, 'DLR': 0.0018, 'BK': 0.0018,
            'ANSS': 0.0018, 'HUBB': 0.0018, 'EA': 0.0018, 'MTB': 0.0018, 'IRM': 0.0017,
            'HBAN': 0.0017, 'ON': 0.0017, 'WY': 0.0017, 'STT': 0.0017, 'HPQ': 0.0017,
            'KIM': 0.0017, 'GIS': 0.0017, 'K': 0.0017, 'RF': 0.0017, 'MAA': 0.0017,
            'MPWR': 0.0017, 'LDOS': 0.0017, 'BRO': 0.0017, 'CBRE': 0.0017, 'EIX': 0.0017,
            'WAB': 0.0017, 'POOL': 0.0017, 'NTRS': 0.0017, 'CINF': 0.0017, 'MOS': 0.0017,
            'ALGN': 0.0017, 'EXPD': 0.0017, 'SYF': 0.0016, 'DAL': 0.0016, 'MKC': 0.0016,
            'COO': 0.0016, 'LH': 0.0016, 'TYL': 0.0016, 'NVTA': 0.0016, 'UAL': 0.0016,
            'BALL': 0.0016, 'LUV': 0.0016, 'HOLX': 0.0016, 'SMCI': 0.0016, 'SWK': 0.0016,
            'EPAM': 0.0016, 'TROW': 0.0016, 'LNT': 0.0016, 'PKI': 0.0016, 'NUE': 0.0016,
            'IP': 0.0016, 'AKAM': 0.0016, 'NTAP': 0.0016, 'CNP': 0.0016, 'CAH': 0.0016,
            'ARE': 0.0016, 'JBHT': 0.0016, 'CLX': 0.0015, 'CBOE': 0.0015, 'PFG': 0.0015,
            'LEN': 0.0015, 'J': 0.0015, 'AMCR': 0.0015, 'L': 0.0015, 'BBY': 0.0015,
            'TDG': 0.0015, 'CHRW': 0.0015, 'WAT': 0.0015, 'PAYC': 0.0015, 'FRT': 0.0015,
            'UDR': 0.0015, 'ULTA': 0.0015, 'ROK': 0.0015, 'FTV': 0.0015, 'ILMN': 0.0015,
            'STLD': 0.0015, 'GRMN': 0.0015, 'TPG': 0.0015, 'TSN': 0.0015, 'DRI': 0.0015,
            'TECH': 0.0015, 'EQT': 0.0015, 'NI': 0.0015, 'ATO': 0.0015, 'WRB': 0.0015,
            'CMS': 0.0015, 'DFS': 0.0015, 'SWKS': 0.0015, 'CFG': 0.0015, 'AES': 0.0015,
            'FE': 0.0015, 'ESS': 0.0015, 'JKHY': 0.0015, 'PKG': 0.0015, 'CTLT': 0.0015,
            'NRG': 0.0015, 'ZBRA': 0.0015, 'INVH': 0.0015, 'TXT': 0.0015, 'TPR': 0.0015,
            'WBA': 0.0015, 'FFIV': 0.0015, 'HST': 0.0015, 'VTRS': 0.0015, 'MRNA': 0.0015,
            'ETSY': 0.0015, 'EMN': 0.0015, 'KMX': 0.0015, 'DTE': 0.0015, 'MTCH': 0.0015,
            'BXP': 0.0014, 'LKQ': 0.0014, 'STE': 0.0014, 'JNPR': 0.0014, 'PPL': 0.0014,
            'REG': 0.0014, 'GEN': 0.0014, 'BWA': 0.0014, 'KEY': 0.0014, 'VTR': 0.0014,
            'ENPH': 0.0014, 'ZBH': 0.0014, 'FSLR': 0.0014, 'TER': 0.0014, 'TAP': 0.0014,
            'PODD': 0.0014, 'MOH': 0.0014, 'CZR': 0.0014, 'XRAY': 0.0014, 'TRMB': 0.0014,
            'CE': 0.0014, 'AIZ': 0.0014, 'SJM': 0.0014, 'INCY': 0.0014, 'PEAK': 0.0014,
            'EVRG': 0.0014, 'CRL': 0.0014, 'MHK': 0.0014, 'BF.B': 0.0014, 'LVS': 0.0014,
            'DISH': 0.0014, 'SOLV': 0.0014, 'QRVO': 0.0014, 'NDSN': 0.0014, 'GNRC': 0.0014,
            'RL': 0.0014, 'CPT': 0.0014, 'PNW': 0.0014, 'IPG': 0.0014, 'HSIC': 0.0014,
            'CAG': 0.0014, 'DVA': 0.0014, 'CTVA': 0.0014, 'IEX': 0.0014, 'MAT': 0.0014,
            'LW': 0.0014, 'MAS': 0.0014, 'RJF': 0.0014, 'NCLH': 0.0014, 'UHS': 0.0014,
            'BEN': 0.0014, 'FMC': 0.0014, 'WHR': 0.0014, 'CCL': 0.0014, 'BG': 0.0014,
            'PARA': 0.0014, 'PNR': 0.0014, 'ALB': 0.0014, 'KDP': 0.0014, 'APA': 0.0014,
            'ALLE': 0.0014, 'WYNN': 0.0014, 'HII': 0.0014, 'AAP': 0.0014, 'HAS': 0.0014,
            'ZION': 0.0014, 'GL': 0.0014, 'NEWR': 0.0014, 'IVZ': 0.0014, 'NWS': 0.0014,
            'NWSA': 0.0014, 'NWL': 0.0014, 'AIR': 0.0014, 'FOX': 0.0014, 'FOXA': 0.0014
        }
        
        self.sp500_weights = weights_data
        print(f"✓ Loaded weights for {len(weights_data)} S&P 500 companies")
        print(f"  Top 5 by weight:")
        
        # Sort by weight and show top 5
        sorted_weights = sorted(weights_data.items(), key=lambda x: x[1], reverse=True)
        for i, (symbol, weight) in enumerate(sorted_weights[:5]):
            print(f"    {i+1}. {symbol}: {weight*100:.2f}%")
            
        return weights_data
    
    def load_rebalancing_events(self):
        """
        Load S&P 500 rebalancing events data
        """
        print("Loading S&P 500 Rebalancing Events...")
        print("-" * 40)
        
        # Try to load the clean rebalancing events
        clean_events_path = "sp500_clean_swaps_nifty_format.csv"
        
        if os.path.exists(clean_events_path):
            self.rebalancing_events = pd.read_csv(clean_events_path)
            print(f"✓ Loaded {len(self.rebalancing_events)} rebalancing events")
            
            # Convert date to datetime
            if 'Date of Replacement' in self.rebalancing_events.columns:
                self.rebalancing_events['Date'] = pd.to_datetime(self.rebalancing_events['Date of Replacement'], format='%Y-%m-%d')
                print(f"  Date range: {self.rebalancing_events['Date'].min().strftime('%Y-%m-%d')} to {self.rebalancing_events['Date'].max().strftime('%Y-%m-%d')}")
            
            print("  Sample events:")
            for idx, row in self.rebalancing_events.head(3).iterrows():
                print(f"    {row['Date'].strftime('%Y-%m-%d')}: {row['Constituent Excluded']} → {row['Constituent Included']}")
                
        else:
            print(f"✗ Clean events file not found: {clean_events_path}")
            self.rebalancing_events = None
        
        print()
        return self.rebalancing_events
    
    def load_all_data(self):
        """
        Load all required data for simulation
        """
        print("Sub-Part 1.2: Loading and Pre-processing Static Data")
        print("-" * 50)
        
        # Load weights and events
        self.load_sp500_weights()
        self.load_rebalancing_events()
        
        print("✓ Data loading completed successfully!")
        print()
        
        return {
            'sp500_weights': self.sp500_weights,
            'rebalancing_events': self.rebalancing_events
        }

if __name__ == "__main__":
    # Test the data ingestion
    engine = SP500DataIngestionEngine()
    engine.setup_environment()
    data = engine.load_all_data()
    
    print("=== Data Summary ===")
    print(f"S&P 500 weights: {len(data['sp500_weights'])} companies")
    if data['rebalancing_events'] is not None:
        print(f"Rebalancing events: {len(data['rebalancing_events'])} events")
    else:
        print("Rebalancing events: Not loaded")