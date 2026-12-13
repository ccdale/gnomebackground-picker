import os
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    not (os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")),
    reason="GTK integration test requires a graphical display",
)


def test_window_loads_thumbnail_and_copies_selection(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    from gi.repository import Gio, GLib
    from gnomebackground_picker.app import GdkPixbuf, PickerApplication, PickerWindow

    pictures = tmp_path / "Pictures"
    destination = pictures / "gnomebackground"
    destination.mkdir(parents=True)
    pixbuf = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 8, 8)
    pixbuf.fill(0x55AAFFFF)
    source = pictures / "sample.png"
    pixbuf.savev(str(source), "png", [], [])
    app = PickerApplication()
    app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
    assert app.register(None)
    window = PickerWindow(app)
    context = GLib.MainContext.default()

    def wait_for(predicate) -> None:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            if predicate():
                return
            time.sleep(0.01)
        pytest.fail("Timed out waiting for GTK")

    try:
        child = window.flow.get_first_child()
        assert child.picture_path == source
        image = child.get_child().get_first_child()
        wait_for(lambda: image.get_paintable() is not None)
        window.flow.select_all()
        assert window.copy.get_sensitive()
        window.copy.emit("clicked")
        wait_for(lambda: not window.busy)
        assert (destination / source.name).read_bytes() == source.read_bytes()
        assert "Completed: 1" in window.status.get_text()
    finally:
        window.close()
