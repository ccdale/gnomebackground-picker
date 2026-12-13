import configparser
import os
from pathlib import Path

EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"}


def pictures_in(directory: Path) -> list[Path]:
    with os.scandir(directory) as entries:
        return sorted(
            (
                Path(entry.path)
                for entry in entries
                if Path(entry.name).suffix.lower() in EXTENSIONS and entry.is_file()
            ),
            key=lambda path: path.name.casefold(),
        )


def default_destination(home: Path) -> Path:
    config = home / ".config/gnomebackground"
    if not config.exists():
        return home / "Pictures/gnomebackground"
    parser = configparser.ConfigParser(interpolation=None)
    with config.open(encoding="utf-8") as file:
        parser.read_file(file)
    path = Path(parser["slideshow"]["directory"]).expanduser()
    if not path.is_absolute():
        raise ValueError(f"Directory in {config} must be absolute or start with ~/")
    return path
