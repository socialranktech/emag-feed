from scripts.config import CATEGORY_MAPPING
import pandas as pd

def detect_category(range_name):
    """
    Maps supplier Range/ProductType to an eMAG Category ID
    """
    if pd.isna(range_name) or not isinstance(range_name, str):
        return CATEGORY_MAPPING["DEFAULT"]
    
    # Try direct mapping or fallback
    return CATEGORY_MAPPING.get(range_name.strip(), CATEGORY_MAPPING["DEFAULT"])

def apply_categories(df):
    """
    Applies category logic to the dataframe
    """
    if 'Range' in df.columns:
        df['category_id'] = df['Range'].apply(detect_category)
    else:
        df['category_id'] = CATEGORY_MAPPING["DEFAULT"]
    return df
