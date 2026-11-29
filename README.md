# MusicVerse — Your Personal Music Universe

MusicVerse est une application personnelle pour organiser et explorer sa bibliothèque musicale. Ce projet vise à créer une application simple mais complète, utilisable à la fois par un humain via une interface graphique et par un agent IA via une CLI.

## Objectif du projet

Créer une application non triviale avec :
- Une bibliothèque de **20 chansons de démonstration** (données fixes)
- Une **interface graphique simple** pour parcourir les chansons et les playlists
- Une **CLI utilisable par un agent IA**, avec sorties JSON

## Périmètre du MVP

### ✅ Fonctionnalités incluses
- **Bibliothèque** : 20 chansons avec métadonnées (`titre`, `artiste`, `album`, `durée`, `année`, `genre`, **`humeur`**).
- **Recherche** : par `titre`, `artiste`, `album`, `genre` ou **`humeur`** (recherche partielle).
- **Favoris** : marquer/démarquer des chansons (`is_favorite: true/false`).
- **Playlists** : créer, modifier, supprimer des playlists et gérer leurs chansons (ajout/suppression par ID).
- **Statistiques** : compteur d’`écoutes` (entier) et `dernière_écoute` (date). Les **valeurs sont fixes et reproductibles** (pas de génération aléatoire au lancement) et modifiables uniquement via `simulate-listens`.
- **Suggestions** : trouver des titres similaires (même `genre` **ou** même `humeur`).
- **Lecture audio locale** : associer à une chanson un fichier audio autorisé (MP3, WAV, OGG, OPUS, M4A, AAC, FLAC ou WEBM) et le lire dans le navigateur.
- **Panneau d’écoute** : afficher le lecteur, une pochette ajoutée localement et les paroles saisies par l’utilisateur dans un panneau latéral.

### 🖥️ Interface
- **GUI** : interface graphique légère pour naviguer dans la bibliothèque et les playlists, avec un lecteur audio pour les fichiers ajoutés par l’utilisateur.
- **CLI** : interface en ligne de commande avec **sorties JSON**, partageant la même logique et les mêmes données que la GUI.

### ❌ Hors périmètre
- Intégration avec des services de streaming (Spotify, Deezer, etc.).
- Journal musical.

Les chansons de démonstration ne contiennent pas les enregistrements commerciaux, pochettes ni paroles. Pour écouter un titre, utilisez « Choisir l’audio » dans la bibliothèque ou dans une playlist et sélectionnez un fichier que vous avez le droit d’utiliser. Le panneau permet aussi d’ajouter une pochette et de saisir les paroles. Les fichiers sont conservés localement dans `musicverse_audio/` et exclus de Git.

## Utilisation par un agent IA

Une interface en ligne de commande donnera à l’agent accès aux principales fonctions de l’application. L’agent pourra notamment :

| Commande | Description |
|---|---|
| `musicverse search --query "terme"` | Recherche des chansons (titre, artiste, album, genre, humeur). |
| `musicverse create-playlist --name "Nom" --mood "humeur"` | Crée une playlist avec toutes les chansons d’une humeur donnée. |
| `musicverse similar --song-id ID --limit N` | Trouve N chansons similaires (même genre ou humeur). |
| `musicverse simulate-listens --song-id ID --count N` | Simule N écoutes pour une chanson (met à jour `écoutes` et `dernière_écoute`). |
| `musicverse list --favorites` | Liste les chansons marquées comme favorites. |
| `musicverse stats` | Affiche les statistiques (top 3 artistes, top 3 genres, chanson la plus écoutée). |

Les suggestions s’appuient **uniquement sur les métadonnées** (genre, humeur) de la bibliothèque.

## Étapes de réalisation
1. Définir la structure des données (chansons, playlists, favoris, statistiques).
2. Implémenter le stockage local (JSON ou autre format simple).
3. Développer le cœur métier : recherche, gestion des playlists/favoris, similarité, statistiques.
4. Créer la **GUI** pour la navigation dans la bibliothèque et les playlists.
5. Implémenter la **CLI** avec sorties JSON (elles partagent les mêmes données et le cœur métier).
6. Ajouter les **20 chansons de démonstration** (données fixes).
7. Tester avec les **3 scénarios de démonstration**. 
8. Documenter et finaliser.
9. Rédiger `report.md` sur le processus de développement.

## Scénarios de démonstration

### 1️⃣ Recherche et favoris
- **CLI** : `musicverse search --query "Calme"` → Affiche les chansons correspondantes.
- **GUI** : Marquer une chanson comme favorite.
- **CLI** : `musicverse list --favorites` → Vérifie que la chanson est bien dans les favoris.

### 2️⃣ Création de playlist par humeur
- **CLI** : `musicverse create-playlist --name "Déprime" --mood "Triste"` → Crée une playlist avec toutes les chansons d’humeur "Triste".
- **GUI** : Vérifier que la playlist "Déprime" contient bien les chansons attendues.

### 3️⃣ Titres similaires et statistiques
- **CLI** : `musicverse similar --song-id 123 --limit 3` → Affiche 3 chansons similaires (même genre/humeur).
- **CLI** : `musicverse simulate-listens --song-id 123 --count 5` → Met à jour les stats.
- **CLI** : `musicverse stats` → Affiche les tops (artistes, genres, chansons) mis à jour.

## Installation et exécution

### Prérequis
- Python 3.9 ou supérieur
- pip (pour l'installation des dépendances)

### Installation

1. Cloner le dépôt :
   ```bash
   git clone <url-du-depot>
   cd MusicVerse
   ```

2. Créer et activer un environnement virtuel :
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Sur Linux/Mac
   # OU
   .venv\Scripts\activate  # Sur Windows
   ```

3. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```

### Exécution

#### Lancer l'interface web (Flask)
```bash
# Depuis le répertoire racine du projet
python -m flask run --with-threads
# L'application sera accessible à http://localhost:5000
```

#### Utiliser la CLI
```bash
# Tous les commandes utilisent le préfixe musicverse
python -m musicverse.cli <commande> [options]
```

## Exemples de commandes CLI

Voici des exemples concrets avec les sorties JSON attendues :

### Recherche de chansons
```bash
# Rechercher toutes les chansons avec humeur "Calme"
python -m musicverse.cli search --query "Calme"
```
**Sortie attendue** :
```json
[
  {
    "id": 107,
    "titre": "Something About Us",
    "artiste": "Daft Punk",
    "album": "Discovery",
    "duree": 237,
    "annee": 2001,
    "genre": "Electro",
    "humeur": "Calme",
    "is_favorite": false,
    "ecoutes": 22,
    "derniere_ecoute": "2024-11-05"
  },
  {
    "id": 109,
    "titre": "Clocks",
    "artiste": "Coldplay",
    "album": "A Rush of Blood to the Head",
    "duree": 311,
    "annee": 2002,
    "genre": "Rock",
    "humeur": "Calme",
    "is_favorite": false,
    "ecoutes": 40,
    "derniere_ecoute": "2024-11-12"
  },
  {
    "id": 111,
    "titre": "Viva La Vida",
    "artiste": "Coldplay",
    "album": "Viva la Vida or Death and All His Friends",
    "duree": 245,
    "annee": 2008,
    "genre": "Rock",
    "humeur": "Calme",
    "is_favorite": false,
    "ecoutes": 50,
    "derniere_ecoute": "2024-11-18"
  }
]
```

### Créer une playlist par humeur
```bash
python -m musicverse.cli create-playlist --name "Déprime" --mood "Triste"
```
**Sortie attendue** :
```json
{
  "playlist_id": 1,
  "nom": "Déprime"
}
```

### Trouver des chansons similaires
```bash
# Trouver 3 chansons similaires à la chanson ID 104 (Around the World)
python -m musicverse.cli similar --song-id 104 --limit 3
```
**Sortie attendue** :
```json
[
  {
    "id": 119,
    "titre": "Blinding Lights",
    "artiste": "The Weeknd",
    "album": "After Hours",
    "duree": 200,
    "annee": 2020,
    "genre": "Pop",
    "humeur": "Énergique",
    "is_favorite": false,
    "ecoutes": 95,
    "derniere_ecoute": "2024-11-21"
  },
  {
    "id": 108,
    "titre": "Digital Love",
    "artiste": "Daft Punk",
    "album": "Discovery",
    "duree": 296,
    "annee": 2001,
    "genre": "Electro",
    "humeur": "Romantique",
    "is_favorite": false,
    "ecoutes": 65,
    "derniere_ecoute": "2024-11-20"
  },
  {
    "id": 121,
    "titre": "Levitating",
    "artiste": "Dua Lipa",
    "album": "Future Nostalgia",
    "duree": 203,
    "annee": 2020,
    "genre": "Pop",
    "humeur": "Énergique",
    "is_favorite": false,
    "ecoutes": 62,
    "derniere_ecoute": "2024-11-11"
  }
]
```

### Simuler des écoutes
```bash
# Ajouter 5 écoutes à la chanson ID 104
python -m musicverse.cli simulate-listens --song-id 104 --count 5
```
**Sortie attendue** :
```json
{
  "message": "Added 5 écoutes to song 104"
}
```

### Lister les favoris
```bash
python -m musicverse.cli list --favorites
```
**Sortie attendue** (si aucune chanson favorite) :
```json
[]
```

### Afficher les statistiques
```bash
python -m musicverse.cli stats
```
**Sortie attendue** :
```json
{
  "top_artistes": [
    {"artiste": "Daft Punk", "total_ecoutes": 222},
    {"artiste": "Coldplay", "total_ecoutes": 190},
    {"artiste": "Queen", "total_ecoutes": 166}
  ],
  "top_genres": [
    {"genre": "Pop", "total_ecoutes": 371},
    {"genre": "Rock", "total_ecoutes": 356},
    {"genre": "Electro", "total_ecoutes": 222}
  ],
  "most_listened": {
    "titre": "Blinding Lights",
    "artiste": "The Weeknd",
    "ecoutes": 95
  }
}
```

### Lister toutes les chansons
```bash
python -m musicverse.cli list
```
Affiche la liste complète des 20 chansons avec toutes leurs métadonnées.

## Structure du projet

```
musicverse/
├── app/                  # Interface web (Flask)
│   ├── __init__.py       # Factory Flask
│   ├── routes.py         # Routes web
│   ├── static/           # CSS, JS
│   └── templates/        # Templates HTML
├── cli/                  # Interface CLI
│   └── __main__.py       # Entry point CLI
├── core/                 # Cœur métier
│   ├── database.py       # Base de données SQLite
│   ├── models.py         # Modèles (Song, Playlist)
│   ├── repository.py     # CRUD operations
│   └── services.py       # Logique métier
└── data/
    └── demo_songs.json   # 20 chansons de démonstration

musicverse.db            # Base de données SQLite (générée)
musicverse_audio/        # Fichiers audio (exclus de Git)
events/                  # Logs Vibe (à committer)
.vibe/                   # Configuration hooks Vibe
```

## Contraintes du mini-projet
- Projet réalisé en **groupe de deux ou trois personnes**. 
- Code et développement suivis dans Git.
- Application au moins partiellement utilisable par un agent.
- Utilisation de Mistral Vibe et conservation des événements enregistrés dans `events/`.
- Cible indicative du cours : un projet assez conséquent pour commencer à passer à l’échelle (environ vingt fichiers de code et cinquante commits).
