"""
Scoring and suggestion algorithm for hero recommendations
"""

from typing import List, Dict, Optional, Set
from .picking_phase import Role

class HeroScorer:
    """Calculates hero scores based on various factors"""
    
    def __init__(self, heroes_data: List[Dict], maps_data: List[Dict]):
        self.heroes_data = {hero['Name']: hero for hero in heroes_data if 'Name' in hero}
        self.maps_data = {map_data['Name']: map_data for map_data in maps_data if 'Name' in map_data}
        
        # Scoring weights
        self.MAP_ADVANTAGE_POINTS = 20
        self.MAP_DISADVANTAGE_POINTS = -20
        self.SYNERGY_POINTS = 10
        self.COUNTER_POINTS = -10
        
    def calculate_hero_score(self, 
                           hero_name: str, 
                           selected_map: Optional[str] = None,
                           team_picks: List[str] = None,
                           enemy_picks: List[str] = None,
                           user_favorites: List[str] = None,
                           user_bans: List[str] = None) -> Dict:
        """Calculate a comprehensive score for a hero"""
        
        if hero_name not in self.heroes_data:
            return {'total_score': 0, 'breakdown': {}, 'error': 'Hero not found'}
        
        hero = self.heroes_data[hero_name]
        team_picks = team_picks or []
        enemy_picks = enemy_picks or []
        user_favorites = user_favorites or []
        user_bans = user_bans or []
        
        score_breakdown = {}
        total_score = 0
        
        # Base score
        score_breakdown['base'] = 0
        
        # Map advantage/disadvantage
        if selected_map and selected_map in self.maps_data:
            map_score = self._calculate_map_score(hero, selected_map)
            score_breakdown['map'] = map_score
            total_score += map_score
        
        # Team synergy
        synergy_score = self._calculate_synergy_score(hero, team_picks)
        score_breakdown['synergy'] = synergy_score
        total_score += synergy_score
        
        # Enemy counters
        counter_score = self._calculate_counter_score(hero, enemy_picks)
        score_breakdown['counters'] = counter_score
        total_score += counter_score
        
        # User preferences
        preference_score = self._calculate_preference_score(hero_name, user_favorites, user_bans)
        score_breakdown['preferences'] = preference_score
        total_score += preference_score
        
        # Role balance (bonus for needed roles)
        role_score = self._calculate_role_balance_score(hero, team_picks)
        score_breakdown['role_balance'] = role_score
        total_score += role_score
        
        return {
            'hero_name': hero_name,
            'total_score': total_score,
            'breakdown': score_breakdown,
            'role': hero.get('Role', 'Unknown')
        }
    
    def _calculate_map_score(self, hero: Dict, map_name: str) -> int:
        """Calculate score based on map strength/weakness"""
        # Check if hero is strong on this map (column J - Strong_Maps)
        strong_maps = hero.get('Strong_Maps', '').split(',')
        weak_maps = hero.get('Weak_Maps', '').split(',')
        
        # Clean up map names (remove whitespace and handle empty strings)
        strong_maps = [m.strip() for m in strong_maps if m.strip()]
        weak_maps = [m.strip() for m in weak_maps if m.strip()]
        
        if map_name in strong_maps:
            return self.MAP_ADVANTAGE_POINTS
        elif map_name in weak_maps:
            return self.MAP_DISADVANTAGE_POINTS
        
        return 0
    
    def _calculate_synergy_score(self, hero: Dict, team_picks: List[str]) -> int:
        """Calculate score based on synergy with team picks"""
        if not team_picks:
            return 0
        
        synergy_score = 0
        # Use comma delimiter for Strong_With field
        hero_synergies = hero.get('Strong_With', '').split(',')
        hero_synergies = [s.strip() for s in hero_synergies if s.strip()]
        
        # Check each team pick for synergy
        for picked_hero in team_picks:
            if picked_hero and picked_hero in hero_synergies:
                synergy_score += self.SYNERGY_POINTS
        
        return synergy_score
    
    def _calculate_counter_score(self, hero: Dict, enemy_picks: List[str]) -> int:
        """Calculate score based on effectiveness against enemy picks"""
        if not enemy_picks:
            return 0
        
        counter_score = 0
        # Use comma delimiter for Strong_Against and Weak_Against fields
        hero_counters = hero.get('Strong_Against', '').split(',')
        hero_weaknesses = hero.get('Weak_Against', '').split(',')
        
        hero_counters = [c.strip() for c in hero_counters if c.strip()]
        hero_weaknesses = [w.strip() for w in hero_weaknesses if w.strip()]
        
        # Check each enemy pick
        for enemy_hero in enemy_picks:
            if enemy_hero:
                if enemy_hero in hero_counters:
                    counter_score += abs(self.COUNTER_POINTS)  # Positive for countering enemies
                elif enemy_hero in hero_weaknesses:
                    counter_score += self.COUNTER_POINTS  # Negative for being countered
        
        return counter_score
    
    def _calculate_preference_score(self, hero_name: str, favorites: List[str], bans: List[str]) -> int:
        """Calculate score based on user preferences"""
        score = 0
        
        if hero_name in favorites:
            score += 15  # Bonus for favorite heroes
        
        if hero_name in bans:
            score -= 25  # Penalty for heroes user wants banned
        
        return score
    
    def _calculate_role_balance_score(self, hero: Dict, team_picks: List[str]) -> int:
        """Calculate score based on team role balance"""
        if not team_picks:
            return 5  # Small bonus for first pick
        
        hero_role = hero.get('Role', '')
        
        # Count roles already picked
        role_counts = {}
        for picked_hero in team_picks:
            if picked_hero and picked_hero in self.heroes_data:
                role = self.heroes_data[picked_hero].get('Role', 'Unknown')
                role_counts[role] = role_counts.get(role, 0) + 1
        
        # Bonus for needed roles (simplified logic)
        current_role_count = role_counts.get(hero_role, 0)
        
        # Basic role balance: prefer diversity early, avoid duplicates
        if current_role_count == 0:
            return 8  # Bonus for new role
        elif current_role_count == 1 and hero_role in ['Tank', 'Healer']:
            return -5  # Small penalty for second tank/healer
        elif current_role_count >= 2:
            return -15  # Larger penalty for too many of same role
        
        return 0
    
    def get_hero_suggestions(self, 
                           available_heroes: List[str],
                           selected_map: Optional[str] = None,
                           team_picks: List[str] = None,
                           enemy_picks: List[str] = None,
                           user_favorites: List[str] = None,
                           user_bans: List[str] = None,
                           limit: int = 10) -> List[Dict]:
        """Get top hero suggestions based on current game state"""
        
        suggestions = []
        
        for hero_name in available_heroes:
            if hero_name in self.heroes_data:
                score_data = self.calculate_hero_score(
                    hero_name, selected_map, team_picks, enemy_picks,
                    user_favorites, user_bans
                )
                suggestions.append(score_data)
        
        # Sort by total score (descending)
        suggestions.sort(key=lambda x: x['total_score'], reverse=True)
        
        return suggestions[:limit]
    
    def get_heroes_by_role(self, role: str) -> List[str]:
        """Get all heroes of a specific role"""
        return [name for name, hero in self.heroes_data.items() 
                if hero.get('Role', '') == role]
    
    def get_available_roles(self) -> List[str]:
        """Get all available roles"""
        roles = set()
        for hero in self.heroes_data.values():
            role = hero.get('Role', '')
            if role:
                roles.add(role)
        return sorted(list(roles))
