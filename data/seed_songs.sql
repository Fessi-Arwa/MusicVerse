-- Optional manual import into an already initialized database.
-- Recommended: python -m musicverse.cli.seed_catalog
-- This file only inserts missing IDs and never clears existing songs.

-- Insert songs with their audio file paths (relative to musicverse_audio/)
INSERT OR IGNORE INTO songs (id, titre, artiste, album, genre, audio_file, cover_file) VALUES
  (124, 'dynamite', 'BTS', 'Permission to dance', 'pop', '124.mp3', NULL),
  (125, 'clocks', 'coldolay', 'lovely', 'rock', '125.mp3', NULL),
  (126, 'lovely', 'billie eilish', 'the night', 'slow', '126.mp3', NULL),
  (127, 'Shape of You', 'Ed Sheeran', '÷ (Divide)', 'Pop', '127.mp3', NULL),
  (129, 'Uptown Funk', 'Mark Ronson ft. Bruno Mars', 'Uptown Special', 'Funk', '129.mp3', NULL),
  (130, 'Rolling in the Deep', 'Adele', '21', 'Pop', '130.mp3', NULL),
  (131, 'Someone Like You', 'Adele', '21', 'Pop', '131.mp3', NULL),
  (132, 'Dance Monkey', 'Tones and I', 'The Kids Are Coming', 'Pop', '132.mp3', NULL);

-- Note: This does NOT create playlists, user favorites, or user accounts
-- Those must be preserved separately or recreated
