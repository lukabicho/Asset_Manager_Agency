"""Exceptions module."""
class AppException(Exception):
    def __init__(self, message: str):
        """Base class for all exceptions."""
        self.message = message
        super().__init__(message)

class NotFoundError(AppException):
    """Base class for missing or unauthorized tenant resources (maps to HTTP 404)."""
    pass

class ConflictError(AppException):
    """Base class for conflict errors."""
    pass

class UserNotFoundError(NotFoundError):
    """Raised when a user is not found."""
    pass

class UserAlreadyExistsError(ConflictError):
    """Raised when a user already exists."""
    pass

class InvalidCredentialsError(AppException):
    """Raised when an invalid credentials are passed and login fails."""
    pass

class AssetStorageError(AppException):
    """Raised when an asset storage error occurs."""
    pass

class AgencyNotFoundError(NotFoundError):
    """Raised when an agency is not found."""
    pass

class ProjectNotFoundError(NotFoundError):
    """Raised when a project does not exist or does not belong to the agency."""
    pass

class ProjectAlreadyExistsError(ConflictError):
    """Raised when a project already exists."""
    pass

class AssetTypeValidationError(AppException):
    """Raised when an asset type validation error occurs."""
    pass

class AssetNotFoundError(NotFoundError):
    """Raised when an asset type is not found."""
    pass

class FileTooLargeError(AppException):
    """Raised when an uploaded file exceeds the configured size limit."""
    pass

class RateLimitExceededError(AppException):
    """Raised when a client exceeds the allowed request rate."""
    pass