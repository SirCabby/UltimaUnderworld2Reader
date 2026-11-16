"""
Shared helper for the debug tools: find the game's files the way main.py does.

The tools accept a DATA folder, an install folder (CD or GOG), GOG's game.gog,
or a LEV.ARK file (for the tools that only read LEV.ARK).
"""

import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.game_files import find_game_data, GameDataNotFound  # noqa: E402

DEFAULT_GAME_PATH = Path("Input/UW2")


@contextmanager
def game_data_folder(path: str | Path = DEFAULT_GAME_PATH) -> Iterator[Path]:
    """Yield a DATA folder for the game files at path (exits with a message if there are none)."""
    try:
        game_data = find_game_data(path)
    except GameDataNotFound as e:
        print(f"Error: {e}")
        sys.exit(1)
    with game_data.open() as data_path:
        yield data_path


@contextmanager
def lev_ark_file(path: str | Path = DEFAULT_GAME_PATH) -> Iterator[Path]:
    """Yield a LEV.ARK: path itself if it is one, otherwise the game's (or a save's) LEV.ARK."""
    path = Path(path)
    if path.is_file() and path.name.upper() == "LEV.ARK":
        yield path
        return
    if path.is_dir():
        for entry in path.iterdir():
            if entry.is_file() and entry.name.upper() == "LEV.ARK" and not (path / "STRINGS.PAK").exists():
                yield entry  # A save game folder
                return
    with game_data_folder(path) as data_path:
        yield data_path / "LEV.ARK"
