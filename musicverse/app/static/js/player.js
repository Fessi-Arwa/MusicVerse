document.addEventListener('DOMContentLoaded', () => {
    const overlay = document.getElementById('player-overlay');
    const panel = document.getElementById('audio-dock');
    const player = document.getElementById('music-player');
    const title = document.getElementById('player-title');
    const artist = document.getElementById('player-artist');
    const album = document.getElementById('player-album');
    const cover = document.getElementById('player-cover');
    const coverPlaceholder = document.getElementById('player-cover-placeholder');
    const placeholderAlbum = document.getElementById('cover-placeholder-album');
    const coverForm = document.getElementById('cover-upload-form');
    const coverInput = document.getElementById('cover-file-input');
    const lyricsForm = document.getElementById('lyrics-form');
    const lyricsInput = document.getElementById('lyrics-input');
    const lyricsDisplay = document.getElementById('lyrics-display');
    const lyricsEmpty = document.getElementById('lyrics-empty');
    const lyricsStatus = document.getElementById('lyrics-status');
    const lyricsEditToggle = document.getElementById('lyrics-edit-toggle');
    const closeButton = document.getElementById('player-close');

    // Mini Player elements
    const miniPlayer = document.getElementById('mini-player');
    const miniPlayerExpand = document.getElementById('mini-player-expand');
    const miniPlayerToggle = document.getElementById('mini-player-toggle');
    const miniPlayerIcon = document.getElementById('mini-player-icon');
    const miniPlayerTitle = document.getElementById('mini-player-title');
    const miniPlayerArtist = document.getElementById('mini-player-artist');
    const minimizeButton = document.getElementById('player-minimize');

    if (!overlay || !panel || !player) return;

    let lastPlayButton = null;
    let isMinimized = false;

    const closePanel = () => {
        player.pause();
        isMinimized = false;
        panel.hidden = false;
        panel.setAttribute('aria-modal', 'true');
        overlay.classList.remove('is-minimized');
        overlay.hidden = true;
        if (miniPlayer) miniPlayer.hidden = true;
        sessionStorage.removeItem('musicverse-player-state');
        if (lastPlayButton) lastPlayButton.focus();
    };

    const minimizePanel = () => {
        isMinimized = true;
        panel.hidden = true;
        if (miniPlayer) {
            miniPlayer.hidden = false;
            miniPlayerTitle.textContent = title.textContent;
            miniPlayerArtist.textContent = artist.textContent || '';
        }
        updateMiniPlayerIcon();
        overlay.classList.add('is-minimized');
        panel.setAttribute('aria-modal', 'false');
    };

    const restorePanel = () => {
        isMinimized = false;
        overlay.hidden = false;
        overlay.classList.remove('is-minimized');
        panel.hidden = false;
        panel.setAttribute('aria-modal', 'true');
        if (miniPlayer) miniPlayer.hidden = true;
        panel.focus();
    };

    // Update mini player play/pause icon based on player state
    const updateMiniPlayerIcon = () => {
        if (miniPlayerIcon) {
            miniPlayerIcon.textContent = player.paused ? '▶' : '⏸';
            if (miniPlayerToggle) {
                miniPlayerToggle.setAttribute('aria-label', player.paused ? 'Reprendre la lecture' : 'Mettre la lecture en pause');
            }
        }
    };

    const persistPlayerState = () => {
        if (!player.dataset.audioUrl) return;
        const state = {
            audioUrl: player.dataset.audioUrl,
            currentTime: Number.isFinite(player.currentTime) ? player.currentTime : 0,
            wasPlaying: !player.paused,
            minimized: isMinimized,
            title: title.textContent,
            artist: artist.textContent,
            album: album.textContent,
            coverUrl: cover.hidden ? '' : cover.src,
            lyrics: lyricsInput.value,
            lyricsUrl: lyricsForm.action,
            coverUploadUrl: coverForm.action,
        };
        sessionStorage.setItem('musicverse-player-state', JSON.stringify(state));
    };

    const restorePlayerState = () => {
        let state;
        try {
            state = JSON.parse(sessionStorage.getItem('musicverse-player-state') || 'null');
        } catch {
            sessionStorage.removeItem('musicverse-player-state');
            return;
        }
        if (!state || !state.audioUrl || new URL(state.audioUrl, location.href).origin !== location.origin) return;

        title.textContent = state.title || '';
        artist.textContent = state.artist || '';
        album.textContent = state.album || '';
        placeholderAlbum.textContent = state.album || 'Pochette à ajouter';
        lyricsForm.action = state.lyricsUrl || '';
        coverForm.action = state.coverUploadUrl || '';
        lyricsInput.value = state.lyrics || '';
        lyricsDisplay.textContent = lyricsInput.value;
        lyricsDisplay.hidden = !lyricsInput.value;
        lyricsEmpty.hidden = Boolean(lyricsInput.value);
        lyricsEditToggle.textContent = lyricsInput.value ? 'Modifier' : 'Ajouter';
        if (state.coverUrl) {
            cover.src = state.coverUrl;
            cover.hidden = false;
            coverPlaceholder.hidden = true;
        } else {
            cover.removeAttribute('src');
            cover.hidden = true;
            coverPlaceholder.hidden = false;
        }

        player.dataset.audioUrl = state.audioUrl;
        player.addEventListener('loadedmetadata', () => {
            if (Number.isFinite(state.currentTime) && state.currentTime > 0) {
                player.currentTime = Math.min(state.currentTime, player.duration || state.currentTime);
            }
            if (state.wasPlaying) player.play().catch(() => {});
        }, { once: true });
        player.src = state.audioUrl;
        player.load();
        overlay.hidden = false;
        if (state.minimized) minimizePanel();
        updateMiniPlayerIcon();
    };

    document.querySelectorAll('.play-track-button').forEach(button => {
        button.addEventListener('click', async () => {
            lastPlayButton = button;
            // Si on est minimisé, restaurer le panneau complet
            if (isMinimized) {
                restorePanel();
            } else {
                overlay.hidden = false;
                panel.setAttribute('aria-modal', 'true');
            }
            panel.focus();
            title.textContent = button.dataset.title;
            artist.textContent = button.dataset.artist;
            album.textContent = button.dataset.album || 'Album non renseigné';
            placeholderAlbum.textContent = button.dataset.album || 'Pochette à ajouter';
            coverForm.action = button.dataset.coverUploadUrl;
            lyricsForm.action = button.dataset.lyricsUrl;
            lyricsInput.value = button.dataset.lyrics || '';
            lyricsStatus.textContent = '';
            lyricsForm.hidden = true;
            lyricsEditToggle.textContent = lyricsInput.value ? 'Modifier' : 'Ajouter';
            lyricsDisplay.textContent = lyricsInput.value;
            lyricsDisplay.hidden = !lyricsInput.value;
            lyricsEmpty.hidden = Boolean(lyricsInput.value);

            const coverUrl = button.dataset.coverUrl;
            if (coverUrl) {
                cover.src = coverUrl;
                cover.hidden = false;
                coverPlaceholder.hidden = true;
                cover.onerror = () => {
                    cover.hidden = true;
                    coverPlaceholder.hidden = false;
                };
            } else {
                cover.removeAttribute('src');
                cover.hidden = true;
                coverPlaceholder.hidden = false;
            }

            const nextUrl = button.dataset.audioUrl;
            if (player.dataset.audioUrl !== nextUrl) {
                player.dataset.audioUrl = nextUrl;
                player.src = nextUrl;
                player.load();
            }
            persistPlayerState();

            try {
                await player.play();
            } catch (error) {
                // The native controls remain available if autoplay is blocked.
                console.info('Clique sur Lecture dans le lecteur pour démarrer.', error);
            }
        });
    });

    closeButton.addEventListener('click', closePanel);

    // Minimize button handler
    if (minimizeButton) {
        minimizeButton.addEventListener('click', minimizePanel);
    }

    // Listen for play/pause events to update mini player icon
    player.addEventListener('play', updateMiniPlayerIcon);
    player.addEventListener('pause', updateMiniPlayerIcon);
    player.addEventListener('timeupdate', persistPlayerState);
    player.addEventListener('play', persistPlayerState);
    player.addEventListener('pause', persistPlayerState);
    window.addEventListener('pagehide', persistPlayerState);

    // Mini player expand handler
    if (miniPlayerExpand) {
        miniPlayerExpand.addEventListener('click', restorePanel);
    }

    // Mini player toggle play/pause handler
    if (miniPlayerToggle) {
        miniPlayerToggle.addEventListener('click', (event) => {
            event.stopPropagation();
            if (player.paused) {
                player.play().catch(e => console.info('Play blocked:', e));
            } else {
                player.pause();
            }
        });
    }

    overlay.addEventListener('click', event => {
        if (event.target === overlay) closePanel();
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !overlay.hidden && !isMinimized) closePanel();
    });

    lyricsEditToggle.addEventListener('click', () => {
        lyricsForm.hidden = !lyricsForm.hidden;
        if (!lyricsForm.hidden) lyricsInput.focus();
    });

    lyricsForm.addEventListener('submit', async event => {
        event.preventDefault();
        lyricsStatus.textContent = 'Enregistrement…';
        try {
            const response = await fetch(lyricsForm.action, {
                method: 'POST',
                body: new FormData(lyricsForm),
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            const result = await response.json();
            if (!response.ok || !result.success) throw new Error(result.error || 'Impossible d’enregistrer les paroles.');
            const currentButton = lastPlayButton;
            currentButton.dataset.lyrics = lyricsInput.value;
            lyricsDisplay.textContent = lyricsInput.value;
            lyricsDisplay.hidden = !lyricsInput.value;
            lyricsEmpty.hidden = Boolean(lyricsInput.value);
            lyricsForm.hidden = true;
            lyricsEditToggle.textContent = lyricsInput.value ? 'Modifier' : 'Ajouter';
            lyricsStatus.textContent = 'Paroles enregistrées';
        } catch (error) {
            lyricsStatus.textContent = error.message;
        }
    });

    document.querySelectorAll('.audio-upload-form input[type="file"]').forEach(input => {
        input.addEventListener('change', () => {
            if (input.files.length && input.form.requestSubmit) input.form.requestSubmit();
            else if (input.files.length) input.form.submit();
        });
    });

    coverInput.addEventListener('change', () => {
        if (coverInput.files.length && coverForm.requestSubmit) coverForm.requestSubmit();
        else if (coverInput.files.length) coverForm.submit();
    });

    restorePlayerState();
});
