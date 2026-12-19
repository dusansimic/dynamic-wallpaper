# wallpaper.py
#
# Copyright 2022-2026 Dušan Simić
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.

"""Pure logic to install a light/dark wallpaper pair for GNOME.

This module does not import ``gi``, so tests can run without GTK.
"""

import os
import shutil
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path

FLATPAK_INFO = Path("/.flatpak-info")
MAX_NAME_BYTES = 200

BACKGROUNDS_DIR = "backgrounds"
PROPERTIES_DIR = "gnome-background-properties"


class NameProblem(Enum):
    """Reasons why a wallpaper name is not valid."""

    EMPTY = auto()
    SLASH_OR_NUL = auto()
    CONTROL_CHARACTER = auto()
    DOT_NAME = auto()
    LEADING_DOT = auto()
    TOO_LONG = auto()


class InstallError(Exception):
    """The wallpaper pair could not be installed. No partial output is left."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class AlreadyExistsError(InstallError):
    """A wallpaper with the same name is already installed."""


@dataclass(frozen=True)
class WallpaperPair:
    name: str
    light: Path
    dark: Path


@dataclass(frozen=True)
class TargetPaths:
    """Final locations of all files of one installed pair."""

    directory: Path
    light: Path
    dark: Path
    xml: Path


@dataclass(frozen=True)
class InstalledPair:
    name: str
    light: Path
    dark: Path
    xml: Path


def validate_name(name: str) -> NameProblem | None:
    """Return the reason the name is invalid, or None if it is valid."""
    checks = (
        (not name.strip(), NameProblem.EMPTY),
        ("/" in name or "\0" in name, NameProblem.SLASH_OR_NUL),
        (
            any(unicodedata.category(c) == "Cc" for c in name),
            NameProblem.CONTROL_CHARACTER,
        ),
        (name in {".", ".."}, NameProblem.DOT_NAME),
        (name.startswith("."), NameProblem.LEADING_DOT),
        # File names are limited in bytes, not in characters.
        (len(name.encode("utf-8")) > MAX_NAME_BYTES, NameProblem.TOO_LONG),
    )
    return next((problem for failed, problem in checks if failed), None)


def _in_flatpak(environ: Mapping[str, str]) -> bool:
    return "FLATPAK_ID" in environ or FLATPAK_INFO.exists()


def _absolute_dir(value: str | None) -> Path | None:
    # The XDG specification says to ignore relative paths.
    if value and os.path.isabs(value):
        return Path(value)
    return None


def host_data_dir(environ: Mapping[str, str] | None = None) -> Path:
    """Return the data directory of the host (``$XDG_DATA_HOME``).

    GNOME Settings reads wallpapers from the host data directory, not from the
    private one of the sandbox.

    Verified with the Flatpak 1.18.1 source (common/flatpak-context.c):
    - ``flatpak_context_apply_env_appid`` sets ``XDG_DATA_HOME`` to
      ``~/.var/app/<id>/data`` and, only if the host has ``XDG_DATA_HOME`` set,
      exports its value as ``HOST_XDG_DATA_HOME``.
    - ``--filesystem=xdg-data/...`` resolves with ``g_get_user_data_dir()`` on
      the host, so it is the host ``$XDG_DATA_HOME`` or ``~/.local/share``.
    - ``$HOME`` is the real home directory in the sandbox, so
      ``~/.local/share`` is the correct fallback.
    """
    env = os.environ if environ is None else environ
    if _in_flatpak(env):
        found = _absolute_dir(env.get("HOST_XDG_DATA_HOME"))
    else:
        found = _absolute_dir(env.get("XDG_DATA_HOME"))
    return found or Path.home() / ".local" / "share"


def target_paths(pair: WallpaperPair, data_dir: Path) -> TargetPaths:
    directory = data_dir / BACKGROUNDS_DIR / pair.name
    return TargetPaths(
        directory=directory,
        light=directory / f"{pair.name}-l{pair.light.suffix}",
        dark=directory / f"{pair.name}-d{pair.dark.suffix}",
        xml=data_dir / PROPERTIES_DIR / f"{pair.name}.xml",
    )


def pair_exists(name: str, data_dir: Path) -> bool:
    """Check if a pair with this name is installed (dangling links count)."""
    return os.path.lexists(data_dir / BACKGROUNDS_DIR / name) or os.path.lexists(
        data_dir / PROPERTIES_DIR / f"{name}.xml"
    )


def build_xml(name: str, light: Path, dark: Path) -> bytes:
    """Build the GNOME wallpaper list XML for one pair."""
    root = ET.Element("wallpapers")
    wallpaper = ET.SubElement(root, "wallpaper", {"deleted": "false"})
    ET.SubElement(wallpaper, "name").text = name
    ET.SubElement(wallpaper, "filename").text = str(light)
    ET.SubElement(wallpaper, "filename-dark").text = str(dark)
    ET.SubElement(wallpaper, "options").text = "zoom"
    ET.SubElement(wallpaper, "shade_type").text = "solid"
    ET.SubElement(wallpaper, "pcolor").text = "#3465a4"
    ET.SubElement(wallpaper, "scolor").text = "#000000"
    ET.indent(root)
    header = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">\n'
    )
    body = ET.tostring(root, encoding="unicode")
    return (header + body + "\n").encode("utf-8")


def install_pair(pair: WallpaperPair, data_dir: Path) -> InstalledPair:
    """Copy the images and write the XML.

    Images go to a temporary directory inside ``backgrounds/`` first and are
    then renamed to ``backgrounds/<name>/``. The XML is written to a temporary
    file and moved in place with ``os.replace``. On any error the partial
    output is removed and InstallError is raised.
    """
    if pair_exists(pair.name, data_dir):
        raise AlreadyExistsError(pair.name)

    target = target_paths(pair, data_dir)
    backgrounds = data_dir / BACKGROUNDS_DIR
    properties = data_dir / PROPERTIES_DIR
    tmp_dir: Path | None = None
    tmp_xml: Path | None = None
    renamed = False
    try:
        backgrounds.mkdir(parents=True, exist_ok=True)
        properties.mkdir(parents=True, exist_ok=True)

        tmp_dir = Path(tempfile.mkdtemp(prefix=".tmp-", dir=backgrounds))
        tmp_dir.chmod(0o755)
        shutil.copyfile(pair.light, tmp_dir / target.light.name)
        shutil.copyfile(pair.dark, tmp_dir / target.dark.name)

        fd, tmp_xml_name = tempfile.mkstemp(
            prefix=".tmp-", suffix=".part", dir=properties
        )
        tmp_xml = Path(tmp_xml_name)
        with os.fdopen(fd, "wb") as file:
            file.write(build_xml(pair.name, target.light, target.dark))
        tmp_xml.chmod(0o644)

        tmp_dir.rename(target.directory)
        renamed = True
        tmp_dir = None
        os.replace(tmp_xml, target.xml)
        tmp_xml = None
    except OSError as error:
        reason = error.strerror or str(error)
        raise InstallError(reason) from error
    finally:
        # Only runs real cleanup when something failed.
        if tmp_dir is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        if tmp_xml is not None:
            tmp_xml.unlink(missing_ok=True)
            if renamed:
                shutil.rmtree(target.directory, ignore_errors=True)

    return InstalledPair(pair.name, target.light, target.dark, target.xml)
