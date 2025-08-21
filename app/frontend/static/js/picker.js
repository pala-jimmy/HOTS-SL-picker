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
            // Load heroes
            const heroesResponse = await fetch('/api/data/heroes');
            const heroesData = await heroesResponse.json();
            if (heroesData.success) {
                this.heroes = heroesData.heroes;
                console.log(`Loaded ${this.heroes.length} heroes`);
                
                // Update initial hero count display
                const heroCountDisplay = document.getElementById('hero-count-display');
                if (heroCountDisplay) {
                    heroCountDisplay.textContent = `${this.heroes.length} heroes available`;
                }
            } else {
                showNotification('Failed to load heroes: ' + heroesData.message, 'error');
            }
            
            // Maps will be loaded by populateMapSelect()
            
        } catch (error) {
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
        const searchInput = document.getElementById('hero-search');
        if (searchInput) {
            searchInput.addEventListener('input', debounce(() => this.filterHeroes(), 300));
        }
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
        const searchTerm = document.getElementById('hero-search').value.toLowerCase();
        const selectedRole = document.getElementById('role-filter').value;
        
        let heroesToDisplay = this.filteredHeroes;
        
        // Apply search filter
        if (searchTerm) {
            heroesToDisplay = heroesToDisplay.filter(hero => 
                hero.toLowerCase().includes(searchTerm)
            );
        }
        
        // Apply role filter
        if (selectedRole) {
            heroesToDisplay = heroesToDisplay.filter(heroName => {
                const hero = this.heroes.find(h => h.Name === heroName);
                return hero && hero.Role === selectedRole;
            });
        }
        
        this.displayHeroes(heroesToDisplay);
    }
    
    displayHeroes(heroList) {
        const heroGrid = document.getElementById('hero-grid');
        if (!heroGrid) return;
        
        heroGrid.innerHTML = '';
        
        // If heroList contains score data (suggestions), handle differently
        const isScoreData = heroList.length > 0 && typeof heroList[0] === 'object' && 'total_score' in heroList[0];
        
        const heroesToShow = isScoreData ? heroList : 
            heroList.map(name => ({ hero_name: name, total_score: 0 }));
        
        heroesToShow.forEach(heroData => {
            const heroName = isScoreData ? heroData.hero_name : heroData;
            const score = isScoreData ? heroData.total_score : 0;
            
            const hero = this.heroes.find(h => h.Name === heroName);
            if (!hero) return;
            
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
            
            heroGrid.appendChild(heroCard);
        });
        
        // Update grid display info
        this.updateHeroGridInfo(heroesToShow.length);
    }
    
    displayAllHeroes() {
        // Display all available heroes initially
        if (this.heroes && this.heroes.length > 0) {
            const heroNames = this.heroes.map(hero => hero.Name);
            this.filteredHeroes = heroNames;
            this.displayHeroes(heroNames);
        }
    }
    
    updateHeroGridInfo(heroCount) {
        // Update hero count display
        const heroCountDisplay = document.getElementById('hero-count-display');
        if (heroCountDisplay && heroCount !== undefined) {
            heroCountDisplay.textContent = `${heroCount} heroes shown`;
        }
        
        const heroGrid = document.getElementById('hero-grid');
        if (heroGrid && heroCount !== undefined) {
            heroGrid.setAttribute('data-hero-count', heroCount);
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
        
        // Clear search and filters
        const searchInput = document.getElementById('hero-search');
        const roleFilter = document.getElementById('role-filter');
        if (searchInput) searchInput.value = '';
        if (roleFilter) roleFilter.value = '';
    }
}

function undoAction() {
    if (window.picker) {
        window.picker.undoAction();
    }
}

// Initialize picker when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.picker = new HeroPicker();
});
