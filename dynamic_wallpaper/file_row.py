# file_row.py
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

from gi.repository import Adw, Gio, GLib, GObject, Gtk

from .config import RESOURCE_PATH


@Gtk.Template(resource_path=f"{RESOURCE_PATH}/file-row.ui")
class FileRow(Adw.ActionRow):
    """A row with a button that opens a dialog to pick an image file."""

    __gtype_name__ = "GdwFileRow"

    # Template children are set by GTK at runtime, so type checkers see Unknown.
    button_location_content = Gtk.Template.Child()

    # Backing field of the "file" GObject property.
    _file: Gio.File | None = None

    @GObject.Signal(arg_types=(str,))  # ty: ignore[no-matching-overload]  # stub types arg_types wrongly
    def error(self, message: str) -> None:
        """Emitted when the file dialog fails. Not emitted when dismissed."""

    def __init__(self, title: str) -> None:
        super().__init__(title=title)

    @GObject.Property(type=Gio.File)
    def file(self) -> Gio.File | None:
        """The selected file or None."""
        return self._file

    @file.setter
    def file(self, value: Gio.File | None) -> None:
        self._file = value
        name = value.get_basename() if value is not None else None
        label = name or _("(None)")
        self.button_location_content.set_label(label)

    @Gtk.Template.Callback()
    def on_button_clicked(self, _button: Gtk.Button) -> None:
        images = Gtk.FileFilter()
        images.set_name(_("PNG & JPEG"))
        images.add_mime_type("image/png")
        images.add_mime_type("image/jpeg")

        filters = Gio.ListStore(item_type=Gtk.FileFilter)
        filters.append(images)

        dialog = Gtk.FileDialog(
            title=_("Select wallpaper"),
            filters=filters,
            default_filter=images,
        )
        root = self.get_root()
        parent = root if isinstance(root, Gtk.Window) else None
        dialog.open(parent, None, self._on_dialog_finished)

    def _on_dialog_finished(
        self, dialog: Gtk.FileDialog, result: Gio.AsyncResult
    ) -> None:
        try:
            self.file = dialog.open_finish(result)
        except GLib.Error as error:
            if error.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                return
            self.emit("error", error.message)
