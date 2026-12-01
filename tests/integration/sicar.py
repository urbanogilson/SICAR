import logging
import tempfile
import unittest
from pathlib import Path

from SICAR import FileType, Polygon, Sicar, State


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

    def test_get_cities(self):
        self.assertEqual(self._car.get_cities(State.AP)["Macapá"], 1600303)

    def test_get_release_dates(self):
        self.assertEqual(set(self._car.get_release_dates()), set(Polygon))
