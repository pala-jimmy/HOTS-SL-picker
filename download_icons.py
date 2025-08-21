"""
Hero Icon Downloader - Download and store hero icons locally
Run this script to download hero icons from your Google Sheets database
and store them locally for better performance and reliability.
"""

import os
import requests
import time
from pathlib import Path
from app.backend.google_sheets_api import GoogleSheetsAPI

def normalize_filename(hero_name):
    """Convert hero name to valid filename"""
    return hero_name.lower().replace("'", "").replace(".", "").replace(" ", "-").replace(":", "")

def download_hero_icons():
    """Download all hero icons from the database"""
    # Create icons directory
    icons_dir = Path("app/frontend/static/images/heroes")
    icons_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 Created icons directory: {icons_dir}")
    
    # Initialize Google Sheets API
    sheets_api = GoogleSheetsAPI()
    
    # Get hero icons from database
    print("🔍 Fetching hero icons from Google Sheets...")
    hero_icons = sheets_api.get_hero_icons()
    
    if not hero_icons:
        print("❌ No hero icons found in database")
        return
    
    print(f"📊 Found {len(hero_icons)} heroes with icons")
    
    success_count = 0
    failed_count = 0
    
    for hero_name, icon_url in hero_icons.items():
        try:
            # Generate filename
            filename = normalize_filename(hero_name) + ".png"
            filepath = icons_dir / filename
            
            # Skip if already exists
            if filepath.exists():
                print(f"⏭️  Skipping {hero_name} (already exists)")
                continue
            
            print(f"⬇️  Downloading {hero_name}...")
            
            # Download the image
            response = requests.get(icon_url, timeout=10, stream=True)
            response.raise_for_status()
            
            # Save the image
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"✅ Saved: {filename}")
            success_count += 1
            
            # Be nice to the server
            time.sleep(0.5)
            
        except Exception as e:
            print(f"❌ Failed to download {hero_name}: {e}")
            failed_count += 1
            continue
    
    print(f"\n📈 Download Summary:")
    print(f"   ✅ Success: {success_count}")
    print(f"   ❌ Failed: {failed_count}")
    print(f"   📁 Icons saved to: {icons_dir.absolute()}")
    
    # Generate manifest file for reference
    manifest_path = icons_dir / "manifest.json"
    manifest = {
        "downloaded_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_icons": success_count,
        "icons": {
            hero_name: normalize_filename(hero_name) + ".png" 
            for hero_name in hero_icons.keys()
        }
    }
    
    import json
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"📋 Manifest saved to: {manifest_path}")

def verify_local_icons():
    """Verify which icons are available locally"""
    icons_dir = Path("app/frontend/static/images/heroes")
    
    if not icons_dir.exists():
        print(f"❌ Icons directory doesn't exist: {icons_dir}")
        return
    
    # Get all PNG files
    icon_files = list(icons_dir.glob("*.png"))
    print(f"📁 Found {len(icon_files)} local icon files:")
    
    for icon_file in icon_files:
        size = icon_file.stat().st_size
        print(f"   📄 {icon_file.name} ({size:,} bytes)")

def clean_icon_cache():
    """Remove all downloaded icons (for testing)"""
    icons_dir = Path("app/frontend/static/images/heroes")
    
    if not icons_dir.exists():
        print("❌ Icons directory doesn't exist")
        return
    
    icon_files = list(icons_dir.glob("*.png"))
    manifest_files = list(icons_dir.glob("*.json"))
    
    total_files = len(icon_files) + len(manifest_files)
    
    if total_files == 0:
        print("✅ No files to clean")
        return
    
    response = input(f"🗑️  Delete {total_files} files? (y/N): ")
    if response.lower() != 'y':
        print("❌ Cancelled")
        return
    
    for file in icon_files + manifest_files:
        file.unlink()
        print(f"🗑️  Deleted: {file.name}")
    
    print(f"✅ Cleaned {total_files} files")

if __name__ == "__main__":
    print("🎮 HOTS Hero Icon Manager")
    print("=" * 40)
    
    while True:
        print("\nOptions:")
        print("1. Download hero icons from database")
        print("2. Verify local icons")
        print("3. Clean icon cache")
        print("4. Exit")
        
        choice = input("\nChoose an option (1-4): ").strip()
        
        if choice == "1":
            download_hero_icons()
        elif choice == "2":
            verify_local_icons()
        elif choice == "3":
            clean_icon_cache()
        elif choice == "4":
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice")
