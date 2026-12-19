# window.py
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

from pathlib import Path
from typing import Any

from gi.repository import Adw, Gio, Gtk

from .config import PROFILE, RESOURCE_PATH
from .file_row import FileRow
from .wallpaper import (
    AlreadyExistsError,
    InstallError,
    NameProblem,
    WallpaperPair,
    host_data_dir,
    install_pair,
    pair_exists,
    validate_name,
)


def _name_problem_message(problem: NameProblem) -> str:
    match problem:
        case NameProblem.EMPTY:
            return _("Wallpaper name not set")
        case NameProblem.SLASH_OR_NUL:
            return _("Wallpaper name cannot contain null or /")
        case NameProblem.CONTROL_CHARACTER:
            return _("Wallpaper name cannot contain control characters")
        case NameProblem.DOT_NAME:
            return _("Wallpaper name cannot be . or ..")
        case NameProblem.LEADING_DOT:
            return _("Wallpaper name cannot start with a dot")
        case NameProblem.TOO_LONG:
            return _("Wallpaper name is too long")


@Gtk.Template(resource_path=f"{RESOURCE_PATH}/window.ui")
class DynamicWallpaperWindow(Adw.ApplicationWindow):
    __gtype_name__ = "DynamicWallpaperWindow"

    # Template children are set by GTK at runtime, so type checkers see Unknown.
    toast_overlay = Gtk.Template.Child()
    input_rows = Gtk.Template.Child()
    entry_name = Gtk.Template.Child()

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)

        if PROFILE == "development":
            self.add_css_class("devel")

        create_action = Gio.SimpleAction.new("create", None)
        create_action.connect("activate", self._on_create_action)
        self.add_action(create_action)

        self.file_light = FileRow(_("_Light wallpaper"))
        self.file_light.set_use_underline(True)
        self.file_dark = FileRow(_("_Dark wallpaper"))
        self.file_dark.set_use_underline(True)
        for row in (self.file_light, self.file_dark):
            row.connect("error", self._on_file_row_error)
            self.input_rows.add(row)

        self.entry_name.grab_focus()

    def _toast(self, message: str) -> None:
        self.toast_overlay.add_toast(Adw.Toast.new(message))

    def _on_file_row_error(self, _row: FileRow, message: str) -> None:
        self._toast(_("Could not open the file: {reason}").format(reason=message))

    def _selected_path(self, row: FileRow, missing: str) -> Path | None:
        """Return the local path of the file in the row, or toast why not."""
        file: Gio.File | None = row.file
        if file is None:
            self._toast(missing)
            return None
        path = file.get_path()
        if path is None:
            self._toast(_("Only files on this computer can be used"))
            return None
        return Path(path)

    def _on_create_action(self, _action: Gio.SimpleAction, _param: None) -> None:
        name = self.entry_name.get_text().strip()

        problem = validate_name(name)
        if problem is not None:
            self._toast(_name_problem_message(problem))
            return

        data_dir = host_data_dir()
        if pair_exists(name, data_dir):
            self._toast(_("Wallpaper with the same name already exists"))
            return

        light = self._selected_path(
            self.file_light, _("Light mode wallpaper not selected")
        )
        dark = self._selected_path(
            self.file_dark, _("Dark mode wallpaper not selected")
        )
        if light is None or dark is None:
            return

        try:
            install_pair(WallpaperPair(name, light, dark), data_dir)
        except AlreadyExistsError:
            self._toast(_("Wallpaper with the same name already exists"))
            return
        except InstallError as error:
            self._toast(
                _("Could not create the wallpaper: {reason}").format(
                    reason=error.reason
                )
            )
            return

        self._toast(_("New dynamic wallpaper created"))
        self.entry_name.set_text("")
        self.file_light.file = None
        self.file_dark.file = None
