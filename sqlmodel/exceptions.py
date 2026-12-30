class SQLModelError(RuntimeError):
    """A generic, SQLModel-specific error."""


class SQLModelDeprecationWarning(UserWarning):
    """
    A custom deprecation warning as DeprecationWarning is ignored
    Ref: https://sethmlarson.dev/deprecations-via-warnings-dont-work-for-python-libraries
    """
