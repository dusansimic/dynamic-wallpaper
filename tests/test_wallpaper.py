# test_wallpaper.py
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

import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from dynamic_wallpaper import wallpaper
from dynamic_wallpaper.wallpaper import (
    AlreadyExistsError,
    InstallError,
    NameProblem,
    WallpaperPair,
    build_xml,
    host_data_dir,
    install_pair,
    pair_exists,
    target_paths,
    validate_name,
)


@pytest.fixture
def sources(tmp_path: Path) -> tuple[Path, Path]:
    light = tmp_path / "src" / "light.png"
    dark = tmp_path / "src" / "dark.jpg"
    light.parent.mkdir()
    light.write_bytes(b"light-bytes")
    dark.write_bytes(b"dark-bytes")
    return light, dark


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Mountains", None),
        ("Ноћ", None),
        ("with space", None),
        ("a.b", None),
        ("a" * 200, None),
        ("", NameProblem.EMPTY),
        ("   ", NameProblem.EMPTY),
        ("a/b", NameProblem.SLASH_OR_NUL),
        ("/", NameProblem.SLASH_OR_NUL),
        ("a\0b", NameProblem.SLASH_OR_NUL),
        ("a\nb", NameProblem.CONTROL_CHARACTER),
        ("a\x01b", NameProblem.CONTROL_CHARACTER),
        (".", NameProblem.DOT_NAME),
        ("..", NameProblem.DOT_NAME),
        (".hidden", NameProblem.LEADING_DOT),
        ("...", NameProblem.LEADING_DOT),
        ("a" * 201, NameProblem.TOO_LONG),
        ("Ш" * 101, NameProblem.TOO_LONG),
    ],
)
def test_validate_name(name: str, expected: NameProblem | None) -> None:
    assert validate_name(name) is expected


@pytest.mark.parametrize(
    "name",
    ["Plain", "A & B", "<tag>", 'say "hi"', "it's", "Ноћ", "emoji 🌙", "a]]>b"],
)
def test_build_xml_round_trip(name: str) -> None:
    light = Path("/data/backgrounds") / name / f"{name}-l.png"
    dark = Path("/data/backgrounds") / name / f"{name}-d.jpg"
    data = build_xml(name, light, dark)

    assert data.startswith(b'<?xml version="1.0" encoding="UTF-8"?>')
    assert b'<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">' in data

    root = ET.fromstring(data)
    assert root.tag == "wallpapers"
    entry = root.find("wallpaper")
    assert entry is not None
    assert entry.get("deleted") == "false"
    assert entry.findtext("name") == name
    assert entry.findtext("filename") == str(light)
    assert entry.findtext("filename-dark") == str(dark)
    assert entry.findtext("options") == "zoom"
    assert entry.findtext("shade_type") == "solid"
    assert entry.findtext("pcolor") == "#3465a4"
    assert entry.findtext("scolor") == "#000000"


def test_install_creates_expected_tree(
    sources: tuple[Path, Path], data_dir: Path
) -> None:
    pair = WallpaperPair("Hills", *sources)
    installed = install_pair(pair, data_dir)

    assert installed.light == data_dir / "backgrounds/Hills/Hills-l.png"
    assert installed.dark == data_dir / "backgrounds/Hills/Hills-d.jpg"
    assert installed.xml == data_dir / "gnome-background-properties/Hills.xml"
    assert installed.light.read_bytes() == b"light-bytes"
    assert installed.dark.read_bytes() == b"dark-bytes"

    root = ET.parse(installed.xml).getroot()
    assert root.findtext("wallpaper/filename") == str(installed.light)
    assert root.findtext("wallpaper/filename-dark") == str(installed.dark)

    # Nothing else: no images directly in backgrounds/, no temporary files.
    assert [p.name for p in (data_dir / "backgrounds").iterdir()] == ["Hills"]
    assert {p.name for p in (data_dir / "backgrounds/Hills").iterdir()} == {
        "Hills-d.jpg",
        "Hills-l.png",
    }
    assert [p.name for p in (data_dir / "gnome-background-properties").iterdir()] == [
        "Hills.xml"
    ]


def test_target_paths(sources: tuple[Path, Path], data_dir: Path) -> None:
    target = target_paths(WallpaperPair("X", *sources), data_dir)
    assert target.directory == data_dir / "backgrounds/X"
    assert target.light.name == "X-l.png"
    assert target.dark.name == "X-d.jpg"
    assert target.xml == data_dir / "gnome-background-properties/X.xml"


def test_duplicate_detection(sources: tuple[Path, Path], data_dir: Path) -> None:
    pair = WallpaperPair("Dup", *sources)
    assert not pair_exists("Dup", data_dir)
    install_pair(pair, data_dir)
    assert pair_exists("Dup", data_dir)
    with pytest.raises(AlreadyExistsError):
        install_pair(pair, data_dir)


def test_duplicate_detection_xml_only(data_dir: Path) -> None:
    props = data_dir / "gnome-background-properties"
    props.mkdir(parents=True)
    (props / "Only.xml").write_text("<wallpapers/>")
    assert pair_exists("Only", data_dir)


def test_rollback_on_copy_failure(
    sources: tuple[Path, Path], data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_copy = shutil.copyfile
    calls = 0

    def failing_copy(src: Path, dst: Path) -> Path:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError(28, "No space left on device")
        return Path(real_copy(src, dst))

    monkeypatch.setattr(shutil, "copyfile", failing_copy)
    with pytest.raises(InstallError) as info:
        install_pair(WallpaperPair("Fail", *sources), data_dir)

    assert info.value.reason == "No space left on device"
    assert list((data_dir / "backgrounds").iterdir()) == []
    assert list((data_dir / "gnome-background-properties").iterdir()) == []


def test_rollback_on_final_replace_failure(
    sources: tuple[Path, Path], data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing_replace(src: Path, dst: Path) -> None:
        raise OSError(13, "Permission denied")

    monkeypatch.setattr(wallpaper.os, "replace", failing_replace)
    with pytest.raises(InstallError):
        install_pair(WallpaperPair("Fail", *sources), data_dir)

    assert list((data_dir / "backgrounds").iterdir()) == []
    assert list((data_dir / "gnome-background-properties").iterdir()) == []


def test_missing_source_is_install_error(data_dir: Path, tmp_path: Path) -> None:
    pair = WallpaperPair("Gone", tmp_path / "no.png", tmp_path / "no2.png")
    with pytest.raises(InstallError):
        install_pair(pair, data_dir)
    assert not pair_exists("Gone", data_dir)
    assert list((data_dir / "backgrounds").iterdir()) == []


def test_source_through_symlinked_directory(
    sources: tuple[Path, Path], data_dir: Path, tmp_path: Path
) -> None:
    # Issue #54: sources reached through a symlinked directory.
    link = tmp_path / "link"
    link.symlink_to(sources[0].parent, target_is_directory=True)
    pair = WallpaperPair("Linked", link / "light.png", link / "dark.jpg")
    installed = install_pair(pair, data_dir)
    assert installed.light.read_bytes() == b"light-bytes"
    assert installed.dark.read_bytes() == b"dark-bytes"


@pytest.fixture
def no_flatpak(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(wallpaper, "FLATPAK_INFO", tmp_path / "missing-flatpak-info")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    for key in ("FLATPAK_ID", "XDG_DATA_HOME", "HOST_XDG_DATA_HOME"):
        monkeypatch.delenv(key, raising=False)


@pytest.mark.usefixtures("no_flatpak")
class TestHostDataDir:
    def test_default(self, tmp_path: Path) -> None:
        assert host_data_dir() == tmp_path / "home/.local/share"

    def test_xdg_data_home(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("XDG_DATA_HOME", "/custom/data")
        assert host_data_dir() == Path("/custom/data")

    def test_relative_xdg_data_home_is_ignored(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("XDG_DATA_HOME", "relative/data")
        assert host_data_dir() == tmp_path / "home/.local/share"

    def test_outside_flatpak_ignores_host_variable(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("HOST_XDG_DATA_HOME", "/host/data")
        assert host_data_dir() == tmp_path / "home/.local/share"

    def test_flatpak_uses_host_variable(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("FLATPAK_ID", "me.dusansimic.DynamicWallpaper")
        monkeypatch.setenv("XDG_DATA_HOME", "/home/u/.var/app/x/data")
        monkeypatch.setenv("HOST_XDG_DATA_HOME", "/host/data")
        assert host_data_dir() == Path("/host/data")

    def test_flatpak_without_host_variable(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("FLATPAK_ID", "me.dusansimic.DynamicWallpaper")
        # The sandbox XDG_DATA_HOME must never be used.
        monkeypatch.setenv("XDG_DATA_HOME", "/home/u/.var/app/x/data")
        assert host_data_dir() == tmp_path / "home/.local/share"

    def test_flatpak_relative_host_variable_is_ignored(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("FLATPAK_ID", "me.dusansimic.DynamicWallpaper")
        monkeypatch.setenv("HOST_XDG_DATA_HOME", "relative")
        assert host_data_dir() == tmp_path / "home/.local/share"

    def test_flatpak_detected_by_info_file(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        info = tmp_path / "flatpak-info"
        info.write_text("[Application]\n")
        monkeypatch.setattr(wallpaper, "FLATPAK_INFO", info)
        monkeypatch.setenv("HOST_XDG_DATA_HOME", "/host/data")
        assert host_data_dir() == Path("/host/data")

    def test_explicit_environ(self) -> None:
        assert host_data_dir({"XDG_DATA_HOME": "/e/data"}) == Path("/e/data")
