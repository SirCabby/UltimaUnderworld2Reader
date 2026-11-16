"""
Critter (NPC) animation parser for Ultima Underworld II

UW2 keeps its creature animations in the CRIT folder (beside DATA):

- AS.AN (128 bytes): for each creature id 0x40-0x7F, two Int8 values: the critter
  file it is drawn from (XX of CRxx.yy) and which of that file's auxiliary palettes
  to use. 0xFF means the creature has no animation (0x7F, the adventurer).
- CR.AN (32 x 512 bytes): one chunk per critter file. A chunk holds 8 actions
  (standing, walking, in combat, 4 attacks, dying) of 64 bytes, each split into 8
  viewing angles (rear, rear right, right, front right, front, front left, left,
  rear left) of 8 bytes: up to 7 frame numbers (0xFF = unused), then the number
  of frames in the sequence.
- PG.MP (32 x 8 bytes): a critter's frames are split over several page files
  CRxx.00, CRxx.01, ... Byte 8 * xx + yy is the last frame number held by
  CRxx.yy (0xFF: no such page).
- CRxx.yy (xx = critter file, yy = page, both written in octal):
    0x000-0x07F  4 auxiliary palettes of 32 bytes (the same in every page); each
                 maps a pixel value ("atom") to an index into palette #0
    0x080-0x27F  256 x Int16 file offsets of the frames, indexed by frame number;
                 only the entries of the page's own frames are set (e.g. CR01.01
                 holds frames 57-68 in entries 57-68)
    0x280-       frames: Int8 width, height, hotspot x, hotspot y, compression
                 type (06 = 5-bit words; 08 = 4-bit words, in some frames),
                 Int16 data length in words, then the run-length encoded atoms
                 (format in uw-formats.txt, 3.2.2)

A pixel's color is palette #0 at aux_palette[atom]. Palette index 0 is
transparent (every aux palette maps atom 1 to it). Index 0xFD is the creatures'
shadow: the game doesn't draw that color, it darkens what's behind the pixel
through XFER.DAT's fade-to-black table.

Usage:
    critters = CritterParser("path/to/CRIT")
    critters.parse()
    info = critters.get_animation_info(0x48)          # skeleton
    frames = critters.get_sequence(info.critter, ACTION_STANDING, ANGLE_FRONT)
    frame = critters.get_frame(info.critter, frames[0])
    image = critters.frame_to_image(frame, palette, info.aux_palette)
"""

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from PIL import Image
except ImportError:
    Image = None

NUM_CRITTERS = 32           # critter files (CR.AN chunks, PG.MP rows)
NUM_CREATURES = 64          # creature ids 0x40-0x7F
FIRST_CREATURE_ID = 0x40
NO_ANIMATION = 0xFF

# CR.AN layout
ACTIONS_PER_CRITTER = 8
ANGLES_PER_ACTION = 8
SEQUENCE_SIZE = 8           # 7 frame numbers + frame count
CRITTER_CHUNK_SIZE = ACTIONS_PER_CRITTER * ANGLES_PER_ACTION * SEQUENCE_SIZE  # 512

ACTION_STANDING = 0
ACTION_WALKING = 1
ACTION_COMBAT = 2
ACTION_ATTACK_1 = 3
ACTION_ATTACK_2 = 4
ACTION_ATTACK_3 = 5
ACTION_ATTACK_4 = 6
ACTION_DYING = 7

ANGLE_REAR = 0
ANGLE_REAR_RIGHT = 1
ANGLE_RIGHT = 2
ANGLE_FRONT_RIGHT = 3
ANGLE_FRONT = 4
ANGLE_FRONT_LEFT = 5
ANGLE_LEFT = 6
ANGLE_REAR_LEFT = 7

# PG.MP layout
PAGES_PER_CRITTER = 8

# CRxx.yy layout
AUX_PALETTE_COUNT = 4
AUX_PALETTE_SIZE = 32
FRAME_TABLE_OFFSET = 0x80
FRAME_TABLE_ENTRIES = 256
FRAME_HEADER_SIZE = 7
COMPRESSION_5BIT_RLE = 0x06

TRANSPARENT_INDEX = 0
# The shadow color, and what drawing it does: XFER.DAT's fade-to-black table
# takes what's behind to about 46% brightness.
SHADOW_INDEX = 0xFD
SHADOW_RGBA = (0, 0, 0, 138)
# A frame's shadow lies around its hotspot (the feet). Creatures such as the dire
# ghost are drawn in the shadow color all over: those keep its palette color.
SHADOW_ROWS_ABOVE_HOTSPOT = 12


@dataclass
class CritterAnimationInfo:
    """Which critter file and auxiliary palette a creature is drawn with (from AS.AN)."""
    npc_id: int          # creature id (0x40-0x7F)
    critter: int         # critter file number (XX of CRxx.yy)
    aux_palette: int     # auxiliary palette within the critter's files (0-3)

    @property
    def file_prefix(self) -> str:
        """Base name of the critter's page files, e.g. "CR20" (octal)."""
        return f"CR{self.critter:02o}"


@dataclass
class CritterFrame:
    """One animation frame of a critter."""
    critter: int
    frame: int           # frame number within the critter
    page: int            # page file it is stored in (YY of CRxx.yy)
    width: int
    height: int
    hotspot_x: int
    hotspot_y: int
    compression_type: int
    data_length: int     # in words
    data: bytes          # run-length encoded atoms


def decode_rle(data: bytes, word_size: int, pixel_count: int, fill: int = 0) -> List[int]:
    """
    Decode run-length encoded image data into pixel values ("atoms").

    The data is a bit stream of 4- or 5-bit words, most significant bit first,
    alternating repeat records (a count, then a word to repeat) and run records
    (a count, then that many words). A count is one word, or 0 followed by two
    words, or three 0 words followed by three more (each shifted by 4 bits).
    A repeat count of 1 means no repeat (a run follows); a count of 2 means
    another count follows, giving the number of repeat records before the run.

    The result is cut to pixel_count values, or padded with fill if the data
    runs out early.
    """
    pixels: List[int] = []
    bit_pos = 0
    total_bits = len(data) * 8
    mask = (1 << word_size) - 1

    def next_word() -> Optional[int]:
        nonlocal bit_pos
        if bit_pos + word_size > total_bits:
            return None
        byte_index = bit_pos >> 3
        chunk = int.from_bytes(data[byte_index:byte_index + 2].ljust(2, b'\0'), 'big')
        word = (chunk >> (16 - word_size - (bit_pos & 7))) & mask
        bit_pos += word_size
        return word

    def next_count() -> Optional[int]:
        count = next_word()
        if count != 0:
            return count
        words = [next_word(), next_word()]
        if None in words:
            return None
        count = (words[0] << 4) | words[1]
        if count != 0:
            return count
        words = [next_word(), next_word(), next_word()]
        if None in words:
            return None
        return (((words[0] << 4) | words[1]) << 4) | words[2]

    repeat_records = 1  # repeat records before the next run record
    while len(pixels) < pixel_count:
        # Repeat records
        while repeat_records > 0 and len(pixels) < pixel_count:
            count = next_count()
            if count is None:
                return _fit(pixels, pixel_count, fill)
            if count == 1:
                break           # no repeat: a run record follows
            if count == 2:
                more = next_count()
                if more is None:
                    return _fit(pixels, pixel_count, fill)
                repeat_records = more
                continue
            value = next_word()
            if value is None:
                return _fit(pixels, pixel_count, fill)
            pixels.extend([value] * count)
            repeat_records -= 1
        repeat_records = 1

        # Run record
        count = next_count()
        if count is None:
            break
        for _ in range(count):
            value = next_word()
            if value is None:
                return _fit(pixels, pixel_count, fill)
            pixels.append(value)

    return _fit(pixels, pixel_count, fill)


def _fit(pixels: List[int], pixel_count: int, fill: int) -> List[int]:
    """Cut a decoded pixel list to the image size, or pad it with fill."""
    if len(pixels) < pixel_count:
        pixels.extend([fill] * (pixel_count - len(pixels)))
    return pixels[:pixel_count]


class CritterParser:
    """
    Parser for UW2's critter animations (AS.AN, CR.AN, PG.MP and the CRxx.yy pages).

    Usage:
        critters = CritterParser("path/to/CRIT")
        critters.parse()
        info = critters.get_animation_info(0x52)        # yeti
        for frame_number in critters.get_sequence(info.critter, ACTION_STANDING, ANGLE_FRONT):
            frame = critters.get_frame(info.critter, frame_number)
            image = critters.frame_to_image(frame, palette, info.aux_palette)
    """

    def __init__(self, crit_path: str | Path):
        self.crit_path = Path(crit_path)
        self.animation_infos: Dict[int, CritterAnimationInfo] = {}  # creature id -> info
        self._cr_an: bytes = b''
        self._pg_mp: bytes = b''
        self._pages: Dict[Tuple[int, int], bytes] = {}   # (critter, page) -> file data
        self._parsed = False

    def parse(self) -> None:
        """Read AS.AN, CR.AN and PG.MP (page files are read when first needed)."""
        as_an = self._read("AS.AN")
        self._cr_an = self._read("CR.AN")
        self._pg_mp = self._read("PG.MP")

        self.animation_infos = {}
        for slot in range(min(NUM_CREATURES, len(as_an) // 2)):
            critter, aux_palette = as_an[slot * 2], as_an[slot * 2 + 1]
            if critter == NO_ANIMATION or critter >= NUM_CRITTERS:
                continue
            npc_id = FIRST_CREATURE_ID + slot
            self.animation_infos[npc_id] = CritterAnimationInfo(npc_id, critter, aux_palette)

        self._parsed = True

    def _read(self, name: str) -> bytes:
        path = self._find(name)
        return path.read_bytes() if path else b''

    def _find(self, name: str) -> Optional[Path]:
        """A file in the CRIT folder, whatever the case of its name."""
        path = self.crit_path / name
        if path.exists():
            return path
        if self.crit_path.is_dir():
            for candidate in self.crit_path.iterdir():
                if candidate.name.upper() == name.upper():
                    return candidate
        return None

    def _ensure_parsed(self) -> None:
        if not self._parsed:
            self.parse()

    # AS.AN

    def get_animation_info(self, npc_id: int) -> Optional[CritterAnimationInfo]:
        """The critter file and aux palette a creature (0x40-0x7F) is drawn with."""
        self._ensure_parsed()
        return self.animation_infos.get(npc_id)

    def get_all_animation_infos(self) -> Dict[int, CritterAnimationInfo]:
        """All creatures that have an animation, by creature id."""
        self._ensure_parsed()
        return self.animation_infos

    # CR.AN

    def get_sequence(self, critter: int, action: int, angle: int) -> List[int]:
        """Frame numbers of one action seen from one angle (empty if there are none)."""
        self._ensure_parsed()
        if not (0 <= critter < NUM_CRITTERS and 0 <= action < ACTIONS_PER_CRITTER
                and 0 <= angle < ANGLES_PER_ACTION):
            return []
        offset = critter * CRITTER_CHUNK_SIZE + (action * ANGLES_PER_ACTION + angle) * SEQUENCE_SIZE
        entry = self._cr_an[offset:offset + SEQUENCE_SIZE]
        if len(entry) < SEQUENCE_SIZE:
            return []
        count = min(entry[SEQUENCE_SIZE - 1], SEQUENCE_SIZE - 1)
        return [frame for frame in entry[:count] if frame != NO_ANIMATION]

    # PG.MP

    def get_page(self, critter: int, frame: int) -> Optional[int]:
        """Which page file (YY of CRxx.yy) holds a frame of a critter."""
        self._ensure_parsed()
        if not 0 <= critter < NUM_CRITTERS:
            return None
        row = self._pg_mp[critter * PAGES_PER_CRITTER:(critter + 1) * PAGES_PER_CRITTER]
        for page, last_frame in enumerate(row):
            if last_frame == NO_ANIMATION:
                return None
            if frame <= last_frame:
                return page
        return None

    # CRxx.yy

    def _page_data(self, critter: int, page: int) -> bytes:
        key = (critter, page)
        if key not in self._pages:
            self._pages[key] = self._read(f"CR{critter:02o}.{page:02o}")
        return self._pages[key]

    def get_aux_palette(self, critter: int, index: int) -> Optional[List[int]]:
        """One of a critter's 4 auxiliary palettes (atom -> palette #0 index)."""
        if not 0 <= index < AUX_PALETTE_COUNT:
            return None
        data = self._page_data(critter, 0)
        start = index * AUX_PALETTE_SIZE
        if len(data) < start + AUX_PALETTE_SIZE:
            return None
        return list(data[start:start + AUX_PALETTE_SIZE])

    def get_frame(self, critter: int, frame: int) -> Optional[CritterFrame]:
        """A frame of a critter, by frame number (as CR.AN gives them)."""
        if not 0 <= frame < FRAME_TABLE_ENTRIES:
            return None
        page = self.get_page(critter, frame)
        if page is None:
            return None
        data = self._page_data(critter, page)
        entry = FRAME_TABLE_OFFSET + frame * 2
        if len(data) < entry + 2:
            return None
        offset = struct.unpack_from('<H', data, entry)[0]
        if offset == 0 or offset + FRAME_HEADER_SIZE > len(data):
            return None
        width, height, hotspot_x, hotspot_y, compression = data[offset:offset + 5]
        data_length = struct.unpack_from('<H', data, offset + 5)[0]
        if width == 0 or height == 0:
            return None
        word_size = 5 if compression == COMPRESSION_5BIT_RLE else 4
        start = offset + FRAME_HEADER_SIZE
        end = min(len(data), start + (data_length * word_size + 7) // 8)
        return CritterFrame(
            critter=critter, frame=frame, page=page,
            width=width, height=height, hotspot_x=hotspot_x, hotspot_y=hotspot_y,
            compression_type=compression, data_length=data_length,
            data=data[start:end],
        )

    def frame_to_image(self, frame: CritterFrame, palette: List[Tuple[int, int, int]],
                       aux_palette: int) -> Optional['Image.Image']:
        """
        Draw a frame as an RGBA image, using one of its critter's aux palettes.

        Palette index 0 is transparent. The shadow (index 0xFD) is drawn as
        translucent black, as the game draws it, when it lies around the frame's
        hotspot; otherwise it is part of the creature and keeps its palette color.
        """
        if Image is None:
            return None
        aux = self.get_aux_palette(frame.critter, aux_palette)
        if aux is None:
            return None
        word_size = 5 if frame.compression_type == COMPRESSION_5BIT_RLE else 4
        transparent_atom = aux.index(TRANSPARENT_INDEX) if TRANSPARENT_INDEX in aux else 0
        atoms = decode_rle(frame.data, word_size, frame.width * frame.height, fill=transparent_atom)
        indices = [aux[atom] if atom < len(aux) else TRANSPARENT_INDEX for atom in atoms]

        shadow_rows = [i // frame.width for i, index in enumerate(indices) if index == SHADOW_INDEX]
        translucent_shadow = bool(shadow_rows) and (
            min(shadow_rows) >= frame.hotspot_y - SHADOW_ROWS_ABOVE_HOTSPOT)

        pixels = []
        for index in indices:
            if index == TRANSPARENT_INDEX:
                pixels.append((0, 0, 0, 0))
            elif index == SHADOW_INDEX and translucent_shadow:
                pixels.append(SHADOW_RGBA)
            elif index < len(palette):
                pixels.append(tuple(palette[index]) + (255,))
            else:
                pixels.append((0, 0, 0, 255))

        image = Image.new('RGBA', (frame.width, frame.height))
        image.putdata(pixels)
        return image
