# gnomebackground-picker

A GTK 4 companion to [gnomebackground](https://github.com/ccdale/gnomebackground).
Browse thumbnails in a source directory, select pictures, and copy or move
them into the slideshow directory (or one of its subdirectories).

## Requirements

- Linux with GTK 4, GObject Introspection, Cairo and their development files
- `pkg-config`, a C compiler and Python development headers, to build PyGObject
- Python 3.13 or newer and [uv](https://docs.astral.sh/uv/)
- A graphical desktop session

The precise system package names vary by distribution. In particular,
`pkg-config --modversion gtk4 girepository-2.0 cairo` should succeed before
installing the Python dependencies.

## Run

```sh
uv sync --locked
uv run gnomebackground-picker
```

To add the app to GNOME's application picker, install the desktop entry:

```sh
uv run --locked python scripts/install_desktop.py
```

The entry uses this checkout and its uv environment. Run the command again
if you move the checkout or change the location of `uv`. To remove the
launcher, delete
`~/.local/share/applications/io.github.ccdale.GnomebackgroundPicker.desktop`
(or the equivalent under `$XDG_DATA_HOME`, if set).

Choose a source directory to view its pictures; subdirectories are not included.
Use Ctrl or Shift to select multiple pictures, or **Select all**. Choose an
existing destination directory, then **Copy selected** or **Move selected**.
When a filename already exists, you can skip it, replace it, or cancel the
remaining batch. Failures are reported at the end of the batch.

The initial destination comes from `~/.config/gnomebackground` when available,
otherwise it defaults to `~/Pictures/gnomebackground`. The picker does not
change that configuration. If the watcher is running, it detects the resulting
files and updates the slideshow independently.

## Development

```sh
uv run ruff format --check .
uv run pytest
```

Pushes run these checks with Python 3.13 and 3.14 in an Arch Linux container
with a virtual display. The checkout defaults to Python 3.14; use
`uv run --python 3.13 pytest` to test with Python 3.13.

For branch coverage and an HTML report at `htmlcov/index.html`:

```sh
uv run pytest --cov --cov-report=term-missing --cov-report=html
```

Coverage measures the application package, excluding installer scripts and
tests. The GTK integration test requires an available graphical display.

## License

GPL-3.0-or-later; see [LICENSE](LICENSE).
