// Main application JavaScript
class HOTSApp {
    constructor() {
        this.init();
    }
    
    init() {
        this.loadAuthStatus();
        this.setupEventListeners();
    }
    
    async loadAuthStatus() {
        try {
            const response = await fetch('/auth/status');
            const data = await response.json();
            this.updateAuthNav(data);
        } catch (error) {
            console.error('Error loading auth status:', error);
        }
    }
    
    updateAuthNav(authData) {
        const authNav = document.getElementById('auth-nav');
        if (!authNav) return;
        
        if (authData.authenticated) {
            authNav.innerHTML = `
                <li class="nav-item dropdown">
                    <a class="nav-link dropdown-toggle" href="#" id="navbarDropdown" role="button" data-bs-toggle="dropdown">
                        👤 ${authData.username}
                    </a>
                    <ul class="dropdown-menu dropdown-menu-dark">
                        <li><a class="dropdown-item" href="/auth/profile">Profile</a></li>
                        <li><hr class="dropdown-divider"></li>
                        <li><button class="dropdown-item" onclick="app.logout()">Logout</button></li>
                    </ul>
                </li>
            `;
        } else {
            authNav.innerHTML = `
                <li class="nav-item">
                    <a class="nav-link" href="/auth/login">Login</a>
                </li>
                <li class="nav-item">
                    <a class="nav-link" href="/auth/register">Register</a>
                </li>
            `;
        }
    }
    
    async logout() {
        try {
            const response = await fetch('/auth/logout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            const data = await response.json();
            
            if (data.success) {
                showNotification('Logged out successfully', 'success');
                this.loadAuthStatus();
                setTimeout(() => {
                    window.location.href = '/';
                }, 1000);
            } else {
                showNotification('Logout failed', 'error');
            }
        } catch (error) {
            showNotification('Logout error: ' + error.message, 'error');
        }
    }
    
    setupEventListeners() {
        // Global event listeners can be added here
        document.addEventListener('DOMContentLoaded', () => {
            // Add any DOM-ready functionality
        });
    }
}

// Utility functions
function showNotification(message, type = 'info') {
    const toast = document.getElementById('notification-toast');
    const toastMessage = document.getElementById('toast-message');
    
    if (!toast || !toastMessage) return;
    
    // Set message
    toastMessage.textContent = message;
    
    // Set appropriate classes based on type
    toast.className = 'toast';
    if (type === 'success') {
        toast.classList.add('bg-success', 'text-white');
    } else if (type === 'error') {
        toast.classList.add('bg-danger', 'text-white');
    } else if (type === 'warning') {
        toast.classList.add('bg-warning', 'text-dark');
    } else {
        toast.classList.add('bg-info', 'text-white');
    }
    
    // Show toast
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
}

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

function formatRole(role) {
    if (!role) return '';
    return role.toLowerCase().replace(/\s+/g, '-');
}

function getRoleIcon(role) {
    const icons = {
        'Tank': '🛡️',
        'Bruiser': '⚔️',
        'Healer': '💚',
        'Support': '🔧',
        'Melee Assassin': '🗡️',
        'Ranged Assassin': '🏹'
    };
    return icons[role] || '❓';
}

function getHeroIcon(heroName, heroData = null) {
    // If we have hero data with an icon URL, use it
    if (heroData && heroData.Icon && heroData.Icon.trim()) {
        return `<img src="${heroData.Icon}" alt="${heroName}" loading="lazy" onerror="this.style.display='none'; this.parentNode.innerHTML='🦸';">`;
    }
    
    // If we have a global heroes array, try to find the hero's icon
    if (window.picker && window.picker.heroes) {
        const hero = window.picker.heroes.find(h => h.Name === heroName);
        if (hero && hero.Icon && hero.Icon.trim()) {
            return `<img src="${hero.Icon}" alt="${heroName}" loading="lazy" onerror="this.style.display='none'; this.parentNode.innerHTML='🦸';">`;
        }
    }
    
    // Fallback to emoji icon
    return '🦸';
}

// Initialize the app
const app = new HOTSApp();
