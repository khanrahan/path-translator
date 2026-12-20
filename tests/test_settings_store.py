"""Tests for XML preset persistence."""

import xml.etree.ElementTree as Etree
from pathlib import Path

import pytest

from path_translator_preset import PresetPathTranslator
from path_translator_settings_store import SettingsStore

# Presets saved by v2 are child elements, not attributes, under a 2.x.x block.
V2_FILE = (
    '<?xml version="1.0"?>'
    '<settings><script_name>Path Translator<version>2.1.2<presets>'
    '<preset><name>Old</name><clipboard_contents>true</clipboard_contents>'
    '<pattern_input>{root}{path}</pattern_input>'
    '<pattern_output>/mnt/&lt;path&gt;</pattern_output></preset>'
    '</presets></version></script_name></settings>'
)


def _store(path: Path) -> SettingsStore:
    return SettingsStore(path, 'Path Translator', '3.0.0', PresetPathTranslator)


def _windows() -> PresetPathTranslator:
    return PresetPathTranslator(
        name='Windows',
        clipboard=True,
        pattern_input='{root}{path}',
        pattern_output='/mnt/<path>',
    )


def test_missing_file_starts_empty(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    assert store.preset_names == []
    assert store.presets == {}


def test_add_save_reload_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    store = _store(path)
    store.add_preset(_windows())
    store.save()

    preset = _store(path).presets['Windows']
    assert preset.clipboard is True
    assert preset.pattern_input == '{root}{path}'
    assert preset.pattern_output == '/mnt/<path>'


def test_save_creates_missing_folder(tmp_path: Path) -> None:
    path = tmp_path / 'config' / 'path-translator' / 'settings.xml'
    store = _store(path)
    store.add_preset(_windows())
    store.save()
    assert path.is_file()


def test_corrupt_file_becomes_empty_store(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    path.write_text('not xml')
    assert _store(path).preset_names == []


def test_add_empty_name_raises(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    with pytest.raises(ValueError, match='non-empty'):
        store.add_preset(PresetPathTranslator(name=''))


def test_delete_missing_preset_raises(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    with pytest.raises(ValueError, match='does not exist'):
        store.delete_preset(name='Nope')


def test_delete_last_preset_leaves_none(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    store.add_preset(_windows())
    store.delete_preset(name='Windows')
    assert store.preset_names == []


def test_overwrite_preset(tmp_path: Path) -> None:
    file = tmp_path / 'settings.xml'
    store = _store(file)
    store.add_preset(_windows())
    store.overwrite_preset(PresetPathTranslator(
        name='Windows', pattern_input='{path}', pattern_output='<path>'))
    store.save()

    preset = _store(file).presets['Windows']
    assert preset.clipboard is False
    assert preset.pattern_input == '{path}'
    assert preset.pattern_output == '<path>'


def test_sort_presets_is_case_sensitive(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    store.add_preset(PresetPathTranslator(name='alpha'))
    store.add_preset(PresetPathTranslator(name='Zulu'))
    store.sort_presets()
    assert store.preset_names == ['Zulu', 'alpha']


def test_v2_presets_are_migrated(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    path.write_text(V2_FILE)
    store = _store(path)
    assert store.migrated_from == '2.1.2'
    assert store.preset_names == ['Old']
    preset = store.presets['Old']
    assert preset.clipboard is True
    assert preset.pattern_input == '{root}{path}'
    assert preset.pattern_output == '/mnt/<path>'


def test_v2_presets_are_left_in_the_file(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    path.write_text(V2_FILE)
    store = _store(path)
    store.add_preset(_windows())
    store.save()

    script = Etree.parse(path).find('script_name')
    versions = {
        element.text: element.find('presets')
        for element in script.findall('version')
    }
    assert set(versions) == {'2.1.2', '3.0.0'}
    assert versions['2.1.2'].find('preset/name').text == 'Old'
    assert [preset.get('name') for preset in versions['3.0.0']] == [
        'Old', 'Windows']

    reloaded = _store(path)
    assert reloaded.migrated_from is None
    assert reloaded.preset_names == ['Old', 'Windows']


def test_same_major_version_presets_are_reused(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    store = _store(path)
    store.add_preset(_windows())
    store.save()

    newer = SettingsStore(
        path, 'Path Translator', '3.1.0', PresetPathTranslator)
    assert newer.preset_names == ['Windows']
