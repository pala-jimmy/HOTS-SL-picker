# Configuration settings for the HOTS SL Picker app
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask app configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hots-sl-picker-dev-key-change-in-production'
    
    # Google Sheets API configuration
    GOOGLE_SHEETS_ID = os.environ.get('GOOGLE_SHEETS_ID') or '1sguhYJxFn5_Qnj28wR4rKYkHIrH1_Etcv-KOzR-ht_M'
    GOOGLE_CREDENTIALS_FILE = os.environ.get('GOOGLE_CREDENTIALS_FILE') or 'config/credentials.json'
    
    # Database configuration (for user data)
    DATABASE_PATH = os.environ.get('DATABASE_PATH') or 'data/users.json'
    
    # App settings
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    HOST = os.environ.get('FLASK_HOST', '127.0.0.1')
    PORT = int(os.environ.get('FLASK_PORT', 5000))
