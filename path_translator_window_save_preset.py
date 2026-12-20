"""Save Preset Window Module.

This module provides the WindowSavePreset dialog class for saving preset
configurations with a name.

Credits:
    All the credit goes to Mike Vaglienty and his incredible PyFlame Library
    that he has very generously shared with us. You can find more information
    about the library and its usage at http://logik-portal.com/#pyflame/
"""

from PySide6 import QtWidgets

from path_translator_pyflame_button import PyFlameButton
from path_translator_pyflame_label import PyFlameLabel
from path_translator_pyflame_line_edit import PyFlameLineEdit
from path_translator_pyflame_window_mixin import WindowMixin


class WindowSavePreset(WindowMixin, QtWidgets.QDialog):
    """Dialog window for saving presets with a name.

    The dialog should be shown using exec(). After the dialog closes, check
    the return value: QDialog.Accepted means the user clicked Save and
    QDialog.Rejected means the user clicked Cancel.  Access the entered name
    via the name property.
    """

    _WINDOW_X = 500
    _WINDOW_Y = 100

    def __init__(self, parent: QtWidgets.QWidget | None) -> None:
        """Initialize the save preset dialog window.

        Args:
            parent: Optional parent Qt widget.

        Note:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the WindowMain could get lost behind the
            Flame app window.
        """
        super().__init__(parent)
        self._labels = {}
        self._line_edits = {}
        self._buttons = {}
        self._layouts = {}
        self._init_window()

    def _init_widgets(self) -> None:
        """Initialize all widgets used in the window."""
        # Labels
        self._labels['preset_name'] = PyFlameLabel('Preset Name', 'normal')

        # Line Edits
        self._line_edits['preset_name'] = PyFlameLineEdit('')

        # Buttons
        self._buttons['save'] = PyFlameButton(
            'Save', button_color='blue', button_width=110)
        self._buttons['save'].clicked.connect(self.accept)
        self._buttons['cancel'] = PyFlameButton('Cancel', button_width=110)
        self._buttons['cancel'].clicked.connect(self.reject)

    def _init_layouts(self) -> None:
        """Initialize all layouts used in the window."""
        self._layouts['grid'] = QtWidgets.QGridLayout()
        self._layouts['grid'].setVerticalSpacing(10)
        self._layouts['grid'].setHorizontalSpacing(10)
        self._layouts['grid'].addWidget(self._labels['preset_name'], 0, 0)
        self._layouts['grid'].addWidget(self._line_edits['preset_name'], 0, 1)

        self._layouts['hbox'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox'].addStretch(1)
        self._layouts['hbox'].addWidget(self._buttons['cancel'])
        self._layouts['hbox'].addWidget(self._buttons['save'])

        self._layouts['vbox'] = QtWidgets.QVBoxLayout()
        self._layouts['vbox'].setContentsMargins(20, 20, 20, 20)
        self._layouts['vbox'].addLayout(self._layouts['grid'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox'])

    def _init_window(self) -> None:
        """Initialize the window."""
        self.setMinimumSize(self._WINDOW_X, self._WINDOW_Y)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle('Save Preset As...')

        self._init_widgets()
        self._init_layouts()
        self.setLayout(self._layouts['vbox'])
        self._center_window()

    @property
    def name(self) -> str:
        """The preset name. Can be set."""
        return self._line_edits['preset_name'].text()

    @name.setter
    def name(self, string: str) -> None:
        """Set the present name."""
        self._line_edits['preset_name'].setText(string)
