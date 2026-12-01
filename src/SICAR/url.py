"""
URL Class Module.

This module defines a class representing CAR URLs for various resources.

Classes:
    Url: Class representing CAR URLs for various resources.
"""


class Url:
    """
    Class representing CAR URLs for various resources.

    Attributes:
        _BASE (str): Base URL for the public consultation website.
        _API (str): Base URL for the public consultation API.
        _DOWNLOAD_URL (str): Returns a pre-signed URL for a CSV or GeoPackage file of a state or city.
        _SHAPEFILE_URL (str): Returns a pre-signed URL for a zipped shapefile of a state.
        _CITIES (str): Lists the cities of a state.
        _RELEASE_DATE (str): Returns the date of the latest data release.
    """

    _BASE = "https://consulta.car.gov.br"
    _API = f"{_BASE}/api"
    _DOWNLOAD_URL = f"{_API}/downloadBase/get-url-file-s3"
    _SHAPEFILE_URL = f"{_API}/geo/zip"
    _CITIES = f"{_API}/state/getCitiesByUf"
    _RELEASE_DATE = f"{_API}/theme/latest-update"
