/**
 * Hero Icon Management - Hybrid approach with local storage + URL fallback
 */

class HeroIconManager {
    constructor() {
        this.localIconsPath = '/static/images/heroes/';
        this.cache = new Map(); // Cache loaded icons
    }
    
    /**
     * Get hero icon with fallback strategy:
     * 1. Try local storage first
     * 2. Fallback to URL from database
     * 3. Fallback to placeholder
     */
    getHeroIcon(heroName, iconUrl = null) {
        const cacheKey = heroName.toLowerCase();
        
        // Return cached result if available
        if (this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey);
        }
        
        // Try local icon first
        const localPath = this.getLocalIconPath(heroName);
        const result = this.createIconElement(heroName, localPath, iconUrl);
        
        // Cache the result
        this.cache.set(cacheKey, result);
        return result;
    }
    
    /**
     * Create icon element with fallback handling
     */
    createIconElement(heroName, localPath, fallbackUrl) {
        const img = document.createElement('img');
        img.alt = heroName;
        img.title = heroName;
        img.className = 'hero-card-icon';
        
        // Try local first
        img.src = localPath;
        
        // Fallback to URL if local fails
        img.onerror = () => {
            if (fallbackUrl && img.src !== fallbackUrl) {
                console.log(`Local icon failed for ${heroName}, trying URL: ${fallbackUrl}`);
                img.src = fallbackUrl;
                
                // If URL also fails, use placeholder
                img.onerror = () => {
                    console.log(`URL icon failed for ${heroName}, using placeholder`);
                    img.src = this.getPlaceholderIcon(heroName);
                    img.onerror = null; // Prevent infinite loop
                };
            } else {
                // Use placeholder if no URL provided or URL already failed
                img.src = this.getPlaceholderIcon(heroName);
                img.onerror = null;
            }
        };
        
        return img;
    }
    
    /**
     * Generate local icon path
     */
    getLocalIconPath(heroName) {
        // Normalize hero name for filename
        const filename = heroName
            .toLowerCase()
            .replace(/[^a-z0-9]/g, '') // Remove special characters
            .replace(/\s+/g, '-'); // Replace spaces with dashes
        
        return `${this.localIconsPath}${filename}.png`;
    }
    
    /**
     * Generate placeholder icon (colored circle with initial)
     */
    getPlaceholderIcon(heroName) {
        // Create a data URL for a simple colored circle with hero initial
        const canvas = document.createElement('canvas');
        canvas.width = 64;
        canvas.height = 64;
        const ctx = canvas.getContext('2d');
        
        // Background circle
        const hue = this.getHeroColorHue(heroName);
        ctx.fillStyle = `hsl(${hue}, 70%, 50%)`;
        ctx.beginPath();
        ctx.arc(32, 32, 32, 0, 2 * Math.PI);
        ctx.fill();
        
        // Hero initial
        ctx.fillStyle = 'white';
        ctx.font = 'bold 24px Arial';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(heroName.charAt(0).toUpperCase(), 32, 32);
        
        return canvas.toDataURL();
    }
    
    /**
     * Generate consistent color for hero based on name
     */
    getHeroColorHue(heroName) {
        let hash = 0;
        for (let i = 0; i < heroName.length; i++) {
            hash = heroName.charCodeAt(i) + ((hash << 5) - hash);
        }
        return Math.abs(hash) % 360;
    }
    
    /**
     * Preload icons for better performance
     */
    async preloadIcons(heroList) {
        const promises = heroList.map(hero => {
            return new Promise((resolve) => {
                const img = new Image();
                img.onload = () => resolve({ hero: hero.name, success: true });
                img.onerror = () => resolve({ hero: hero.name, success: false });
                img.src = hero.icon || this.getLocalIconPath(hero.name);
            });
        });
        
        const results = await Promise.all(promises);
        console.log('Preloaded icons:', results);
        return results;
    }
}

// Global instance
window.heroIconManager = new HeroIconManager();
