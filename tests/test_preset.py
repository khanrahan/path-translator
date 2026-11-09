"""Tests for preset defaults and XML conversion."""

from xml.etree.ElementTree import Element, SubElement

import pytest

from path_translator_preset import PresetPathTranslator


def test_defaults() -> None:
    preset = PresetPathTranslator(name='Windows')
    assert preset.clipboard is False
    assert preset.pattern_input == ''
    assert preset.pattern_output == ''


def test_from_element_missing_attributes_use_defaults() -> None:
    preset = PresetPathTranslator.from_element(
        Element('preset', attrib={'name': 'Legacy'}))
    assert preset.name == 'Legacy'
    assert preset.clipboard is False
    assert preset.pattern_input == ''
    assert preset.pattern_output == ''


def test_from_element_reads_attributes() -> None:
    preset = PresetPathTranslator.from_element(Element('preset', attrib={
        'name': 'Windows',
        'clipboard': 'true',
        'pattern_input': '{root}{path}',
        'pattern_output': '/mnt/<path>',
    }))
    assert preset.clipboard is True
    assert preset.pattern_input == '{root}{path}'
    assert preset.pattern_output == '/mnt/<path>'


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('true', True),
        ('True', True),
        (' true ', True),
        ('false', False),
        ('', False),
        ('yes', False),
    ],
)
def test_from_element_clipboard_text(text: str, expected: bool) -> None:
    preset = PresetPathTranslator.from_element(
        Element('preset', attrib={'name': 'Windows', 'clipboard': text}))
    assert preset.clipboard is expected


def test_to_element_attributes() -> None:
    element = PresetPathTranslator(
        name='Windows',
        clipboard=True,
        pattern_input='{root}{path}',
        pattern_output='/mnt/<path>',
    ).to_element()
    assert element.attrib == {
        'name': 'Windows',
        'clipboard': 'true',
        'pattern_input': '{root}{path}',
        'pattern_output': '/mnt/<path>',
    }


def test_to_element_clipboard_off() -> None:
    element = PresetPathTranslator(name='Windows').to_element()
    assert element.get('clipboard') == 'false'


def test_to_element_from_element_roundtrip() -> None:
    original = PresetPathTranslator(
        name='Windows',
        clipboard=True,
        pattern_input=r'{root}\dir\{path}',
        pattern_output='/mnt/<YYYY>/<path>',
    )
    restored = PresetPathTranslator.from_element(original.to_element())
    assert restored == original


def test_roundtrip_empty_fields() -> None:
    original = PresetPathTranslator(name='Empty')
    restored = PresetPathTranslator.from_element(original.to_element())
    assert restored == original


def _v2(**children: str) -> Element:
    element = Element('preset')
    for tag, text in children.items():
        SubElement(element, tag).text = text
    return element


def test_migrate_reads_v2_child_elements() -> None:
    preset = PresetPathTranslator._migrate(_v2(
        name='Old',
        clipboard_contents='true',
        pattern_input='{root}{path}',
        pattern_output='/mnt/<path>',
    ), '2.1.2')
    assert preset == PresetPathTranslator(
        name='Old',
        clipboard=True,
        pattern_input='{root}{path}',
        pattern_output='/mnt/<path>',
    )


def test_migrate_clipboard_false() -> None:
    preset = PresetPathTranslator._migrate(
        _v2(name='Old', clipboard_contents='false'), '2.1.2')
    assert preset.clipboard is False


def test_migrate_empty_and_missing_text_become_empty_strings() -> None:
    element = _v2(name='Old', clipboard_contents='false')
    SubElement(element, 'pattern_input')  # v2 saved empty text as <x />
    preset = PresetPathTranslator._migrate(element, '2.1.2')
    assert preset.pattern_input == ''
    assert preset.pattern_output == ''
