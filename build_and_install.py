#!/usr/bin/env python3
"""Validate, package, and optionally deploy Solar Forge Theme for JetBrains IDEs.

Produces both a pure resource-only plugin JAR and a JetBrains Marketplace-compliant ZIP:
  dist/solar-forge-theme-<version>.zip
  └── solar-forge-theme/
      └── lib/
          └── solar-forge-theme-<version>.jar
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESOURCES_DIR = ROOT / "src" / "main" / "resources"
DIST_DIR = ROOT / "dist"
PLUGIN_SLUG = "solar-forge-theme"
PLUGIN_FOLDER_NAME = "Solar Forge Theme"

HOME = Path.home()
HEX_COLOR_RE = re.compile(r"^#(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
XML_HEX_RE = re.compile(r"^(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})?$")
SINCE_BUILD_RE = re.compile(r"^\d{3,}\.\d+$")


def _iter_theme_strings(node: object, prefix: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(node, dict):
        for k, v in node.items():
            found.extend(_iter_theme_strings(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(node, str):
        found.append((prefix, node))
    return found


def validate_resources() -> tuple[str, list[Path]]:
    required = [
        RESOURCES_DIR / "META-INF" / "plugin.xml",
        RESOURCES_DIR / "META-INF" / "pluginIcon.svg",
        RESOURCES_DIR / "META-INF" / "pluginIcon_dark.svg",
        RESOURCES_DIR / "META-INF" / "LICENSE",
        RESOURCES_DIR / "themes" / "solar_forge.theme.json",
        RESOURCES_DIR / "colors" / "solar_forge.xml",
    ]
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(f"Missing required plugin resource: {path}")

    plugin_xml = ET.parse(RESOURCES_DIR / "META-INF" / "plugin.xml").getroot()
    assert plugin_xml.tag == "idea-plugin", "plugin.xml root must be <idea-plugin>"
    plugin_id = (plugin_xml.findtext("id") or "").strip()
    plugin_name = (plugin_xml.findtext("name") or "").strip()
    version = (plugin_xml.findtext("version") or "").strip()
    assert plugin_id == "dev.ak.theme.solarforge", f"Unexpected plugin id: {plugin_id}"
    assert plugin_name == "Solar Forge Theme", f"Unexpected plugin name: {plugin_name}"
    assert len(plugin_name) <= 30, "JetBrains Marketplace limits plugin names to 30 characters"
    assert version, "plugin.xml must declare a non-empty <version>"

    vendor = plugin_xml.find("vendor")
    assert vendor is not None and (vendor.text or "").strip(), "plugin.xml must declare <vendor>"
    assert vendor.attrib.get("email"), "Marketplace requires vendor email attribute"
    assert vendor.attrib.get("url"), "Marketplace requires vendor url attribute"

    idea_ver = plugin_xml.find("idea-version")
    assert idea_ver is not None, "plugin.xml must declare <idea-version>"
    since_build = idea_ver.attrib.get("since-build", "")
    assert SINCE_BUILD_RE.match(since_build), f"Invalid multi-part since-build: {since_build!r}"

    theme_ep = plugin_xml.find(".//themeProvider")
    assert theme_ep is not None
    assert theme_ep.attrib.get("id") == "SOLAR_FORGE"
    assert theme_ep.attrib.get("path") == "/themes/solar_forge.theme.json"

    scheme_ep = plugin_xml.find(".//bundledColorScheme")
    assert scheme_ep is not None
    assert scheme_ep.attrib.get("id") == "Solar Forge"
    assert scheme_ep.attrib.get("path") == "/colors/solar_forge.xml"

    # Validate SVG icons (40x40 Marketplace requirement)
    for icon_name in ("pluginIcon.svg", "pluginIcon_dark.svg"):
        icon_xml = ET.parse(RESOURCES_DIR / "META-INF" / icon_name).getroot()
        assert icon_xml.attrib.get("width") == "40" and icon_xml.attrib.get("height") == "40", (
            f"{icon_name} must be 40x40"
        )

    # Validate theme JSON
    theme_data = json.loads(
        (RESOURCES_DIR / "themes" / "solar_forge.theme.json").read_text(encoding="utf-8")
    )
    assert theme_data["name"] == "Solar Forge Theme"
    assert theme_data["dark"] is True
    assert theme_data["parentTheme"] == "Islands Dark"
    assert theme_data["editorScheme"] == "Solar Forge"
    assert theme_data["ui"].get("Islands") == 1

    palette = theme_data.get("colors", {})
    for key, val in palette.items():
        assert isinstance(val, str) and HEX_COLOR_RE.match(val), f"Invalid palette color {key}={val!r}"
    for key, val in _iter_theme_strings(theme_data.get("ui", {})):
        if val.startswith("#"):
            assert HEX_COLOR_RE.match(val), f"Invalid UI hex color {key}={val!r}"
        elif val not in ("transparent",) and "," not in val:
            assert val in palette, f"Unresolved named color reference in UI: {key}={val!r}"

    # Validate color scheme XML
    scheme_xml = ET.parse(RESOURCES_DIR / "colors" / "solar_forge.xml").getroot()
    assert scheme_xml.tag == "scheme", "color scheme root must be <scheme>"
    assert scheme_xml.attrib.get("name") == "Solar Forge"
    assert scheme_xml.attrib.get("parent_scheme") == "Darcula"

    assert not scheme_xml.findall("font"), "Bundled color scheme must not hardcode <font>"
    assert not scheme_xml.findall("console-font"), "Bundled color scheme must not hardcode <console-font>"
    original_props = [
        p for p in scheme_xml.findall(".//metaInfo/property")
        if p.attrib.get("name") == "originalScheme"
    ]
    assert not original_props, "Bundled color scheme must not declare user-copy originalScheme"

    color_opts = scheme_xml.findall("./colors/option")
    color_counts = collections.Counter(o.attrib["name"] for o in color_opts)
    dups_c = {k: v for k, v in color_counts.items() if v > 1}
    assert not dups_c, f"Duplicate <colors> keys: {dups_c}"
    mt_keys = [k for k in color_counts if k.startswith("MT_")]
    assert not mt_keys, f"Residual Material Theme keys found: {mt_keys}"
    for o in color_opts:
        v = o.attrib.get("value", "")
        assert XML_HEX_RE.match(v), f"Invalid XML color {o.attrib['name']}={v!r}"

    attr_opts = scheme_xml.findall("./attributes/option")
    attr_counts = collections.Counter(o.attrib["name"] for o in attr_opts)
    dups_a = {k: v for k, v in attr_counts.items() if v > 1}
    assert not dups_a, f"Duplicate <attributes> keys: {dups_a}"
    for required_console in (
        "CONSOLE_NORMAL_OUTPUT",
        "CONSOLE_ERROR_OUTPUT",
        "CONSOLE_RED_OUTPUT",
        "CONSOLE_RED_BRIGHT_OUTPUT",
        "CONSOLE_GREEN_OUTPUT",
        "CONSOLE_GREEN_BRIGHT_OUTPUT",
        "CONSOLE_YELLOW_OUTPUT",
        "CONSOLE_YELLOW_BRIGHT_OUTPUT",
        "CONSOLE_BLUE_OUTPUT",
        "CONSOLE_BLUE_BRIGHT_OUTPUT",
        "CONSOLE_MAGENTA_OUTPUT",
        "CONSOLE_MAGENTA_BRIGHT_OUTPUT",
        "CONSOLE_CYAN_OUTPUT",
        "CONSOLE_CYAN_BRIGHT_OUTPUT",
        "CONSOLE_GRAY_OUTPUT",
        "CONSOLE_DARKGRAY_OUTPUT",
        "CONSOLE_WHITE_OUTPUT",
        "CONSOLE_BLACK_OUTPUT",
    ):
        assert required_console in attr_counts, f"Missing terminal ANSI key: {required_console}"

    resource_files = sorted(p for p in RESOURCES_DIR.rglob("*") if p.is_file())
    assert not any(p.suffix == ".class" for p in resource_files), "Pure resource theme must have zero .class files"
    return version, resource_files


def build_packages(version: str, resource_files: list[Path]) -> tuple[Path, Path]:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    jar_out = DIST_DIR / f"{PLUGIN_SLUG}-{version}.jar"
    zip_out = DIST_DIR / f"{PLUGIN_SLUG}-{version}.zip"

    # Deterministic ZIP timestamps for reproducible builds
    fixed_time = (2026, 11, 27, 0, 0, 0)

    with zipfile.ZipFile(jar_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for res in resource_files:
            arcname = res.relative_to(RESOURCES_DIR).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=fixed_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, res.read_bytes())

    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        jar_arcname = f"{PLUGIN_SLUG}/lib/{jar_out.name}"
        info = zipfile.ZipInfo(jar_arcname, date_time=fixed_time)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        zf.writestr(info, jar_out.read_bytes())

    return jar_out, zip_out


def discover_ide_plugin_dirs() -> list[Path]:
    targets: set[Path] = set()
    toolbox_apps = HOME / ".local" / "share" / "JetBrains" / "Toolbox" / "apps"
    if toolbox_apps.is_dir():
        for app_dir in sorted(toolbox_apps.iterdir()):
            prod_json = app_dir / "product-info.json"
            if not prod_json.is_file():
                continue
            try:
                data_dir = json.loads(prod_json.read_text(encoding="utf-8")).get("dataDirectoryName")
            except Exception:
                data_dir = None
            if not data_dir:
                continue
            base = (
                HOME / ".local" / "share" / "Google"
                if str(data_dir).startswith("AndroidStudio")
                else HOME / ".local" / "share" / "JetBrains"
            )
            targets.add(base / str(data_dir))

    for cfg_base, share_base in (
        (HOME / ".config" / "JetBrains", HOME / ".local" / "share" / "JetBrains"),
        (HOME / ".config" / "Google", HOME / ".local" / "share" / "Google"),
    ):
        if cfg_base.is_dir():
            for cfg_dir in sorted(cfg_base.iterdir()):
                if not cfg_dir.is_dir() or cfg_dir.name in ("headless", "Toolbox", "Toolbox-Dev"):
                    continue
                if "2026" in cfg_dir.name and (cfg_dir / "options").is_dir():
                    targets.add(share_base / cfg_dir.name)
        if share_base.is_dir():
            for ide_dir in sorted(share_base.iterdir()):
                if not ide_dir.is_dir() or ide_dir.name in ("Toolbox", "Toolbox-Dev"):
                    continue
                if (ide_dir / PLUGIN_FOLDER_NAME).is_dir() or "2026" in ide_dir.name:
                    targets.add(ide_dir)

    return sorted(targets)


def deploy(jar_out: Path, targets: list[Path]) -> None:
    for ide_dir in targets:
        lib_dir = ide_dir / PLUGIN_FOLDER_NAME / "lib"
        lib_dir.mkdir(parents=True, exist_ok=True)
        for old_jar in lib_dir.glob("*.jar"):
            if old_jar.name != jar_out.name:
                old_jar.unlink()
        shutil.copy2(jar_out, lib_dir / jar_out.name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate, package, and install Solar Forge Theme.")
    parser.add_argument("--build-only", action="store_true", help="Validate and build dist/ artifacts without deploying locally.")
    args = parser.parse_args()

    version, resource_files = validate_resources()
    jar_out, zip_out = build_packages(version, resource_files)
    print(f"Validated {len(resource_files)} resources for Solar Forge Theme v{version}")
    print(f"Built plugin JAR:       {jar_out} ({jar_out.stat().st_size} bytes)")
    print(f"Built Marketplace ZIP:  {zip_out} ({zip_out.stat().st_size} bytes)")

    if args.build_only:
        return

    targets = discover_ide_plugin_dirs()
    deploy(jar_out, targets)
    print(f"Deployed '{PLUGIN_FOLDER_NAME}' to {len(targets)} IDE directories:")
    for t in targets:
        print(f"  - {t / PLUGIN_FOLDER_NAME}")


if __name__ == "__main__":
    main()
