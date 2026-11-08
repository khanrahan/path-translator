r"""
Script Name: Path Translator
Written By: Kieran Hanrahan

Script Version: 2.1.2
Flame Version: 2025

URL: http://www.github.com/khanrahan/path-translator

Creation Date: 02.10.24
Update Date: 05.18.26

Description:

    Take a path, either Windows or POSIX, and extract part of the path using tokens.
    Useful for converting windows paths to POSIX for Flame, or even paths from other
    machines that just have different mount points.

    Example paths this was tested on below.

    windows path no trailing slash
    J:\dir\dir\dir\dir\_dir\000000

    frankenstein path with posix slashes and windows mount
    J:/dir/dir/dir/dir/dir/dir/dir-dir/file_file_file_file-file_v000.mov

Menus:

    Right-click selected folders in the Media Hub --> Navigate... --> Path Translator

To Install:

    For all users, copy this file to:
    /opt/Autodesk/shared/python

    For a specific user, copy this file to:
    /opt/Autodesk/user/<user name>/python
"""

import datetime as dt
import os
import re
import xml.etree.ElementTree as ETree

import flame
from PySide6 import QtCore, QtGui, QtWidgets

from path_translator_pyflame_button import PyFlameButton
from path_translator_pyflame_label import PyFlameLabel
from path_translator_pyflame_line_edit import PyFlameLineEdit
from path_translator_pyflame_message_window import PyFlameMessageWindow
from path_translator_pyflame_push_button import PyFlamePushButton
from path_translator_pyflame_push_button_menu import PyFlamePushButtonMenu
from path_translator_pyflame_token_push_button import PyFlameTokenPushButton

TITLE = 'Path Translator'
VERSION_INFO = (2, 1, 2)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'

SETTINGS_FOLDER = '~/.config/path-translator'
XML = 'path_translator.xml'


class SettingsStore:
    """Store settings as XML.

    The setting XML is structured as below:

    <settings>
        <script_name>Script Name
            <version>X.X.X
                <presets>
                    <preset>
                    </preset>
                </preset>
            </version>
        </script_name>
    </settings>
    """

    def __init__(self, file):
        """Initialize the instance.

        Args:
            file: Filepath of existing or to be created XML file of settings.
        """
        self.file = file
        self.root = None
        self.tree = None
        self.presets = None
        self.load()

    def load(self):
        """Load preset file if preset and store XML tree & root."""
        if os.path.isfile(self.file):
            self.tree = ETree.parse(self.file)
        else:
            self.init_tree()

        self.get_settings_root()
        self.get_settings_presets()

    def reload(self):
        """Reload the file and store root & presets again."""
        self.load()
        self.get_settings_root()
        self.get_settings_presets()

    def init_tree(self):
        """Create a new empty tree if one does not already exists."""
        settings = ETree.Element('settings')

        name = ETree.SubElement(settings, 'script_name')
        name.text = TITLE

        version = ETree.SubElement(name, 'version')
        version.text = VERSION

        presets = ETree.SubElement(version, 'presets')
        self.tree = ETree.ElementTree(settings)

    def get_settings_root(self):
        """Store the root object for the ElementTree of settings."""
        self.root = self.tree.getroot()

    def get_settings_presets(self):
        """Store the element object for the ElementTree of settings."""
        self.presets = self.root.find('script_name/version/presets')

    def get_presets(self):
        """Return a list of preset Element objects."""
        return self.presets.findall('preset')

    def load_preset_by_index_element(self, index, element):
        """Convert None to empty string.

        ElementTree saves empty string as None.
        """
        preset_element = (
            self.presets.findall('preset')[index].find(element).text)

        if preset_element is None:
            preset_element = ''

        return preset_element

    def duplicate_check(self, preset_name):
        """Check that preset to be saved would not be a duplicate."""
        duplicate = False

        for preset in self.get_presets():
            if preset.find('name').text == preset_name:
                duplicate = True

        return duplicate

    def sort(self):
        """Alphabetically sort presets by name attribute."""
        self.presets[:] = sorted(
            self.presets,
            key=lambda preset: preset.find('name').text)

    def get_preset_names(self):
        """Return a list of all the preset names."""
        return [preset.find('name').text for preset in self.get_presets()]

    def add_preset(
        self,
        name=None,
        clipboard_contents=False,
        pattern_input=None,
        pattern_output=None
    ):
        """Add preset Element object to the presets Element Tree."""
        preset = ETree.Element('preset')

        preset_name = ETree.SubElement(preset, 'name')
        preset_name.text = name

        preset_clipboard = ETree.SubElement(preset, 'clipboard_contents')
        preset_clipboard.text = str(clipboard_contents).lower()

        preset_find = ETree.SubElement(preset, 'pattern_input')
        preset_find.text = pattern_input

        preset_replace = ETree.SubElement(preset, 'pattern_output')
        preset_replace.text = pattern_output

        self.presets.append(preset)

    def overwrite_preset(
        self,
        name=None,
        clipboard_contents=False,
        pattern_input=None,
        pattern_output=None
    ):
        """Replace pattern in presets XML tree then save to XML file."""
        for preset in self.get_presets():
            if preset.find('name').text == name:
                preset.find('clipboard_contents').text = str(clipboard_contents).lower()
                preset.find('pattern_input').text = pattern_input
                preset.find('pattern_output').text = pattern_output

    def delete(self, preset):
        """Remove preset Element from presets Element Tree."""
        self.presets.remove(preset)

    def save(self):
        """Create folder path if necessary then write out the XML."""
        if not os.path.exists(os.path.dirname(self.file)):
            os.makedirs(os.path.dirname(self.file))

        self.tree.write(
            self.file,
            encoding='UTF-8',
            xml_declaration=True
        )


class InputTokenStore:
    """Store all of the tokens found in the string.

    By convention in Flame, input tokens are wrapped with curly braces, ie {token}.
    """

    def __init__(self, pattern, string):
        """Inits InputTokenStore.

        Args:
            pattern: A string containing tokens to interpret the input.
            string: The string to extract the tokens from.
        """
        self.pattern = pattern
        self.string = string
        self.tokens = {}
        self.init_tokens()
        self.capture_tokens()

    def init_tokens(self):
        """Initialize the dict containing all of the token information.

        Included is their names, tokens, their corresponding regex, and the (not yet)
        captured result.
        """
        self.tokens['Root'] = ['{root}', r'[A-Z]:\\', '<root>', '']
        self.tokens['Path'] = [
            '{path}', r'(?P<Path>[a-zA-Z0-9_\.\-\\\/]+)', '<path>', '']

    def capture_tokens(self):
        """Generate the regex and then perform the capture."""
        regex = self.generate_capture_regex()
        self.capture_pattern_input_regex(regex)

    def generate_capture_regex(self):
        r"""Generate a regex based on the input pattern tokens.

        This regex will be used to find matching folders.  Use the token regex if
        available otherwise just token.

        for example, {path} would become [a-zA-Z0-9+\\
        """
        regex = self.pattern.replace('\\', '\\\\')  # ugly

        for name, values in self.tokens.items():
            del name
            capture_token, pattern_regex, *unused = values
            del unused
            if capture_token:
                regex = regex.replace(capture_token, pattern_regex)

        return regex

    def capture_pattern_input_regex(self, regex):
        """Perform the regex match on the input path.

        Use the input pattern converted to a regex and the input path to create a match
        object.
        """
        for match in re.finditer(regex, self.string):
            if match:
                for key, value in match.groupdict().items():
                    self.tokens[key][3] = value

    @property
    def data(self):
        """Get the raw dictionary of nested listed."""
        return self.tokens


class TokenStore:
    """Store all of the available tokens for the passed in Flame object."""

    def __init__(self, epoch=None, input_tokens=None):
        """Initialize the instance.

        Args:
            flame_object: Flame API object
            epoch: A date time object.  Useful to have all tokens referencing the exact
                same moment, instead of being very verry verrry slightly offset.
            input_tokens: Dict of separately captured tokens.
        """
        self.now = epoch
        self.tokens = {}
        self.input_tokens = input_tokens
        self.get_tokens()

    def get_tokens(self):
        """Get all available tokens: generic and object specific."""
        self.get_tokens_generic()
        self.append_input_tokens()

    def get_tokens_generic(self):
        """Populate the token list."""
        self.tokens['am/pm'] = ['<pp>', self.now.strftime('%p').lower()]
        self.tokens['AM/PM'] = ['<PP>', self.now.strftime('%p').upper()]
        self.tokens['Day'] = ['<DD>', self.now.strftime('%d')]
        self.tokens['Hour (12hr)'] = ['<hh>', self.now.strftime('%I')]
        self.tokens['Hour (24hr)'] = ['<HH>', self.now.strftime('%H')]
        self.tokens['Minute'] = ['<mm>', self.now.strftime('%M')]
        self.tokens['Month'] = ['<MM>', self.now.strftime('%m')]
        self.tokens['Project'] = ['<project>', flame.project.current_project.name]
        self.tokens['User'] = ['<user>', flame.users.current_user.name]
        self.tokens['Year (YYYY)'] = ['<YYYY>', self.now.strftime('%Y')]
        self.tokens['Year (YY)'] = ['<YY>', self.now.strftime('%y')]

    def append_input_tokens(self):
        """Append input tokens to the TokenStore.

        Input tokens are created using InputTokenStore.  They extract tokens from paths
        or names using curly braces, ie {token}.
        """
        if self.input_tokens:
            for name, [input_token, regex, token, value] in self.input_tokens.items():
                del input_token
                del regex
                self.tokens[name] = [token, value]

    @property
    def data(self):
        """Get the raw dictionary of nested listed."""
        return self.tokens


class SavePresetWindow(QtWidgets.QDialog):
    """View to confirm name of preset before saving."""

    def __init__(self, parent):
        """Initialize the instance.

        Args:
            parent: Pyside object to make this window a child of.
        """
        super().__init__(parent)
        self.dimensions = {'x': 500, 'y': 100}
        self.init_window()

    @property
    def name(self):
        """Get the preset name."""
        return self.line_edit_preset_name.text()

    @name.setter
    def name(self, string):
        """Set the present name."""
        self.line_edit_preset_name.setText(string)

    def init_window(self):
        """Initialize the window."""
        self.setMinimumSize(
                self.dimensions['x'], self.dimensions['y'])

        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle('Save Preset As...')

        # Center Window
        resolution = QtGui.QGuiApplication.primaryScreen().screenGeometry()
        self.move(
            (resolution.width() / 2) - (self.dimensions['x'] / 2),
            (resolution.height() / 2) - (self.dimensions['y'] / 2 + 44))

        # Labels
        self.label_preset_name = PyFlameLabel('Preset Name', 'normal')

        # Line Edits
        self.line_edit_preset_name = PyFlameLineEdit('')

        # Buttons
        self.save_btn_cancel = PyFlameButton(
            'Cancel', self.reject, button_width=110)
        self.save_btn_save = PyFlameButton(
            'Save', self.accept, button_color='blue', button_width=110)

        # Layout
        self.save_grid = QtWidgets.QGridLayout()
        self.save_grid.setVerticalSpacing(10)
        self.save_grid.setHorizontalSpacing(10)
        self.save_grid.addWidget(self.label_preset_name, 0, 0)
        self.save_grid.addWidget(self.line_edit_preset_name, 0, 1)

        self.save_hbox = QtWidgets.QHBoxLayout()
        self.save_hbox.addStretch(1)
        self.save_hbox.addWidget(self.save_btn_cancel)
        self.save_hbox.addWidget(self.save_btn_save)

        self.save_vbox = QtWidgets.QVBoxLayout()
        self.save_vbox.setContentsMargins(20, 20, 20, 20)
        self.save_vbox.addLayout(self.save_grid)
        self.save_vbox.addSpacing(20)
        self.save_vbox.addLayout(self.save_hbox)

        self.setLayout(self.save_vbox)


class MainWindow(QtWidgets.QWidget):
    """A view class for the main window."""
    signal_preset = QtCore.Signal()
    signal_save = QtCore.Signal()
    signal_delete = QtCore.Signal()
    signal_path = QtCore.Signal(str)
    signal_clipboard = QtCore.Signal()
    signal_pattern_input = QtCore.Signal(str)
    signal_pattern_output = QtCore.Signal(str)
    signal_ok = QtCore.Signal()
    signal_cancel = QtCore.Signal()

    def __init__(self, parent_widget=None):
        """Initialize the instance."""
        super().__init__(parent=parent_widget)
        self.init_window()

    def init_window(self):
        """Create the pyside objects and layout the window."""
        self.setMinimumSize(1000, 320)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle(TITLE_VERSION)

        # Delete the object once closed
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        # Keeps on top of Flame but not other windows
        self.setWindowFlags(QtCore.Qt.Tool)

        # Labels
        self.label_preset = PyFlameLabel('Preset', 'normal')
        self.label_path = PyFlameLabel('Path', 'normal')
        self.label_pattern_input = PyFlameLabel('Input Pattern', 'normal')
        self.label_pattern_output = PyFlameLabel('Output Pattern', 'normal')
        self.label_folder = PyFlameLabel('New Destination', 'normal')

        # Lines
        self.line_edit_path = PyFlameLineEdit('')
        self.line_edit_path.textChanged.connect(self.signal_path.emit)

        self.line_edit_pattern_input = PyFlameLineEdit('')
        self.line_edit_pattern_input.textChanged.connect(
            self.signal_pattern_input.emit
        )

        self.line_edit_pattern_output = PyFlameLineEdit('')
        self.line_edit_pattern_output.textChanged.connect(
            self.signal_pattern_output.emit
        )

        self.line_edit_folder = PyFlameLabel('', 'background')

        # Buttons
        self.btn_preset = PyFlamePushButtonMenu(
            '',
            [],
            menu_action=self.signal_preset.emit,
        )
        self.btn_preset.setMaximumSize(QtCore.QSize(4000, 28))  # span over to Save btn

        self.btn_preset_save = PyFlameButton(
            'Save', self.signal_save.emit, button_width=110)
        self.btn_preset_delete = PyFlameButton(
            'Delete', self.signal_delete.emit, button_width=110)
        self.btn_path_clipboard = PyFlamePushButton(
            'Clipboard Contents',
            False,
            button_width=240,
            button_max_width=240)
        self.btn_path_clipboard.clicked.connect(self.signal_clipboard.emit)
        self.btn_tokens_input = PyFlameTokenPushButton(
            'Add Token', {}, self.line_edit_pattern_input, sort=True)
        self.btn_tokens_output = PyFlameTokenPushButton(
            'Add Token', {}, self.line_edit_pattern_output, sort=True)
        self.btn_ok = PyFlameButton(
            'Ok', self.signal_ok.emit, button_color='blue', button_width=110)
        self.btn_cancel = PyFlameButton(
            'Cancel', self.signal_cancel.emit, button_width=110)

        # Layout
        self.hbox1 = QtWidgets.QHBoxLayout()
        self.hbox1.addStretch()

        self.grid = QtWidgets.QGridLayout()
        self.grid.setVerticalSpacing(10)
        self.grid.setHorizontalSpacing(10)
        self.grid.addWidget(self.label_preset, 0, 0)
        self.grid.addWidget(self.btn_preset, 0, 1)
        self.grid.addWidget(self.btn_preset_save, 0, 2)
        self.grid.addWidget(self.btn_preset_delete, 0, 3)
        self.grid.addWidget(self.label_path, 1, 0)
        self.grid.addWidget(self.line_edit_path, 1, 1)
        self.grid.addWidget(self.btn_path_clipboard, 1, 2, 1, 2)
        self.grid.addWidget(self.label_pattern_input, 2, 0)
        self.grid.addWidget(self.line_edit_pattern_input, 2, 1)
        self.grid.addWidget(self.btn_tokens_input, 2, 2)
        self.grid.addWidget(self.label_pattern_output, 3, 0)
        self.grid.addWidget(self.line_edit_pattern_output, 3, 1)
        self.grid.addWidget(self.btn_tokens_output, 3, 2)
        self.grid.addWidget(self.label_folder, 4, 0)
        self.grid.addWidget(self.line_edit_folder, 4, 1)
        self.grid.addLayout(self.hbox1, 4, 1)

        self.hbox2 = QtWidgets.QHBoxLayout()
        self.hbox2.addStretch(1)
        self.hbox2.addWidget(self.btn_cancel)
        self.hbox2.addWidget(self.btn_ok)

        self.vbox = QtWidgets.QVBoxLayout()
        self.vbox.setContentsMargins(20, 20, 20, 20)
        self.vbox.addLayout(self.grid)
        self.vbox.addSpacing(20)
        self.vbox.addLayout(self.hbox2)

        self.setLayout(self.vbox)

        self.center_window()

    def center_window(self):
        """Center the window on screen.

        Important to note this is centering the window BEFORE it is shown.  frameSize is
        based on setMinimumSize until the window is shown with show(), THEN it will
        reflect actual size.  Therefore, its important to have your setMinimumSize be
        very close to final size.
        """
        resolution = QtGui.QGuiApplication.primaryScreen().screenGeometry()
        self.move(
                (resolution.width() / 2) - (self.frameSize().width() / 2),
                (resolution.height() / 2) - (self.frameSize().height() / 2))

    @property
    def destination(self):
        """Get or set the destination filepath."""
        return self.line_edit_folder.text()

    @destination.setter
    def destination(self, string):
        self.line_edit_folder.setText(string)

    @property
    def clipboard_enabled(self):
        """Get the status or set the status of the Get Clipboard Contents button."""
        return self.btn_path_clipboard.isChecked()

    @clipboard_enabled.setter
    def clipboard_enabled(self, boolean):
        self.btn_path_clipboard.setChecked(boolean)

    @property
    def path(self):
        """Get or set the input path line edit."""
        return self.line_edit_path.text()

    @path.setter
    def path(self, string):
        self.line_edit_path.setText(string)

    @property
    def path_enabled(self):
        """Get or set the enabled state of the path line edit."""
        return self.line_edit_path.isEnabled()

    @path_enabled.setter
    def path_enabled(self, boolean):
        self.line_edit_path.setEnabled(boolean)

    @property
    def preset(self):
        """Get or set the currently selected preset name."""
        return self.btn_preset.text()

    @preset.setter
    def preset(self, string):
        self.btn_preset.setText(string)

    @property
    def presets(self):
        """Get or set a list of the available preset names."""
        return self.btn_preset.menu_options

    @presets.setter
    def presets(self, presets):
        self.btn_preset.populate_menu(presets)

    @property
    def pattern_input(self):
        """Get or set the input pattern."""
        return self.line_edit_pattern_input.text()

    @pattern_input.setter
    def pattern_input(self, string):
        self.line_edit_pattern_input.setText(string)

    @property
    def pattern_output(self):
        """Get or set the output pattern."""
        return self.line_edit_pattern_output.text()

    @pattern_output.setter
    def pattern_output(self, string):
        self.line_edit_pattern_output.setText(string)

    @property
    def tokens_input(self):
        """Get or set a dictionary of input tokens available."""
        return self.btn_tokens_input.token_dict

    @tokens_input.setter
    def tokens_input(self, tokens_dict):
        self.btn_tokens_input.populate_menu(tokens_dict)

    @property
    def tokens_output(self):
        """Get or set a dictionary of output tokens available."""
        return self.btn_tokens_output.token_dict

    @tokens_output.setter
    def tokens_output(self, tokens_dict):
        self.btn_tokens_output.populate_menu(tokens_dict)


class PathTranslator:
    """Convert a path from one system to a valid path on another system.

    Mostly useful to convert windows paths to posix paths, but could also be used for
    posix paths on machines that have different mount points.
    """
    def __init__(self, selection):
        """Create object with necessary attributes."""
        self.message(TITLE_VERSION)
        self.message(f'Script called from {__file__}')

        del selection

        # Load settings
        self.settings_file = None
        self.get_settings_file()
        self.settings = SettingsStore(self.settings_file)

        # Load starting path
        self.path = None
        self.load_path()

        # Load the input pattern
        self.pattern_input = None
        self.load_pattern_input()

        # Load the output pattern
        self.pattern_output = None
        self.load_pattern_output()

        # Tokens
        self.input_tokens = InputTokenStore(self.pattern_input, self.path)
        self.now = dt.datetime.now()
        self.tokens = TokenStore(epoch=self.now, input_tokens=self.input_tokens.data)

        # Replace tokens to generate new folder name
        self.folder_new = None
        self.generate_folder_new()

        # Windows Values
        self.parent_window = self.get_flame_main_window()
        self.main_window = MainWindow(self.parent_window)
        self.main_window.preset = (self.settings.get_preset_names()[0] if
                                   self.settings.get_preset_names() else None)
        self.main_window.presets = self.settings.get_preset_names()
        self.main_window.clipboard_enabled = self.get_clipboard_enabled()
        self.main_window.path = self.path
        self.main_window.path_enabled = not self.main_window.clipboard_enabled
        self.main_window.pattern_input = self.pattern_input
        self.main_window.pattern_output = self.pattern_output
        self.main_window.tokens_input = {key: values[0] for
                                         key, values in self.input_tokens.data.items()}
        self.main_window.tokens_output = {key: values[0] for
                                          key, values in self.tokens.data.items()}
        self.main_window.destination = self.folder_new

        # Windows Connects
        self.main_window.signal_preset.connect(self.update_pattern)
        self.main_window.signal_save.connect(self.preset_save_button)
        self.main_window.signal_delete.connect(self.preset_delete_button)
        self.main_window.signal_path.connect(self.update_folder)
        self.main_window.signal_clipboard.connect(self.clipboard_button)
        self.main_window.signal_pattern_input.connect(self.update_folder)
        self.main_window.signal_pattern_output.connect(self.update_folder)
        self.main_window.signal_ok.connect(self.ok_button)
        self.main_window.signal_cancel.connect(self.cancel_button)

        # Windows Parent & Show
        self.save_window = SavePresetWindow(self.main_window)
        self.main_window.show()

    @staticmethod
    def message(string):
        """Print message to shell window and append global MESSAGE_PREFIX."""
        print(' '.join([MESSAGE_PREFIX, string]))

    @staticmethod
    def get_flame_main_window():
        """Return the Flame main window widget."""
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == 'CF Main Window':
                return widget
        return None

    def get_settings_file(self):
        """Generate filepath for settings."""
        user_folder = os.path.expanduser(SETTINGS_FOLDER)
        self.settings_file = os.path.join(user_folder, XML)

    def get_clipboard_enabled(self):
        """Return whether to load path from clipboard for first preset."""
        clipboard_enabled = False
        if self.settings.get_preset_names():
            clipboard_enabled = self.settings.load_preset_by_index_element(
                0, 'clipboard_contents') == 'true'
        return clipboard_enabled

    def load_path(self):
        """Load the input path from the clipboard contents or empty str."""
        if (self.settings.get_preset_names() and
            self.settings.load_preset_by_index_element(
                0, 'clipboard_contents') == 'true'):
            self.load_path_from_clipboard()
        else:
            self.path = ''

    def load_path_from_clipboard(self):
        """Get clipboard contents."""
        qt_app_instance = QtWidgets.QApplication.instance()
        self.path = qt_app_instance.clipboard().text()  # raw string?

    def load_pattern_input(self):
        """Load the first preset's pattern or use the default pattern."""
        if self.settings.get_preset_names():
            # load output pattern for first element in list of presets
            self.pattern_input = self.settings.load_preset_by_index_element(
                0, 'pattern_input')
        else:
            self.pattern_input = ''

    def load_pattern_output(self):
        """Load output pattern from settings."""
        if self.settings.get_preset_names():
            # load input pattern for first element in list of presets
            self.pattern_output = self.settings.load_preset_by_index_element(
                0, 'pattern_output')
        else:
            self.pattern_output = ''

    def generate_folder_new(self):
        """Replace output path tokens with values."""
        result = self.pattern_output

        for name, values in self.tokens.data.items():
            del name
            token, value = values
            result = result.replace(token, value)

        # ensure all slashes are forward
        result = result.replace('\\', '/')

        if os.path.splitext(result)[1]:
            self.folder_new = os.path.dirname(result)
        else:
            self.folder_new = os.path.join(result, '')

    def preset_save_button(self):
        """Triggered when the Save button the Presets line is pressed."""
        self.save_window.name = self.main_window.preset
        if self.save_window.exec() == QtWidgets.QDialog.Accepted:
            duplicate = self.settings.duplicate_check(self.save_window.name)

            if duplicate and PyFlameMessageWindow.confirm(
                    'Overwrite Existing Preset', 'Are you '
                    + 'sure want to permanently overwrite this preset?' + '<br/>'
                    + 'This operation cannot be undone.', self.main_window):
                self.settings.overwrite_preset(
                        name=self.save_window.name,
                        clipboard_contents=self.main_window.clipboard_enabled,
                        pattern_input=self.pattern_input,
                        pattern_output=self.pattern_output,
                )

            if not duplicate:
                self.settings.add_preset(
                        name=self.save_window.name,
                        clipboard_contents=self.main_window.clipboard_enabled,
                        pattern_input=self.pattern_input,
                        pattern_output=self.pattern_output,
                )
                self.settings.sort()

            try:
                self.settings.save()
                self.message(f'{self.save_window.name} preset saved ' +
                             f'to {self.settings_file}')
            except OSError:  # removed IOError based on linter rule UP024
                PyFlameMessageWindow.error(
                    f'Check permissions on {self.settings_file}',
                    self.main_window)

            self.main_window.presets = self.settings.get_preset_names()
            self.main_window.preset = self.save_window.name

    def clipboard_button(self):
        """Update UI when Clipboard Contents button is pressed."""
        if self.main_window.clipboard_enabled:
            self.main_window.path_enabled = False
            self.load_path_from_clipboard()
            self.main_window.path = self.path
        else:
            self.main_window.path_enabled = True

    def update_folder(self):
        """Update folder when pattern is changed."""
        self.path = self.main_window.path
        self.pattern_input = self.main_window.pattern_input
        self.pattern_output = self.main_window.pattern_output
        self.input_tokens = InputTokenStore(self.pattern_input, self.path)
        self.now = dt.datetime.now()
        self.tokens = TokenStore(epoch=self.now, input_tokens=self.input_tokens.data)
        self.generate_folder_new()
        self.main_window.destination = self.folder_new

    def update_pattern(self):
        """Update pattern when preset is changed."""
        preset_name = self.main_window.preset

        if preset_name:  # might be empty str if all presets were deleted
            for preset in self.settings.get_presets():
                if preset.find('name').text == preset_name:
                    if preset.find('clipboard_contents').text == 'true':
                        self.load_path_from_clipboard()
                        self.main_window.path = self.path
                        self.main_window.path_enabled = False
                        self.main_window.clipboard_enabled = True
                    else:
                        self.main_window.path_enabled = True
                        self.main_window.clipboard_enabled = False
                    self.main_window.pattern_input = preset.find('pattern_input').text
                    self.main_window.pattern_output = preset.find('pattern_output').text
                    break  # should not be any duplicates

    def preset_delete_button(self):
        """Triggered when the Delete button on the Preset line is pressed."""
        if PyFlameMessageWindow.confirm(
                'Confirm Operation', 'Are you sure want to'
                + ' permanently delete this preset?' + '<br/>' + 'This operation'
                + ' cannot be undone.', self.main_window):
            preset_name = self.main_window.preset

            for preset in self.settings.get_presets():
                if preset.find('name').text == preset_name:
                    self.settings.delete(preset)
                    self.message(
                        f'{preset_name} preset deleted from ' +
                        f'{self.settings_file}')

            self.settings.save()

        # Reload presets button
        self.settings.reload()
        self.main_window.presets = self.settings.get_preset_names()
        self.main_window.preset = self.settings.get_preset_names()[0]
        self.update_pattern()

    def ok_button(self):
        """Triggered when the Okay button at the bottom is pressed."""
        # add try and error msg window if path doesnt exist
        if os.path.exists(self.folder_new):
            flame.mediahub.files.set_path(self.folder_new)
            self.main_window.close()
            self.message(f'MediaHub path changed to {self.folder_new}')
            self.message('Done!')
        else:
            PyFlameMessageWindow.error(
                f'{self.folder_new} does not exist.', self.main_window)

    def cancel_button(self):
        """Triggered when the Cancel button at the bottom is pressed."""
        self.main_window.close()
        self.message('Cancelled!')


def scope_folders(selection):
    """Determine if selection is a folder in the MediaHub > Files tab."""
    return any(isinstance(item, flame.PyMediaHubFilesFolder) for item in selection)


def get_mediahub_files_custom_ui_actions():
    """Add right click menu items."""
    return [{'name': 'Navigate...',
             'actions': [{'name': 'Path Translator',
                          'isVisible': scope_folders,
                          'execute': PathTranslator,
                          'minimumVersion': '2025.0.0'}]
            }]
