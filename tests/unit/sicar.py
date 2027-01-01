import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx

from SICAR import FileType, Polygon, Sicar, State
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

API = "https://consulta.car.gov.br/api"
S3_URL = "https://s3.example.com/file?X-Amz-Signature=abc"
CITIES = [
    {"id": 1600303, "name": "Macapá", "bounderBox": "POLYGON(())"},
    {"id": 1600600, "name": "Santana", "bounderBox": "POLYGON(())"},
    {"id": 1600501, "name": "Pedra Branca do Amapari", "bounderBox": "POLYGON(())"},
]


def response(status_code=httpx.codes.OK, text="", json=None):
    mock = MagicMock(status_code=status_code, text=text)
    mock.json.return_value = json
    return mock


def stream(status_code=httpx.codes.OK, chunks=(b"abc", b"def"), headers=None):
    mock = MagicMock(status_code=status_code)
    mock.headers = {"Content-Length": "6"} if headers is None else headers
    mock.iter_bytes.return_value = iter(chunks)
    context = MagicMock()
    context.__enter__.return_value = mock
    return context


class SicarTestCase(unittest.TestCase):
    def setUp(self):
        self.sicar = Sicar()
        self.sicar._session = MagicMock()
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        sleep = patch("SICAR.sicar.time.sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)
        tqdm = patch("SICAR.sicar.tqdm")
        self.tqdm = tqdm.start()
        self.addCleanup(tqdm.stop)


class SessionTestCase(unittest.TestCase):
    @patch("httpx.Client")
    def test_create_session_with_default_headers(self, client):
        sicar = Sicar()
        client.assert_called_once_with()
        headers = sicar._session.headers.update.call_args.args[0]
        self.assertNotIn("Connection", headers)
        self.assertIn("User-Agent", headers)

    @patch("httpx.Client")
    def test_create_session_with_custom_headers(self, client):
        sicar = Sicar(headers={"Custom-Header": "Value"})
        sicar._session.headers.update.assert_called_once_with(
            {"Custom-Header": "Value"}
        )


class GetTestCase(SicarTestCase):
    def test_get_success(self):
        self.sicar._session.get.return_value = response()
        self.assertIs(
            self.sicar._get("https://example.com", params={"a": 1}),
            self.sicar._session.get.return_value,
        )
        self.sicar._session.get.assert_called_once_with(
            "https://example.com", params={"a": 1}
        )

    def test_get_bad_status(self):
        self.sicar._session.get.return_value = response(httpx.codes.NOT_FOUND)
        with self.assertRaises(UrlNotOkException):
            self.sicar._get("https://example.com")

    def test_get_retries_dropped_connection_once(self):
        self.sicar._session.get.side_effect = [
            httpx.RemoteProtocolError("Server disconnected"),
            response(),
        ]
        self.sicar._get("https://example.com")
        self.assertEqual(self.sicar._session.get.call_count, 2)

    def test_get_dropped_connection_twice(self):
        self.sicar._session.get.side_effect = httpx.RemoteProtocolError("boom")
        with self.assertRaises(UrlNotOkException):
            self.sicar._get("https://example.com")
        self.assertEqual(self.sicar._session.get.call_count, 2)

    def test_get_transport_error(self):
        self.sicar._session.get.side_effect = httpx.ConnectError("boom")
        with self.assertRaises(UrlNotOkException) as context:
            self.sicar._get("https://example.com")
        self.assertEqual(context.exception.reason, "ConnectError: boom")


class ParseTestCase(unittest.TestCase):
    def test_parse_state(self):
        self.assertIs(Sicar._parse_state(State.MG), State.MG)
        self.assertIs(Sicar._parse_state("mg"), State.MG)
        with self.assertRaises(StateCodeNotValidException):
            Sicar._parse_state("XX")

    def test_parse_polygon(self):
        self.assertIs(Sicar._parse_polygon(Polygon.APPS), Polygon.APPS)
        self.assertIs(Sicar._parse_polygon("apps"), Polygon.APPS)
        with self.assertRaises(PolygonNotValidException):
            Sicar._parse_polygon("NOPE")

    def test_parse_file_type(self):
        self.assertIs(Sicar._parse_file_type(FileType.CSV), FileType.CSV)
        self.assertIs(Sicar._parse_file_type("gpkg"), FileType.GPKG)
        self.assertIs(Sicar._parse_file_type("shp"), FileType.SHAPEFILE)
        with self.assertRaises(FileTypeNotValidException):
            Sicar._parse_file_type("pdf")

    def test_theme(self):
        self.assertEqual(Sicar._theme(Polygon.APPS, FileType.CSV), "APP")
        self.assertEqual(Sicar._theme(Polygon.APPS, FileType.GPKG), "APP")
        self.assertEqual(Sicar._theme(Polygon.APPS, FileType.SHAPEFILE), "APPS")
        self.assertEqual(
            Sicar._theme(Polygon.LEGAL_RESERVE, FileType.CSV), "RESERVA_LEGAL"
        )

    def test_normalize(self):
        self.assertEqual(Sicar._normalize("  São   Paulo "), "sao paulo")
        self.assertEqual(Sicar._normalize("PAU D'ARCO"), "pau d'arco")


class CitiesTestCase(SicarTestCase):
    def setUp(self):
        super().setUp()
        self.sicar._session.get.return_value = response(json=CITIES)

    def test_get_cities_is_cached(self):
        expected = {
            "Macapá": 1600303,
            "Santana": 1600600,
            "Pedra Branca do Amapari": 1600501,
        }
        self.assertEqual(self.sicar.get_cities("ap"), expected)
        cities = self.sicar.get_cities(State.AP)
        self.assertEqual(cities, expected)
        self.sicar._session.get.assert_called_once_with(f"{API}/state/getCitiesByUf/AP")
        cities.clear()
        self.assertEqual(self.sicar.get_cities(State.AP), expected)

    def test_resolve_city(self):
        for city in ["Macapá", "macapa", " MACAPÁ ", 1600303]:
            self.assertEqual(self.sicar._resolve_city(State.AP, city), "Macapá")

    def test_resolve_city_invalid(self):
        for city in ["Belém", 1234567]:
            with self.assertRaises(CityNotValidException):
                self.sicar._resolve_city(State.AP, city)


class GetFileUrlTestCase(SicarTestCase):
    def test_state_csv(self):
        self.sicar._session.get.return_value = response(text=f" {S3_URL}\n")
        self.assertEqual(
            self.sicar._get_file_url(State.AC, Polygon.APPS, FileType.CSV), S3_URL
        )
        self.sicar._session.get.assert_called_once_with(
            f"{API}/downloadBase/get-url-file-s3",
            params={"fileName": "AC_APP.csv", "typeFile": "csv"},
        )

    def test_city_gpkg(self):
        self.sicar._session.get.return_value = response(text=S3_URL)
        self.sicar._get_file_url(
            State.AP, Polygon.AREA_FALL, FileType.GPKG, city="Macapá"
        )
        self.sicar._session.get.assert_called_once_with(
            f"{API}/downloadBase/get-url-file-s3",
            params={"fileName": "AP_Macapá_AREA_POUSIO.gpkg", "typeFile": "gpkg"},
        )

    def test_state_shapefile(self):
        self.sicar._session.get.return_value = response(text=S3_URL)
        self.sicar._get_file_url(State.MG, Polygon.APPS, FileType.SHAPEFILE)
        self.sicar._session.get.assert_called_once_with(
            f"{API}/geo/zip", params={"uf": "MG", "tema": "APPS"}
        )

    def test_not_found(self):
        self.sicar._session.get.return_value = response(httpx.codes.NOT_FOUND)
        with self.assertRaises(PolygonNotFoundException) as context:
            self.sicar._get_file_url(State.AC, Polygon.APPS, FileType.CSV)
        self.assertEqual(context.exception.file_name, "AC_APP.csv")

    def test_server_error(self):
        self.sicar._session.get.return_value = response(
            httpx.codes.INTERNAL_SERVER_ERROR, text="https://oops"
        )
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            self.sicar._get_file_url(State.AC, Polygon.APPS, FileType.SHAPEFILE)
        self.assertEqual(
            str(context.exception),
            f"Failed to download polygon! SICAR answered HTTP 500 Internal Server Error"
            f" for {API}/geo/zip?uf=AC&tema=APPS (an error on SICAR's side; try again later)",
        )

    def test_client_error(self):
        self.sicar._session.get.return_value = response(httpx.codes.FORBIDDEN)
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            self.sicar._get_file_url(State.AC, Polygon.APPS, FileType.CSV)
        self.assertEqual(
            context.exception.reason,
            f"SICAR answered HTTP 403 Forbidden for {API}/downloadBase/get-url-file-s3"
            "?fileName=AC_APP.csv&typeFile=csv",
        )

    def test_unexpected_body(self):
        self.sicar._session.get.return_value = response(text="<html>")
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            self.sicar._get_file_url(State.AC, Polygon.APPS, FileType.CSV)
        self.assertIn(
            "SICAR answered '<html>' instead of a download URL", str(context.exception)
        )


class DownloadFileTestCase(SicarTestCase):
    def setUp(self):
        super().setUp()
        self.path = Path(self.folder.name) / "AC_APPS.zip"

    def test_success(self):
        self.sicar._session.stream.return_value = stream()
        self.assertEqual(
            self.sicar._download_file(S3_URL, self.path, "desc", 3, 10), self.path
        )
        self.assertEqual(self.path.read_bytes(), b"abcdef")
        self.assertEqual(os.listdir(self.folder.name), ["AC_APPS.zip"])
        self.sicar._session.stream.assert_called_once_with("GET", S3_URL, timeout=10)
        self.sicar._session.stream.return_value.__enter__.return_value.iter_bytes.assert_called_once_with(
            3
        )

    def test_skips_complete_file_when_not_overwriting(self):
        self.path.write_bytes(b"abcdef")
        self.sicar._session.stream.return_value = stream()
        with self.assertLogs("SICAR", level="INFO"):
            path = self.sicar._download_file(S3_URL, self.path, "desc", overwrite=False)
        self.assertEqual(path, self.path)
        self.sicar._session.stream.return_value.__enter__.return_value.iter_bytes.assert_not_called()
        self.assertEqual(os.listdir(self.folder.name), ["AC_APPS.zip"])

    def test_redownloads_incomplete_file_when_not_overwriting(self):
        self.path.write_bytes(b"abc")
        self.sicar._session.stream.return_value = stream()
        self.sicar._download_file(S3_URL, self.path, "desc", overwrite=False)
        self.assertEqual(self.path.read_bytes(), b"abcdef")

    def test_redownloads_when_size_unknown(self):
        self.path.write_bytes(b"abcdef")
        self.sicar._session.stream.return_value = stream(headers={}, chunks=(b"new",))
        self.sicar._download_file(S3_URL, self.path, "desc", overwrite=False)
        self.assertEqual(self.path.read_bytes(), b"new")

    def test_overwrites_by_default(self):
        self.path.write_bytes(b"old!!!")
        self.sicar._session.stream.return_value = stream()
        self.sicar._download_file(S3_URL, self.path, "desc")
        self.assertEqual(self.path.read_bytes(), b"abcdef")

    def test_progress_bar(self):
        for progress in (True, False):
            self.sicar._session.stream.return_value = stream()
            self.sicar._download_file(S3_URL, self.path, "desc", progress=progress)
            self.assertEqual(self.tqdm.call_args.kwargs["disable"], not progress)

    def test_success_without_content_length(self):
        self.sicar._session.stream.return_value = stream(headers={})
        self.sicar._download_file(S3_URL, self.path, "desc")
        self.assertEqual(self.path.read_bytes(), b"abcdef")

    def test_bad_status(self):
        self.sicar._session.stream.return_value = stream(httpx.codes.FORBIDDEN)
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            self.sicar._download_file(S3_URL, self.path, "desc")
        self.assertEqual(
            context.exception.reason, "The file server answered HTTP 403 Forbidden"
        )
        self.assertEqual(os.listdir(self.folder.name), [])

    def test_connect_timeout_does_not_blame_sicar(self):
        # The file server, unlike the API, accepts connections from outside Brazil.
        self.sicar._session.stream.side_effect = httpx.ConnectTimeout("timed out")
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            self.sicar._download_file(S3_URL, self.path, "desc")
        self.assertEqual(context.exception.reason, "ConnectTimeout: timed out")

    def test_interrupted_download_leaves_no_file(self):
        def chunks():
            yield b"abc"
            raise httpx.ReadTimeout("timeout")

        self.sicar._session.stream.return_value = stream(chunks=chunks())
        with self.assertRaises(FailedToDownloadPolygonException) as context:
            self.sicar._download_file(S3_URL, self.path, "desc")
        self.assertEqual(context.exception.reason, "ReadTimeout: timeout")
        self.assertEqual(os.listdir(self.folder.name), [])


class DownloadTestCase(SicarTestCase):
    def setUp(self):
        super().setUp()
        self.sicar._get_file_url = MagicMock(return_value=S3_URL)
        self.sicar._download_file = MagicMock(side_effect=lambda url, path, **_: path)

    def test_download_state(self):
        folder = Path(self.folder.name) / "new"
        path = self.sicar.download_state("ac", "apps", folder)
        self.assertEqual(path, folder / "AC_APPS.zip")
        self.assertTrue(folder.is_dir())
        self.sicar._get_file_url.assert_called_once_with(
            State.AC, Polygon.APPS, FileType.SHAPEFILE, None
        )
        self.sicar._download_file.assert_called_once_with(
            S3_URL,
            folder / "AC_APPS.zip",
            description="Downloading 'APPS' (SHP) for 'AC'",
            chunk_size=1024,
            timeout=60,
            overwrite=True,
            progress=True,
        )

    def test_download_state_file_type(self):
        path = self.sicar.download_state(
            State.AC, Polygon.APPS, self.folder.name, file_type="csv"
        )
        self.assertEqual(path, Path(self.folder.name) / "AC_APPS.csv")

    def test_download_city(self):
        self.sicar._session.get.return_value = response(json=CITIES)
        path = self.sicar.download_city(
            "AP", "macapa", Polygon.AREA_FALL, self.folder.name
        )
        self.assertEqual(path, Path(self.folder.name) / "AP_Macapá_AREA_POUSIO.gpkg")
        self.sicar._get_file_url.assert_called_once_with(
            State.AP, Polygon.AREA_FALL, FileType.GPKG, "Macapá"
        )

    def test_download_city_rejects_shapefile(self):
        with self.assertRaises(FileTypeNotValidException):
            self.sicar.download_city(
                "AP", "Macapá", Polygon.APPS, file_type=FileType.SHAPEFILE
            )
        self.sicar._session.get.assert_not_called()

    def test_retries_then_succeeds(self):
        self.sicar._get_file_url.side_effect = [
            FailedToDownloadPolygonException(),
            httpx.ConnectError("boom"),
            S3_URL,
        ]
        path = self.sicar.download_state(State.AC, Polygon.APPS, self.folder.name)
        self.assertEqual(path, Path(self.folder.name) / "AC_APPS.zip")
        self.assertEqual(self.sicar._get_file_url.call_count, 3)
        self.assertEqual(self.sleep.call_count, 2)

    def test_gives_up_after_tries(self):
        self.sicar._download_file.side_effect = FailedToDownloadPolygonException("boom")
        with self.assertLogs("SICAR", level="WARNING") as logs:
            self.assertIsNone(
                self.sicar.download_state(State.AC, Polygon.APPS, self.folder.name, 2)
            )
        self.assertIn(
            "Gave up on 'APPS' (SHP) for 'AC' after 2 attempt(s)."
            " Last error: Failed to download polygon! boom",
            logs.output[-1],
        )
        self.assertEqual(self.sicar._download_file.call_count, 2)
        self.assertEqual(self.sleep.call_count, 1)

    def test_gives_up_explains_connection_failure(self):
        self.sicar._get_file_url.side_effect = httpx.ConnectTimeout("timed out")
        with self.assertLogs("SICAR", level="WARNING") as logs:
            self.assertIsNone(
                self.sicar.download_state(State.AC, Polygon.APPS, self.folder.name)
            )
        self.assertIn("ConnectTimeout: timed out (could not connect", logs.output[-1])

    def test_not_found_does_not_retry(self):
        self.sicar._get_file_url.side_effect = PolygonNotFoundException("AC_APP.csv")
        with self.assertLogs("SICAR", level="WARNING"):
            self.assertIsNone(
                self.sicar.download_state(State.AC, Polygon.APPS, self.folder.name)
            )
        self.sicar._get_file_url.assert_called_once()
        self.sleep.assert_not_called()

    def test_download_country(self):
        self.sicar.download_state = MagicMock(return_value=Path("x.gpkg"))
        result = self.sicar.download_country(
            Polygon.APPS,
            self.folder.name,
            2,
            10,
            5,
            file_type="gpkg",
            overwrite=False,
            progress=False,
        )
        self.assertEqual(result, {state.value: Path("x.gpkg") for state in State})
        self.sicar.download_state.assert_any_call(
            state=State.MG,
            polygon=Polygon.APPS,
            folder=self.folder.name,
            tries=2,
            chunk_size=10,
            timeout=5,
            file_type="gpkg",
            overwrite=False,
            progress=False,
        )


class ReleaseDatesTestCase(SicarTestCase):
    def test_get_release_dates(self):
        # 1796099697000 ms is 2026-12-01 04:34:57 UTC, 01:34:57 in Brasília.
        self.sicar._session.get.return_value = response(text="1796099697000")
        dates = self.sicar.get_release_dates()
        self.assertEqual(dates, dict.fromkeys(Polygon, "01/12/2026"))
        self.sicar._session.get.assert_any_call(
            f"{API}/theme/latest-update", params={"theme": "APP"}
        )

    def test_get_release_dates_uses_brasilia_time(self):
        # 1796086800000 ms is 2026-12-01 01:00 UTC, still 30/11 in Brasília.
        self.sicar._session.get.return_value = response(text="1796086800000")
        self.assertEqual(set(self.sicar.get_release_dates().values()), {"30/11/2026"})

    def test_get_release_dates_request_failure(self):
        self.sicar._session.get.return_value = response(httpx.codes.BAD_GATEWAY)
        with self.assertRaises(FailedToGetReleaseDateException):
            self.sicar.get_release_dates()

    def test_get_release_dates_connect_timeout(self):
        self.sicar._session.get.side_effect = httpx.ConnectTimeout("timed out")
        with self.assertRaises(FailedToGetReleaseDateException) as context:
            self.sicar.get_release_dates()
        message = str(context.exception)
        self.assertIn(f"{API}/theme/latest-update?theme=AREA_IMOVEL", message)
        self.assertIn("ConnectTimeout: timed out (could not connect", message)

    def test_get_release_dates_bad_body(self):
        self.sicar._session.get.return_value = response(text="<html>")
        with self.assertRaises(FailedToGetReleaseDateException):
            self.sicar.get_release_dates()
