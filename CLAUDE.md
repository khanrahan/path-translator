# Path Translator

Autodesk Flame 2025+ MediaHub plugin (Python 3.11, PySide6) that takes a
Windows or POSIX path, extracts parts of it with input tokens and builds a
new MediaHub path with output tokens. Laid out like `../continue-folder/`
(see the `flame-script-refactor` skill).

## Running things

- Tests: `.venv/bin/python -m pytest -q` (`python` is not on PATH).
- Lint: `ruff check .` (ruff is installed globally, not in `.venv`).
- `flame` and the bundled PySide6 only import inside Flame, so
  `path_translator.py` and the window/widget modules cannot be imported or
  run here. Tests cover only the Flame-free modules; say so when a change
  touches anything they don't import.

## Layout

All modules sit flat in the repo root, prefixed `path_translator_`, because
Flame loads every `path_translator*.py` from one folder.

- `path_translator.py`: entry point and controller (`PathTranslator`), the
  Flame menu hook, and `TITLE` / `VERSION_INFO` constants.
- Model, no Qt or Flame: `_destination` (`get_destination`), `_preset`
  (`PresetPathTranslator`), plus the settings and token stores below. All
  are tested.
- Token store: `_token`, `_token_store_input`, `_token_store_output` are
  copies of the token-store library (`../token-store/`), with only their
  imports renamed. Their tests are copied from it too. Fix them there first,
  then copy across.
- Settings store: `_settings_store`, `_settings_store_preset` are copies of
  the settings-store library (`../settings-store/`), with only their imports
  renamed. Fix them there first, then copy across.
- Windows: `_window_main`, `_window_save_preset`. They emit Qt signals that
  carry their values; the controller connects them.
- Widgets: `_pyflame_*`, including `_pyflame_button_mixin` and
  `_pyflame_window_mixin`, are copies of the pyflame-lib-knhn library
  (`../pyflame-lib-knhn/`), with only their imports renamed. Fix them there
  first, then copy across.

## Conventions

- Module and class names use the same word order: `<script>_<group>_<thing>`
  → `<Group><Thing>` (`window_main` → `WindowMain`). Attributes follow suit.
- Controller signal handlers are `_on_<thing>_<event>`; helpers are private.
- Style is set in `pyproject.toml`: single quotes, Google docstrings, code
  lines ≤ 88, docstring lines ≤ 79.
- Rename files with `git mv`, never a plain move.

## Behaviour to keep

- `get_destination` replaces backslashes with `/`, takes the parent if
  `os.path.splitext` finds an extension, otherwise adds a trailing slash. A
  dotted folder such as `/mnt/show.v2` therefore counts as a file (see
  `TODO.md`).
- The input pattern is matched from the start of the path
  (`TokenStoreInput.apply_path`); text after the match is ignored.
- `<root>` is not offered as an output token.
- The menu shows when any selected item is a folder.
- A preset with clipboard on loads the path from the clipboard and disables
  the path field.

## Leave as is

- The `path_translator.py` module docstring is a fixed Flame script header
  and fails D205/D212/D415. Don't reformat it.
- The version appears in that header, in `VERSION_INFO` and in
  `pyproject.toml`; bump all three together, along with `Update Date`.
  `tests/test_version.py` checks they match.
- `PathTranslator._windows` stays a dict keyed `'parent'`, `'main'`,
  `'save'`.
- `media_hub` stays in Python names (`scope_selection_media_hub`), though
  Flame's UI says MediaHub.

## Settings

Presets live in `~/.config/path-translator/path_translator.xml` under
`<script_name>/<version>/<presets>`. `SettingsStore` loads the highest saved
`<version>` with the running major version and rewrites its text to the
running version; other major versions are left untouched. Presets saved by
v2 are child elements in a 2.x.x block; `PresetPathTranslator._migrate` copies
them into the 3.x.x block the first time v3 runs and leaves the 2.x.x block in
the file.

`PresetPathTranslator` (in `_preset`) subclasses the library's `Preset` and
converts its fields in `_decode` / `_encode`.
