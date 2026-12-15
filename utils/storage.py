"""Atomic local JSON storage with serialized writes across app instances."""

import json
import os
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

if os.name == "nt":
    import msvcrt
else:
    import fcntl


class StorageError(Exception):
    pass


def data_directory():
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "GelLab"
    if os.name == "nt":
        return Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "GelLab"
    return Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "GelLab"


def empty_state():
    return {"version": 1, "presets": {}, "history": [], "settings": {}, "language": "zh"}


class Store:
    def __init__(self, path=None):
        self.path = path if path is not None else data_directory() / "gellab.json"

    def read(self):
        try:
            with self.path.open(encoding="utf-8") as file:
                state = json.load(file)
        except FileNotFoundError:
            return empty_state()
        except (OSError, ValueError) as exc:
            raise StorageError(str(exc)) from exc
        if (
            not isinstance(state, dict) or state.get("version") != 1
            or not isinstance(state.get("presets"), dict)
            or not isinstance(state.get("history"), list)
            or not isinstance(state.get("settings"), dict)
            or any(not isinstance(value, dict) for value in state["presets"].values())
            or any(not isinstance(value, dict) for value in state["history"])
            or any(not isinstance(value, dict) for value in state["settings"].values())
        ):
            raise StorageError("Invalid GelLab JSON (version 1)")
        return state

    @contextmanager
    def _locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.with_suffix(".lock").open("a+b") as lock:
            if os.name == "nt":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            yield

    def change(self, mutate):
        temporary = None
        try:
            with self._locked():
                state = self.read()
                mutate(state)
                with NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=self.path.parent, delete=False
                ) as file:
                    temporary = Path(file.name)
                    json.dump(state, file, ensure_ascii=False, indent=2, allow_nan=False)
                    file.write("\n")
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temporary, self.path)
                temporary = None
            return state
        except (OSError, ValueError, KeyError) as exc:
            raise StorageError(str(exc)) from exc
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def save_preset(self, name, payload):
        key = str(uuid4())
        return self.change(lambda state: state["presets"].update(
            {key: {"name": name, "payload": payload}}))

    def rename(self, key, name):
        return self.change(lambda state: state["presets"][key].update(name=name))

    def delete(self, key):
        return self.change(lambda state: state["presets"].pop(key))

    def record(self, payload, settings=None):
        def append(state):
            state["history"].append({
                "id": str(uuid4()), "time": datetime.now().astimezone().isoformat(timespec="seconds"),
                "payload": payload,
            })
            if settings:
                state["settings"].update(settings)
        return self.change(append)
