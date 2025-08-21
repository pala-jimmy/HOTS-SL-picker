"""
Google Sheets API integration for loading hero and map data
Supports both public access (CSV export) and authenticated API access
"""

import os
import json
import requests
import csv
from io import StringIO
from datetime import datetime, timedelta
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from config.config import Config

class GoogleSheetsAPI:
    """Handles all Google Sheets API operations"""
    
    def __init__(self):
        self.spreadsheet_id = Config.GOOGLE_SHEETS_ID
        self.service = None
        self.cache = {}
        self.cache_timestamp = None
        self.cache_duration = timedelta(minutes=5)  # Cache for 5 minutes
        self.use_public_access = True  # Try public access first
        
    def _get_csv_url(self, sheet_id, sheet_name=None):
        """Generate CSV export URL for public Google Sheets"""
        if sheet_name:
            # Map sheet names to their GIDs (sheet IDs within the spreadsheet)
            sheet_gids = {
                'Heroes': '0',           # Usually the first sheet
                'Database': '0',        # Main hero database (assuming first sheet)
                'Maps': '1318648727',   # From the URL you provided - this should be the Maps sheet
                'Sheet2': '1318648727', # Alternative name for the Maps sheet
                # Add more mappings as discovered
            }
            gid = sheet_gids.get(sheet_name, '0')
            return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        else:
            return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
    
    def _fetch_public_data(self, sheet_name):
        """Fetch data from public Google Sheet using CSV export"""
        try:
            csv_url = self._get_csv_url(self.spreadsheet_id, sheet_name)
            print(f"Attempting to fetch public data from: {csv_url}")
            
            response = requests.get(csv_url, timeout=10)
            response.raise_for_status()
            
            # Parse CSV data
            csv_data = StringIO(response.text)
            reader = csv.reader(csv_data)
            data = list(reader)
            
            print(f"Successfully fetched {len(data)} rows from {sheet_name}")
            return data
            
        except Exception as e:
            print(f"Error fetching public data for {sheet_name}: {e}")
            return None
        
    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            # Define the scope
            SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
            
            # Load credentials from the service account file
            if os.path.exists(Config.GOOGLE_CREDENTIALS_FILE):
                creds = Credentials.from_service_account_file(
                    Config.GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
            else:
                raise FileNotFoundError(f"Credentials file not found: {Config.GOOGLE_CREDENTIALS_FILE}")
                
            # Build the service
            self.service = build('sheets', 'v4', credentials=creds)
            return True
            
        except Exception as e:
            print(f"Authentication failed: {e}")
            return False
    
    def _is_cache_valid(self):
        """Check if cached data is still valid"""
        if not self.cache_timestamp:
            return False
        return datetime.now() - self.cache_timestamp < self.cache_duration
    
    def get_sheet_data(self, sheet_name, range_name='A:Z'):
        """Get data from a specific sheet"""
        cache_key = f"{sheet_name}_{range_name}"
        
        # Return cached data if valid
        if self._is_cache_valid() and cache_key in self.cache:
            print(f"Returning cached data for {sheet_name}")
            return self.cache[cache_key]
        
        # Try public access first
        if self.use_public_access:
            data = self._fetch_public_data(sheet_name)
            if data:
                # Cache the result
                self.cache[cache_key] = data
                self.cache_timestamp = datetime.now()
                return data
            else:
                print(f"Public access failed for {sheet_name}, trying authenticated access...")
        
        # Fall back to authenticated access
        if not self.service and not self._authenticate():
            print("Both public and authenticated access failed")
            return None
            
        try:
            # Call the Sheets API
            sheet = self.service.spreadsheets()
            result = sheet.values().get(
                spreadsheetId=self.spreadsheet_id,
                range=f"{sheet_name}!{range_name}"
            ).execute()
            
            values = result.get('values', [])
            
            # Cache the result
            self.cache[cache_key] = values
            self.cache_timestamp = datetime.now()
            
            print(f"Successfully fetched {len(values)} rows via API for {sheet_name}")
            return values
            
        except Exception as e:
            print(f"Error fetching sheet data via API: {e}")
            return None
    
    def get_heroes_data(self):
        """Get all heroes data from the spreadsheet (Database sheet)"""
        try:
            # Get data from the Database sheet (main hero data)
            raw_data = self.get_sheet_data('Database')
            if not raw_data:
                print("No data found in Database sheet")
                return []
            
            # Parse the data (assuming first row contains headers)
            headers = raw_data[0] if raw_data else []
            heroes = []
            
            print(f"Headers found: {headers}")
            print(f"Raw data preview (first 3 rows): {raw_data[:3] if raw_data else 'Empty'}")
            
            for row_idx, row in enumerate(raw_data[1:], start=2):
                if len(row) > 0 and any(cell.strip() for cell in row):  # Skip empty rows
                    hero = {}
                    
                    # Parse based on headers
                    for i, header in enumerate(headers):
                        value = row[i] if i < len(row) else ''
                        hero[header] = value.strip() if value else ''
                    
                    # Force Column B to be the Icon field (index 1)
                    if len(row) > 1:
                        icon_url = row[1].strip() if row[1] else ''
                        if icon_url:
                            hero['Icon'] = icon_url
                            print(f"Found icon URL for {hero.get('Name', 'Unknown')}: {icon_url}")
                    
                    # Only add heroes with a name
                    if hero.get('Name', '').strip():
                        # If no icon found in Column B or headers, generate HeroesProfile URL
                        if not hero.get('Icon', '').strip():
                            # Try alternative column names first
                            icon_fields = ['Icon', 'icon', 'Icon URL', 'IconURL', 'icon_url', 'Image', 'image']
                            for field in icon_fields:
                                if hero.get(field, '').strip():
                                    hero['Icon'] = hero[field]
                                    print(f"Found icon in field '{field}' for {hero.get('Name')}: {hero[field]}")
                                    break
                            
                            # If still no icon, generate HeroesProfile URL
                            if not hero.get('Icon', '').strip():
                                hero['Icon'] = self._generate_heroesprofile_icon_url(hero.get('Name'))
                                print(f"Generated HeroesProfile icon for {hero.get('Name')}: {hero['Icon']}")
                        
                        heroes.append(hero)
            
            print(f"Parsed {len(heroes)} heroes from Database sheet")
            if heroes:
                print(f"Sample hero: {heroes[0]}")
                # Check if heroes have icon data
                heroes_with_icons = sum(1 for hero in heroes if hero.get('Icon', '').strip())
                print(f"Heroes with icon URLs: {heroes_with_icons}/{len(heroes)}")
            
            # If no heroes found or no icons, add some test data
            if not heroes or heroes_with_icons == 0:
                print("Adding fallback test heroes with HeroesProfile icons...")
                test_heroes = [
                    # Tanks (13 heroes)
                    {'Name': 'Arthas', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/arthas.png'},
                    {'Name': 'Muradin', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/muradin.png'},
                    {'Name': 'Johanna', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/johanna.png'},
                    {'Name': 'Diablo', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/diablo.png'},
                    {'Name': 'E.T.C.', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/etc.png'},
                    {'Name': 'Garrosh', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/garrosh.png'},
                    {'Name': 'Mal\'Ganis', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/malganis.png'},
                    {'Name': 'Stitches', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/stitches.png'},
                    {'Name': 'Tyrael', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/tyrael.png'},
                    {'Name': 'Anub\'arak', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/anubarak.png'},
                    {'Name': 'Mei', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/mei.png'},
                    {'Name': 'Reinhardt', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/reinhardt.png'},
                    {'Name': 'Blaze', 'Role': 'Tank', 'Icon': 'https://www.heroesprofile.com/images/heroes/blaze.png'},
                    
                    # Bruisers
                    {'Name': 'Sonya', 'Role': 'Bruiser', 'Icon': 'https://www.heroesprofile.com/images/heroes/sonya.png'},
                    {'Name': 'Malthael', 'Role': 'Bruiser', 'Icon': 'https://www.heroesprofile.com/images/heroes/malthael.png'},
                    {'Name': 'Artanis', 'Role': 'Bruiser', 'Icon': 'https://www.heroesprofile.com/images/heroes/artanis.png'},
                    {'Name': 'Leoric', 'Role': 'Bruiser', 'Icon': 'https://www.heroesprofile.com/images/heroes/leoric.png'},
                    
                    # Healers
                    {'Name': 'Uther', 'Role': 'Healer', 'Icon': 'https://www.heroesprofile.com/images/heroes/uther.png'},
                    {'Name': 'Li Li', 'Role': 'Healer', 'Icon': 'https://www.heroesprofile.com/images/heroes/lili.png'},
                    {'Name': 'Rehgar', 'Role': 'Healer', 'Icon': 'https://www.heroesprofile.com/images/heroes/rehgar.png'},
                    {'Name': 'Malfurion', 'Role': 'Healer', 'Icon': 'https://www.heroesprofile.com/images/heroes/malfurion.png'},
                    
                    # Melee Assassins  
                    {'Name': 'Illidan', 'Role': 'Melee Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/illidan.png'},
                    {'Name': 'Thrall', 'Role': 'Melee Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/thrall.png'},
                    {'Name': 'Kerrigan', 'Role': 'Melee Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/kerrigan.png'},
                    {'Name': 'Zeratul', 'Role': 'Melee Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/zeratul.png'},
                    
                    # Ranged Mages
                    {'Name': 'Jaina', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/jaina.png'},
                    {'Name': 'Kael\'thas', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/kaelthas.png'},
                    {'Name': 'Li-Ming', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/liming.png'},
                    {'Name': 'Azmodan', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/azmodan.png'},
                    {'Name': 'Gul\'dan', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/guldan.png'},
                    {'Name': 'Chromie', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/chromie.png'},
                    {'Name': 'Nazeebo', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/nazeebo.png'},
                    {'Name': 'Sylvanas', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/sylvanas.png'},
                    
                    # Ranged AA
                    {'Name': 'Raynor', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/raynor.png'},
                    {'Name': 'Valla', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/valla.png'},
                    {'Name': 'Tychus', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/tychus.png'},
                    {'Name': 'Falstad', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/falstad.png'},
                    {'Name': 'Greymane', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/greymane.png'},
                    {'Name': 'Tracer', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/tracer.png'},
                    {'Name': 'Hanzo', 'Role': 'Ranged Assassin', 'Icon': 'https://www.heroesprofile.com/images/heroes/hanzo.png'},
                    
                    # Support
                    {'Name': 'Tassadar', 'Role': 'Support', 'Icon': 'https://www.heroesprofile.com/images/heroes/tassadar.png'},
                    {'Name': 'Tyrande', 'Role': 'Support', 'Icon': 'https://www.heroesprofile.com/images/heroes/tyrande.png'}
                ]
                
                if not heroes:
                    heroes = test_heroes
                else:
                    # Generate HeroesProfile URLs for existing heroes that don't have icons
                    for hero in heroes:
                        if not hero.get('Icon', '').strip():
                            hero['Icon'] = self._generate_heroesprofile_icon_url(hero.get('Name'))
                            print(f"Generated HeroesProfile icon for {hero.get('Name')}: {hero['Icon']}")
            
            return heroes
            
        except Exception as e:
            print(f"Error parsing heroes data: {e}")
            return []
    
    def _generate_heroesprofile_icon_url(self, hero_name):
        """Generate HeroesProfile.com icon URL for a hero name"""
        if not hero_name:
            return ''
        
        # Convert hero name to the format used by HeroesProfile
        # Examples: "Jaina" -> "jaina", "Li Li" -> "lili", "D.Va" -> "dva"
        formatted_name = hero_name.lower()
        
        # Remove common characters that don't appear in URLs
        formatted_name = formatted_name.replace(' ', '')  # Remove spaces
        formatted_name = formatted_name.replace('-', '')  # Remove hyphens  
        formatted_name = formatted_name.replace("'", '')  # Remove apostrophes
        formatted_name = formatted_name.replace('.', '')  # Remove periods
        formatted_name = formatted_name.replace(':', '')  # Remove colons
        
        # Special cases for heroes with unusual naming
        name_mappings = {
            'dva': 'dva',
            'lili': 'lili', 
            'ltmorales': 'ltmorales',
            'sgthammersergeanthammer': 'sgtHammer',
            'sgtHammer': 'sgtHammer',
            'thebutcher': 'thebutcher',
            'thelostmings': 'thelostmings',
            'chen': 'chen',
            'etc': 'etc',
            'etcetera': 'etc',
            'malganis': 'malganis',
            'anubarak': 'anubarak',
            'kaelthas': 'kaelthas',
            'kael': 'kaelthas'
        }
        
        final_name = name_mappings.get(formatted_name, formatted_name)
        return f'https://www.heroesprofile.com/images/heroes/{final_name}.png'
    
    def get_maps_data(self):
        """Get all maps data from the Maps sheet (column C) with fallback to Database sheet"""
        try:
            # First try to get data from the Maps sheet
            raw_data = self.get_sheet_data('Maps')
            if raw_data and len(raw_data) > 0:
                print(f"Raw Maps data preview: {raw_data[:5] if raw_data else 'Empty'}")
                
                # Assuming maps are in column C (index 2)
                maps = []
                
                for row_idx, row in enumerate(raw_data):
                    if len(row) > 2:  # Ensure column C exists
                        map_name = row[2].strip() if row[2] else ''
                        
                        # Skip headers and empty cells
                        if map_name and map_name.lower() not in ['map', 'maps', 'map name', 'mapname']:
                            maps.append({
                                'Name': map_name,
                                'Index': len(maps) + 1
                            })
                
                if maps:
                    print(f"Parsed {len(maps)} maps from Maps sheet")
                    print(f"Sample maps: {maps[:3]}")
                    return maps
            
            # Fallback: Extract unique maps from Database sheet (Strong_Maps and Weak_Maps columns)
            print("Maps sheet not available, trying to extract from Database sheet...")
            heroes_data = self.get_heroes_data()
            
            unique_maps = set()
            for hero in heroes_data:
                # Extract from Strong_Maps (column J)
                strong_maps = hero.get('Strong_Maps', '').split(',')
                for map_name in strong_maps:
                    map_name = map_name.strip()
                    if map_name:
                        unique_maps.add(map_name)
                
                # Extract from Weak_Maps (column K)
                weak_maps = hero.get('Weak_Maps', '').split(',')
                for map_name in weak_maps:
                    map_name = map_name.strip()
                    if map_name:
                        unique_maps.add(map_name)
            
            # Convert to list and sort
            maps = [{'Name': map_name, 'Index': i+1} for i, map_name in enumerate(sorted(unique_maps))]
            print(f"Extracted {len(maps)} unique maps from Database sheet")
            if maps:
                print(f"Sample maps: {maps[:3]}")
            
            return maps
            
        except Exception as e:
            print(f"Error parsing maps data: {e}")
            return []
    
    def get_all_map_names(self):
        """Get a simple list of all active map names"""
        try:
            maps_data = self.get_maps_data()
            map_names = [map_data['Name'] for map_data in maps_data if map_data.get('Name')]
            
            # If no maps found, return a fallback list for testing
            if not map_names:
                print("No maps found from data source, using fallback list")
                map_names = [
                    "Alterac Pass",
                    "Battlefield of Eternity", 
                    "Braxis Holdout",
                    "Cursed Hollow",
                    "Dragon Shire",
                    "Garden of Terror",
                    "Hanamura Temple",
                    "Infernal Shrines",
                    "Sky Temple",
                    "Tomb of the Spider Queen",
                    "Towers of Doom",
                    "Volskaya Foundry"
                ]
            
            return map_names
        except Exception as e:
            print(f"Error getting map names: {e}")
            # Return fallback list even on error
            return [
                "Alterac Pass",
                "Battlefield of Eternity", 
                "Braxis Holdout",
                "Cursed Hollow",
                "Dragon Shire",
                "Garden of Terror",
                "Hanamura Temple",
                "Infernal Shrines",
                "Sky Temple",
                "Tomb of the Spider Queen",
                "Towers of Doom",
                "Volskaya Foundry"
            ]
    
    def refresh_cache(self):
        """Force refresh of cached data"""
        self.cache.clear()
        self.cache_timestamp = None
        return self.get_heroes_data(), self.get_maps_data()
    
    def get_all_data(self):
        """Get both heroes and maps data"""
        heroes = self.get_heroes_data()
        maps = self.get_maps_data()
        return {
            'heroes': heroes,
            'maps': maps,
            'last_updated': datetime.now().isoformat()
        }
