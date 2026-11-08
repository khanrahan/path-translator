r"""
Script Name: Path Translator
Written by: Kieran Hanrahan

Script Version: 2.1.2
Flame Version: 2025

URL: http://www.github.com/khanrahan/path-translator

Creation Date: 02.10.24
Update Date: 05.18.26

Description:

    Take a path, either Windows or POSIX, and extract part of the path using
    tokens.  Useful for converting windows paths to POSIX for Flame, or even
    paths from other machines that just have different mount points.

    Example paths this was tested on below.

    windows path no trailing slash
    J:\dir\dir\dir\dir\_dir\000000

    frankenstein path with posix slashes and windows mount
    J:/dir/dir/dir/dir/dir/dir/dir-dir/file_file_file_file-file_v000.mov

Menus:

    Right-click selected folders in the Media Hub --> Navigate... -->
    Path Translator

To Install:

    Copy all of the path_translator*.py files together into the same folder.

    For all users, copy the files to:
    /opt/Autodesk/shared/python/

    For a specific user on Linux, copy the files to:
    /home/<user_name>/flame/python/

    For a specific user on Mac, copy the files to:
    /Users/<user_name>/Library/Preferences/Autodesk/flame/python/
"""  # noqa: D205, D212, D415

import os
from pathlib import Path
from typing import Any

import flame
from PySide6 import QtWidgets

from path_translator_destination import get_destination
from path_translator_preset import PresetPathTranslator
from path_translator_pyflame_message_window import PyFlameMessageWindow
from path_translator_settings_store import SettingsStore
from path_translator_token_store_input import TokenStoreInput
from path_translator_token_store_output import TokenStoreOutput
from path_translator_window_main import WindowMain
from path_translator_window_save_preset import WindowSavePreset

TITLE = 'Path Translator'
VERSION_INFO = (2, 1, 2)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'

CONFIG_FOLDER = '~/.config/path-translator'
XML = 'path_translator.xml'


class PathTranslator:
    """Convert a path from one system to a valid path on another system.

    Mostly useful to convert windows paths to posix paths, but could also be
    used for posix paths on machines that have different mount points.
    """

    def __init__(self, selection: tuple) -> None:
        """Create the controller with necessary starting values.

        Args:
            selection: Tuple of selected Flame objects provided by the Flame
                API. Not used, because the selection is not needed.
        """
        self._message(TITLE_VERSION)
        self._message(f'Script called from {__file__}')

        # Load settings (includes the presets)
        self._settings_file = Path(CONFIG_FOLDER).expanduser() / XML
        self._store = SettingsStore(
            self._settings_file, TITLE, VERSION, PresetPathTranslator)

        # Token stores
        self.token_store_input = TokenStoreInput('', include=['path', 'root'])
        self.token_store_output = TokenStoreOutput(
            self.token_store_input,
            include=[
                'pp', 'PP', 'DD', 'hh', 'HH', 'mm', 'MM',
                'project', 'user', 'YYYY', 'YY', 'path',
            ],
            values={
                'project': flame.project.current_project.name,
                'user': flame.users.current_user.name,
            },
        )

        # Windows
        self._windows = {
            'parent': self._get_flame_parent(),
            'main': None,
            'save': None,
        }
        self._windows['main'] = WindowMain(
            TITLE_VERSION, self._windows['parent'])
        self._windows['save'] = WindowSavePreset(self._windows['main'])

        self._windows['main'].presets = self._store.preset_names
        self._windows['main'].tokens_input = (
            self.token_store_input.name_token_pairs)
        self._windows['main'].tokens_output = (
            self.token_store_output.name_token_pairs)

        # Window signals
        self._windows['main'].signal_preset.connect(self._on_preset_change)
        self._windows['main'].signal_save.connect(self._on_preset_save)
        self._windows['main'].signal_delete.connect(self._on_preset_delete)
        self._windows['main'].signal_path.connect(self._on_text_change)
        self._windows['main'].signal_clipboard.connect(
            self._on_clipboard_change)
        self._windows['main'].signal_pattern_input.connect(
            self._on_text_change)
        self._windows['main'].signal_pattern_output.connect(
            self._on_text_change)
        self._windows['main'].signal_ok.connect(self._on_ok_clicked)
        self._windows['main'].signal_cancel.connect(self._on_cancel_clicked)

        self._preset_load(self._get_preset_first())

        self._windows['main'].show()

    @staticmethod
    def _message(text: str) -> None:
        """Print message to shell window and prepend global MESSAGE_PREFIX."""
        print(MESSAGE_PREFIX, text)

    @staticmethod
    def _get_flame_parent() -> QtWidgets.QWidget | None:
        """Return Flame main window as parent for dialogs, or None."""
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == 'CF Main Window':
                return widget
        return None

    @staticmethod
    def _get_clipboard_text() -> str:
        """Return the text currently on the clipboard."""
        return QtWidgets.QApplication.instance().clipboard().text()

    def _get_preset_first(self) -> PresetPathTranslator:
        """Return the first preset, or an empty one if there are none."""
        presets = self._store.presets.values()
        return next(iter(presets), PresetPathTranslator(name=''))

    def _preset_load(self, preset: PresetPathTranslator) -> None:
        """Show a preset in the main window and update the destination.

        A preset with clipboard on loads the path from the clipboard and
        disables the path field.  Otherwise the path is left as it is.
        """
        main = self._windows['main']
        main.preset = preset.name
        main.clipboard_enabled = preset.clipboard
        main.path_enabled = not preset.clipboard
        if preset.clipboard:
            main.path = self._get_clipboard_text()
        main.pattern_input = preset.pattern_input
        main.pattern_output = preset.pattern_output
        self._update()

    def _update(self) -> None:
        """Recompute the destination from the window's fields and show it."""
        main = self._windows['main']
        self.token_store_input.path = main.path
        self.token_store_input.apply_path(main.pattern_input)
        result = self.token_store_output.resolve(main.pattern_output)
        main.destination = get_destination(result)

    def _on_text_change(self, _text: str) -> None:
        """Update the destination when the path or a pattern is changed.

        Ignore the string emitted by PyFlameLineEdit.
        """
        self._update()

    def _on_clipboard_change(self, enabled: bool) -> None:
        """Update the path field when Clipboard Contents button is pressed."""
        main = self._windows['main']
        main.path_enabled = not enabled
        if enabled:
            main.path = self._get_clipboard_text()

    def _on_preset_change(self) -> None:
        """Update fields when preset is changed."""
        preset_name = self._windows['main'].preset

        if preset_name:  # might be empty str if all presets were deleted
            preset = self._store.presets.get(preset_name)
            if preset:
                self._preset_load(preset)

    def _on_preset_save(self) -> None:
        """Triggered when the Save button the Presets line is pressed."""
        main = self._windows['main']
        self._windows['save'].name = main.preset
        if self._windows['save'].exec() == QtWidgets.QDialog.Accepted:
            preset = PresetPathTranslator(
                name=self._windows['save'].name,
                clipboard=main.clipboard_enabled,
                pattern_input=main.pattern_input,
                pattern_output=main.pattern_output,
            )
            duplicate = preset.name in self._store.preset_names

            try:
                if duplicate and PyFlameMessageWindow.confirm(
                        'Overwrite Existing Preset',
                        'Are you sure want to permanently overwrite this preset?'
                        '<br/>This operation cannot be undone.',
                        main):
                    self._store.overwrite_preset(preset)

                if not duplicate:
                    self._store.add_preset(preset)
                    self._store.sort_presets()
            except ValueError as error:  # empty name
                PyFlameMessageWindow.error(str(error), main)
                return

            try:
                self._store.save()
                self._message(f'{preset.name} preset saved to {self._settings_file}')
            except OSError:  # removed IOError based on linter rule UP024
                PyFlameMessageWindow.error(
                    f'Check permissions on {self._settings_file}', main)

            main.presets = self._store.preset_names
            main.preset = preset.name

    def _on_preset_delete(self) -> None:
        """Triggered when the Delete button on the Preset line is pressed."""
        main = self._windows['main']

        if main.preset not in self._store.preset_names:  # none selected
            return

        if PyFlameMessageWindow.confirm(
                'Confirm Operation',
                'Are you sure want to permanently delete this preset?'
                '<br/>This operation cannot be undone.',
                main):
            preset_name = main.preset

            if preset_name in self._store.preset_names:
                self._store.delete_preset(name=preset_name)
                self._message(
                    f'{preset_name} preset deleted from {self._settings_file}')

            try:
                self._store.save()
            except OSError:
                PyFlameMessageWindow.error(
                    f'Check permissions on {self._settings_file}', main)

        # Reload presets button
        self._store.load()
        main.presets = self._store.preset_names
        main.preset = self._store.preset_names[0] if self._store.preset_names else ''
        self._on_preset_change()

    def _on_ok_clicked(self) -> None:
        """Triggered when the Okay button at the bottom is pressed."""
        main = self._windows['main']
        # add try and error msg window if path doesnt exist
        if os.path.exists(main.destination):
            flame.mediahub.files.set_path(main.destination)
            main.close()
            self._message(f'MediaHub path changed to {main.destination}')
            self._message('Done!')
        else:
            PyFlameMessageWindow.error(f'{main.destination} does not exist.', main)

    def _on_cancel_clicked(self) -> None:
        """Triggered when the Cancel button at the bottom is pressed."""
        self._windows['main'].close()
        self._message('Cancelled!')


def scope_selection_media_hub(selection: tuple) -> bool:
    """Determine if selection has a folder in the Media Hub > Files tab."""
    return any(isinstance(item, flame.PyMediaHubFilesFolder) for item in selection)


def get_mediahub_files_custom_ui_actions() -> list[dict[str, Any]]:
    """Add right click menu items."""
    menu_name = 'Navigate...'
    action = {
        'name': 'Path Translator',
        'isVisible': scope_selection_media_hub,
        'execute': PathTranslator,
        'minimumVersion': '2025.0.0.0'
    }
    menu = {'name': menu_name, 'actions': [action]}
    return [menu]
