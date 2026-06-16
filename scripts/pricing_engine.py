def apply_pricing(df):
    """
    Applies the pricing logic to the feed.
    Formula: selling_price = (supplier_price * 1.35) + 65
    """
    if 'supplier_price' in df.columns:
        df['selling_price'] = (df['supplier_price'] * 1.35) + 65
        df['selling_price'] = df['selling_price'].round(2)
    return df
