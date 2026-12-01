import unittest

from SICAR import FileType


class FileTypeTestCase(unittest.TestCase):
    def test_enum_values(self):
        self.assertEqual(FileType.SHAPEFILE, "SHP")
        self.assertEqual(FileType.CSV, "CSV")
        self.assertEqual(FileType.GPKG, "GPKG")

    def test_extension(self):
        self.assertEqual(FileType.SHAPEFILE.extension, "zip")
        self.assertEqual(FileType.CSV.extension, "csv")
        self.assertEqual(FileType.GPKG.extension, "gpkg")
