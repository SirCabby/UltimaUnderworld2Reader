"""
ISO 9660 disc image reader.

GOG's release of Ultima Underworld II doesn't install the game's DATA files: it runs the
game from a copy of its CD, game.gog, a plain ISO 9660 image that DOSBox mounts as
drive D:. This reads files straight out of such an image, with no extra dependencies.

Raw .bin images (2352-byte sectors, MODE1 or MODE2 form 1) are read too.
"""

import struct
from pathlib import Path, PurePosixPath
from typing import Dict, Iterator, List, NamedTuple, Optional, Tuple

SECTOR_SIZE = 2048            # Data bytes per logical sector
FIRST_DESCRIPTOR_SECTOR = 16  # Volume descriptors start after the 32 KB system area

# (bytes per sector in the image file, offset of the 2048 data bytes within each sector)
SECTOR_LAYOUTS = (
    (2048, 0),   # .iso
    (2352, 16),  # raw MODE1 .bin
    (2352, 24),  # raw MODE2 form 1 .bin
)

DESCRIPTOR_PRIMARY = 1
DESCRIPTOR_TERMINATOR = 255
DIRECTORY_FLAG = 0x02
MIN_RECORD_LENGTH = 34


class IsoEntry(NamedTuple):
    """A file or directory in the image."""
    name: str     # As stored, without the ';1' version suffix
    sector: int   # First logical sector of its data
    size: int     # Size of its data in bytes
    is_dir: bool


class IsoImage:
    """
    Read-only access to the files in an ISO 9660 image.

    Paths use '/' and are case-insensitive, e.g. "UW2/DATA/STRINGS.PAK".

    Usage:
        with IsoImage("game.gog") as image:
            for folder, entries in image.walk():
                ...
            data = image.read_file("UW2/DATA/STRINGS.PAK")
            image.extract_dir("UW2/DATA", "some/folder")
    """

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        self._file = open(self.filepath, 'rb')
        self._dirs: Dict[int, Dict[str, IsoEntry]] = {}
        try:
            self._sector_bytes, self._data_offset = self._detect_layout()
            self._root = self._read_root_entry()
        except Exception:
            self._file.close()
            raise

    def __enter__(self) -> 'IsoImage':
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def close(self) -> None:
        self._file.close()

    def _detect_layout(self) -> Tuple[int, int]:
        """Find the sector layout by looking for the first volume descriptor's 'CD001' tag."""
        for sector_bytes, data_offset in SECTOR_LAYOUTS:
            self._file.seek(FIRST_DESCRIPTOR_SECTOR * sector_bytes + data_offset + 1)
            if self._file.read(5) == b'CD001':
                return sector_bytes, data_offset
        raise ValueError(f"{self.filepath} is not an ISO 9660 disc image")

    def _read(self, sector: int, size: int) -> bytes:
        """Read size bytes of data starting at a logical sector."""
        if self._sector_bytes == SECTOR_SIZE:
            self._file.seek(sector * SECTOR_SIZE)
            data = self._file.read(size)
        else:
            chunks: List[bytes] = []
            remaining = size
            current = sector
            while remaining > 0:
                self._file.seek(current * self._sector_bytes + self._data_offset)
                chunk = self._file.read(min(remaining, SECTOR_SIZE))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
                current += 1
            data = b''.join(chunks)
        if len(data) != size:
            raise ValueError(f"{self.filepath} is truncated (reading {size} bytes at sector {sector})")
        return data

    def _read_root_entry(self) -> IsoEntry:
        """Get the root directory from the primary volume descriptor."""
        sector = FIRST_DESCRIPTOR_SECTOR
        while True:
            descriptor = self._read(sector, SECTOR_SIZE)
            if descriptor[1:6] != b'CD001' or descriptor[0] == DESCRIPTOR_TERMINATOR:
                raise ValueError(f"{self.filepath} has no primary volume descriptor")
            if descriptor[0] == DESCRIPTOR_PRIMARY:
                return self._parse_record(descriptor[156:156 + MIN_RECORD_LENGTH])
            sector += 1

    @staticmethod
    def _parse_record(record: bytes) -> IsoEntry:
        """
        Parse a directory record.

        Layout: 1 extended attribute length, 2 extent sector, 10 data length (both
        little-endian, each followed by a big-endian copy), 25 flags, 32 name length, 33 name.
        """
        extended_attribute_sectors = record[1]
        sector, size = struct.unpack_from('<I4xI', record, 2)
        name_length = record[32]
        name = record[33:33 + name_length].decode('ascii', 'replace')
        # 'STRINGS.PAK;1' -> 'STRINGS.PAK', 'DESC.;1' -> 'DESC'
        if len(name) > 1:
            name = name.split(';', 1)[0].rstrip('.')
        return IsoEntry(name, sector + extended_attribute_sectors, size,
                        bool(record[25] & DIRECTORY_FLAG))

    def _entries(self, directory: IsoEntry) -> Dict[str, IsoEntry]:
        """A directory's entries by upper-cased name."""
        cached = self._dirs.get(directory.sector)
        if cached is not None:
            return cached
        data = self._read(directory.sector, directory.size)
        entries: Dict[str, IsoEntry] = {}
        pos = 0
        while pos < len(data):
            length = data[pos]
            if length == 0:
                # Records never cross a sector boundary: the rest of this sector is padding
                pos = (pos // SECTOR_SIZE + 1) * SECTOR_SIZE
                continue
            if length < MIN_RECORD_LENGTH or pos + length > len(data):
                raise ValueError(f"{self.filepath} has a corrupt directory at sector {directory.sector}")
            entry = self._parse_record(data[pos:pos + length])
            if entry.name not in ('\x00', '\x01'):  # Skip the '.' and '..' records
                entries[entry.name.upper()] = entry
            pos += length
        self._dirs[directory.sector] = entries
        return entries

    def _find(self, path: str) -> Optional[IsoEntry]:
        entry = self._root
        for part in PurePosixPath(path.replace('\\', '/')).parts:
            if part in ('/', '.'):
                continue
            if not entry.is_dir:
                return None
            entry = self._entries(entry).get(part.upper())
            if entry is None:
                return None
        return entry

    def _find_dir(self, path: str) -> IsoEntry:
        entry = self._find(path)
        if entry is None or not entry.is_dir:
            raise FileNotFoundError(f"No folder {path!r} in {self.filepath}")
        return entry

    def is_dir(self, path: str) -> bool:
        entry = self._find(path)
        return entry is not None and entry.is_dir

    def list_dir(self, path: str = '') -> List[IsoEntry]:
        """The files and folders in a folder, sorted by name."""
        return sorted(self._entries(self._find_dir(path)).values(), key=lambda e: e.name.upper())

    def walk(self, path: str = '') -> Iterator[Tuple[str, List[IsoEntry]]]:
        """Yield (folder path, its entries) for a folder and every folder below it, parents first."""
        entries = self.list_dir(path)
        yield path, entries
        for entry in entries:
            if entry.is_dir:
                yield from self.walk(f"{path}/{entry.name}" if path else entry.name)

    def read_file(self, path: str) -> bytes:
        entry = self._find(path)
        if entry is None or entry.is_dir:
            raise FileNotFoundError(f"No file {path!r} in {self.filepath}")
        return self._read(entry.sector, entry.size)

    def extract_dir(self, path: str, destination: str | Path) -> int:
        """Copy a folder's files (and its subfolders) out of the image. Returns the number of files."""
        destination = Path(destination)
        destination.mkdir(parents=True, exist_ok=True)
        count = 0
        for entry in self.list_dir(path):
            source = f"{path}/{entry.name}" if path else entry.name
            if entry.is_dir:
                count += self.extract_dir(source, destination / entry.name)
            else:
                (destination / entry.name).write_bytes(self._read(entry.sector, entry.size))
                count += 1
        return count
