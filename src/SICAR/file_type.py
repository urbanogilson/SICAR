"""
File Type Enumeration Module.

This module defines an enumeration representing the file formats SICAR publishes.

Enumerations:
    FileType: Enumeration representing SICAR file formats.
        - SHAPEFILE: Zipped ESRI shapefile (states only)
        - CSV: Attribute table without geometry (states and cities)
        - GPKG: OGC GeoPackage (states and cities)
"""

from enum import Enum


class FileType(str, Enum):
    """
    Enumeration representing SICAR file formats.

    Options:
        - SHAPEFILE: Zipped ESRI shapefile (states only)
        - CSV: Attribute table without geometry (states and cities)
        - GPKG: OGC GeoPackage (states and cities)
    """

    SHAPEFILE = "SHP"
    CSV = "CSV"
    GPKG = "GPKG"

    @property
    def extension(self) -> str:
        """
        File extension of the downloaded file, without the leading dot.

        Returns:
            str: "zip" for shapefiles, otherwise the lowercase format name.
        """
        return "zip" if self is FileType.SHAPEFILE else self.value.lower()
