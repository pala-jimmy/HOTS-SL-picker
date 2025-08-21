// Hero Picker functionality
class HeroPicker {
    constructor() {
        this.gameState = null;
        this.heroes = [];
        this.maps = [];
        this.suggestions = [];
        this.filteredHeroes = [];
        this.init();
    }
    
    async init() {
        await this.loadData();
        this.setupEventListeners();
        this.setupSearch();
        this.populateMapSelect(); // Load maps into dropdown
        this.displayAllHeroes(); // Show all heroes initially
    }
    
    async loadData() {
        try {
            console.log('Loading hero data from API...');
            // Load heroes
            const heroesResponse = await fetch('/api/data/heroes');
            const heroesData = await heroesResponse.json();
            console.log('Heroes API response:', heroesData);
            
            if (heroesData.success) {
                this.heroes = heroesData.heroes;
                console.log(`Loaded ${this.heroes.length} heroes`);
                console.log('Sample heroes:', this.heroes.slice(0, 3));
                
                // Update initial hero count display
                const heroCountDisplay = document.getElementById('hero-count-display');
                if (heroCountDisplay) {
                    heroCountDisplay.textContent = `${this.heroes.length} heroes available`;
                }
            } else {
                console.error('Failed to load heroes:', heroesData.message);
                showNotification('Failed to load heroes: ' + heroesData.message, 'error');
            }
            
            // Maps will be loaded by populateMapSelect()
            
        } catch (error) {
            console.error('Error loading data:', error);
            showNotification('Error loading data: ' + error.message, 'error');
        }
    }
    
    populateMapSelect() {
        const mapSelect = document.getElementById('map-select');
        if (!mapSelect) {
            console.error('Map select element not found');
            return;
        }
        
        mapSelect.innerHTML = '<option value="">Loading maps...</option>';
        
        // Load maps from API
        fetch('/api/data/maps')
            .then(response => {
                console.log('Maps response status:', response.status);
                return response.json();
            })
            .then(data => {
                console.log('Maps data received:', data);
                
                if (data.success && data.map_names && data.map_names.length > 0) {
                    mapSelect.innerHTML = '<option value="">Select a map...</option>';
                    data.map_names.forEach(mapName => {
                        const option = document.createElement('option');
                        option.value = mapName;
                        option.textContent = mapName;
                        mapSelect.appendChild(option);
                    });
                    console.log(`Loaded ${data.map_names.length} maps into dropdown`);
                } else if (data.success && (!data.map_names || data.map_names.length === 0)) {
                    mapSelect.innerHTML = '<option value="">No maps found</option>';
                    console.warn('No maps found in response');
                } else {
                    mapSelect.innerHTML = '<option value="">Error loading maps</option>';
                    console.error('Failed to load maps:', data.message || 'Unknown error');
                }
            })
            .catch(error => {
                mapSelect.innerHTML = '<option value="">Error loading maps</option>';
                console.error('Error fetching maps:', error);
            });
    }
    
    setupEventListeners() {
        // Start game button
        const startGameBtn = document.getElementById('start-game');
        if (startGameBtn) {
            startGameBtn.addEventListener('click', () => this.startGame());
        }
        
        // Undo button
        const undoBtn = document.getElementById('undo-btn');
        if (undoBtn) {
            undoBtn.addEventListener('click', () => this.undoAction());
        }
        
        // Role filter
        const roleFilter = document.getElementById('role-filter');
        if (roleFilter) {
            roleFilter.addEventListener('change', () => this.filterHeroes());
        }
    }
    
    setupSearch() {
        // Search functionality disabled for role-based column layout
        // Heroes are organized by role columns instead
        console.log('Role-based hero display initialized');
    }
    
    async startGame() {
        const mapSelect = document.getElementById('map-select');
        const firstPickSelect = document.getElementById('first-pick');
        
        if (!mapSelect.value) {
            showNotification('Please select a map', 'warning');
            return;
        }
        
        try {
            const response = await fetch('/api/game/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    selected_map: mapSelect.value,
                    team1_first: firstPickSelect.value === 'true'
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.gameState = data.game_state;
                this.showGameInterface();
                this.updateGameDisplay();
                this.loadSuggestions();
                showNotification('Game started successfully!', 'success');
            } else {
                showNotification(data.message, 'error');
            }
        } catch (error) {
            showNotification('Error starting game: ' + error.message, 'error');
        }
    }
    
    showGameInterface() {
        const gameSetup = document.getElementById('game-setup');
        const gameInterface = document.getElementById('game-interface');
        
        if (gameSetup) gameSetup.style.display = 'none';
        if (gameInterface) gameInterface.classList.remove('d-none');
    }
    
    async updateGameDisplay() {
        try {
            const response = await fetch('/api/game/state');
            const data = await response.json();
            
            if (data.success) {
                this.gameState = data.game_state;
                this.updateCurrentAction();
                this.updateTeamSlots();
                this.updateUndoButton();
            }
        } catch (error) {
            console.error('Error updating game display:', error);
        }
    }
    
    updateCurrentAction() {
        const currentActionDiv = document.getElementById('current-action');
        if (!currentActionDiv || !this.gameState) return;
        
        if (this.gameState.is_complete) {
            currentActionDiv.innerHTML = '🎉 Picking phase complete!';
            currentActionDiv.className = 'alert alert-success text-center';
        } else if (this.gameState.current_action) {
            const action = this.gameState.current_action;
            const teamName = action.team === 'team1' ? 'Our Team' : 'Enemy Team';
            const actionType = action.phase_type === 'ban' ? 'Ban' : 'Pick';
            const slotNumber = action.slot + 1;
            
            currentActionDiv.innerHTML = `
                ${teamName} - ${actionType} ${slotNumber}
                ${action.team === 'team1' ? '(Click a hero below)' : '(Waiting for enemy pick)'}
            `;
            currentActionDiv.className = action.team === 'team1' ? 
                'alert alert-warning text-center' : 'alert alert-info text-center';
        }
    }
    
    updateTeamSlots() {
        if (!this.gameState) return;
        
        // Update Team 1 bans
        this.gameState.team1.bans.forEach((hero, index) => {
            const slot = document.querySelector(`[data-team="team1"][data-slot="${index}"].ban-slot`);
            if (slot) {
                this.updateSlot(slot, hero, 'ban');
            }
        });
        
        // Update Team 1 picks
        this.gameState.team1.picks.forEach((hero, index) => {
            const slot = document.querySelector(`[data-team="team1"][data-slot="${index}"].pick-slot`);
            if (slot) {
                this.updateSlot(slot, hero, 'pick');
            }
        });
        
        // Update Team 2 bans
        this.gameState.team2.bans.forEach((hero, index) => {
            const slot = document.querySelector(`[data-team="team2"][data-slot="${index}"].ban-slot`);
            if (slot) {
                this.updateSlot(slot, hero, 'ban');
            }
        });
        
        // Update Team 2 picks
        this.gameState.team2.picks.forEach((hero, index) => {
            const slot = document.querySelector(`[data-team="team2"][data-slot="${index}"].pick-slot`);
            if (slot) {
                this.updateSlot(slot, hero, 'pick');
            }
        });
        
        // Highlight current slot
        this.highlightCurrentSlot();
    }
    
    updateSlot(slot, hero, type) {
        if (hero) {
            slot.innerHTML = `
                <div class="hero-icon">${getHeroIcon(hero)}</div>
                <div class="hero-name">${hero}</div>
            `;
            slot.classList.add('filled');
        } else {
            const slotNumber = parseInt(slot.dataset.slot) + 1;
            slot.textContent = `${type === 'ban' ? 'Ban' : 'Pick'} ${slotNumber}`;
            slot.classList.remove('filled');
        }
    }
    
    highlightCurrentSlot() {
        // Remove all current highlights
        document.querySelectorAll('.hero-slot.current').forEach(slot => {
            slot.classList.remove('current');
        });
        
        if (this.gameState && this.gameState.current_action && !this.gameState.is_complete) {
            const action = this.gameState.current_action;
            const slotType = action.phase_type === 'ban' ? 'ban-slot' : 'pick-slot';
            const currentSlot = document.querySelector(
                `[data-team="${action.team}"][data-slot="${action.slot}"].${slotType}`
            );
            
            if (currentSlot) {
                currentSlot.classList.add('current');
            }
        }
    }
    
    updateUndoButton() {
        const undoBtn = document.getElementById('undo-btn');
        if (undoBtn && this.gameState) {
            undoBtn.disabled = !this.gameState.can_undo;
        }
    }
    
    async loadSuggestions() {
        try {
            const response = await fetch('/api/suggestions');
            const data = await response.json();
            
            if (data.success) {
                this.suggestions = data.suggestions;
                this.filteredHeroes = data.available_heroes;
                this.displayHeroes(this.suggestions.length > 0 ? this.suggestions : data.available_heroes);
            }
        } catch (error) {
            console.error('Error loading suggestions:', error);
        }
    }
    
    filterHeroes() {
        // Filtering is now done by role columns automatically
        // This function is kept for compatibility but does nothing
        console.log('Filter functionality handled by role columns');
    }
    
    normalizeRole(role) {
        // Normalize role names to match our column structure
        if (!role) return 'Support';
        
        const roleMapping = {
            // Tank variations
            'Tank': 'Tank',
            'tank': 'Tank',
            'Warrior': 'Tank',
            'warrior': 'Tank',
            
            // Bruiser variations  
            'Bruiser': 'Bruiser',
            'bruiser': 'Bruiser',
            'Offtank': 'Bruiser',
            'Off-tank': 'Bruiser',
            
            // Melee Assassin variations
            'Melee Assassin': 'Melee Assassin',
            'melee assassin': 'Melee Assassin',
            'Melee': 'Melee Assassin',
            'melee': 'Melee Assassin',
            'Assassin': 'Melee Assassin', // Default assassins to melee
            
            // Ranged Assassin variations
            'Ranged Assassin': 'Ranged Assassin',
            'ranged assassin': 'Ranged Assassin',
            'Ranged': 'Ranged Assassin',
            'ranged': 'Ranged Assassin',
            'Mage': 'Ranged Assassin',
            'mage': 'Ranged Assassin',
            'Specialist': 'Ranged Assassin', // Specialists are usually ranged
            
            // Healer variations
            'Healer': 'Healer',
            'healer': 'Healer',
            'Heal': 'Healer',
            'heal': 'Healer',
            
            // Support variations
            'Support': 'Support',
            'support': 'Support',
            'Supp': 'Support',
            'supp': 'Support'
        };
        
        return roleMapping[role] || 'Support'; // Default to Support for unknown roles
    }
    
    displayHeroes(heroList) {
        // For role-based display, we organize heroes by their roles
        console.log('displayHeroes called with', heroList.length, 'heroes');
        const isScoreData = heroList.length > 0 && typeof heroList[0] === 'object' && 'total_score' in heroList[0];
        
        const heroesToShow = isScoreData ? heroList : 
            heroList.map(name => ({ hero_name: name, total_score: 0 }));
        
        // Group heroes by role
        const roleGroups = {
            'Tank': [],
            'Bruiser': [],
            'Melee Assassin': [],
            'Ranged Mage': [],
            'Ranged AA': [],
            'Healer': [],
            'Support': []
        };
        
        // Define specific heroes for each ranged category
        const rangedMageHeroes = [
            'Azmodan', 'Chromie', 'Gall', 'Gul\'dan', 'Jaina', 'Junkrat', 'Kael\'thas', 
            'Kel\'Thuzad', 'Li-Ming', 'Mephisto', 'Nazeebo', 'Orphea', 'Probius', 
            'Sylvanas', 'Tassadar', 'Zagara'
        ];
        
        const rangedAAHeroes = [
            'Cassia', 'Falstad', 'Fenix', 'Greymane', 'Hanzo', 'Lunara', 'Nova', 
            'Raynor', 'Sgt. Hammer', 'Tracer', 'Tychus', 'Valla', 'Zul\'jin', 'Genji'
        ];
        
        // Process each hero and assign to appropriate role group
        heroesToShow.forEach(heroData => {
            const heroName = isScoreData ? heroData.hero_name : heroData;
            const score = isScoreData ? heroData.total_score : 0;
            
            const hero = this.heroes.find(h => h.Name === heroName);
            if (!hero) {
                console.warn('Hero not found:', heroName);
                return;
            }
            
            let role = this.normalizeRole(hero.Role);
            
            // Special handling for Ranged Assassins - split into Mage and AA
            if (role === 'Ranged Assassin') {
                if (rangedMageHeroes.includes(heroName)) {
                    role = 'Ranged Mage';
                } else if (rangedAAHeroes.includes(heroName)) {
                    role = 'Ranged AA';
                } else {
                    // Default unknown ranged to AA
                    role = 'Ranged AA';
                }
            }
            
            if (roleGroups[role]) {
                roleGroups[role].push({ hero, heroName, score, isScoreData });
                console.log(`Added ${heroName} to ${role} group`);
            } else {
                // If role is still not found, add to Support as fallback
                roleGroups['Support'].push({ hero, heroName, score, isScoreData });
                console.log(`Added ${heroName} to Support (fallback) group`);
            }
        });
        
        // Log role group counts
        Object.keys(roleGroups).forEach(role => {
            console.log(`${role}: ${roleGroups[role].length} heroes`);
        });
        
        // Clear and populate each role column
        Object.keys(roleGroups).forEach(role => {
            let roleId;
            // Map role names to HTML element IDs
            switch(role) {
                case 'Tank': roleId = 'tank-heroes'; break;
                case 'Bruiser': roleId = 'bruiser-heroes'; break;
                case 'Melee Assassin': roleId = 'melee-assassin-heroes'; break;
                case 'Ranged Mage': roleId = 'ranged-mage-heroes'; break;
                case 'Ranged AA': roleId = 'ranged-aa-heroes'; break;
                case 'Healer': roleId = 'healer-heroes'; break;
                case 'Support': roleId = 'support-heroes'; break;
                default: roleId = 'support-heroes'; // fallback
            }
            
            const roleContainer = document.getElementById(roleId);
            console.log(`Looking for container: ${roleId}`, roleContainer ? 'Found' : 'NOT FOUND');
            if (!roleContainer) return;
            
            roleContainer.innerHTML = '';
            console.log(`Populating ${role} with ${roleGroups[role].length} heroes`);
            
            roleGroups[role].forEach(({ hero, heroName, score, isScoreData }) => {
                console.log(`Creating card for ${heroName}`);
                const heroCard = document.createElement('div');
                heroCard.className = 'hero-card';
                heroCard.setAttribute('data-hero', heroName);
                heroCard.setAttribute('data-role', hero.Role || '');
                
                // Add special classes
                if (isScoreData && score > 0) {
                    heroCard.classList.add('suggested');
                }
                
                // Check if hero is banned or picked
                if (this.gameState) {
                    const isBanned = this.gameState.team1.bans.includes(heroName) || 
                                   this.gameState.team2.bans.includes(heroName);
                    const isPicked = this.gameState.team1.picks.includes(heroName) || 
                                   this.gameState.team2.picks.includes(heroName);
                    
                    if (isBanned) {
                        heroCard.classList.add('banned');
                    } else if (isPicked) {
                        heroCard.classList.add('picked');
                    }
                }
                
                heroCard.innerHTML = `
                    <div class="hero-icon">${getHeroIcon(heroName, hero)}</div>
                    <div class="hero-name">${heroName}</div>
                    <div class="hero-role role-${formatRole(hero.Role)}">${hero.Role || 'Unknown'}</div>
                    ${score > 0 ? `<div class="hero-score">+${score}</div>` : ''}
                `;
                
                // Only allow clicking if hero is not banned/picked and it's our turn
                if (!heroCard.classList.contains('banned') && !heroCard.classList.contains('picked')) {
                    heroCard.addEventListener('click', () => this.selectHero(heroName));
                }
                
                roleContainer.appendChild(heroCard);
                console.log(`Added ${heroName} card to ${role} container`);
            });
        });
        
        // Update grid display info
        this.updateHeroGridInfo(heroesToShow.length);
    }
    
    displayAllHeroes() {
        // Display all available heroes initially
        console.log('displayAllHeroes called');
        console.log('Heroes available:', this.heroes.length);
        if (this.heroes && this.heroes.length > 0) {
            const heroNames = this.heroes.map(hero => hero.Name);
            this.filteredHeroes = heroNames;
            console.log('Calling displayHeroes with', heroNames.length, 'heroes');
            this.displayHeroes(heroNames);
        } else {
            console.warn('No heroes available to display');
        }
    }
    
    updateHeroGridInfo(heroCount) {
        // Update hero count display
        const heroCountDisplay = document.getElementById('hero-count-display');
        if (heroCountDisplay && heroCount !== undefined) {
            heroCountDisplay.textContent = `${heroCount} heroes shown`;
        }
        
        // Update role columns container with hero count data
        const roleContainer = document.querySelector('.role-columns-container');
        if (roleContainer && heroCount !== undefined) {
            roleContainer.setAttribute('data-hero-count', heroCount);
        }
    }
    
    async selectHero(heroName) {
        if (!this.gameState || this.gameState.is_complete) {
            showNotification('No active game or game is complete', 'warning');
            return;
        }
        
        // Check if it's our team's turn
        if (this.gameState.current_action.team !== 'team1') {
            showNotification('It\'s not our team\'s turn', 'warning');
            return;
        }
        
        try {
            const response = await fetch('/api/game/select', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ hero_name: heroName })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.gameState = data.game_state;
                this.updateGameDisplay();
                this.loadSuggestions();
                showNotification(data.message, 'success');
            } else {
                showNotification(data.message, 'error');
            }
        } catch (error) {
            showNotification('Error selecting hero: ' + error.message, 'error');
        }
    }
    
    async undoAction() {
        try {
            const response = await fetch('/api/game/undo', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.gameState = data.game_state;
                this.updateGameDisplay();
                this.loadSuggestions();
                showNotification(data.message, 'success');
            } else {
                showNotification(data.message, 'error');
            }
        } catch (error) {
            showNotification('Error undoing action: ' + error.message, 'error');
        }
    }
}

// Global functions for template buttons
function showSuggestions() {
    if (window.picker) {
        window.picker.loadSuggestions();
    }
}

function showAllHeroes() {
    if (window.picker) {
        window.picker.displayAllHeroes();
    }
}

function undoAction() {
    if (window.picker) {
        window.picker.undoAction();
    }
}

// Helper function to get hero icon HTML
function getHeroIcon(heroName, hero) {
    if (hero && hero.Icon && hero.Icon.trim()) {
        // Use icon URL (now from HeroesProfile.com or Google Sheets Column B)
        return `<img src="${hero.Icon}" alt="${heroName}" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';" style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%;">
                <div class="hero-icon-fallback" style="display: none; background: linear-gradient(45deg, #666, #888); color: white; width: 100%; height: 100%; border-radius: 50%; align-items: center; justify-content: center; font-weight: bold; font-size: 10px;">${heroName ? heroName.split(' ').map(word => word[0]).join('').substring(0, 2).toUpperCase() : '?'}</div>`;
    } else {
        // Fallback: Create a simple text-based icon with hero initials
        const initials = heroName ? heroName.split(' ').map(word => word[0]).join('').substring(0, 2).toUpperCase() : '?';
        return `<div class="hero-icon-text" style="background: linear-gradient(45deg, #666, #888); color: white; width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 10px;">${initials}</div>`;
    }
}

// Helper function to format role names for CSS classes
function formatRole(role) {
    if (!role) return 'unknown';
    return role.toLowerCase().replace(/\s+/g, '-');
}

// Debounce utility function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Notification system
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type === 'error' ? 'danger' : type === 'success' ? 'success' : type === 'warning' ? 'warning' : 'info'} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 300px;';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    // Add to page
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// Initialize picker when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.picker = new HeroPicker();
});
