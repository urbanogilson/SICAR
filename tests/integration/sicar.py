import logging
import tempfile
import unittest
from pathlib import Path

import httpx

from SICAR import FileType, Polygon, Sicar, State
from SICAR.url import Url

# SICAR theme codes whose Polygon value is not simply the code in upper case.
THEME_CODES = {"app": Polygon.APPS, "imovel_rural": Polygon.AREA_PROPERTY}


class TestSicarBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logging.basicConfig(level=logging.WARNING)
        logging.getLogger("SICAR").setLevel(logging.DEBUG)
        cls._car = Sicar()

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_download_state(self):
        for file_type in FileType:
            with self.subTest(file_type=file_type):
                path = self._car.download_state(
                    State.RR, Polygon.AREA_FALL, self.folder.name, file_type=file_type
                )
                self.assertIsInstance(path, Path)
                self.assertGreater(path.stat().st_size, 0)

    def test_download_city(self):
        path = self._car.download_city(
            State.AP, "macapa", Polygon.APPS, self.folder.name
        )
        self.assertEqual(path, Path(self.folder.name) / "AP_Macapá_APPS.gpkg")

    def test_download_skips_existing_file(self):
        first = self._car.download_state(
            State.RR, Polygon.AREA_FALL, self.folder.name, file_type=FileType.GPKG
        )
        modified = first.stat().st_mtime_ns
        second = self._car.download_state(
            State.RR,
            Polygon.AREA_FALL,
            self.folder.name,
            file_type=FileType.GPKG,
            overwrite=False,
        )
        self.assertEqual(second, first)
        self.assertEqual(second.stat().st_mtime_ns, modified)

    def test_themes_match_polygons(self):
        # Fails when SICAR adds, removes or renames a theme, so Polygon can be updated.
        response = httpx.get(f"{Url._API}/geoServices/getGeoServerLayerNames")
        response.raise_for_status()
        themes = {
            THEME_CODES.get(theme["code"]) or Polygon(theme["code"].upper())
            for theme in response.json()
        }
        self.assertEqual(themes, set(Polygon))

    def test_get_cities(self):
        self.assertEqual(self._car.get_cities(State.AP)["Macapá"], 1600303)

    def test_get_release_dates(self):
        self.assertEqual(set(self._car.get_release_dates()), set(Polygon))
