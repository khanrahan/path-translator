# Path Translator

Plugin for [Autodesk Flame software](http://www.autodesk.com/products/flame).

Translate a path from one system to another system.  Basically, for converting windows paths to POSIX paths but could
also be used to for 2 systems that have different mount points for some reason.

![screenshot](screenshot.png)

## Tokens
Input tokens use curly braces and interpret the path.  Text after the end of the pattern is ignored, so the pattern is matched from the start of the path.
- `{root}` the drive, such as `J:\`
- `{path}` everything else in the path

Output tokens use angle brackets and form the new path.
- `<path>`
- `<project>`
- `<user>`
- `<YYYY>`, `<YY>`, `<MM>`, `<DD>`, `<HH>`, `<hh>`, `<mm>`, `<pp>`, `<PP>`

## Compatibility
|Script Version|Flame Version|
|---|---|
|v3.X.X|Flame 2025 and newer|
|v2.X.X|Flame 2025 and newer|
|v1.X.X|Flame 2023.3.2 up to 2024.2|

## Installation
Download the latest release from [Github](https://github.com/khanrahan/path-translator/releases).

Extract the zip and copy the `path-translator-#.#.#/` folder to the appropriate location below:

### Flame 2025 and newer
To make available to all users on the workstation, copy the folder to `/opt/Autodesk/shared/python`

For specific users, copy the folder to the appropriate path below...
|Platform|Path|
|---|---|
|Linux|`/home/<user_name>/flame/python`|
|Mac|`/Users/<user_name>/Library/Preferences/Autodesk/flame/python`|

**Upgrading from v2.X.X?** Delete the old single `path_translator.py` from your python folder first.  Otherwise Flame loads both copies and the menu item shows up twice.  Presets saved with v2.X.X are copied over the first time v3.X.X is launched, and the v2.X.X block stays in the settings file.

### Flame 2023.3.2 up to 2024.2
These versions use the older v1.X.X release, which is a single script.

To make available to all users on the workstation, copy `path_translator.py` to `/opt/Autodesk/shared/python`

For specific users, copy `path_translator.py` to `/opt/Autodesk/user/<user name>/python`

### Last Step
Finally, inside of Flame, go to Flame (fish) menu `->` Python `->` Rescan Python Hooks

## Menus
- Right-click a selected folder in the MediaHub `->` Navigate... `->` Path Translator

## Acknowledgements
UI Templates courtesy of [pyflame.com](http://www.pyflame.com)
