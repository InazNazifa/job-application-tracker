"""The one error type for bad user input."""


class InputError(ValueError):
    """Raised when user input is refused. Its message is plain language, safe to show."""
