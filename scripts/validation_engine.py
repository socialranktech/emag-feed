import pandas as pd
from scripts.config import MIN_STOCK_BUFFER

def validate_feed(df):
    """
    Validates the feed and splits into valid and rejected DataFrames.
    Rules:
    - EAN (ean) must not be empty
    - Price (selling_price) must be > 0
    - Stock (stock) must be >= 0 (will treat NA as 0)
    - Enforce MIN_STOCK_BUFFER
    """
    # Create copies to avoid SettingWithCopyWarning
    df = df.copy()

    # Clean and fill stock
    df['stock'] = pd.to_numeric(df['stock'], errors='coerce').fillna(0).astype(int)
    
    # Apply safety margin
    df.loc[df['stock'] < MIN_STOCK_BUFFER, 'stock'] = 0

    # Convert prices to numeric
    df['price'] = pd.to_numeric(df['price'], errors='coerce')
    
    # Validation Rules
    valid_ean = df['ean'].notna() & (df['ean'] != '')
    valid_price = df['price'] > 0
    
    valid_mask = valid_ean & valid_price
    
    valid_df = df[valid_mask].copy()
    rejected_df = df[~valid_mask].copy()
    
    return valid_df, rejected_df
