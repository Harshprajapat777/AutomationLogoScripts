"""
Usage:
  python download_logos.py brands.csv output_folder
Example:
  python download_logos.py brands.csv logos
"""

import sys
import os
import pandas as pd
from icrawler.builtin import BingImageCrawler
from PIL import Image
import io
import re

def slugify(s):
    s = s.strip().lower()
    s = re.sub(r'[^a-z0-9\-_]+', '_', s)
    s = re.sub(r'_+', '_', s).strip('_')
    return s or "brand"

def download_logo_for_brand(brand, out_dir, num_images=1, timeout=30):
    safe_name = slugify(brand)
    brand_dir = os.path.join(out_dir, safe_name)
    os.makedirs(brand_dir, exist_ok=True)

    # Use BingImageCrawler to fetch image(s)
    crawler = BingImageCrawler(storage={'root_dir': brand_dir})
    # Query tweak: add "logo" to bias results toward logos
    query = f"{brand} logo"
    try:
        crawler.crawl(keyword=query, max_num=num_images)
    except Exception as e:
        print(f"[ERROR] crawling for '{brand}': {e}")
        return None

    # find the first image file downloaded
    files = sorted([f for f in os.listdir(brand_dir) if os.path.isfile(os.path.join(brand_dir, f))])
    if not files:
        print(f"[WARN] No images found for {brand}")
        return None

    original_path = os.path.join(brand_dir, files[0])
    # Convert / resize image to a clean square PNG (optional)
    try:
        with Image.open(original_path) as im:
            # convert mode if needed
            if im.mode not in ("RGBA", "RGB"):
                im = im.convert("RGBA")
            # make square by padding with transparent background
            max_side = max(im.width, im.height)
            new_im = Image.new("RGBA", (max_side, max_side), (255,255,255,0))
            paste_x = (max_side - im.width)//2
            paste_y = (max_side - im.height)//2
            new_im.paste(im, (paste_x, paste_y), im if im.mode=="RGBA" else None)
            # resize to 512x512 (you can change)
            final = new_im.resize((512,512), Image.LANCZOS)
            out_path = os.path.join(out_dir, f"{safe_name}.png")
            final.save(out_path, format="PNG")
    except Exception as e:
        print(f"[WARN] Image processing failed for {brand}, keeping original. Error: {e}")
        out_path = original_path

    # Optionally remove the brand_dir with raw images keeping only final PNG
    # Clean up raw files:
    try:
        for f in files:
            p = os.path.join(brand_dir, f)
            if os.path.exists(p):
                os.remove(p)
        # remove the empty folder
        os.rmdir(brand_dir)
    except Exception:
        pass

    return out_path

def main():
    if len(sys.argv) < 3:
        print("Usage: python download_logos.py brands.csv output_folder")
        sys.exit(1)

    csv_path = sys.argv[1]
    out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)

    df = pd.read_csv(csv_path)
    # Try to autodetect column with brand names
    col = None
    for candidate in ['brand','Brand','name','Name']:
        if candidate in df.columns:
            col = candidate
            break
    if col is None:
        # fallback to first column
        col = df.columns[0]

    results = []
    for idx, brand in enumerate(df[col].astype(str).dropna().unique(), 1):
        print(f"[{idx}/{len(df)}] Downloading logo for: {brand}")
        out_path = download_logo_for_brand(brand, out_dir, num_images=2)
        results.append({'brand': brand, 'logo_path': out_path})
    result_df = pd.DataFrame(results)
    result_csv = os.path.join(out_dir, "download_results.csv")
    result_df.to_csv(result_csv, index=False)
    print(f"Done. Results saved to {result_csv}")

if __name__ == "__main__":
    main()
