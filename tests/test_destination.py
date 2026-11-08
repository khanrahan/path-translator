"""Tests for turning the resolved output text into a destination."""

import pytest

from path_translator_destination import get_destination


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('/mnt/show', '/mnt/show/'),
        ('/mnt/show/', '/mnt/show/'),
        ('/', '/'),
        ('', ''),
    ],
)
def test_folder_gets_trailing_slash(text: str, expected: str) -> None:
    assert get_destination(text) == expected


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('/mnt/show/shot/plate.mov', '/mnt/show/shot'),
        ('/mnt/show/shot_v001.exr', '/mnt/show'),
        ('/plate.mov', '/'),
        ('plate.mov', ''),
    ],
)
def test_file_gives_parent_folder(text: str, expected: str) -> None:
    assert get_destination(text) == expected


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        (r'J:\dir\dir\000000', 'J:/dir/dir/000000/'),
        (r'J:\dir\dir\plate.mov', 'J:/dir/dir'),
        ('J:/dir\\dir/file_v000.mov', 'J:/dir/dir'),
        (r'\\server\share\dir', '//server/share/dir/'),
    ],
)
def test_backslashes_become_forward_slashes(text: str, expected: str) -> None:
    assert get_destination(text) == expected


def test_dotted_folder_is_treated_as_a_file() -> None:
    # Known limitation, see TODO.md: splitext cannot tell show.v2 from a
    # filename, so the parent is returned.
    assert get_destination('/mnt/show.v2') == '/mnt'
    assert get_destination(r'J:\show.v2\shot.v3') == 'J:/show.v2'


def test_dotted_folder_with_trailing_slash_is_a_folder() -> None:
    assert get_destination('/mnt/show.v2/') == '/mnt/show.v2/'


def test_leading_dot_is_not_an_extension() -> None:
    assert get_destination('/mnt/.hidden') == '/mnt/.hidden/'
