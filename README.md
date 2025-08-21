# Heroes of the Storm - Storm League Picker

A sophisticated web application designed to optimize hero picks during Heroes of the Storm Storm League drafting phase. This tool provides data-driven suggestions based on team synergies, map advantages, and counter-picks in real-time.

## 🎮 Features

### Core Functionality
- **Real-time Picking Phase**: Simulates the exact Storm League picking order
- **Map-specific Recommendations**: +20/-20 point scoring based on hero-map synergies
- **Team Synergy Analysis**: +10 points for each synergy with already picked heroes
- **Counter-pick Intelligence**: -10 points for heroes weak against enemy picks
- **Undo Functionality**: Revert the last action during picking phase
- **Role Balance**: Smart suggestions based on team composition needs

### User Features
- **Personal Preferences**: Save up to 10 favorite heroes and 10 ban preferences
- **User Authentication**: Secure account system with Flask-Login
- **Live Data Refresh**: Reload hero and map data from Google Sheets on demand
- **Responsive Design**: Works on desktop and mobile devices

### Technical Features
- **Google Sheets Integration**: Real-time data loading from online spreadsheet
- **Caching System**: Intelligent data caching to minimize API calls
- **REST API**: Full API for all game operations
- **Modern UI**: HOTS/Blizzard-inspired design with smooth animations

## 🏗️ Project Structure

```
Heroes of the Storm - SL Picker/
├── app/
│   ├── backend/                 # Data handling and API integration
│   │   ├── __init__.py
│   │   ├── google_sheets_api.py # Google Sheets API integration
│   │   └── user_manager.py      # User authentication and data
│   ├── business_logic/          # Game rules and scoring
│   │   ├── __init__.py
│   │   ├── picking_phase.py     # Picking phase workflow
│   │   └── hero_scorer.py       # Scoring algorithm
│   ├── frontend/                # UI and templates
│   │   ├── templates/           # HTML templates
│   │   │   ├── base.html
│   │   │   ├── index.html
│   │   │   ├── picker.html
│   │   │   ├── login.html
│   │   │   └── register.html
│   │   ├── static/              # Static assets
│   │   │   ├── css/
│   │   │   │   └── style.css    # HOTS-inspired styling
│   │   │   ├── js/
│   │   │   │   ├── app.js       # Main app functionality
│   │   │   │   └── picker.js    # Hero picker logic
│   │   │   └── images/          # Hero icons and assets
│   │   ├── routes.py            # Main application routes
│   │   └── auth_routes.py       # Authentication routes
│   └── __init__.py
├── config/
│   ├── config.py                # Application configuration
│   └── credentials.json         # Google API credentials (create this)
├── data/
│   └── users.json              # User data storage (auto-created)
├── venv/                       # Virtual environment
├── app.py                      # Application entry point
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
└── README.md                  # This file
```

## 🚀 Quick Setup

### Prerequisites
- Python 3.8 or higher
- Google Account (for Sheets API access)
- Git

### 1. Clone the Repository
```bash
git clone https://github.com/pala-jimmy/HOTS-SL-picker.git
cd "Heroes of the Storm - SL Picker"
```

### 2. Set Up Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Google Sheets API

#### A. Create Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Sheets API
4. Create credentials (Service Account)
5. Download the JSON credentials file
6. Save it as `config/credentials.json`

#### B. Share Your Spreadsheet
1. Open your Google Sheet: [HOTS Data Sheet](https://docs.google.com/spreadsheets/d/1sguhYJxFn5_Qnj28wR4rKYkHIrH1_Etcv-KOzR-ht_M/edit)
2. Click "Share" button
3. Add the service account email (found in your credentials.json file)
4. Give it "Viewer" permissions

### 5. Configure Environment
```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your settings
# Update GOOGLE_SHEETS_ID if using a different spreadsheet
```

### 6. Run the Application
```bash
python app.py
```

The application will be available at `http://127.0.0.1:5000`

## 📊 Data Format

### Google Sheets Structure

Your spreadsheet should have two main sheets:

#### Heroes Sheet
Required columns:
- `Name`: Hero name
- `Role`: Tank, Bruiser, Healer, Support, Melee Assassin, Ranged Assassin
- `Strong_Maps`: Comma-separated list of maps where hero is strong
- `Weak_Maps`: Comma-separated list of maps where hero is weak
- `Strong_With`: Comma-separated list of heroes this hero synergizes with
- `Strong_Against`: Comma-separated list of heroes this hero counters
- `Weak_Against`: Comma-separated list of heroes that counter this hero
- `Icon`: (Optional) URL or path to hero icon

#### Maps Sheet
Required columns:
- `Name`: Map name

## 🎯 How to Use

### Starting a Game
1. Navigate to the Picker page
2. Select a map from the dropdown
3. Choose which team picks first
4. Click "Start Game"

### During Picking Phase
1. The app shows whose turn it is (your team or enemy team)
2. For your team's turns, click on a hero to select them
3. Use the search and role filters to find heroes quickly
4. View suggestions (highlighted in yellow) for optimal picks
5. Use the Undo button to revert mistakes

### Scoring System
- **Map Advantage**: +20 points for heroes strong on selected map
- **Map Disadvantage**: -20 points for heroes weak on selected map
- **Team Synergy**: +10 points for each synergy with picked heroes
- **Enemy Counter**: +10 points for countering enemy heroes
- **Enemy Advantage**: -10 points if enemy heroes counter this hero
- **User Preferences**: +15 for favorites, -25 for ban preferences
- **Role Balance**: Bonus for needed roles, penalty for duplicates

### User Accounts
- Register for a free account to save preferences
- Set up to 10 favorite heroes and 10 ban preferences
- Preferences influence the scoring algorithm

## 🔧 API Reference

### Game Management
- `POST /api/game/start` - Start new picking phase
- `GET /api/game/state` - Get current game state
- `POST /api/game/select` - Select hero for current action
- `POST /api/game/undo` - Undo last action

### Data Management
- `GET /api/data/heroes` - Get all heroes data
- `GET /api/data/maps` - Get all maps data
- `POST /api/data/refresh` - Refresh data from Google Sheets
- `GET /api/suggestions` - Get hero suggestions for current state

### User Management
- `POST /auth/register` - Register new user
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/status` - Check authentication status
- `GET/POST /api/user/preferences` - Manage user preferences

## 🔒 Security Notes

- User passwords are hashed using SHA-256
- Google Sheets access is read-only through service account
- Session management handled by Flask-Login
- No sensitive data stored in browser

## 🚀 Deployment

### Local Network Access
To run on your local network (accessible from other devices):

1. Update `config/config.py`:
   ```python
   HOST = '0.0.0.0'  # Listen on all interfaces
   ```

2. Run the application:
   ```bash
   python app.py
   ```

3. Access from other devices using your computer's IP address:
   ```
   http://YOUR_IP_ADDRESS:5000
   ```

### Production Deployment
For production deployment, consider:

- Use a proper WSGI server (Gunicorn, uWSGI)
- Set up a reverse proxy (Nginx)
- Use environment variables for configuration
- Implement proper logging
- Use a real database instead of JSON files
- Enable HTTPS

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📝 License

This project is open source and available under the MIT License.

## 🐛 Troubleshooting

### Common Issues

**Import Errors**: The import errors shown in the IDE are normal during initial setup. They will resolve once you run the application.

**Google Sheets Access**: Ensure your service account has access to the spreadsheet and the Google Sheets API is enabled.

**Port Already in Use**: Change the port in `config/config.py` if 5000 is already in use.

**Data Not Loading**: Check your Google Sheets ID and credentials file path.

### Getting Help

1. Check the console for error messages
2. Verify your Google Sheets setup
3. Ensure all dependencies are installed
4. Check file permissions for the data directory

## 🎮 Heroes of the Storm Resources

- [Official HOTS Website](https://heroesofthestorm.com/)
- [Heroes Profile](https://heroesprofile.com/) - Statistics and builds
- [HOTS Logs](https://www.hotslogs.com/) - Match data and analytics

---

**Happy Picking!** ⚡🎯

*May your drafts be ever in your favor!*
