"""Why a file could not be read or written, in words for the user.

What Python says of such an error is meant for programmers: error numbers, codec names, and the
paths of the temporary files a safe write goes through. Messages name the file themselves and
add only the reason from here.
"""

from __future__ import annotations

from euterpes.i18n import _, explained


def plain_reason(error: object) -> str:
    """The reason an error gives, without the numbers and paths around it."""
    if isinstance(error, UnicodeDecodeError):
        return _("it is not a UTF-8 text file")
    if isinstance(error, FileNotFoundError):
        return _("the file or its folder is no longer there")
    if isinstance(error, FileExistsError):
        return _("there is already a file or folder of that name")
    if isinstance(error, OSError) and error.strerror:
        return str(error.strerror)  # the system's own words, such as "Permission denied"
    return explained(error) if isinstance(error, BaseException) else str(error)
