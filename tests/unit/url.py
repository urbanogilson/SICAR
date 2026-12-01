import unittest

from SICAR.url import Url


class UrlTestCase(unittest.TestCase):
    def test_urls(self):
        self.assertEqual(Url._BASE, "https://consulta.car.gov.br")
        self.assertEqual(Url._API, "https://consulta.car.gov.br/api")
        self.assertEqual(
            Url._DOWNLOAD_URL,
            "https://consulta.car.gov.br/api/downloadBase/get-url-file-s3",
        )
        self.assertEqual(Url._SHAPEFILE_URL, "https://consulta.car.gov.br/api/geo/zip")
        self.assertEqual(
            Url._CITIES, "https://consulta.car.gov.br/api/state/getCitiesByUf"
        )
        self.assertEqual(
            Url._RELEASE_DATE, "https://consulta.car.gov.br/api/theme/latest-update"
        )
