import os
from pathlib import Path

import pytest
from gi.repository import GLib

from gnomebackground_picker.transfer import Result, Transfer


def transfer(
    sources: list[Path], destination: Path, move: bool, choice: str = "skip"
) -> Result:
    loop = GLib.MainLoop()
    results = []
    timer = GLib.timeout_add_seconds(10, lambda: loop.quit())

    def finished(result: Result) -> None:
        results.append(result)
        loop.quit()

    operation = Transfer(
        sources,
        destination,
        move,
        lambda source, target, respond: respond(choice),
        finished,
    )
    operation.start()
    if not results:
        loop.run()
    GLib.source_remove(timer)
    assert results, "Transfer timed out"
    return results[0]


@pytest.mark.parametrize("move", [False, True])
def test_copies_or_moves_to_destination(tmp_path: Path, move: bool) -> None:
    source = tmp_path / "photo.jpg"
    source.write_bytes(b"picture")
    dest = tmp_path / "destination"
    dest.mkdir()
    result = transfer([source], dest, move)
    assert result.completed == 1
    assert (dest / source.name).read_bytes() == b"picture"
    assert source.exists() is not move


@pytest.mark.parametrize("choice", ["skip", "replace", "cancel"])
@pytest.mark.parametrize("move", [False, True])
def test_conflict_requires_decision(tmp_path: Path, choice: str, move: bool) -> None:
    source = tmp_path / "photo.jpg"
    source.write_bytes(b"new")
    dest = tmp_path / "destination"
    dest.mkdir()
    (dest / source.name).write_bytes(b"old")
    result = transfer([source], dest, move, choice)
    assert (dest / source.name).read_bytes() == (
        b"new" if choice == "replace" else b"old"
    )
    assert source.exists() is not (choice == "replace" and move)
    assert result.completed == (choice == "replace")
    assert result.skipped == (choice == "skip")
    assert result.cancelled is (choice == "cancel")


def test_cancel_stops_remaining_items(tmp_path: Path) -> None:
    first = tmp_path / "first.jpg"
    second = tmp_path / "second.jpg"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    destination = tmp_path / "destination"
    destination.mkdir()
    (destination / first.name).write_bytes(b"existing")
    result = transfer([first, second], destination, True, "cancel")
    assert result.cancelled
    assert first.exists() and second.exists()
    assert not (destination / second.name).exists()


def test_same_file_and_hard_link_are_never_overwritten(tmp_path: Path) -> None:
    source = tmp_path / "photo.jpg"
    source.write_bytes(b"original")
    dest = tmp_path / "destination"
    dest.mkdir()
    os.link(source, dest / source.name)
    result = transfer([source], dest, True, "replace")
    assert result.completed == 0
    assert result.errors
    assert source.read_bytes() == b"original"
    assert (dest / source.name).read_bytes() == b"original"


def test_missing_source_is_reported(tmp_path: Path) -> None:
    result = transfer([tmp_path / "missing.jpg"], tmp_path, False)
    assert result.errors
