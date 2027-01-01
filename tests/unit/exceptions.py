import unittest

from SICAR.exceptions import (
    CityNotValidException,
    FailedToDownloadPolygonException,
    FailedToGetReleaseDateException,
    FileTypeNotValidException,
    PolygonNotFoundException,
    PolygonNotValidException,
    StateCodeNotValidException,
    UrlNotOkException,
)


class ExceptionTestCase(unittest.TestCase):
    def test_url_not_ok_exception(self):
        url = "https://gilsonurbano.com"
        with self.assertRaises(UrlNotOkException) as context:
            raise UrlNotOkException(url)
        self.assertEqual(str(context.exception), f"Oh no! Failed to access {url}!")
        self.assertIsNone(context.exception.reason)

    def test_url_not_ok_exception_with_reason(self):
        error = UrlNotOkException("https://example.com", "HTTP 500")
        self.assertEqual(error.reason, "HTTP 500")
        self.assertEqual(
            str(error), "Oh no! Failed to access https://example.com! HTTP 500"
        )

    def test_state_code_not_valid_exception(self):
        state = "XYZ"
        with self.assertRaises(StateCodeNotValidException) as context:
            raise StateCodeNotValidException(state)
        self.assertEqual(str(context.exception), f"State code {state} not valid!")

    def test_polygon_not_valid_exception(self):
        state = "XYZ"
        with self.assertRaises(PolygonNotValidException) as context:
            raise PolygonNotValidException(state)
        self.assertEqual(str(context.exception), f"Polygon {state} not valid!")

    def test_file_type_not_valid_exception(self):
        self.assertEqual(
            str(FileTypeNotValidException("PDF")), "File type PDF not valid!"
        )
        self.assertEqual(
            str(FileTypeNotValidException("SHP", "is only available per state")),
            "File type SHP is only available per state!",
        )

    def test_city_not_valid_exception(self):
        error = CityNotValidException("AP", "Belém")
        self.assertEqual((error.state, error.city), ("AP", "Belém"))
        self.assertEqual(str(error), "City Belém not found in state AP!")

    def test_polygon_not_found_exception(self):
        error = PolygonNotFoundException("AC_APP.csv")
        self.assertEqual(error.file_name, "AC_APP.csv")
        self.assertEqual(str(error), "File AC_APP.csv not found in SICAR!")

    def test_failed_to_download_polygon_exception(self):
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            raise FailedToDownloadPolygonException()
        self.assertEqual(str(context.exception), "Failed to download polygon!")
        self.assertIsNone(context.exception.reason)

    def test_failed_to_download_polygon_exception_with_reason(self):
        error = FailedToDownloadPolygonException("HTTP 500")
        self.assertEqual(error.reason, "HTTP 500")
        self.assertEqual(str(error), "Failed to download polygon! HTTP 500")

    def test_failed_to_get_release_dates_exception(self):
        with self.assertRaises(FailedToGetReleaseDateException) as context:
            raise FailedToGetReleaseDateException()
        self.assertEqual(str(context.exception), "Failed to get release date!")
        self.assertIsNone(context.exception.reason)

    def test_failed_to_get_release_dates_exception_with_reason(self):
        error = FailedToGetReleaseDateException("HTTP 500")
        self.assertEqual(error.reason, "HTTP 500")
        self.assertEqual(str(error), "Failed to get release date! HTTP 500")
