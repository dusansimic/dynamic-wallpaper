# main.py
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

import sys
from collections.abc import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk  # noqa: E402

from .config import APP_ID, RESOURCE_PATH, VERSION  # noqa: E402
from .window import DynamicWallpaperWindow  # noqa: E402


class DynamicWallpaperApplication(Adw.Application):
    """The main application singleton class."""

    def __init__(self, app_id: str = APP_ID, version: str = VERSION) -> None:
        super().__init__(
            application_id=app_id,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
            resource_base_path=RESOURCE_PATH,
        )
        self._app_id = app_id
        self._version = version
        self.create_action("quit", self.on_quit_action, ["<primary>q"])
        self.create_action("about", self.on_about_action)
        self.set_accels_for_action("win.create", ["<primary>Return"])
        # app.shortcuts is added by Adw.Application from shortcuts-dialog.ui.
        self.set_accels_for_action("app.shortcuts", ["<primary>question"])

    def do_activate(self) -> None:
        """Raise the main window, create it if needed."""
        win = self.props.active_window
        if not win:
            win = DynamicWallpaperWindow(application=self)
        win.present()

    def on_quit_action(self, _action: Gio.SimpleAction, _param: None) -> None:
        """Callback for the app.quit action."""
        self.quit()

    def on_about_action(self, _action: Gio.SimpleAction, _param: None) -> None:
        """Callback for the app.about action."""
        about = Adw.AboutDialog(
            application_name=_("Dynamic Wallpaper"),
            application_icon=self._app_id,
            version=self._version,
            copyright="© 2022–2026 Dušan Simić",  # noqa: RUF001 (en dash is intended)
            website="https://github.com/dusansimic/dynamic-wallpaper",
            license_type=Gtk.License.GPL_2_0,
            issue_url="https://github.com/dusansimic/dynamic-wallpaper/issues/new/choose",
            developer_name="Dušan Simić",
            developers=[
                "Dušan Simić <dusan.simic1810@gmail.com>",
                "Mattia B",
                "0xMRTT https://github.com/0xMRTT",
            ],
            artists=[
                "Rokwallaby",
                "David Lapshin <ddaudix@gmail.com>",
            ],
            translator_credits=_("translator-credits"),
        )
        about.present(self.props.active_window)

    def create_action(
        self,
        name: str,
        callback: Callable[[Gio.SimpleAction, None], None],
        shortcuts: list[str] | None = None,
    ) -> None:
        """Add an application action with optional accelerators."""
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        if shortcuts:
            self.set_accels_for_action(f"app.{name}", shortcuts)


def main(app_id: str, version: str) -> int:
    """The application's entry point."""
    app = DynamicWallpaperApplication(app_id, version)
    return app.run(sys.argv)
