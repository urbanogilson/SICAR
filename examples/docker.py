import logging
import pprint

from SICAR import FileType, Polygon, Sicar, State

# Show SICAR's per-attempt download logs
logging.basicConfig(level=logging.INFO)
logging.getLogger("SICAR").setLevel(logging.DEBUG)

# Create Sicar instance
car = Sicar()

# Get the release date of each polygon
pprint.pprint(car.get_release_dates())

# Download the fallow area polygon for the Roraima state (zipped shapefile)
car.download_state(state=State.RR, polygon=Polygon.AREA_FALL, folder="data/Roraima")

# Download the fallow area polygon for the city of Boa Vista as a GeoPackage
car.download_city(
    state=State.RR,
    city="Boa Vista",
    polygon=Polygon.AREA_FALL,
    folder="data/Roraima",
    file_type=FileType.GPKG,
)

# Download APPS polygons for all states in Brazil
# car.download_country(polygon=Polygon.APPS, folder="data/Brazil")
