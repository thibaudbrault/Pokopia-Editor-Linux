`PokopiaIcons.ttf` is the icon font used where *Segoe Fluent Icons* is not installed (Linux, macOS).

It is a subset of Google's [Material Symbols Rounded](https://github.com/google/material-design-icons)
(Apache License 2.0, see `LICENSE-PokopiaIcons.txt`), with each glyph placed on the Segoe Fluent Icons
code point the app uses, so `gui/theme.py` can draw the same `G[...]` characters with either font.
