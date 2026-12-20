"""Main Window Module.

This module provides the WindowMain widget class for the main application
interface.

Credits:
    All the credit goes to Mike Vaglienty and his incredible PyFlame Library
    that he has very generously shared with us. You can find more information
    about the library and its usage at http://logik-portal.com/#pyflame/
"""

from PySide6 import QtCore, QtWidgets

from path_translator_pyflame_button import PyFlameButton
from path_translator_pyflame_label import PyFlameLabel
from path_translator_pyflame_line_edit import PyFlameLineEdit
from path_translator_pyflame_push_button import PyFlamePushButton
from path_translator_pyflame_push_button_menu import PyFlamePushButtonMenu
from path_translator_pyflame_push_button_token import PyFlamePushButtonToken
from path_translator_pyflame_window_mixin import WindowMixin


class WindowMain(WindowMixin, QtWidgets.QWidget):
    """Main application window for Path Translator.

    The window uses Qt signals to communicate user interactions to the
    controller class (PathTranslator), following a view-controller pattern.

    Attributes:
        signal_preset: Emitted when preset selection changes.
        signal_save: Emitted when Save preset button is clicked.
        signal_delete: Emitted when Delete preset button is clicked.
        signal_path: Emitted with the path text when it changes.
        signal_clipboard: Emitted with the checked state when the Clipboard
            Contents button is clicked.
        signal_pattern_input: Emitted with the input pattern text when it
            changes.
        signal_pattern_output: Emitted with the output pattern text when it
            changes.
        signal_ok: Emitted when OK button is clicked.
        signal_cancel: Emitted when Cancel button is clicked.
    """

    signal_preset = QtCore.Signal()
    signal_save = QtCore.Signal()
    signal_delete = QtCore.Signal()
    signal_path = QtCore.Signal(str)
    signal_clipboard = QtCore.Signal(bool)
    signal_pattern_input = QtCore.Signal(str)
    signal_pattern_output = QtCore.Signal(str)
    signal_ok = QtCore.Signal()
    signal_cancel = QtCore.Signal()

    _WINDOW_X = 1000
    _WINDOW_Y = 320

    def __init__(
            self,
            title_version: str,
            parent_widget: QtWidgets.QWidget | None = None
    ) -> None:
        """Initialize the main window instance.

        Args:
            title_version: Window title string to display.
            parent_widget: Optional parent Qt widget.

        Note:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the WindowMain could get lost behind the
            Flame app window.
        """
        super().__init__(parent=parent_widget)
        self.title_version = title_version
        self._labels = {}
        self._line_edits = {}
        self._buttons = {}
        self._layouts = {}
        self._init_window()

    def _init_labels(self) -> None:
        """Initialize all label widgets used in the window."""
        self._labels['preset'] = PyFlameLabel('Preset', 'normal')
        self._labels['path'] = PyFlameLabel('Path', 'normal')
        self._labels['pattern_input'] = PyFlameLabel('Input Pattern', 'normal')
        self._labels['pattern_output'] = PyFlameLabel('Output Pattern', 'normal')
        self._labels['destination'] = PyFlameLabel('New Destination', 'normal')
        self._labels['destination_text'] = PyFlameLabel('', 'background')

    def _init_line_edits(self) -> None:
        """Initialize the path and pattern line edits."""
        self._line_edits['path'] = PyFlameLineEdit('')
        self._line_edits['path'].textChanged.connect(self.signal_path.emit)

        self._line_edits['pattern_input'] = PyFlameLineEdit('')
        self._line_edits['pattern_input'].textChanged.connect(
            self.signal_pattern_input.emit)

        self._line_edits['pattern_output'] = PyFlameLineEdit('')
        self._line_edits['pattern_output'].textChanged.connect(
            self.signal_pattern_output.emit)

    def _init_buttons(self) -> None:
        """Initialize all button widgets used in the window."""
        self._buttons['preset'] = PyFlamePushButtonMenu()
        self._buttons['preset'].selected_option.connect(
            self._on_preset_selected)
        # span over to Save btn
        self._buttons['preset'].setMaximumSize(QtCore.QSize(4000, 28))

        self._buttons['preset_save'] = PyFlameButton('Save', button_width=110)
        self._buttons['preset_save'].clicked.connect(self._on_save_clicked)
        self._buttons['preset_delete'] = PyFlameButton(
            'Delete', button_width=110)
        self._buttons['preset_delete'].clicked.connect(
            self._on_delete_clicked)

        self._buttons['clipboard'] = PyFlamePushButton(
            'Clipboard Contents',
            False,
            button_width=240,
            button_max_width=240)
        self._buttons['clipboard'].clicked.connect(self._on_clipboard_clicked)

        self._buttons['tokens_input'] = PyFlamePushButtonToken(
            self._line_edits['pattern_input'], sort=True)
        self._buttons['tokens_output'] = PyFlamePushButtonToken(
            self._line_edits['pattern_output'], sort=True)

        self._buttons['ok'] = PyFlameButton(
            'Ok', button_color='blue', button_width=110)
        self._buttons['ok'].clicked.connect(self._on_ok_clicked)
        self._buttons['cancel'] = PyFlameButton('Cancel', button_width=110)
        self._buttons['cancel'].clicked.connect(self._on_cancel_clicked)

    def _on_preset_selected(self, _option: str) -> None:
        """Emit signal_preset; ignore the option the menu button emits."""
        self.signal_preset.emit()

    def _on_save_clicked(self) -> None:
        """Emit signal_save; ignore the checked state clicked emits."""
        self.signal_save.emit()

    def _on_delete_clicked(self) -> None:
        """Emit signal_delete; ignore the checked state clicked emits."""
        self.signal_delete.emit()

    def _on_ok_clicked(self) -> None:
        """Emit signal_ok; ignore the checked state clicked emits."""
        self.signal_ok.emit()

    def _on_cancel_clicked(self) -> None:
        """Emit signal_cancel; ignore the checked state clicked emits."""
        self.signal_cancel.emit()

    def _on_clipboard_clicked(self) -> None:
        """Emit signal_clipboard with the Clipboard Contents checked state.

        PySide connects clicked to its no-argument overload, so connecting it
        straight to signal_clipboard.emit would emit without the state.
        """
        self.signal_clipboard.emit(self.clipboard_enabled)

    def _init_layouts(self) -> None:
        """Initialize and configure all layout managers for the window."""
        self._layouts['grid'] = QtWidgets.QGridLayout()
        self._layouts['grid'].setVerticalSpacing(10)
        self._layouts['grid'].setHorizontalSpacing(10)
        self._layouts['grid'].addWidget(self._labels['preset'], 0, 0)
        self._layouts['grid'].addWidget(self._buttons['preset'], 0, 1)
        self._layouts['grid'].addWidget(self._buttons['preset_save'], 0, 2)
        self._layouts['grid'].addWidget(self._buttons['preset_delete'], 0, 3)
        self._layouts['grid'].addWidget(self._labels['path'], 1, 0)
        self._layouts['grid'].addWidget(self._line_edits['path'], 1, 1)
        self._layouts['grid'].addWidget(self._buttons['clipboard'], 1, 2, 1, 2)
        self._layouts['grid'].addWidget(self._labels['pattern_input'], 2, 0)
        self._layouts['grid'].addWidget(self._line_edits['pattern_input'], 2, 1)
        self._layouts['grid'].addWidget(self._buttons['tokens_input'], 2, 2)
        self._layouts['grid'].addWidget(self._labels['pattern_output'], 3, 0)
        self._layouts['grid'].addWidget(self._line_edits['pattern_output'], 3, 1)
        self._layouts['grid'].addWidget(self._buttons['tokens_output'], 3, 2)
        self._layouts['grid'].addWidget(self._labels['destination'], 4, 0)
        self._layouts['grid'].addWidget(self._labels['destination_text'], 4, 1)

        self._layouts['hbox'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox'].addStretch(1)
        self._layouts['hbox'].addWidget(self._buttons['cancel'])
        self._layouts['hbox'].addWidget(self._buttons['ok'])

        self._layouts['vbox'] = QtWidgets.QVBoxLayout()
        self._layouts['vbox'].setContentsMargins(20, 20, 20, 20)
        self._layouts['vbox'].addLayout(self._layouts['grid'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox'])

    def _init_window(self) -> None:
        """Build and configure the complete window interface."""
        self.setMinimumSize(self._WINDOW_X, self._WINDOW_Y)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle(self.title_version)

        # Mac needs this to close the window
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        # Keeps on top of Flame but not other windows
        self.setWindowFlags(QtCore.Qt.Tool)

        # Widgets
        self._init_labels()
        self._init_line_edits()
        self._init_buttons()

        # Layouts
        self._init_layouts()
        self.setLayout(self._layouts['vbox'])

        self._center_window()

    @property
    def clipboard_enabled(self) -> bool:
        """The checked state of the Clipboard Contents button. Can be set."""
        return self._buttons['clipboard'].isChecked()

    @clipboard_enabled.setter
    def clipboard_enabled(self, boolean: bool) -> None:
        self._buttons['clipboard'].setChecked(boolean)

    @property
    def destination(self) -> str:
        """The destination filepath. Can be set."""
        return self._labels['destination_text'].text()

    @destination.setter
    def destination(self, string: str) -> None:
        self._labels['destination_text'].setText(string)

    @property
    def path(self) -> str:
        """The input path line edit. Can be set."""
        return self._line_edits['path'].text()

    @path.setter
    def path(self, string: str) -> None:
        self._line_edits['path'].setText(string)

    @property
    def path_enabled(self) -> bool:
        """The enabled state of the path line edit. Can be set."""
        return self._line_edits['path'].isEnabled()

    @path_enabled.setter
    def path_enabled(self, boolean: bool) -> None:
        self._line_edits['path'].setEnabled(boolean)

    @property
    def pattern_input(self) -> str:
        """The input pattern. Can be set."""
        return self._line_edits['pattern_input'].text()

    @pattern_input.setter
    def pattern_input(self, string: str) -> None:
        self._line_edits['pattern_input'].setText(string)

    @property
    def pattern_output(self) -> str:
        """The output pattern. Can be set."""
        return self._line_edits['pattern_output'].text()

    @pattern_output.setter
    def pattern_output(self, string: str) -> None:
        self._line_edits['pattern_output'].setText(string)

    @property
    def preset(self) -> str:
        """The currently selected preset name. Can be set."""
        return self._buttons['preset'].text()

    @preset.setter
    def preset(self, string: str) -> None:
        self._buttons['preset'].setText(string)

    @property
    def presets(self) -> list[str]:
        """The available preset names. Can be set."""
        return self._buttons['preset'].menu_options

    @presets.setter
    def presets(self, presets: list[str]) -> None:
        self._buttons['preset'].populate_menu(presets)

    @property
    def tokens_input(self) -> dict[str, str]:
        """The available input tokens, as a dictionary. Can be set."""
        return self._buttons['tokens_input'].token_dict

    @tokens_input.setter
    def tokens_input(self, tokens_dict: dict[str, str]) -> None:
        self._buttons['tokens_input'].populate_menu(tokens_dict)

    @property
    def tokens_output(self) -> dict[str, str]:
        """The available output tokens, as a dictionary. Can be set."""
        return self._buttons['tokens_output'].token_dict

    @tokens_output.setter
    def tokens_output(self, tokens_dict: dict[str, str]) -> None:
        self._buttons['tokens_output'].populate_menu(tokens_dict)
