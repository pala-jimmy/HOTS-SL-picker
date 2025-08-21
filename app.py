"""
Heroes of the Storm - Storm League Picker
Main Flask application entry point
"""

from flask import Flask
from flask_login import LoginManager
from config.config import Config
import os

def create_app():
    """Application factory pattern"""
    app = Flask(__name__, 
                template_folder='app/frontend/templates',
                static_folder='app/frontend/static')
    
    # Load configuration
    app.config.from_object(Config)
    
    # Initialize extensions
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.backend.user_manager import UserManager
        user_manager = UserManager()
        return user_manager.get_user(user_id)
    
    # Register blueprints
    from app.frontend.routes import main_bp
    from app.frontend.auth_routes import auth_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    # Ensure data directory exists
    os.makedirs('data', exist_ok=True)
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])
