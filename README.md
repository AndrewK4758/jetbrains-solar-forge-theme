# Solar Forge Theme for JetBrains IDEs

[![JetBrains Marketplace](https://img.shields.io/jetbrains/plugin/v/36539-solar-forge-theme?label=JetBrains%20Marketplace&color=FFD300)](https://plugins.jetbrains.com/plugin/36539-solar-forge-theme)
[![Downloads](https://img.shields.io/jetbrains/plugin/d/36539-solar-forge-theme?color=FF3D00)](https://plugins.jetbrains.com/plugin/36539-solar-forge-theme)
[![License: MIT](https://img.shields.io/badge/License-MIT-98C379.svg)](LICENSE)

Native JetBrains Islands Dark UI theme and matching editor and terminal color scheme. Built as a pure resource-only plugin with zero Java classes and no dependency on Material Theme UI.

## Palette

| Role | Hex | Notes |
| --- | --- | --- |
| Outer Shell / Window Chrome | `#24221F` | Elevated Warm Tungsten Ash frame |
| Floating Islands / Editor / Terminal | `#181716` | Deep matte island background |
| Contrast Surface | `#121110` | Recessed strips, text over gold accents |
| Popups / Menus / Tooltips | `#21201E` | Elevated warm surface |
| Active Tabs / Controls | `#282623` | Raised button and selected tab fill |
| Warm Borders / Dividers | `#383530` | Subtle structural contrast |
| Primary Text | `#E8E2D5` | Warm Bone foreground |
| Tree & Icon Stroke | `#CFC6B8` | Crisp sidebar icons and file tree text |
| Secondary / Muted Text | `#9E9689` | Info text and inactive labels |
| Primary Accent (Cyber Gold) | `#FFD300` | Focus rings, active tab underlines, primary buttons |
| Secondary Accent (Vermilion Blaze) | `#FF3D00` | Inactive tab accents, badges, errors |
| Success / Added | `#98C379` | VCS additions and passing states |

## Features

- **Native Islands Dark UI:** True Islands polarity (`#24221F` outer shell framing `#181716` rounded islands with transparent chrome dividers) designed for JetBrains 2025.3+ and 2026.x IDEs.
- **Complete Editor & Terminal Scheme:** Paired `Solar Forge` color scheme covering syntax highlighting across JetBrains IDEs, VCS gutter markers, diffs, sticky lines, inlay hints, block terminal, and all 16 ANSI console colors.
- **No Forced Fonts:** Does not embed `<font>` or `<console-font>` overrides in the color scheme XML, so your IDE UI, editor, and terminal font choices remain untouched.
- **Compatible With Stock & Atom Material Icons:** Leaves icon palette tinting clean (`#CED0D6` mapped to `#CFC6B8`) and configures 20px main toolbar and tool-window stripe icon sizing.

## Installation

### From JetBrains Marketplace

1. Visit the [Solar Forge Theme Marketplace page](https://plugins.jetbrains.com/plugin/36539-solar-forge-theme) or open **Settings -> Plugins -> Marketplace**.
2. Search for **Solar Forge Theme** and click **Install**.
3. Open **Settings -> Appearance & Behavior -> Appearance** and select **Solar Forge Theme**.

### From GitHub Releases (Install from Disk)

1. Download `solar-forge-theme-<version>.zip` from the [Releases](https://github.com/AndrewK4758/jetbrains-solar-forge-theme/releases) page.
2. Open **Settings -> Plugins**, click the gear icon, and choose **Install Plugin from Disk...**.
3. Select the downloaded `.zip` archive and restart the IDE if prompted.

### Build From Source

Requires Python 3.10+.

```bash
# Build validated Marketplace ZIP and JAR into dist/
python3 build_and_install.py --build-only

# Build and install locally into all detected JetBrains and Android Studio plugin directories
python3 build_and_install.py
```

## Recommended Optional Companion Setup

The theme works out of the box with default IDE settings. For a matching high-contrast setup:

- **Icons:** [Atom Material Icons](https://plugins.jetbrains.com/plugin/10044-atom-material-icons) with Saturated Icons enabled and Material tree arrows.
- **Editor Font:** JetBrains Mono (14 pt, 1.4 line height, ligatures enabled).
- **Terminal Font:** Fira Code Retina or FiraCode Nerd Font Retina (14 pt, ligatures enabled).

## Compatibility

Supports IntelliJ Platform builds `253.0` and newer across IntelliJ IDEA, WebStorm, GoLand, Rider, PyCharm, CLion, RustRover, PhpStorm, RubyMine, DataGrip, DataSpell, MPS, JetBrains Gateway, and Android Studio.

## License & Credits

Released under the [MIT License](LICENSE).

The base XML attribute structure in `src/main/resources/colors/solar_forge.xml` is derived from Material Darker (MIT License, Copyright (c) 2015-2023 Elior "Mallowigi" Boukhobza).
