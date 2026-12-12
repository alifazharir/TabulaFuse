class InputFailure(Exception):
    """A fixed, public diagnostic safe to include in a run report."""


class ConfigError(ValueError):
    """A configuration error that must be corrected before compilation."""
