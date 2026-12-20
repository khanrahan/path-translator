"""Preset Module.

This module provides the PresetPathTranslator class, the Path Translator
preset stored by SettingsStore.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Self
from xml.etree.ElementTree import Element

from path_translator_settings_store_preset import Preset


@dataclass(kw_only=True)
class PresetPathTranslator(Preset):
    """A named pair of patterns and where the path comes from.

    Attributes:
        name: Unique preset identifier.
        clipboard: Whether the path is loaded from the clipboard.
        pattern_input: Curly-brace pattern used to interpret the path.
        pattern_output: Angle-bracket pattern used to form the destination.
    """

    clipboard: bool = False
    pattern_input: str = ''
    pattern_output: str = ''

    @classmethod
    def _decode(cls, attrib: Mapping[str, str]) -> dict[str, Any]:
        """Parse the clipboard and pattern attributes.

        Missing attributes fall back to the same defaults as a newly
        constructed PresetPathTranslator.
        """
        return {
            'clipboard': attrib.get('clipboard', '').strip().lower() == 'true',
            'pattern_input': attrib.get('pattern_input', ''),
            'pattern_output': attrib.get('pattern_output', ''),
        }

    def _encode(self) -> dict[str, str]:
        """Return the clipboard and patterns as attribute text."""
        return {
            'clipboard': str(self.clipboard).lower(),
            'pattern_input': self.pattern_input,
            'pattern_output': self.pattern_output,
        }

    @classmethod
    def _migrate(cls, element: Element, version: str) -> Self | None:
        """Convert a preset saved by v2, which used child elements.

        v2 wrote each preset as <preset><name>, <clipboard_contents>,
        <pattern_input> and <pattern_output> child elements, with empty
        text for an empty pattern. Its output tokens already used angle
        brackets, so the patterns are kept as they are.

        Args:
            element: The v2 preset element.
            version: The v2 version text, e.g. '2.1.2'.

        Returns:
            The converted preset.
        """
        return cls(
            name=element.findtext('name') or '',
            clipboard=element.findtext('clipboard_contents') == 'true',
            pattern_input=element.findtext('pattern_input') or '',
            pattern_output=element.findtext('pattern_output') or '',
        )
