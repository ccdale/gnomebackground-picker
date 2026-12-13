import configparser
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango

from gnomebackground_picker.files import default_destination, pictures_in
from gnomebackground_picker.transfer import Result, Transfer

LOG = logging.getLogger(__name__)


class PickerWindow(Gtk.ApplicationWindow):
    def __init__(self, application: Gtk.Application):
        super().__init__(application=application, title="Background Picture Picker")
        self.set_default_size(900, 650)
        self.source = Path.home() / "Pictures"
        self.destination = Path.home() / "Pictures/gnomebackground"
        self.generation = 0
        self.executor = ThreadPoolExecutor(
            max_workers=4, thread_name_prefix="thumbnail"
        )
        self.busy = False
        self.transfer: Transfer | None = None
        self.chooser: Gtk.FileChooserNative | None = None
        self.connect("close-request", self._close)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        self.set_child(box)

        self.source_button = Gtk.Button(label="Choose source…")
        self.destination_button = Gtk.Button(label="Choose destination…")
        self.source_label = Gtk.Label(
            xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE
        )
        self.destination_label = Gtk.Label(
            xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE
        )
        for button, label in (
            (self.source_button, self.source_label),
            (self.destination_button, self.destination_label),
        ):
            row = Gtk.Box(spacing=8)
            row.append(button)
            row.append(label)
            box.append(row)
        self.source_button.connect("clicked", lambda _: self._choose_directory(True))
        self.destination_button.connect(
            "clicked", lambda _: self._choose_directory(False)
        )

        self.flow = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.MULTIPLE,
            activate_on_single_click=False,
            homogeneous=True,
            min_children_per_line=1,
            max_children_per_line=12,
            row_spacing=8,
            column_spacing=8,
        )
        self.flow.connect("selected-children-changed", lambda _: self._update_buttons())
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_child(self.flow)
        box.append(scroll)

        actions = Gtk.Box(spacing=8)
        self.select_all = Gtk.Button(label="Select all")
        self.select_all.connect("clicked", lambda _: self.flow.select_all())
        self.copy = Gtk.Button(label="Copy selected")
        self.copy.connect("clicked", lambda _: self._transfer(False))
        self.move = Gtk.Button(label="Move selected")
        self.move.connect("clicked", lambda _: self._transfer(True))
        actions.append(self.select_all)
        actions.append(self.copy)
        actions.append(self.move)
        box.append(actions)
        self.status = Gtk.Label(xalign=0, wrap=True)
        box.append(self.status)

        try:
            self.destination = default_destination(Path.home())
        except (OSError, ValueError, KeyError, configparser.Error) as error:
            self._message("Could not read the slideshow configuration", str(error))
        self._update_labels()
        self._load_source()

    def _update_labels(self) -> None:
        self.source_label.set_text(str(self.source))
        self.destination_label.set_text(str(self.destination))

    def _update_buttons(self) -> None:
        selected = bool(self.flow.get_selected_children())
        self.copy.set_sensitive(selected and not self.busy)
        self.move.set_sensitive(selected and not self.busy)
        self.select_all.set_sensitive(not self.busy)
        self.source_button.set_sensitive(not self.busy)
        self.destination_button.set_sensitive(not self.busy)
        self.flow.set_sensitive(not self.busy)

    def _message(self, title: str, detail: str) -> None:
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.CLOSE,
            text=title,
            secondary_text=detail,
        )
        dialog.connect("response", lambda widget, _: widget.destroy())
        dialog.present()

    def _choose_directory(self, source: bool) -> None:
        title = "Choose source directory" if source else "Choose background directory"
        chooser = Gtk.FileChooserNative.new(
            title, self, Gtk.FileChooserAction.SELECT_FOLDER, "Choose", "Cancel"
        )
        current = self.source if source else self.destination
        if current.is_dir():
            chooser.set_current_folder(Gio.File.new_for_path(str(current)))
        self.chooser = chooser

        def selected(dialog: Gtk.FileChooserNative, response: int) -> None:
            if response == Gtk.ResponseType.ACCEPT:
                file = dialog.get_file()
                path = file.get_path() if file else None
                if path is None:
                    self._message("Cannot use directory", "Choose a local directory.")
                elif source:
                    self.source = Path(path)
                    self._update_labels()
                    self._load_source()
                else:
                    self.destination = Path(path)
                    self._update_labels()
            dialog.destroy()
            self.chooser = None

        chooser.connect("response", selected)
        chooser.show()

    def _load_source(self) -> None:
        self.generation += 1
        generation = self.generation
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.executor = ThreadPoolExecutor(
            max_workers=4, thread_name_prefix="thumbnail"
        )
        while child := self.flow.get_first_child():
            self.flow.remove(child)
        try:
            paths = pictures_in(self.source)
        except OSError as error:
            self.status.set_text("Could not read the source directory.")
            self._message("Could not read the source directory", str(error))
            self._update_buttons()
            return

        for path in paths:
            image = Gtk.Image.new_from_icon_name("image-x-generic-symbolic")
            image.set_pixel_size(128)
            label = Gtk.Label(label=path.name, ellipsize=Pango.EllipsizeMode.MIDDLE)
            label.set_max_width_chars(20)
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            content.set_size_request(160, 155)
            content.append(image)
            content.append(label)
            child = Gtk.FlowBoxChild()
            child.set_child(content)
            child.picture_path = path
            child.set_tooltip_text(str(path))
            self.flow.append(child)
            future = self.executor.submit(self._thumbnail, path)
            future.add_done_callback(
                lambda result, widget=image, name=path, version=generation: (
                    GLib.idle_add(self._thumbnail_ready, result, widget, name, version)
                )
            )
        self.status.set_text(
            f"{len(paths)} image(s). Use Ctrl or Shift to select multiple pictures."
        )
        self._update_buttons()

    @staticmethod
    def _thumbnail(path: Path) -> GdkPixbuf.Pixbuf:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 144, 120, True)

    def _thumbnail_ready(
        self, future, image: Gtk.Image, path: Path, generation: int
    ) -> None:
        if generation != self.generation or future.cancelled():
            return
        try:
            pixbuf = future.result()
        except (GLib.Error, OSError) as error:
            LOG.warning("Could not load thumbnail for %s: %s", path, error)
            image.set_tooltip_text(f"Could not load thumbnail: {error}")
            return
        image.set_from_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))

    def _transfer(self, move: bool) -> None:
        sources = [child.picture_path for child in self.flow.get_selected_children()]
        if not sources:
            return
        if not self.destination.is_dir():
            self._message(
                "Destination unavailable",
                f"Choose an existing directory: {self.destination}",
            )
            return
        self.busy = True
        self._update_buttons()
        self.status.set_text(
            f"{'Moving' if move else 'Copying'} {len(sources)} image(s)…"
        )
        self.transfer = Transfer(
            sources, self.destination, move, self._conflict, self._finished
        )
        self.transfer.start()

    def _conflict(self, source: Path, target: Path, decide) -> None:
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            text="A picture with this name already exists",
            secondary_text=f"{target}\n\nReplace it with {source.name}?",
        )
        dialog.add_button("Cancel remaining", Gtk.ResponseType.CANCEL)
        dialog.add_button("Skip", Gtk.ResponseType.NO)
        dialog.add_button("Replace", Gtk.ResponseType.YES)
        dialog.set_default_response(Gtk.ResponseType.NO)

        def response(widget: Gtk.MessageDialog, answer: int) -> None:
            widget.destroy()
            decide(
                {Gtk.ResponseType.YES: "replace", Gtk.ResponseType.NO: "skip"}.get(
                    answer, "cancel"
                )
            )

        dialog.connect("response", response)
        dialog.present()

    def _finished(self, result: Result) -> None:
        self.busy = False
        self.transfer = None
        self._load_source()
        cancelled = " Cancelled remaining items." if result.cancelled else ""
        self.status.set_text(
            f"Completed: {result.completed}; skipped: {result.skipped}; "
            f"failed: {len(result.errors)}.{cancelled}"
        )
        if result.errors:
            self._message(
                "Some pictures could not be transferred", "\n".join(result.errors)
            )

    def _close(self, _window: Gtk.Window) -> bool:
        if self.busy:
            self._message(
                "Transfer in progress",
                "Wait for the transfer to finish before closing.",
            )
            return True
        self.generation += 1
        self.executor.shutdown(wait=False, cancel_futures=True)
        return False


class PickerApplication(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id="io.github.ccdale.GnomebackgroundPicker")

    def do_activate(self) -> None:
        window = self.props.active_window or PickerWindow(self)
        window.present()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    PickerApplication().run(sys.argv)
