"""
SICAR Class Module.

This module defines a class representing the Sicar system for managing environmental rural properties in Brazil.

Classes:
    Sicar: Class representing the Sicar system.
"""

import logging
import os
import random
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
from tqdm import tqdm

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
from SICAR.file_type import FileType
from SICAR.polygon import Polygon
from SICAR.state import State
from SICAR.url import Url

logger = logging.getLogger(__name__)

# Per-chunk read timeout (seconds) for polygon downloads; big states take a while to stream.
_DEFAULT_DOWNLOAD_TIMEOUT = 60

# Release dates are published in Brasília time, which has had no daylight saving since 2019.
_BRASILIA = timezone(timedelta(hours=-3))


class Sicar(Url):
    """
    Class representing the Sicar system.

    Sicar is a system for managing environmental rural properties in Brazil.

    It inherits from the Url class to provide access to URLs related to the Sicar system.

    Files are served from pre-signed object storage URLs handed out by the public
    consultation API (https://consulta.car.gov.br/geoservices), so no captcha is involved.
    """

    def __init__(self, headers: dict[str, str] | None = None) -> None:
        """
        Initialize an instance of the Sicar class.

        Parameters:
            headers (Dict): Additional headers for HTTP requests. Default is None.

        Returns:
            None
        """
        self._create_session(headers=headers)
        self._cities: dict[State, dict[str, int]] = {}

    def _create_session(self, headers: dict[str, str] | None = None) -> None:
        """
        Create a new session for making HTTP requests.

        Parameters:
            headers (Dict): Additional headers for the session. Default is None.

        Returns:
            None
        """
        self._session = httpx.Client()
        self._session.headers.update(
            headers
            if isinstance(headers, dict)
            else {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
                "Accept-Encoding": "gzip, deflate, br",
                "Accept": "application/json, text/plain, */*",
            }
        )

    def _send(self, url: str, **kwargs: Any) -> httpx.Response:
        """
        Send a GET request, retrying once if the server dropped a pooled connection.

        Connections are kept alive so consecutive API calls skip the TLS handshake. The API
        server closes connections left idle while a long download streams from object storage,
        and reusing one fails with `httpx.RemoteProtocolError`; the retry opens a fresh one.

        Parameters:
            url (str): The URL to send the GET request to.
            **kwargs: Variable-length keyword arguments forwarded to `httpx.Client.get`.

        Returns:
            httpx.Response: The response from the GET request.
        """
        try:
            return self._session.get(url, **kwargs)
        except httpx.RemoteProtocolError:
            return self._session.get(url, **kwargs)

    def _get(self, url: str, **kwargs: Any) -> httpx.Response:
        """
        Send a GET request to the specified URL using the session.

        Parameters:
            url (str): The URL to send the GET request to.
            **kwargs: Variable-length keyword arguments forwarded to `httpx.Client.get`.

        Returns:
            httpx.Response: The response from the GET request.

        Raises:
            UrlNotOkException: If the request fails or the response status code is not 200 OK.
        """
        request_url = str(httpx.URL(url, params=kwargs.get("params")))

        try:
            response = self._send(url, **kwargs)
        except httpx.HTTPError as error:
            raise UrlNotOkException(request_url, self._describe_error(error)) from error

        if response.status_code != httpx.codes.OK:
            raise UrlNotOkException(
                request_url,
                f"SICAR answered {self._describe_status(response.status_code)}",
            )

        return response

    @staticmethod
    def _parse_state(state: State | str) -> State:
        """
        Convert a state code to a `State`.

        Parameters:
            state (State | str): A `State` or a state abbreviation such as "MG".

        Returns:
            State: The parsed state.

        Raises:
            StateCodeNotValidException: If the state code is not valid.
        """
        if isinstance(state, State):
            return state
        try:
            return State(state.upper())
        except ValueError as error:
            raise StateCodeNotValidException(state) from error

    @staticmethod
    def _parse_polygon(polygon: Polygon | str) -> Polygon:
        """
        Convert a polygon name to a `Polygon`.

        Parameters:
            polygon (Polygon | str): A `Polygon` or a polygon value such as "APPS".

        Returns:
            Polygon: The parsed polygon.

        Raises:
            PolygonNotValidException: If the polygon is not valid.
        """
        if isinstance(polygon, Polygon):
            return polygon
        try:
            return Polygon(polygon.upper())
        except ValueError as error:
            raise PolygonNotValidException(polygon) from error

    @staticmethod
    def _parse_file_type(file_type: FileType | str) -> FileType:
        """
        Convert a file type name to a `FileType`.

        Parameters:
            file_type (FileType | str): A `FileType` or a name such as "gpkg".

        Returns:
            FileType: The parsed file type.

        Raises:
            FileTypeNotValidException: If the file type is not valid.
        """
        if isinstance(file_type, FileType):
            return file_type
        try:
            return FileType(file_type.upper())
        except ValueError as error:
            raise FileTypeNotValidException(file_type) from error

    @staticmethod
    def _theme(polygon: Polygon, file_type: FileType) -> str:
        """
        Name SICAR uses for a polygon in its file names.

        The CSV and GeoPackage files call the permanent preservation area "APP", while the
        shapefiles call it "APPS"; every other polygon uses its enum value in both.

        Parameters:
            polygon (Polygon): The polygon.
            file_type (FileType): The file type being requested.

        Returns:
            str: The theme name used by SICAR.
        """
        if polygon is Polygon.APPS and file_type is not FileType.SHAPEFILE:
            return "APP"
        return polygon.value

    @staticmethod
    def _normalize(name: str) -> str:
        """
        Normalize a city name for accent- and case-insensitive comparison.

        Parameters:
            name (str): The city name.

        Returns:
            str: The name without accents, casefolded, and with collapsed whitespace.
        """
        decomposed = unicodedata.normalize("NFKD", name)
        stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
        return " ".join(stripped.casefold().split())

    def get_cities(self, state: State | str) -> dict[str, int]:
        """
        Get the cities of a state.

        Parameters:
            state (State | str): The state. It can be either a `State` enum value or a string representing the state's abbreviation.

        Returns:
            dict[str, int]: A dict mapping each city name, as SICAR spells it, to its IBGE code.

        Raises:
            StateCodeNotValidException: If the state code is not valid.
            UrlNotOkException: If the city list fails to load.
        """
        state = self._parse_state(state)

        if state not in self._cities:
            response = self._get(f"{self._CITIES}/{state.value}")
            self._cities[state] = {city["name"]: city["id"] for city in response.json()}

        return dict(self._cities[state])

    def _resolve_city(self, state: State, city: str | int) -> str:
        """
        Find the official name of a city, as used in SICAR file names.

        Parameters:
            state (State): The state the city belongs to.
            city (str | int): The city name (accents and case are ignored) or its IBGE code.

        Returns:
            str: The city name exactly as SICAR spells it.

        Raises:
            CityNotValidException: If the city does not exist in the state.
        """
        cities = self.get_cities(state)

        if isinstance(city, int):
            for name, code in cities.items():
                if code == city:
                    return name
            raise CityNotValidException(state.value, city)

        if city in cities:
            return city

        wanted = self._normalize(city)
        for name in cities:
            if self._normalize(name) == wanted:
                return name

        raise CityNotValidException(state.value, city)

    def _get_file_url(
        self,
        state: State,
        polygon: Polygon,
        file_type: FileType,
        city: str | None = None,
    ) -> str:
        """
        Ask SICAR for a pre-signed URL to download a file.

        Parameters:
            state (State): The state.
            polygon (Polygon): The polygon.
            file_type (FileType): The file type.
            city (str | None): The official city name, or None for the whole state.

        Returns:
            str: A pre-signed URL, valid for about an hour.

        Raises:
            PolygonNotFoundException: If SICAR has no such file.
            FailedToDownloadPolygonException: If the API fails or returns something unexpected.
        """
        theme = self._theme(polygon, file_type)

        if file_type is FileType.SHAPEFILE:
            file_name = f"{state.value}/{theme}.zip"
            url = self._SHAPEFILE_URL
            params = {"uf": state.value, "tema": theme}
        else:
            prefix = f"{state.value}_{city}" if city else state.value
            file_name = f"{prefix}_{theme}.{file_type.extension}"
            url = self._DOWNLOAD_URL
            params = {"fileName": file_name, "typeFile": file_type.extension}

        response = self._send(url, params=params)

        if response.status_code == httpx.codes.NOT_FOUND:
            raise PolygonNotFoundException(file_name)

        request_url = httpx.URL(url, params=params)

        if response.status_code != httpx.codes.OK:
            reason = f"SICAR answered {self._describe_status(response.status_code)} for {request_url}"
            if httpx.codes.is_server_error(response.status_code):
                reason += " (an error on SICAR's side; try again later)"
            raise FailedToDownloadPolygonException(reason)

        file_url = response.text.strip()

        if not file_url.startswith("https://"):
            raise FailedToDownloadPolygonException(
                f"SICAR answered {file_url[:100]!r} instead of a download URL for {request_url}"
            )

        return file_url

    @staticmethod
    def _describe_status(status_code: int) -> str:
        """
        Describe an HTTP status code, e.g. "HTTP 500 Internal Server Error".

        Parameters:
            status_code (int): The HTTP status code.

        Returns:
            str: The code followed by its reason phrase, when known.
        """
        return (
            f"HTTP {status_code} {httpx.codes.get_reason_phrase(status_code)}".strip()
        )

    @staticmethod
    def _describe_error(error: Exception) -> str:
        """
        Describe an error from the SICAR API, explaining what a connection timeout usually means.

        Parameters:
            error (Exception): The error to describe.

        Returns:
            str: The error, preceded by its type for transport errors.
        """
        if not isinstance(error, httpx.HTTPError):
            return str(error)

        description = f"{type(error).__name__}: {error}"
        if isinstance(error, httpx.ConnectTimeout):
            description += (
                " (could not connect to SICAR: it may be down, or blocking connections"
                " from outside Brazil, which includes most cloud services such as Google Colab;"
                " try from a Brazilian network)"
            )
        return description

    def _download_file(
        self,
        url: str,
        path: Path,
        description: str,
        chunk_size: int = 1024,
        timeout: float = _DEFAULT_DOWNLOAD_TIMEOUT,
        overwrite: bool = True,
        progress: bool = True,
    ) -> Path:
        """
        Stream a file to disk with a progress bar.

        The file is written next to its destination with a ".part" suffix and renamed once
        complete, so an interrupted download never leaves a truncated file behind.

        With `overwrite=False`, an existing file whose size matches the server's Content-Length
        is kept and nothing is transferred.

        Parameters:
            url (str): The URL to download.
            path (Path): Where to save the file.
            description (str): Label for the progress bar.
            chunk_size (int, optional): The size of each chunk to download. Defaults to 1024.
            timeout (float, optional): The per-request timeout, in seconds. Defaults to 60.
            overwrite (bool, optional): Download even if a complete file already exists. Defaults to True.
            progress (bool, optional): Show a progress bar. Defaults to True.

        Returns:
            Path: The path to the downloaded file.

        Raises:
            FailedToDownloadPolygonException: If the download fails. Transport errors
                (timeouts, dropped connections) are wrapped too, so callers can retry.
        """
        partial = path.with_name(f"{path.name}.part")

        try:
            with self._session.stream("GET", url, timeout=timeout) as response:
                if response.status_code != httpx.codes.OK:
                    raise FailedToDownloadPolygonException(
                        f"The file server answered {self._describe_status(response.status_code)}"
                    )

                content_length = int(response.headers.get("Content-Length", 0))

                if (
                    not overwrite
                    and content_length
                    and path.is_file()
                    and path.stat().st_size == content_length
                ):
                    logger.info("Skipping %s, already downloaded", path)
                    return path

                with (
                    open(partial, "wb") as fd,
                    tqdm(
                        total=content_length or None,
                        unit="iB",
                        unit_scale=True,
                        desc=description,
                        disable=not progress,
                    ) as progress_bar,
                ):
                    for chunk in response.iter_bytes(chunk_size):
                        fd.write(chunk)
                        progress_bar.update(len(chunk))

            os.replace(partial, path)
        except httpx.HTTPError as error:
            raise FailedToDownloadPolygonException(
                f"{type(error).__name__}: {error}"
            ) from error
        finally:
            partial.unlink(missing_ok=True)

        return path

    def _download(
        self,
        state: State,
        polygon: Polygon,
        file_type: FileType,
        folder: Path | str,
        city: str | None,
        tries: int,
        chunk_size: int,
        timeout: float,
        overwrite: bool,
        progress: bool,
    ) -> Path | None:
        """
        Download a file, retrying on transient failures.

        Parameters:
            state (State): The state.
            polygon (Polygon): The polygon.
            file_type (FileType): The file type.
            folder (Path | str): The folder where the file will be saved.
            city (str | None): The official city name, or None for the whole state.
            tries (int): The number of attempts.
            chunk_size (int): The size of each chunk to download.
            timeout (float): The per-request timeout, in seconds.
            overwrite (bool): Download even if a complete file already exists.
            progress (bool): Show a progress bar.

        Returns:
            Path | None: The path to the downloaded file, or None if SICAR has no such file
                or every attempt failed.
        """
        Path(folder).mkdir(parents=True, exist_ok=True)

        prefix = f"{state.value}_{city}" if city else state.value
        path = Path(folder) / f"{prefix}_{polygon.value}.{file_type.extension}"
        info = f"'{polygon.value}' ({file_type.value}) for '{city + '/' if city else ''}{state.value}'"

        last_error: Exception | None = None

        for attempt in range(1, tries + 1):
            try:
                logger.debug("[%02d] - Requesting %s", attempt, info)
                url = self._get_file_url(state, polygon, file_type, city)
                return self._download_file(
                    url,
                    path,
                    description=f"Downloading {info}",
                    chunk_size=chunk_size,
                    timeout=timeout,
                    overwrite=overwrite,
                    progress=progress,
                )
            except PolygonNotFoundException as error:
                logger.warning("%s", error)
                return None
            except (FailedToDownloadPolygonException, httpx.HTTPError) as error:
                last_error = error
                logger.debug("[%02d] - %s when requesting %s", attempt, error, info)
                if attempt < tries:
                    time.sleep(attempt + random.random())

        logger.warning(
            "Gave up on %s after %d attempt(s). Last error: %s",
            info,
            tries,
            self._describe_error(last_error) if last_error else None,
        )
        return None

    def download_state(
        self,
        state: State | str,
        polygon: Polygon | str,
        folder: Path | str = Path("temp"),
        tries: int = 3,
        chunk_size: int = 1024,
        timeout: float = _DEFAULT_DOWNLOAD_TIMEOUT,
        *,
        file_type: FileType | str = FileType.SHAPEFILE,
        overwrite: bool = True,
        progress: bool = True,
    ) -> Path | None:
        """
        Download a polygon for the specified state.

        Parameters:
            state (State | str): The state for which to download the files. It can be either a `State` enum value or a string representing the state's abbreviation.
            polygon (Polygon | str): The polygon to download the files. It can be either a `Polygon` enum value or a string representing the polygon's.
            folder (Path | str, optional): The folder path where the downloaded data will be saved. Defaults to "temp".
            tries (int, optional): The number of attempts to download the data. Defaults to 3.
            chunk_size (int, optional): The size of each chunk to download. Defaults to 1024.
            timeout (float, optional): The per-request timeout, in seconds, applied to the download stream. Defaults to 60.
            file_type (FileType | str, optional): The file format: SHAPEFILE (zip), CSV (attributes only) or GPKG. Defaults to SHAPEFILE.
            overwrite (bool, optional): Download even if the file already exists. With False, a file whose size matches SICAR's is kept and not downloaded again. Defaults to True.
            progress (bool, optional): Show a progress bar. Defaults to True.

        Returns:
            Path | None: The path to the downloaded data (named "<UF>_<POLYGON>.<ext>"), or None if
                SICAR has no such file or the download fails after the specified number of tries.

        Note:
            Enable per-attempt diagnostics by configuring logging (e.g. `logging.basicConfig(level=logging.DEBUG)`).
        """
        return self._download(
            state=self._parse_state(state),
            polygon=self._parse_polygon(polygon),
            file_type=self._parse_file_type(file_type),
            folder=folder,
            city=None,
            tries=tries,
            chunk_size=chunk_size,
            timeout=timeout,
            overwrite=overwrite,
            progress=progress,
        )

    def download_city(
        self,
        state: State | str,
        city: str | int,
        polygon: Polygon | str,
        folder: Path | str = Path("temp"),
        tries: int = 3,
        chunk_size: int = 1024,
        timeout: float = _DEFAULT_DOWNLOAD_TIMEOUT,
        *,
        file_type: FileType | str = FileType.GPKG,
        overwrite: bool = True,
        progress: bool = True,
    ) -> Path | None:
        """
        Download a polygon for the specified city.

        Parameters:
            state (State | str): The state the city belongs to. It can be either a `State` enum value or a string representing the state's abbreviation.
            city (str | int): The city name (accents and case are ignored, e.g. "macapa") or its IBGE code (e.g. 1600303). See `get_cities`.
            polygon (Polygon | str): The polygon to download the files. It can be either a `Polygon` enum value or a string representing the polygon's.
            folder (Path | str, optional): The folder path where the downloaded data will be saved. Defaults to "temp".
            tries (int, optional): The number of attempts to download the data. Defaults to 3.
            chunk_size (int, optional): The size of each chunk to download. Defaults to 1024.
            timeout (float, optional): The per-request timeout, in seconds, applied to the download stream. Defaults to 60.
            file_type (FileType | str, optional): The file format: CSV (attributes only) or GPKG. Defaults to GPKG.
            overwrite (bool, optional): Download even if the file already exists. With False, a file whose size matches SICAR's is kept and not downloaded again. Defaults to True.
            progress (bool, optional): Show a progress bar. Defaults to True.

        Returns:
            Path | None: The path to the downloaded data (named "<UF>_<City>_<POLYGON>.<ext>"), or None if
                SICAR has no such file or the download fails after the specified number of tries.

        Raises:
            CityNotValidException: If the city does not exist in the state.
            FileTypeNotValidException: If the file type is SHAPEFILE, which SICAR only publishes per state.
        """
        state = self._parse_state(state)
        polygon = self._parse_polygon(polygon)
        file_type = self._parse_file_type(file_type)

        if file_type is FileType.SHAPEFILE:
            raise FileTypeNotValidException(
                file_type.value, "is only available per state, not per city"
            )

        return self._download(
            state=state,
            polygon=polygon,
            file_type=file_type,
            folder=folder,
            city=self._resolve_city(state, city),
            tries=tries,
            chunk_size=chunk_size,
            timeout=timeout,
            overwrite=overwrite,
            progress=progress,
        )

    def download_country(
        self,
        polygon: Polygon | str,
        folder: Path | str = Path("brazil"),
        tries: int = 3,
        chunk_size: int = 1024,
        timeout: float = _DEFAULT_DOWNLOAD_TIMEOUT,
        *,
        file_type: FileType | str = FileType.SHAPEFILE,
        overwrite: bool = True,
        progress: bool = True,
    ) -> dict[str, Path | None]:
        """
        Download polygon for the entire country.

        Parameters:
            polygon (Polygon | str): The polygon to download the files. It can be either a `Polygon` enum value or a string representing the polygon's.
            folder (Path | str, optional): The folder path where the downloaded files will be saved. Defaults to 'brazil'.
            tries (int, optional): The number of download attempts allowed per state. Defaults to 3.
            chunk_size (int, optional): The size of each chunk to download. Defaults to 1024.
            timeout (float, optional): The per-request timeout, in seconds, applied to each download stream. Defaults to 60.
            file_type (FileType | str, optional): The file format: SHAPEFILE (zip), CSV (attributes only) or GPKG. Defaults to SHAPEFILE.
            overwrite (bool, optional): Download even if the file already exists. With False, a file whose size matches SICAR's is kept and not downloaded again. Defaults to True.
            progress (bool, optional): Show a progress bar. Defaults to True.

        Returns:
            dict[str, Path | None]: A dictionary mapping each state abbreviation to the path of the
                downloaded data, or None if the download failed for that state.

        Note:
            Pass `overwrite=False` to resume an interrupted run: states already downloaded are skipped.
        """
        return {
            state.value: self.download_state(
                state=state,
                polygon=polygon,
                folder=folder,
                tries=tries,
                chunk_size=chunk_size,
                timeout=timeout,
                file_type=file_type,
                overwrite=overwrite,
                progress=progress,
            )
            for state in State
        }

    def _get_release_date(self, polygon: Polygon) -> str:
        """
        Get the release date of one polygon.

        Parameters:
            polygon (Polygon): The polygon.

        Returns:
            str: The release date in dd/mm/yyyy format (Brasília time).

        Raises:
            UrlNotOkException: If the request fails.
            ValueError: If the response is not a timestamp.
        """
        response = self._get(
            self._RELEASE_DATE,
            params={"theme": self._theme(polygon, FileType.CSV)},
        )
        timestamp = int(response.text.strip()) / 1000
        return datetime.fromtimestamp(timestamp, _BRASILIA).strftime("%d/%m/%Y")

    def get_release_dates(self) -> dict[Polygon, str]:
        """
        Get the release date of each polygon in SICAR.

        Returns:
            dict[Polygon, str]: A dict mapping each polygon to its release date in dd/mm/yyyy format (Brasília time).

        Raises:
            FailedToGetReleaseDateException: If a release date fails to load or cannot be parsed.

        Note:
            The requests run in parallel, one per polygon, as on the SICAR website.
        """
        try:
            with ThreadPoolExecutor(max_workers=len(Polygon)) as executor:
                dates = executor.map(self._get_release_date, Polygon)
                return dict(zip(Polygon, dates, strict=True))
        except (UrlNotOkException, ValueError) as error:
            raise FailedToGetReleaseDateException(str(error)) from error
