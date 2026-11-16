"""
Find Ultima Underworld II's game files, from either kind of install.

- CD install: the files are in the game's DATA folder, with the NPC animations
  in the CRIT folder beside it.
- GOG: the install folder holds game.gog, a copy of the "Ultima Underworld I & II"
  CD (volume UW12), which DOSBox mounts as drive D:. The game's files are in the
  image's UW2/DATA and UW2/CRIT folders. The install's own UNDEROM2/DATA folder
  only holds the game's settings (UW.CFG). Both GOG games ship the same image.

Usage:
    game_data = find_game_data("path/to/Ultima Underworld 2")
    with game_data.open() as data_path:
        StringsParser(data_path / "STRINGS.PAK").parse()
"""

import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterator, Optional

from .parsers.iso_parser import IsoImage

# Files every extraction needs
REQUIRED_FILES = ("STRINGS.PAK", "LEV.ARK", "CNV.ARK", "OBJECTS.DAT", "COMOBJ.DAT")

# GOG's name for the game's CD image
GOG_IMAGE_NAME = "game.gog"

# Only Ultima Underworld II's DATA folder has this file (NPC schedules)
UW2_ONLY_FILE = "SCD.ARK"

USAGE_HINT = ("Give the game's DATA folder or install folder (CD install), "
              f"or GOG's install folder or its {GOG_IMAGE_NAME}.")


class GameDataNotFound(Exception):
    """The path given doesn't lead to Ultima Underworld II's game files."""


@dataclass(frozen=True)
class GameData:
    """Where the game files are: a DATA folder, or a folder inside a disc image."""
    path: Path
    image_folder: Optional[str] = None  # e.g. "UW2/DATA" when path is a disc image

    def __str__(self) -> str:
        if self.image_folder:
            return f"{self.path} (disc image, {self.image_folder})"
        return str(self.path)

    @contextmanager
    def open(self) -> Iterator[Path]:
        """
        Yield a DATA folder to read the game files from.

        From a disc image, its DATA folder and the CRIT folder beside it are copied to
        a temporary folder (about 6 MB), which is removed again afterwards.
        """
        if self.image_folder is None:
            yield self.path
            return
        with tempfile.TemporaryDirectory(prefix="uw2-game-files-") as temp:
            data_path = Path(temp) / "DATA"
            with IsoImage(self.path) as image:
                image.extract_dir(self.image_folder, data_path)
                crit_folder = str(PurePosixPath(self.image_folder).parent / "CRIT")
                if image.is_dir(crit_folder):
                    image.extract_dir(crit_folder, Path(temp) / "CRIT")
            yield data_path


def find_game_data(path: str | Path) -> GameData:
    """
    Find the game files from a path the user gave.

    Accepts the game's DATA folder, its install folder (CD or GOG), GOG's game.gog
    (or another CD image of the game), or a folder inside a GOG install such as
    UNDEROM2/DATA.

    Raises:
        GameDataNotFound: with a message saying what's wrong
    """
    path = Path(path).expanduser()
    if not path.exists():
        raise GameDataNotFound(f"Path does not exist: {path}")
    if path.is_file():
        return _find_in_image(path)

    for folder in (path, path / "DATA"):
        if _has_files(folder, REQUIRED_FILES):
            if not (folder / UW2_ONLY_FILE).exists():
                raise GameDataNotFound(f"{folder} holds Ultima Underworld I's files; "
                                       "this toolkit reads Ultima Underworld II")
            return GameData(folder)

    # GOG: game.gog is in the install folder, two levels above UNDEROM2/DATA
    for folder in (path, path.parent, path.parent.parent):
        image = folder / GOG_IMAGE_NAME
        if image.is_file():
            return _find_in_image(image)

    for folder in (path, path / "DATA"):
        missing = [name for name in REQUIRED_FILES if not (folder / name).is_file()]
        if len(missing) < len(REQUIRED_FILES):
            raise GameDataNotFound(f"Missing required files in {folder}: {', '.join(missing)}")
        if (folder / "UW.CFG").is_file():
            raise GameDataNotFound(
                f"{folder} only holds the game's settings (UW.CFG), like GOG's UNDEROM2/DATA folder. "
                f"GOG keeps the game's files in {GOG_IMAGE_NAME}, in its install folder: give that "
                f"folder or file, or copy {GOG_IMAGE_NAME} into {path}.")
    raise GameDataNotFound(f"No Ultima Underworld II game files found in {path}. {USAGE_HINT}")


def _has_files(folder: Path, names) -> bool:
    return all((folder / name).is_file() for name in names)


def _find_in_image(image_path: Path) -> GameData:
    """Find the folder in a disc image that holds UW2's DATA files."""
    try:
        with IsoImage(image_path) as image:
            for folder, entries in image.walk():
                names = {entry.name.upper() for entry in entries if not entry.is_dir}
                if names.issuperset(REQUIRED_FILES) and UW2_ONLY_FILE in names:
                    return GameData(image_path, folder)
    except ValueError as e:  # Not an ISO 9660 image, or a damaged one
        raise GameDataNotFound(f"{e}. {USAGE_HINT}") from e
    except OSError as e:
        raise GameDataNotFound(f"Can't read {image_path}: {e.strerror or e}") from e
    raise GameDataNotFound(f"No Ultima Underworld II DATA folder in disc image {image_path}")
