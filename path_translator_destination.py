"""Destination Module.

This module provides get_destination, which turns the resolved output text
into the folder the MediaHub is sent to.
"""

import os


def get_destination(text: str) -> str:
    """Return the destination folder for the resolved output text.

    Backslashes become forward slashes. Text that ends in an extension is
    taken to be a file, so the destination is its parent folder. Anything
    else is a folder and gets a trailing slash.

    Note:
        A folder name with a dot in it, such as /mnt/show.v2, has an
        extension as far as os.path.splitext can tell, so it is treated as a
        file and the destination is its parent, /mnt. This is a known
        limitation (see TODO.md), kept as it was before the refactor.

    Args:
        text: The output pattern with its tokens already resolved.

    Returns:
        The destination, or an empty string when text is empty.
    """
    text = text.replace('\\', '/')

    if os.path.splitext(text)[1]:
        return os.path.dirname(text)

    return os.path.join(text, '')
