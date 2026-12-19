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