"""
Heroes of the Storm picking phase logic and game state management
"""

from enum import Enum
from typing import List, Dict, Optional, Tuple
import copy

class Team(Enum):
    TEAM1 = "team1"  # Our team
    TEAM2 = "team2"  # Enemy team

class PhaseType(Enum):
    BAN = "ban"
    PICK = "pick"

class Role(Enum):
    TANK = "Tank"
    BRUISER = "Bruiser"
    HEALER = "Healer"
    SUPPORT = "Support"
    MELEE_ASSASSIN = "Melee Assassin"
    RANGED_ASSASSIN = "Ranged Assassin"

class PickingPhase:
    """Manages the picking phase workflow and rules"""
    
    # Define the picking order (True = Team1's turn, False = Team2's turn)
    # Format: (team, phase_type, slot_number)
    PICKING_ORDER_TEAM1_FIRST = [
        (Team.TEAM1, PhaseType.BAN, 0),    # T1 ban 1
        (Team.TEAM2, PhaseType.BAN, 0),    # T2 ban 1
        (Team.TEAM1, PhaseType.BAN, 1),    # T1 ban 2
        (Team.TEAM2, PhaseType.BAN, 1),    # T2 ban 2
        (Team.TEAM1, PhaseType.PICK, 0),   # T1 pick 1
        (Team.TEAM2, PhaseType.PICK, 0),   # T2 pick 1
        (Team.TEAM2, PhaseType.PICK, 1),   # T2 pick 2
        (Team.TEAM1, PhaseType.PICK, 1),   # T1 pick 2
        (Team.TEAM1, PhaseType.PICK, 2),   # T1 pick 3
        (Team.TEAM2, PhaseType.BAN, 2),    # T2 ban 3
        (Team.TEAM1, PhaseType.BAN, 2),    # T1 ban 3
        (Team.TEAM2, PhaseType.PICK, 2),   # T2 pick 3
        (Team.TEAM2, PhaseType.PICK, 3),   # T2 pick 4
        (Team.TEAM1, PhaseType.PICK, 3),   # T1 pick 4
        (Team.TEAM1, PhaseType.PICK, 4),   # T1 pick 5
        (Team.TEAM2, PhaseType.PICK, 4),   # T2 pick 5
    ]
    
    def __init__(self, team1_first=True):
        self.team1_first = team1_first
        self.current_step = 0
        self.selected_map = None
        
        # Game state
        self.team1_bans = [None, None, None]
        self.team1_picks = [None, None, None, None, None]
        self.team2_bans = [None, None, None]
        self.team2_picks = [None, None, None, None, None]
        
        # History for undo functionality
        self.history = []
        
        # Available heroes (will be populated from data)
        self.available_heroes = []
        self.banned_heroes = set()
        self.picked_heroes = set()
        
        # Set picking order based on who goes first
        if team1_first:
            self.picking_order = self.PICKING_ORDER_TEAM1_FIRST
        else:
            # Swap teams for team2 first
            self.picking_order = [(Team.TEAM2 if team == Team.TEAM1 else Team.TEAM1, 
                                 phase_type, slot) 
                                for team, phase_type, slot in self.PICKING_ORDER_TEAM1_FIRST]
    
    def get_current_action(self) -> Optional[Tuple[Team, PhaseType, int]]:
        """Get the current action (team, phase_type, slot)"""
        if self.current_step < len(self.picking_order):
            return self.picking_order[self.current_step]
        return None
    
    def is_phase_complete(self) -> bool:
        """Check if the picking phase is complete"""
        return self.current_step >= len(self.picking_order)
    
    def can_select_hero(self, hero_name: str) -> Tuple[bool, str]:
        """Check if a hero can be selected (not banned or picked)"""
        if hero_name in self.banned_heroes:
            return False, "Hero is already banned"
        if hero_name in self.picked_heroes:
            return False, "Hero is already picked"
        return True, "Hero can be selected"
    
    def select_hero(self, hero_name: str) -> Tuple[bool, str]:
        """Select a hero for the current action"""
        if self.is_phase_complete():
            return False, "Picking phase is complete"
        
        can_select, reason = self.can_select_hero(hero_name)
        if not can_select:
            return False, reason
        
        current_action = self.get_current_action()
        if not current_action:
            return False, "No current action"
        
        team, phase_type, slot = current_action
        
        # Save state for undo
        self.history.append(self._get_state_snapshot())
        
        # Apply the selection
        if phase_type == PhaseType.BAN:
            if team == Team.TEAM1:
                self.team1_bans[slot] = hero_name
            else:
                self.team2_bans[slot] = hero_name
            self.banned_heroes.add(hero_name)
            
        elif phase_type == PhaseType.PICK:
            if team == Team.TEAM1:
                self.team1_picks[slot] = hero_name
            else:
                self.team2_picks[slot] = hero_name
            self.picked_heroes.add(hero_name)
        
        # Move to next step
        self.current_step += 1
        
        return True, f"Selected {hero_name} for {team.value} {phase_type.value}"
    
    def undo_last_action(self) -> Tuple[bool, str]:
        """Undo the last action"""
        if not self.history:
            return False, "No actions to undo"
        
        # Restore previous state
        previous_state = self.history.pop()
        self._restore_state(previous_state)
        
        return True, "Last action undone"
    
    def _get_state_snapshot(self) -> dict:
        """Get a snapshot of the current state"""
        return {
            'current_step': self.current_step,
            'team1_bans': copy.deepcopy(self.team1_bans),
            'team1_picks': copy.deepcopy(self.team1_picks),
            'team2_bans': copy.deepcopy(self.team2_bans),
            'team2_picks': copy.deepcopy(self.team2_picks),
            'banned_heroes': copy.deepcopy(self.banned_heroes),
            'picked_heroes': copy.deepcopy(self.picked_heroes)
        }
    
    def _restore_state(self, state: dict):
        """Restore state from snapshot"""
        self.current_step = state['current_step']
        self.team1_bans = state['team1_bans']
        self.team1_picks = state['team1_picks']
        self.team2_bans = state['team2_bans']
        self.team2_picks = state['team2_picks']
        self.banned_heroes = state['banned_heroes']
        self.picked_heroes = state['picked_heroes']
    
    def get_game_state(self) -> dict:
        """Get the current game state"""
        current_action = self.get_current_action()
        
        return {
            'selected_map': self.selected_map,
            'current_step': self.current_step,
            'current_action': {
                'team': current_action[0].value if current_action else None,
                'phase_type': current_action[1].value if current_action else None,
                'slot': current_action[2] if current_action else None
            } if current_action else None,
            'is_complete': self.is_phase_complete(),
            'team1': {
                'bans': self.team1_bans,
                'picks': self.team1_picks
            },
            'team2': {
                'bans': self.team2_bans,
                'picks': self.team2_picks
            },
            'can_undo': len(self.history) > 0
        }
    
    def set_map(self, map_name: str):
        """Set the selected map"""
        self.selected_map = map_name
    
    def reset(self):
        """Reset the picking phase"""
        self.current_step = 0
        self.selected_map = None
        self.team1_bans = [None, None, None]
        self.team1_picks = [None, None, None, None, None]
        self.team2_bans = [None, None, None]
        self.team2_picks = [None, None, None, None, None]
        self.banned_heroes = set()
        self.picked_heroes = set()
        self.history = []
