class GestureRoomError(Exception):
    """Base class for expected user-facing errors."""


class ConfigError(GestureRoomError):
    """Configuration is missing or invalid."""


class CameraError(GestureRoomError):
    """A frame source could not be opened or read."""


class TransportError(GestureRoomError):
    """A command transport failed."""
