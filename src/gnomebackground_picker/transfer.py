import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib


@dataclass
class Result:
    completed: int = 0
    skipped: int = 0
    cancelled: bool = False
    errors: list[str] = field(default_factory=list)


class Transfer:
    def __init__(
        self,
        sources: list[Path],
        destination: Path,
        move: bool,
        conflict: Callable[[Path, Path, Callable[[str], None]], None],
        finished: Callable[[Result], None],
    ):
        self.sources = iter(sources)
        self.destination = destination
        self.move = move
        self.conflict = conflict
        self.finished = finished
        self.result = Result()

    def start(self) -> None:
        self._next()

    def _next(self) -> None:
        source = next(self.sources, None)
        if source is None:
            self.finished(self.result)
            return
        target = self.destination / source.name
        try:
            if os.path.samefile(source, target):
                self.result.errors.append(
                    f"{source.name}: source and destination are the same file"
                )
                GLib.idle_add(self._next)
                return
        except FileNotFoundError:
            pass
        except OSError as error:
            self.result.errors.append(f"{source.name}: {error}")
            GLib.idle_add(self._next)
            return
        self._run(source, target, Gio.FileCopyFlags.NONE)

    def _run(self, source: Path, target: Path, flags: Gio.FileCopyFlags) -> None:
        file = Gio.File.new_for_path(str(source))
        destination = Gio.File.new_for_path(str(target))
        method = file.move_async if self.move else file.copy_async
        method(
            destination,
            flags,
            GLib.PRIORITY_DEFAULT,
            None,
            None,
            lambda obj, result: self._completed(obj, result, source, target),
        )

    def _completed(
        self, file: Gio.File, result: Gio.AsyncResult, source: Path, target: Path
    ) -> None:
        try:
            if self.move:
                file.move_finish(result)
            else:
                file.copy_finish(result)
        except GLib.Error as error:
            if error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.EXISTS):
                self.conflict(
                    source, target, lambda choice: self._decide(choice, source, target)
                )
                return
            self.result.errors.append(f"{source.name}: {error.message}")
        else:
            self.result.completed += 1
        GLib.idle_add(self._next)

    def _decide(self, choice: str, source: Path, target: Path) -> None:
        if choice == "replace":
            self._run(source, target, Gio.FileCopyFlags.OVERWRITE)
        elif choice == "skip":
            self.result.skipped += 1
            GLib.idle_add(self._next)
        elif choice == "cancel":
            self.result.cancelled = True
            self.finished(self.result)
        else:
            raise ValueError(f"Unknown conflict decision: {choice}")
