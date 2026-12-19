"""
Étape 1 — Ciblage géographique macro (prospection solaire B2B)
==============================================================
Découpe un territoire en mailles (hexagones H3 ou communes), puis classe chaque
maille selon 3 critères :
  1. Ensoleillement annuel (PVGIS — Europe/Monde)
  2. Densité de zones d'activité (OpenStreetMap — Monde)
  3. Capacité d'accueil du réseau électrique (Caparéseau en France, ou tout CSV/JSON ailleurs)
Sorties générées dans ./outputs/ :
  - <zone>_mailles.csv     : tableau trié par score décroissant
  - <zone>_mailles.geojson : géométries réutilisables à l'étape 2 (ou dans QGIS)
  - <zone>_carte.html      : carte de chaleur interactive ouvrable dans un navigateur
"""

from pathlib import Path

# Dossiers de travail créés automatiquement
CACHE_DIR = Path("cache")
OUTPUT_DIR = Path("outputs")
CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


# Pondérations du score composite (doivent sommer à 1.0 ; ajustées auto si le réseau est absent)
weights = {
    "activite": 0.45, # Priorité n°1 : sans grandes toitures/parkings, pas de prospects
    "solaire": 0.35,  # Rentabilité intrinsèque du kWc installé
    "reseau": 0.20    # Facilité et coût du raccordement au poste source
}


# =============================================================================
# 0. CONFIGURATION DU TERRITOIRE (point d'extension multi-territoires)
# =============================================================================
