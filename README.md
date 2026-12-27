# Card Games Streamlit

Application web en Python/Streamlit proposant deux jeux de cartes, une navigation multipage, des statistiques persistantes avec SQLite et une page d’analyses pour explorer les parties jouées ou simulées.

## Fonctionnalités

- Jeux disponibles : **Blackjack** et **Bataille**.
- Navigation distincte entre la page de jeu et la page d’analyses.
- Profil joueur saisi depuis l’interface.
- Règles consultables depuis la page des jeux.
- Nouvelle partie, rejouer et abandon.
- Statistiques agrégées de victoires, défaites et égalités par joueur et jeu.
- Enregistrement détaillé des parties dans SQLite.
- Analyses interactives avec filtres, indicateurs, tableaux, graphiques et export CSV.
- Génération de parties automatiques avec limite de temps configurable par utilisation.
- Suppression des parties simulées ou de données correspondant à des critères.

## Jeux

### Blackjack

Le joueur affronte le croupier.

- Deux cartes sont distribuées au joueur et au croupier.
- Une carte du croupier est visible au départ.
- Les figures valent 10, les As sont comptés en 1 ou 11 selon le total optimal.
- Le joueur peut tirer ou s’arrêter.
- Le croupier tire jusqu’à atteindre au moins 17.
- Un Blackjack naturel en deux cartes donne une victoire immédiate, sauf égalité si le croupier obtient aussi un Blackjack naturel.

Pour chaque partie, l’application peut enregistrer :

- cartes initiales du joueur ;
- carte(s) visible(s) initialement du croupier ;
- cartes tirées ;
- actions du joueur ;
- nombre de Blackjacks ;
- nombre de dépassements.

### Bataille

Le joueur affronte un bot.

- Chaque tour révèle une carte pour chaque camp.
- La carte la plus forte remporte le pli.
- Une égalité déclenche une bataille avec des cartes supplémentaires.
- Plusieurs règles de victoire sont disponibles.

Modes proposés :

- **Bataille classique** : gagner toutes les cartes.
- **Bataille nombre de plis** : déterminer le vainqueur selon le nombre de cartes après le nombre de plis choisi.
- **Bataille score** : atteindre le score choisi.
- **Bataille nombre de victoire** : premier camp à atteindre le nombre de plis gagnés choisi.

Les objectifs fixes suivants sont utilisés pour les modes concernés :

`5`, `10`, `15`, `20`, `30`.

Pour chaque partie de Bataille, l’application peut enregistrer :

- mode de jeu ;
- paramètre/objectif ;
- nombre de tours ;
- nombre de batailles ;
- résultat ;
- événements des plis et cartes observées.

## Page de jeux

La page **Jeux** permet :

- de choisir le joueur ;
- de choisir Blackjack ou Bataille ;
- de sélectionner un mode Bataille ;
- de choisir un objectif fixe lorsque le mode le nécessite ;
- de consulter les règles ;
- de démarrer une partie ;
- d’abandonner une partie ;
- de rejouer après une issue ;
- de consulter les statistiques globales du joueur dans la barre latérale.

Abandonner une partie en cours l’enregistre comme abandon, sans l’ajouter aux compteurs de victoire/défaite/égalité.

## Page d’analyses

La page **Analyses** est séparée de la page de jeu afin de conserver une navigation discrète.

Elle propose des filtres pour :

- joueur ;
- jeu ;
- résultat ;
- inclusion des abandons.

Les analyses disponibles comprennent notamment :

- nombre de parties ;
- taux de victoire ;
- taux de victoire hors égalités ;
- nombre d’égalités ;
- taux d’abandon ;
- répartition des résultats ;
- taux de victoire par jeu ;
- performance par mode ;
- performance par mode, paramètre et nombre de parties ;
- distribution des tours de Bataille ;
- distribution des batailles de Bataille ;
- mains initiales et cartes tirées au Blackjack ;
- cartes visibles initialement du croupier ;
- actions du joueur ;
- nombre de Blackjacks et de dépassements ;
- cartes observées par rang, couleur et camp ;
- fréquence des événements ;
- gagnants des plis ;
- tableau détaillé des parties ;
- export CSV des données filtrées.

Chaque analyse est accompagnée d’une description indiquant ce qu’elle représente et les précautions d’interprétation utiles.

Les noms normalisés utilisés dans les analyses sont :

- `blackjack` ;
- `bataille classique` ;
- `bataille nombre de plis` ;
- `bataille score` ;
- `bataille nombre de victoire`.

Pour les modes paramétrés, le paramètre et le total correspondant sont affichés.

## Parties automatiques

La page d’analyses permet de générer des parties :

- Blackjack ou Bataille ;
- joueur simulé configurable ;
- nombre de parties souhaité ;
- limite de temps par utilisation, de 1 à 300 secondes ;
- mode Bataille sélectionnable ;
- objectif fixe sélectionnable pour les modes paramétrés.

Il n’existe pas de limite sur la quantité totale de données enregistrées. La limite ne porte que sur la durée d’une seule utilisation de génération ; si elle est atteinte, les parties restantes ne sont pas générées pendant cette utilisation.

Les parties générées sont marquées comme simulées dans la base.

## Suppression des données

La page d’analyses permet :

- de choisir le jeu à supprimer : tous, Blackjack ou Bataille ;
- pour la Bataille, de choisir tous les modes ou un mode précis ;
- de supprimer uniquement les parties simulées ;
- de supprimer les données correspondant aux critères sélectionnés.

Les suppressions sont permanentes et demandent une confirmation.

## Données enregistrées

La base principale est `data/stats.db`.

Elle contient notamment :

- statistiques agrégées par joueur et jeu ;
- journal des parties ;
- parties avec joueur, jeu, résultat, mode, paramètre, état final et indicateur simulé ;
- événements séquentiels de partie ;
- événements de cartes avec camp, rang, couleur et code de carte.

Les champs principaux d’une partie comprennent :

- jeu ;
- mode canonique ;
- paramètre ;
- victoire/défaite/égalité ;
- nombre de tours et de batailles pour les parties de Bataille ;
- données spécifiques au Blackjack décrites plus haut.

## Architecture

```text
.
├── app.py                 # Entrypoint Streamlit et navigation
├── app_pages/
│   ├── games.py           # Page des jeux
│   └── analysis.py        # Page d'analyses et données automatiques
├── analytics/
│   └── generator.py       # Génération de parties
├── core/
│   ├── card.py            # Cartes et valeurs
│   ├── deck.py            # Paquet de cartes
│   └── hand.py            # Calcul des mains Blackjack
├── games/
│   ├── base.py            # Interface commune des jeux
│   ├── registry.py        # Découverte/enregistrement des jeux
│   ├── blackjack.py       # Implémentation Blackjack
│   └── war.py             # Implémentation Bataille
├── storage/
│   └── stats.py           # Accès SQLite, statistiques et analyses
├── ui/
│   ├── components.py      # Composants d'interface
│   └── theme.css          # Thème
├── data/
│   └── stats.db           # Base SQLite
└── requirements.txt
```

## Installation

Prérequis :

- Python 3.11 ou supérieur recommandé ;
- `pip`.

Depuis la racine du projet :

```bash
python -m venv .venv
```

Activation sous Windows PowerShell :

```powershell
.venv\Scripts\Activate.ps1
```

Installation des dépendances :

```bash
python -m pip install -r requirements.txt
```

Lancement :

```bash
streamlit run app.py
```

Puis ouvrir l’adresse indiquée par Streamlit, généralement `http://localhost:8501`.

## Dépendances principales

- Streamlit ;
- Pandas ;
- SQLite via la bibliothèque standard Python.

## Notes

- Les données SQLite sont locales au projet.
- La base peut évoluer entre versions ; des colonnes peuvent être ajoutées automatiquement pour conserver la compatibilité des schémas existants.
- Les suppressions sont irréversibles.
- Les données simulées servent à tester et alimenter les analyses ; elles sont distinguées des parties réelles.
