/**
 * MusicVerse - Animations au défilement
 * Gère les animations déclenchées par IntersectionObserver
 * Respecte prefers-reduced-motion
 */

document.addEventListener('DOMContentLoaded', () => {
    // Vérifier si l'utilisateur préfère réduire les mouvements
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

    // Si l'utilisateur préfère réduire les mouvements, on ne fait rien
    if (prefersReducedMotion.matches) {
        // Ajouter une classe pour désactiver toutes les animations
        document.documentElement.classList.add('reduce-motion');
        return;
    }

    // Configuration de l'IntersectionObserver
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.1
    };

    // Callback pour l'IntersectionObserver
    const observerCallback = (entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                // Ajouter la classe visible pour déclencher l'animation
                entry.target.classList.add('visible');

                // Pour les lignes du tableau, on peut aussi ajouter un léger délai
                if (entry.target.tagName === 'TR') {
                    // Déjà géré par le CSS avec des transition-delays
                }

                // Arrêter d'observer l'élément une fois qu'il a été animé
                observer.unobserve(entry.target);
            }
        });
    };

    // Créer l'IntersectionObserver
    const animationObserver = new IntersectionObserver(observerCallback, observerOptions);

    // Observer tous les éléments avec la classe scroll-animate
    document.querySelectorAll('.scroll-animate, .scroll-animate-up, .scroll-animate-down, .scroll-animate-left, .scroll-animate-right, .scroll-animate-scale').forEach(el => {
        animationObserver.observe(el);
    });

    // Observer les lignes du tableau
    document.querySelectorAll('.song-table tbody tr').forEach((tr, index) => {
        // Ajouter un léger délai basé sur l'index pour un effet de vague
        tr.style.transitionDelay = `${index * 0.03}s`;
        animationObserver.observe(tr);
    });

    // Animation parallaxe légère pour le hero-panel
    const heroPanels = document.querySelectorAll('.hero-panel');
    heroPanels.forEach(heroPanel => {
        window.addEventListener('scroll', () => {
            const rect = heroPanel.getBoundingClientRect();
            const scrolled = window.scrollY;
            const heroHeight = heroPanel.offsetHeight;

            // Ne pas appliquer l'effet si le hero-panel n'est plus visible
            if (rect.bottom < 0 || rect.top > window.innerHeight) {
                return;
            }

            // Effet parallaxe très léger (10% de la vitesse de scroll)
            const parallaxValue = scrolled * 0.1;
            heroPanel.style.backgroundPositionY = `${parallaxValue}px`;
        });
    });

    // Effet sur le topbar quand on scroll
    const topbar = document.querySelector('.topbar');
    if (topbar) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 10) {
                topbar.classList.add('scrolled');
            } else {
                topbar.classList.remove('scrolled');
            }
        });
    }

    // Animation de flottement subtil pour les éléments hover
    // Déjà géré par le CSS

    // Gestion du resize pour recalculer les observations
    let resizeTimeout;
    window.addEventListener('resize', () => {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(() => {
            // Réobserver tous les éléments
            document.querySelectorAll('.scroll-animate, .scroll-animate-up, .scroll-animate-down, .scroll-animate-left, .scroll-animate-right, .scroll-animate-scale, .song-table tbody tr').forEach(el => {
                animationObserver.unobserve(el);
                el.classList.remove('visible');
                animationObserver.observe(el);
            });
        }, 250);
    });

    // Cleanup lors du scroll vers le haut (pour réanimer)
    let lastScrollPosition = window.scrollY;
    window.addEventListener('scroll', () => {
        const currentScrollPosition = window.scrollY;

        // Si on scroll vers le haut de plus de 100px, réinitialiser les animations
        if (currentScrollPosition < lastScrollPosition - 100) {
            document.querySelectorAll('.scroll-animate, .scroll-animate-up, .scroll-animate-down, .scroll-animate-left, .scroll-animate-right, .scroll-animate-scale, .song-table tbody tr').forEach(el => {
                if (!el.classList.contains('visible')) {
                    animationObserver.unobserve(el);
                    el.classList.remove('visible');
                    animationObserver.observe(el);
                }
            });
        }

        lastScrollPosition = currentScrollPosition;
    });
});

// Export pour les modules (si nécessaire)
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { init: () => {} };
}
