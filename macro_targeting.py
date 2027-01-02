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
from dataclasses import dataclass
from shapely.geometry import Polygon, box, shape
import geopandas as gpd
import requests
import h3

# Dossiers de travail créés automatiquement
CACHE_DIR = Path("cache")
OUTPUT_DIR = Path("outputs")
CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


# Pondérations du score composite (doivent sommer à 1.0)
weights = {
	"activite": 0.45, # Priorité n°1 : sans grandes toitures/parkings, pas de prospects
	"solaire": 0.35,  # Rentabilité intrinsèque du kWc installé
	"reseau": 0.20    # Facilité et coût du raccordement au poste source
}


# =============================================================================
# 0. CONFIGURATION DU TERRITOIRE (point d'extension multi-territoires)
# =============================================================================
@dataclass
class TerritoryConfig:
	"""
	Décrit la zone à analyser. Pour élargir à un autre territoire plus tard,
	il suffit de créer une nouvelle instance avec un autre département,
	une bounding box, ou un fichier GeoJSON (France ou étranger).
	"""
	name: str                    # Nom court utilisé pour cache et exports
	grid_file: str | None=None   # Export Caparéseau (CSV/JSON)
	# Traçage de la frontière de la région à analyser
	geojson_path: str | None=None                        # Priorité 1
	bbox: tuple[float, float, float, float] | None=None  # Priorité 2
	fr_department: str | None=None                       # Priorité 3     
	# Découpage de la région en mailles
	mode: str="h3"          # "h3" (hexagones réguliers) ou "commune" (France)
	h3_resolution: int=7    # Résolution 7 ≈ 5,16 km² par hexagone (8 ≈ 0,74 km²)


# =============================================================================
# 1. DÉCOUPAGE DU TERRITOIRE EN MAILLES
# =============================================================================
def load_territory_geometry(cfg: TerritoryConfig):
	"""
	Retourne le polygone du territoire en WGS84 (EPSG:4326, degrés lon/lat).
	Tout le reste du pipeline travaille à partir de cette géométrie standard.
	"""
	# Priorité 1
	if cfg.geojson_path:
		gdf = gpd.read_file(cfg.geojson_path).to_crs(epsg=4326)
		return gdf.union_all()

	# Priorité 2
	if cfg.bbox:
		min_lon, min_lat, max_lon, max_lat = cfg.bbox
		return box(min_lon, min_lat, max_lon, max_lat)

	# Priorité 3
	if cfg.fr_department:
		# API officielle et gratuite de l'État français (contours administratifs)
		url = (
			f"https://geo.api.gouv.fr/departements/{cfg.fr_department}"
			"?fields=nom,code,contour&format=geojson"
		)
		r = requests.get(url, timeout=30)
		r.raise_for_status()
		return shape(r.json()["geometry"])

	raise ValueError("Spécifie fr_department, bbox ou geojson_path dans TerritoryConfig.")


def build_grid(cfg: TerritoryConfig) -> gpd.GeoDataFrame:
	"""
    Découpe le territoire en mailles :
      - mode="h3"      : hexagones réguliers (universel, fonctionne dans le monde entier)
      - mode="commune" : découpage par commune française (pratique pour cibler les mairies/PLU)
    Retourne un GeoDataFrame en EPSG:4326 avec colonnes : cell_id, lat, lon, geometry.
    """
	# Mode Commune
	if cfg.mode == "commune":
		if not cfg.fr_department:
			raise ValueError("Le mode commune nécessite une valeur pour fr_department.")
		url = (
			f"https://geo.api.gouv.fr/departements/{cfg.fr_department}/communes"
			"?fields=nom,code,contour&format=geojson"
		)
		# Récupérer toutes les communes du département
		gdf = gpd.read_file(url).to_crs(epsg=4326)
		# Coordonnées de chaque commune (lat + lon)
		centroids = gdf.geometry.representative_point()
		gdf["cell_id"] = gdf["code"] + "-" + gdf["nom"]
		gdf["lat"] = centroids.y
		gdf["lon"] = centroids.x
		return gdf[["cell_id", "lat", "lon", "geometry"]]

	# Mode H3 : h3.geo_to_cells attend un objet __geo_interface__ en lon/lat
	territory_geom = load_territory_geometry(cfg)
	cells = sorted(h3.geo_to_cells(territory_geom, cfg.h3_resolution))

	# Traiter toutes les sections du territoire
	rows = []
	for cell in cells:
		# Point central de la section
		lt, ln = h3.cell_to_latlng(cell)
		# Sommets de la section
		boundary = [(lg, lt) for lt, lg in h3.cell_to_boundary(cell)]
		# Description finale de la section
		rows.append(
			{"cell_id": cell, "lat": lt, "lon": ln, "geom": Polygon(boundary)}
		)

	return gpd.GeoDataFrame(rows, crs="EPSG:4326")

	
	
	


