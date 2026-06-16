import os
import yaml

# Base Directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPPLIER_DOCS_DIR = os.path.join(BASE_DIR, "supplier-documents")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# Input Files
SOH_FILE = os.path.join(SUPPLIER_DOCS_DIR, "sohRO.csv")
DESC_FILE = os.path.join(SUPPLIER_DOCS_DIR, "descRO (1).csv")
PRICE_FILE = os.path.join(SUPPLIER_DOCS_DIR, "Portwest_PriceList_AR_20260616.csv")

# Output Files
OUTPUT_FEED = os.path.join(OUTPUT_DIR, "emag_feed.csv")
OUTPUT_REJECTED = os.path.join(OUTPUT_DIR, "rejected_products.csv")

# Logs Directory
LOGS_DIR = os.path.join(BASE_DIR, "logs")

# Load configuration from YAML
with open(os.path.join(BASE_DIR, "config.yaml"), 'r', encoding='utf-8') as f:
    config_data = yaml.safe_load(f)

# Constants
BRAND_NAME = config_data.get('settings', {}).get('brand_name', 'Portwest')
MIN_STOCK_BUFFER = config_data.get('settings', {}).get('min_stock_buffer', 5)

# eMAG Category Mappings
CATEGORY_MAPPING = config_data.get('categories', {})
