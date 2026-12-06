# gnomebackground-picker

A GTK 4 companion to [gnomebackground](https://github.com/ccdale/gnomebackground).
Browse thumbnails in a source directory, select pictures, and copy or move
them into the slideshow directory (or one of its subdirectories).

## Requirements

- Linux with GTK 4, GObject Introspection, Cairo and their development files
- `pkg-config`, a C compiler and Python development headers, to build PyGObject
- Python 3.14 and [uv](https://docs.astral.sh/uv/)
- A graphical desktop session

The precise system package names vary by distribution. In particular,
`pkg-config --modversion gtk4 girepository-2.0 cairo` should succeed before
installing the Python dependencies.

## Run

```sh
uv sync --locked
uv run gnomebackground-picker
```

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
uv run pytest
```

## License

GPL-3.0-or-later; see [LICENSE](LICENSE).
