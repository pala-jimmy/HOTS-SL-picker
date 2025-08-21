"""
Main application routes
"""

from flask import Blueprint, render_template, request, jsonify, session
from flask_login import login_required, current_user
from app.backend.google_sheets_api import GoogleSheetsAPI
from app.backend.user_manager import UserManager
from app.business_logic.picking_phase import PickingPhase, Team, PhaseType
from app.business_logic.hero_scorer import HeroScorer

main_bp = Blueprint('main', __name__)

# Global instances (in production, consider using application context)
sheets_api = GoogleSheetsAPI()
user_manager = UserManager()
current_game = None
hero_scorer = None

@main_bp.route('/')
def index():
    """Main application page"""
    return render_template('index.html')

@main_bp.route('/picker')
def picker():
    """Hero picker interface"""
    return render_template('picker.html')

@main_bp.route('/api/debug/sheets')
def debug_sheets():
    """Debug Google Sheets access"""
    try:
        # Test direct URL access
        import requests
        spreadsheet_id = "1sguhYJxFn5_Qnj28wR4rKYkHIrH1_Etcv-KOzR-ht_M"
        
        results = {}
        
        # Test different URLs
        test_urls = {
            'gid_0': f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid=0",
            'gid_1318648727': f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid=1318648727",
            'no_gid': f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv",
        }
        
        for name, url in test_urls.items():
            try:
                response = requests.get(url, timeout=10)
                results[name] = {
                    'status_code': response.status_code,
                    'content_length': len(response.text),
                    'first_100_chars': response.text[:100],
                    'error': None
                }
            except Exception as e:
                results[name] = {
                    'status_code': None,
                    'content_length': 0,
                    'first_100_chars': '',
                    'error': str(e)
                }
        
        # Test our API
        api_results = {}
        try:
            heroes = sheets_api.get_heroes_data()
            api_results['heroes'] = {
                'count': len(heroes) if heroes else 0,
                'sample': heroes[0] if heroes else None,
                'error': None
            }
        except Exception as e:
            api_results['heroes'] = {
                'count': 0,
                'sample': None,
                'error': str(e)
            }
        
        try:
            maps = sheets_api.get_maps_data()
            api_results['maps'] = {
                'count': len(maps) if maps else 0,
                'sample': maps[0] if maps else None,
                'error': None
            }
        except Exception as e:
            api_results['maps'] = {
                'count': 0,
                'sample': None,
                'error': str(e)
            }
        
        return jsonify({
            'success': True,
            'direct_urls': results,
            'api_results': api_results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@main_bp.route('/api/debug/heroes')
def debug_heroes():
    """Debug heroes data and icon URLs"""
    try:
        heroes = sheets_api.get_heroes_data()
        
        # Analyze hero icon data
        icon_stats = {
            'total_heroes': len(heroes),
            'heroes_with_icons': 0,
            'heroes_without_icons': 0,
            'sample_heroes_with_icons': [],
            'sample_heroes_without_icons': []
        }
        
        for hero in heroes[:10]:  # Check first 10 heroes
            has_icon = bool(hero.get('Icon', '').strip())
            if has_icon:
                icon_stats['heroes_with_icons'] += 1
                icon_stats['sample_heroes_with_icons'].append({
                    'name': hero.get('Name', 'Unknown'),
                    'icon_url': hero.get('Icon', ''),
                    'role': hero.get('Role', 'Unknown')
                })
            else:
                icon_stats['heroes_without_icons'] += 1
                icon_stats['sample_heroes_without_icons'].append({
                    'name': hero.get('Name', 'Unknown'),
                    'role': hero.get('Role', 'Unknown'),
                    'available_fields': list(hero.keys())
                })
        
        return jsonify({
            'success': True,
            'icon_stats': icon_stats,
            'first_hero_full_data': heroes[0] if heroes else None
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@main_bp.route('/api/data/refresh', methods=['POST'])
def refresh_data():
    """Refresh data from Google Sheets"""
    try:
        global hero_scorer
        data = sheets_api.get_all_data()
        
        if data['heroes'] and data['maps']:
            # Update global hero scorer
            hero_scorer = HeroScorer(data['heroes'], data['maps'])
            return jsonify({
                'success': True,
                'message': 'Data refreshed successfully',
                'heroes_count': len(data['heroes']),
                'maps_count': len(data['maps']),
                'last_updated': data['last_updated']
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to load data from Google Sheets'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error refreshing data: {str(e)}'
        }), 500

@main_bp.route('/api/data/heroes')
def get_heroes():
    """Get heroes data"""
    try:
        heroes = sheets_api.get_heroes_data()
        return jsonify({
            'success': True,
            'heroes': heroes
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error loading heroes: {str(e)}'
        }), 500

@main_bp.route('/api/data/maps')
def get_maps():
    """Get maps data"""
    try:
        print("Getting maps data...")
        maps = sheets_api.get_maps_data()
        map_names = sheets_api.get_all_map_names()
        print(f"Found {len(maps)} maps, {len(map_names)} map names")
        
        return jsonify({
            'success': True,
            'maps': maps,
            'map_names': map_names,  # Simple list for dropdown
            'count': len(maps)
        })
    except Exception as e:
        print(f"Error in get_maps: {e}")
        return jsonify({
            'success': False,
            'message': f'Error loading maps: {str(e)}'
        }), 500

@main_bp.route('/api/game/start', methods=['POST'])
def start_game():
    """Start a new picking phase"""
    try:
        global current_game, hero_scorer
        
        data = request.get_json()
        team1_first = data.get('team1_first', True)
        selected_map = data.get('selected_map')
        
        # Initialize game
        current_game = PickingPhase(team1_first)
        if selected_map:
            current_game.set_map(selected_map)
        
        # Ensure hero scorer is initialized
        if not hero_scorer:
            game_data = sheets_api.get_all_data()
            hero_scorer = HeroScorer(game_data['heroes'], game_data['maps'])
        
        return jsonify({
            'success': True,
            'game_state': current_game.get_game_state()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error starting game: {str(e)}'
        }), 500

@main_bp.route('/api/game/state')
def get_game_state():
    """Get current game state"""
    try:
        global current_game
        
        if not current_game:
            return jsonify({
                'success': False,
                'message': 'No active game'
            }), 400
        
        return jsonify({
            'success': True,
            'game_state': current_game.get_game_state()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error getting game state: {str(e)}'
        }), 500

@main_bp.route('/api/game/select', methods=['POST'])
def select_hero():
    """Select a hero for current action"""
    try:
        global current_game
        
        if not current_game:
            return jsonify({
                'success': False,
                'message': 'No active game'
            }), 400
        
        data = request.get_json()
        hero_name = data.get('hero_name')
        
        if not hero_name:
            return jsonify({
                'success': False,
                'message': 'Hero name is required'
            }), 400
        
        success, message = current_game.select_hero(hero_name)
        
        return jsonify({
            'success': success,
            'message': message,
            'game_state': current_game.get_game_state()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error selecting hero: {str(e)}'
        }), 500

@main_bp.route('/api/game/undo', methods=['POST'])
def undo_action():
    """Undo last action"""
    try:
        global current_game
        
        if not current_game:
            return jsonify({
                'success': False,
                'message': 'No active game'
            }), 400
        
        success, message = current_game.undo_last_action()
        
        return jsonify({
            'success': success,
            'message': message,
            'game_state': current_game.get_game_state()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error undoing action: {str(e)}'
        }), 500

@main_bp.route('/api/suggestions')
def get_suggestions():
    """Get hero suggestions for current game state"""
    try:
        global current_game, hero_scorer
        
        if not current_game or not hero_scorer:
            return jsonify({
                'success': False,
                'message': 'No active game or scorer not initialized'
            }), 400
        
        # Get available heroes (not banned or picked)
        all_heroes = [hero['Name'] for hero in sheets_api.get_heroes_data() if 'Name' in hero]
        available_heroes = [h for h in all_heroes 
                          if h not in current_game.banned_heroes 
                          and h not in current_game.picked_heroes]
        
        # Get user preferences if logged in
        user_favorites = []
        user_bans = []
        if current_user.is_authenticated:
            prefs = user_manager.get_user_preferences(current_user.username)
            if prefs:
                user_favorites = prefs['favorite_heroes']
                user_bans = prefs['ban_preferences']
        
        # Get current action to determine if we're picking for team1
        current_action = current_game.get_current_action()
        if current_action and current_action[0] == Team.TEAM1 and current_action[1] == PhaseType.PICK:
            # Only show suggestions for team1 picks
            suggestions = hero_scorer.get_hero_suggestions(
                available_heroes=available_heroes,
                selected_map=current_game.selected_map,
                team_picks=[p for p in current_game.team1_picks if p],
                enemy_picks=[p for p in current_game.team2_picks if p],
                user_favorites=user_favorites,
                user_bans=user_bans,
                limit=15
            )
        else:
            suggestions = []
        
        return jsonify({
            'success': True,
            'suggestions': suggestions,
            'available_heroes': available_heroes
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error getting suggestions: {str(e)}'
        }), 500

@main_bp.route('/api/user/preferences', methods=['GET', 'POST'])
@login_required
def user_preferences():
    """Get or update user preferences"""
    try:
        if request.method == 'GET':
            prefs = user_manager.get_user_preferences(current_user.username)
            return jsonify({
                'success': True,
                'preferences': prefs or {'favorite_heroes': [], 'ban_preferences': []}
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            favorite_heroes = data.get('favorite_heroes', [])
            ban_preferences = data.get('ban_preferences', [])
            
            success, message = user_manager.update_user_preferences(
                current_user.username, 
                favorite_heroes, 
                ban_preferences
            )
            
            return jsonify({
                'success': success,
                'message': message
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error handling preferences: {str(e)}'
        }), 500
