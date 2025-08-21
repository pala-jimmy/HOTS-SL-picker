"""
User management system for handling authentication and user data
"""

import json
import os
import hashlib
from datetime import datetime
from flask_login import UserMixin
from config.config import Config

class User(UserMixin):
    """User class for Flask-Login"""
    
    def __init__(self, username, password_hash=None, favorite_heroes=None, ban_preferences=None):
        self.id = username
        self.username = username
        self.password_hash = password_hash
        self.favorite_heroes = favorite_heroes or []
        self.ban_preferences = ban_preferences or []
        self.created_at = datetime.now().isoformat()
    
    def check_password(self, password):
        """Check if provided password matches the stored hash"""
        return self.password_hash == self._hash_password(password)
    
    @staticmethod
    def _hash_password(password):
        """Hash a password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def set_password(self, password):
        """Set user password (hashed)"""
        self.password_hash = self._hash_password(password)
    
    def to_dict(self):
        """Convert user to dictionary for JSON storage"""
        return {
            'username': self.username,
            'password_hash': self.password_hash,
            'favorite_heroes': self.favorite_heroes,
            'ban_preferences': self.ban_preferences,
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create user from dictionary"""
        user = cls(
            username=data['username'],
            password_hash=data.get('password_hash'),
            favorite_heroes=data.get('favorite_heroes', []),
            ban_preferences=data.get('ban_preferences', [])
        )
        user.created_at = data.get('created_at', datetime.now().isoformat())
        return user

class UserManager:
    """Manages user data storage and retrieval"""
    
    def __init__(self):
        self.db_path = Config.DATABASE_PATH
        self._ensure_db_exists()
    
    def _ensure_db_exists(self):
        """Create database file if it doesn't exist"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        if not os.path.exists(self.db_path):
            with open(self.db_path, 'w') as f:
                json.dump({}, f)
    
    def _load_users(self):
        """Load users from JSON file"""
        try:
            with open(self.db_path, 'r') as f:
                data = json.load(f)
                return {username: User.from_dict(user_data) 
                       for username, user_data in data.items()}
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _save_users(self, users):
        """Save users to JSON file"""
        data = {username: user.to_dict() for username, user in users.items()}
        with open(self.db_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def get_user(self, username):
        """Get user by username"""
        users = self._load_users()
        return users.get(username)
    
    def create_user(self, username, password):
        """Create a new user"""
        users = self._load_users()
        
        # Check if user already exists
        if username in users:
            return None, "User already exists"
        
        # Validate input
        if not username or not password:
            return None, "Username and password are required"
        
        if len(username) < 3:
            return None, "Username must be at least 3 characters long"
        
        if len(password) < 6:
            return None, "Password must be at least 6 characters long"
        
        # Create new user
        user = User(username)
        user.set_password(password)
        
        # Save to database
        users[username] = user
        self._save_users(users)
        
        return user, "User created successfully"
    
    def authenticate_user(self, username, password):
        """Authenticate user with username and password"""
        user = self.get_user(username)
        if user and user.check_password(password):
            return user
        return None
    
    def update_user_preferences(self, username, favorite_heroes=None, ban_preferences=None):
        """Update user's hero preferences"""
        users = self._load_users()
        
        if username not in users:
            return False, "User not found"
        
        user = users[username]
        
        if favorite_heroes is not None:
            # Limit to 10 favorite heroes
            user.favorite_heroes = favorite_heroes[:10]
        
        if ban_preferences is not None:
            # Limit to 10 ban preferences
            user.ban_preferences = ban_preferences[:10]
        
        self._save_users(users)
        return True, "Preferences updated successfully"
    
    def get_user_preferences(self, username):
        """Get user's preferences"""
        user = self.get_user(username)
        if user:
            return {
                'favorite_heroes': user.favorite_heroes,
                'ban_preferences': user.ban_preferences
            }
        return None
