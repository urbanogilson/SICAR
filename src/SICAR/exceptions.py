"""
Custom Exception Classes Module.

This module provides custom exception classes for specific error conditions.

Classes:
    UrlNotOkException: Exception raised when a URL is inaccessible or returns an error.
    StateCodeNotValidException: Exception raised when an invalid state code is encountered.
    PolygonNotValidException: Exception raised when an invalid polygon is encountered.
    FileTypeNotValidException: Exception raised when a file type is invalid or unsupported.
    CityNotValidException: Exception raised when a city does not exist in a state.
    PolygonNotFoundException: Exception raised when SICAR has no file for the request.
    FailedToDownloadPolygonException: Exception raised when downloading a polygon fails.
    FailedToGetReleaseDateException: Exception raised when downloading release date fails.
"""


class UrlNotOkException(Exception):
    """
    Exception raised when a URL is inaccessible or returns an error.

    Attributes:
        url (str): The problematic URL.
        reason (str | None): Why the request failed, if known.
    """

    def __init__(self, url: str, reason: str | None = None) -> None:
        """
        Initialize an instance of UrlNotOkException.

        Parameters:
            url (str): The problematic URL.
            reason (str | None, optional): Why the request failed, if known.

        Returns:
            None
        """
        self.url = url
        self.reason = reason
        message = f"Oh no! Failed to access {self.url}!"
        super().__init__(f"{message} {reason}" if reason else message)


class StateCodeNotValidException(Exception):
    """
    Exception raised when an invalid state code is encountered.

    Attributes:
        state (str): The invalid state code.
    """

    def __init__(self, state: str):
        """
        Initialize an instance of StateCodeNotValidException.

        Parameters:
            state (str): The invalid state code.

        Returns:
            None
        """
        self.state = state
        super().__init__(f"State code {self.state} not valid!")


class PolygonNotValidException(Exception):
    """
    Exception raised when an invalid polygon is encountered.

    Attributes:
        polygon (str): The invalid polygon.
    """

    def __init__(self, polygon: str):
        """
        Initialize an instance of PolygonNotValidException.

        Parameters:
            polygon (str): The invalid polygon.

        Returns:
            None
        """
        self.polygon = polygon
        super().__init__(f"Polygon {self.polygon} not valid!")


class FileTypeNotValidException(Exception):
    """
    Exception raised when a file type is invalid or unsupported for the request.

    Attributes:
        file_type (str): The invalid file type.
    """

    def __init__(self, file_type: str, reason: str = "not valid") -> None:
        """
        Initialize an instance of FileTypeNotValidException.

        Parameters:
            file_type (str): The invalid file type.
            reason (str): Why the file type was rejected. Default is "not valid".

        Returns:
            None
        """
        self.file_type = file_type
        super().__init__(f"File type {self.file_type} {reason}!")


class CityNotValidException(Exception):
    """
    Exception raised when a city does not exist in a state.

    Attributes:
        state (str): The state code.
        city (str | int): The invalid city name or IBGE code.
    """

    def __init__(self, state: str, city: str | int) -> None:
        """
        Initialize an instance of CityNotValidException.

        Parameters:
            state (str): The state code.
            city (str | int): The invalid city name or IBGE code.

        Returns:
            None
        """
        self.state = state
        self.city = city
        super().__init__(f"City {self.city} not found in state {self.state}!")


class PolygonNotFoundException(Exception):
    """
    Exception raised when SICAR has no file for the requested polygon.

    Attributes:
        file_name (str): The file that was requested.
    """

    def __init__(self, file_name: str) -> None:
        """
        Initialize an instance of PolygonNotFoundException.

        Parameters:
            file_name (str): The file that was requested.

        Returns:
            None
        """
        self.file_name = file_name
        super().__init__(f"File {self.file_name} not found in SICAR!")


class FailedToDownloadPolygonException(Exception):
    """
    Exception raised when downloading a polygon fails.

    Attributes:
        reason (str | None): Why the download failed, if known.
    """

    def __init__(self, reason: str | None = None) -> None:
        """
        Initialize an instance of FailedToDownloadPolygonException.

        Parameters:
            reason (str | None, optional): Why the download failed, if known.

        Returns:
            None
        """
        self.reason = reason
        message = "Failed to download polygon!"
        super().__init__(f"{message} {reason}" if reason else message)


class FailedToGetReleaseDateException(Exception):
    """
    Exception raised when get release date fails.

    Attributes:
        reason (str | None): Why getting the release date failed, if known.
    """

    def __init__(self, reason: str | None = None) -> None:
        """
        Initialize an instance of FailedToGetReleaseDateException.

        Parameters:
            reason (str | None, optional): Why getting the release date failed, if known.

        Returns:
            None
        """
        self.reason = reason
        message = "Failed to get release date!"
        super().__init__(f"{message} {reason}" if reason else message)
