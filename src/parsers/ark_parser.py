"""
ARK Archive Parser for Ultima Underworld II

ARK files are containers that store multiple data blocks. UW2 uses them for
LEV.ARK (level data), CNV.ARK (conversations), BYT.ARK (bitmaps) and SCD.ARK
(schedules), and its save games hold a LEV.ARK in the same format.

UW2's format differs from UW1's: blocks can be compressed, and the header has
four tables instead of one.

Header:
- Int16: number of blocks (N)
- Int32: unknown (always 0)
- N x Int32: absolute file offset of each block (0 = empty block)
- N x Int32: flags per block
    bit 0: the block should be compressed
    bit 1: the block is compressed
    bit 2: the block has extra space reserved (see "available space")
- N x Int32: size of the block's data on disk (compressed size if compressed)
- N x Int32: space available for the block in the file

A compressed block starts with an Int32 holding its uncompressed size, followed
by LZSS-style data: a flag byte whose bits (LSB first) say whether each of the
next 8 records is a literal byte (1) or a 2-byte copy record (0). A copy record
holds a 12-bit position and a 4-bit count: it copies count + 3 bytes from
position + 18 in the current 4 KB window of the output.

For LEV.ARK (UW2): 320 blocks (80 level slots x 4 block types)
  - Blocks   0-79:  Level tilemap + master object list (0x7E08 bytes each)
  - Blocks  80-159: Texture mapping (0x86 bytes each)
  - Blocks 160-239: Automap info
  - Blocks 240-319: Map notes
  Level slot = world * 8 + level within the world (see constants/levels.py).

For CNV.ARK: up to 256 conversation slots
"""

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

# Header: Int16 block count + Int32 unknown
UW2_HEADER_SIZE = 6

FLAG_SHOULD_COMPRESS = 0x01
FLAG_COMPRESSED = 0x02
FLAG_EXTRA_SPACE = 0x04


def decompress_uw2(data: bytes, offset: int = 0) -> bytes:
    """
    Decompress a UW2 compressed block that starts at offset.

    The block starts with an Int32 giving the uncompressed size. Copy records
    can reach back before the start of the output; those bytes read as 0.
    """
    if offset + 4 > len(data):
        return b''
    size = struct.unpack_from('<I', data, offset)[0]
    pos = offset + 4
    out = bytearray()
    end = len(data)

    while len(out) < size and pos < end:
        bits = data[pos]
        pos += 1
        for _ in range(8):
            if len(out) >= size or pos >= end:
                break
            if bits & 1:
                out.append(data[pos])
                pos += 1
            else:
                if pos + 1 >= end:
                    pos = end
                    break
                position = data[pos] | ((data[pos + 1] & 0xF0) << 4)
                count = (data[pos + 1] & 0x0F) + 3
                pos += 2

                # The 12-bit position is relative to the current 4 KB window,
                # offset by 18; move it to the window just behind the output.
                position += 18
                current = len(out)
                if position > current:
                    position -= 0x1000
                while position < current - 0x1000:
                    position += 0x1000

                for _ in range(count):
                    out.append(out[position] if 0 <= position < len(out) else 0)
                    position += 1
            bits >>= 1

    return bytes(out[:size])


@dataclass
class ArkBlock:
    """A data block from an ARK archive."""
    index: int
    offset: int
    size: int            # Size on disk
    data: bytes          # Uncompressed data
    flags: int = 0
    compressed: bool = False
    available: int = 0   # Space reserved for the block in the file


class ArkParser:
    """
    Parser for UW2 ARK archive files (LEV.ARK, CNV.ARK, SCD.ARK, BYT.ARK).

    Blocks are decompressed when read.

    Usage:
        ark = ArkParser("path/to/LEV.ARK")
        ark.parse()

        # Get specific block data (uncompressed)
        level_0_data = ark.get_block(0)

        # Get all non-empty blocks
        all_blocks = ark.get_all_blocks()
    """

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        self.num_blocks: int = 0
        self.blocks: Dict[int, ArkBlock] = {}
        self._data: bytes = b''
        self._parsed = False

    def parse(self) -> None:
        """Parse the ARK archive file."""
        with open(self.filepath, 'rb') as f:
            self._data = f.read()
        self.parse_bytes(self._data)

    def parse_bytes(self, data: bytes) -> None:
        """Parse an ARK archive already read into memory."""
        self._data = data
        if len(data) < UW2_HEADER_SIZE:
            raise ValueError(f"{self.filepath.name} is too short to be an ARK file")

        n = struct.unpack_from('<H', data, 0)[0]
        tables_end = UW2_HEADER_SIZE + n * 16
        if tables_end > len(data):
            raise ValueError(f"{self.filepath.name} is not a UW2 ARK file "
                             f"({n} blocks need {tables_end} header bytes)")
        self.num_blocks = n

        base = UW2_HEADER_SIZE
        offsets = struct.unpack_from(f'<{n}I', data, base)
        flags = struct.unpack_from(f'<{n}I', data, base + 4 * n)
        sizes = struct.unpack_from(f'<{n}I', data, base + 8 * n)
        available = struct.unpack_from(f'<{n}I', data, base + 12 * n)

        self.blocks = {}
        for i in range(n):
            offset = offsets[i]
            if offset == 0 or offset >= len(data):
                continue
            compressed = bool(flags[i] & FLAG_COMPRESSED)
            if compressed:
                block_data = decompress_uw2(data, offset)
            else:
                block_data = data[offset:offset + sizes[i]]
            self.blocks[i] = ArkBlock(
                index=i,
                offset=offset,
                size=sizes[i],
                data=block_data,
                flags=flags[i],
                compressed=compressed,
                available=available[i],
            )

        self._parsed = True

    def get_block(self, index: int) -> Optional[bytes]:
        """Get the (uncompressed) data for a specific block."""
        if not self._parsed:
            self.parse()

        if index in self.blocks:
            return self.blocks[index].data
        return None

    def get_block_info(self, index: int) -> Optional[ArkBlock]:
        """Get full block info including offset, size and flags."""
        if not self._parsed:
            self.parse()

        return self.blocks.get(index)

    def get_all_blocks(self) -> Dict[int, bytes]:
        """Get all non-empty blocks as a dict of index -> data."""
        if not self._parsed:
            self.parse()

        return {idx: block.data for idx, block in self.blocks.items()}

    def get_block_count(self) -> int:
        """Get total number of block slots (including empty)."""
        if not self._parsed:
            self.parse()
        return self.num_blocks

    def get_non_empty_count(self) -> int:
        """Get count of non-empty blocks."""
        if not self._parsed:
            self.parse()
        return len(self.blocks)

    def dump_info(self) -> str:
        """Return a summary of the archive."""
        if not self._parsed:
            self.parse()

        lines = [
            f"ARK Archive: {self.filepath.name}",
            "=" * 50,
            f"Total block slots: {self.num_blocks}",
            f"Non-empty blocks: {len(self.blocks)}",
            "",
            "Block details:",
            "-" * 50,
        ]

        for idx in sorted(self.blocks.keys()):
            block = self.blocks[idx]
            packed = "compressed" if block.compressed else "raw"
            lines.append(
                f"  Block {idx:3d}: offset=0x{block.offset:08X}, "
                f"disk={block.size:6d} bytes ({packed}), data={len(block.data):6d} bytes"
            )

        return '\n'.join(lines)


class LevArkParser(ArkParser):
    """
    Specialized parser for UW2's LEV.ARK level data.

    Block layout (320 blocks, 80 level slots):
    - Blocks   0-79:  Level tilemap + master object list (one per level slot)
    - Blocks  80-159: Texture mapping
    - Blocks 160-239: Automap info
    - Blocks 240-319: Map notes

    UW2 has no separate animation overlay block: the overlay table is at the end
    of each level's main block (offset 0x7C08).
    """

    NUM_LEVELS = 80
    BLOCKS_PER_CATEGORY = 80

    # Block category offsets
    LEVEL_DATA_START = 0
    TEXTURE_MAP_START = 80
    AUTOMAP_START = 160
    MAP_NOTES_START = 240

    # Animation overlay table inside the level block (64 entries x 6 bytes)
    ANIM_OVERLAY_OFFSET = 0x7C08
    ANIM_OVERLAY_SIZE = 0x180

    def get_level_numbers(self) -> List[int]:
        """Level slots that hold a level, in order."""
        if not self._parsed:
            self.parse()
        return [i for i in range(self.NUM_LEVELS) if i in self.blocks]

    def get_level_data(self, level: int) -> Optional[bytes]:
        """Get the main level data block (tilemap + objects) for a level slot."""
        if not 0 <= level < self.NUM_LEVELS:
            return None
        return self.get_block(self.LEVEL_DATA_START + level)

    def get_texture_mapping(self, level: int) -> Optional[bytes]:
        """Get the texture mapping data for a level slot."""
        if not 0 <= level < self.NUM_LEVELS:
            return None
        return self.get_block(self.TEXTURE_MAP_START + level)

    def get_automap_info(self, level: int) -> Optional[bytes]:
        """Get the automap data for a level slot."""
        if not 0 <= level < self.NUM_LEVELS:
            return None
        return self.get_block(self.AUTOMAP_START + level)

    def get_map_notes(self, level: int) -> Optional[bytes]:
        """Get the map notes data for a level slot."""
        if not 0 <= level < self.NUM_LEVELS:
            return None
        return self.get_block(self.MAP_NOTES_START + level)

    def get_animation_overlay(self, level: int) -> Optional[bytes]:
        """Get the animation overlay table for a level slot (from its level block)."""
        data = self.get_level_data(level)
        if not data or len(data) < self.ANIM_OVERLAY_OFFSET + self.ANIM_OVERLAY_SIZE:
            return None
        return data[self.ANIM_OVERLAY_OFFSET:self.ANIM_OVERLAY_OFFSET + self.ANIM_OVERLAY_SIZE]


class CnvArkParser(ArkParser):
    """
    Specialized parser for CNV.ARK conversation data.

    Contains up to 256 conversation slots. Each conversation
    is bytecode for the conversation VM.
    """

    MAX_CONVERSATIONS = 256

    def get_conversation(self, slot: int) -> Optional[bytes]:
        """Get the conversation bytecode for a specific slot."""
        if not 0 <= slot < self.MAX_CONVERSATIONS:
            return None
        return self.get_block(slot)

    def get_all_conversations(self) -> Dict[int, bytes]:
        """Get all non-empty conversation slots."""
        return {
            idx: data
            for idx, data in self.get_all_blocks().items()
            if idx < self.MAX_CONVERSATIONS
        }


def main():
    """Test the ARK parser."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python ark_parser.py <path_to_ARK_file>")
        sys.exit(1)

    filepath = sys.argv[1]

    # Detect file type and use appropriate parser
    if 'LEV' in filepath.upper():
        parser = LevArkParser(filepath)
    elif 'CNV' in filepath.upper():
        parser = CnvArkParser(filepath)
    else:
        parser = ArkParser(filepath)

    parser.parse()
    print(parser.dump_info())

    # Show first few bytes of first non-empty block
    if parser.blocks:
        first_idx = min(parser.blocks.keys())
        first_block = parser.blocks[first_idx]
        print(f"\nFirst 64 bytes of block {first_idx}:")
        hex_dump = ' '.join(f'{b:02X}' for b in first_block.data[:64])
        print(hex_dump)


if __name__ == '__main__':
    main()
