import os
import sys
# Add project root to sys.path so 'python scripts/feed_generator.py' resolves 'scripts.X' imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import csv
import pandas as pd
import numpy as np
import logging

from scripts.config import SOH_FILE, DESC_FILE, PRICE_FILE, OUTPUT_FEED, OUTPUT_REJECTED, BRAND_NAME, OUTPUT_DIR, LOGS_DIR
from scripts.pricing_engine import apply_pricing
from scripts.category_engine import apply_categories
from scripts.validation_engine import validate_feed
from scripts.alert_engine import send_slack_alert

# Setup logging
os.makedirs(LOGS_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOGS_DIR, "feed_generator.log"), encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def load_descriptions(filepath):
    """
    Parses the Romanian descriptions and features.
    Handles the variable number of feature columns gracefully.
    """
    data = []
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            return pd.DataFrame()
            
        for row in reader:
            if not row: continue
            style = str(row[0]).strip()
            # row[1] = ProductType, row[2] = Range, row[3] = Collection
            range_val = str(row[2]).strip() if len(row) > 2 else ""
            product_name = str(row[4]).strip() if len(row) > 4 else ""
            description = str(row[5]).strip() if len(row) > 5 else ""
            features = [f.strip() for f in row[6:] if f.strip()]
            
            data.append({
                'Style': style,
                'Range': range_val,
                'Product_RO': product_name,
                'Description_RO': description,
                'Features_RO': features
            })
            
    # Cast Style to string to ensure stable merging
    df_desc = pd.DataFrame(data)
    if not df_desc.empty:
        df_desc['Style'] = df_desc['Style'].astype(str)
    return df_desc

from scripts.seo_engine import generate_seo_title

def generate_html_description(title, description, features):
    html = f"<h2>{title}</h2>\n"
    if pd.notna(description) and str(description).strip():
        html += f"<p>{str(description).strip()}</p>\n"
    
    if isinstance(features, list) and features:
        html += "<ul>\n"
        for f in features:
            html += f"  <li>{f}</li>\n"
        html += "</ul>\n"
    return html

def main():
    logger.info("Loading raw data...")
    # Load Main Data (SOH)
    df_soh = pd.read_csv(SOH_FILE, encoding='utf-8-sig', dtype={'Style': str, 'Item': str, 'EAN13': str})
    
    # Load Descriptions
    df_desc = load_descriptions(DESC_FILE)
    
    # Load Pricing
    df_price = pd.read_csv(PRICE_FILE, encoding='utf-8-sig', dtype={'Style': str, 'ItemCode': str})

    logger.info("Merging datasets...")
    # Merge SOH with Descriptions on 'Style'
    df = pd.merge(df_soh, df_desc, on='Style', how='left')
    
    # Merge with Pricing on 'Item' (SKU) = 'ItemCode'
    df = pd.merge(df, df_price[['ItemCode', 'Price']], left_on='Item', right_on='ItemCode', how='left')
    
    # In SOH, price is already there, but we use Price from pricelist if available
    df['supplier_price'] = df['Price_y'].fillna(df['Price_x'])
    
    logger.info("Applying logic engines (Pricing, Categories, SEO)...")
    # Apply pricing logic
    df = apply_pricing(df)
    
    # Apply category logic
    df = apply_categories(df)
    
    # Prepare standard columns
    df['sku'] = df['Item']
    df['ean'] = df['EAN13']
    df['brand'] = BRAND_NAME
    
    # Calculate stock: Sum of PL_SoH and UK_SoH
    df['PL_SoH'] = pd.to_numeric(df['PL_SoH'], errors='coerce').fillna(0)
    df['UK_SoH'] = pd.to_numeric(df['UK_SoH'], errors='coerce').fillna(0)
    df['stock'] = (df['PL_SoH'] + df['UK_SoH']).astype(int)
    
    # Images (incorporating additional images if available)
    images_csv_path = os.path.join(os.path.dirname(OUTPUT_DIR), "input", "portwest_images.csv")
    if os.path.exists(images_csv_path):
        df_images = pd.read_csv(images_csv_path)
        df = pd.merge(df, df_images, left_on='Image_Path', right_on='base_image_url', how='left')
        df['images'] = df['all_image_urls'].fillna(df['Image_Path'])
    else:
        df['images'] = df['Image_Path']
    
    # Generate SEO Titles and HTML Descriptions
    df['name'] = df.apply(
        lambda row: generate_seo_title(
            BRAND_NAME, 
            row.get('Product_RO', ''), 
            row.get('Product_Name', ''), 
            row.get('Description_RO', ''), 
            row.get('Features_RO', []), 
            row.get('Colour', ''), 
            row.get('Size', ''), 
            row.get('Range', ''), 
            ""
        ), axis=1
    )
    
    df['description'] = df.apply(
        lambda row: generate_html_description(row['name'], row['Description_RO'], row['Features_RO']), 
        axis=1
    )
    
    # Ensure all eMAG mandatory columns are present with exact names
    df['product_url'] = ""
    df['warranty'] = ""
    
    df.rename(columns={
        'category_id': 'category',
        'selling_price': 'price',
        'images': 'image_url'
    }, inplace=True)
    
    # Select final columns
    final_cols = ['sku', 'name', 'description', 'brand', 'ean', 'category', 'price', 'stock', 'image_url', 'product_url', 'warranty']
    # If some column is entirely missing, create it to avoid KeyError
    for col in final_cols:
        if col not in df.columns:
            df[col] = np.nan
            
    df_final = df[final_cols]
    
    logger.info("Validating data...")
    valid_df, rejected_df = validate_feed(df_final)
    
    # Ensure output dir exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    logger.info(f"Exporting {len(valid_df)} valid products and {len(rejected_df)} rejected products...")
    valid_df.to_csv(OUTPUT_FEED, index=False, encoding='utf-8-sig', quoting=csv.QUOTE_MINIMAL)
    rejected_df.to_csv(OUTPUT_REJECTED, index=False, encoding='utf-8-sig', quoting=csv.QUOTE_MINIMAL)
    
    # Trigger Slack Alert
    send_slack_alert(len(valid_df), len(rejected_df))
    
    logger.info("✅ eMAG Feed generation complete!")

if __name__ == "__main__":
    main()
