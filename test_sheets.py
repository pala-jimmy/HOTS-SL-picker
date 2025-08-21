#!/usr/bin/env python3
"""
Test Google Sheets public access
"""

import requests
import csv
from io import StringIO

def test_public_access():
    # Test the URL you provided
    spreadsheet_id = "1sguhYJxFn5_Qnj28wR4rKYkHIrH1_Etcv-KOzR-ht_M"
    
    # Try different GIDs
    test_urls = [
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid=0",
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid=1318648727",
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv",
    ]
    
    for i, url in enumerate(test_urls):
        print(f"\n--- Testing URL {i+1} ---")
        print(f"URL: {url}")
        
        try:
            response = requests.get(url, timeout=10)
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                # Parse CSV
                csv_data = StringIO(response.text)
                reader = csv.reader(csv_data)
                rows = list(reader)
                
                print(f"Found {len(rows)} rows")
                if rows:
                    print("Headers:", rows[0])
                    if len(rows) > 1:
                        print("First data row:", rows[1])
                        
                # Look for hero-like data
                hero_indicators = ['name', 'hero', 'role', 'tank', 'assassin', 'healer']
                headers = [str(h).lower() for h in rows[0]] if rows else []
                has_hero_data = any(indicator in ' '.join(headers) for indicator in hero_indicators)
                print(f"Looks like hero data: {has_hero_data}")
                
            else:
                print(f"Error response: {response.text[:200]}")
                
        except Exception as e:
            print(f"Exception: {e}")

if __name__ == "__main__":
    test_public_access()
