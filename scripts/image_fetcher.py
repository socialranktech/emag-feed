import os
import sys
import pandas as pd
import requests
import concurrent.futures
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.config import SOH_FILE, BASE_DIR

OUTPUT_IMG_CSV = os.path.join(BASE_DIR, "input", "portwest_images.csv")

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

def check_url(url):
    try:
        response = requests.head(url, timeout=5)
        return url if response.status_code == 200 else None
    except:
        return None

def fetch_additional_images(base_url):
    if not isinstance(base_url, str) or not base_url.startswith("http"):
        return base_url, base_url
    
    # Generate potential additional image URLs
    base_no_ext = base_url.rsplit('.', 1)[0]
    ext = base_url.rsplit('.', 1)[1] if '.' in base_url else 'jpg'
    
    # We check _1 to _5
    candidates = [f"{base_no_ext}_{i}.{ext}" for i in range(1, 6)]
    
    valid_urls = [base_url]
    for c in candidates:
        if check_url(c):
            valid_urls.append(c)
            
    return base_url, ",".join(valid_urls)

def main():
    logging.info("Loading unique base images from SOH file...")
    df = pd.read_csv(SOH_FILE, encoding='utf-8-sig', usecols=['Image_Path'])
    unique_urls = df['Image_Path'].dropna().unique()
    logging.info(f"Found {len(unique_urls)} unique base images to process.")
    
    results = []
    
    logging.info("Pinging CloudFront for additional images (100 threads). This may take a few minutes...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
        future_to_url = {executor.submit(fetch_additional_images, url): url for url in unique_urls}
        
        count = 0
        for future in concurrent.futures.as_completed(future_to_url):
            base_url = future_to_url[future]
            try:
                b_url, all_urls = future.result()
                results.append({'base_image_url': b_url, 'all_image_urls': all_urls})
            except Exception as e:
                logging.error(f"Error processing {base_url}: {e}")
                results.append({'base_image_url': base_url, 'all_image_urls': base_url})
            
            count += 1
            if count % 200 == 0:
                logging.info(f"Processed {count}/{len(unique_urls)} base images...")
                
    # Save to CSV
    os.makedirs(os.path.dirname(OUTPUT_IMG_CSV), exist_ok=True)
    out_df = pd.DataFrame(results)
    out_df.to_csv(OUTPUT_IMG_CSV, index=False)
    logging.info(f"Successfully saved {len(out_df)} image mappings to {OUTPUT_IMG_CSV}")

if __name__ == "__main__":
    main()
