from pathlib import Path

import pytest

from gnomebackground_picker.files import default_destination, pictures_in


def test_pictures_are_sorted_and_not_recursive(tmp_path: Path) -> None:
    (tmp_path / "B.PNG").touch()
    (tmp_path / "a.jpg").touch()
    (tmp_path / "notes.txt").touch()
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "c.png").touch()
    assert pictures_in(tmp_path) == [tmp_path / "a.jpg", tmp_path / "B.PNG"]


def test_missing_source_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        pictures_in(tmp_path / "missing")


def test_destination_uses_companion_configuration(tmp_path: Path) -> None:
    assert default_destination(tmp_path) == tmp_path / "Pictures/gnomebackground"
    config = tmp_path / ".config/gnomebackground"
    config.parent.mkdir()
    config.write_text(f"[slideshow]\ndirectory = {tmp_path}/custom\n")
    assert default_destination(tmp_path) == tmp_path / "custom"
    config.write_text("[slideshow]\ndirectory = relative\n")
    with pytest.raises(ValueError):
        default_destination(tmp_path)
