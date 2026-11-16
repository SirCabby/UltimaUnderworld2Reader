"""
Texture mapping parser for Ultima Underworld II.

A level's tiles store small texture indices (4 bits for floors, 6 bits for
walls). The level's texture mapping block in LEV.ARK (blocks 80-159) turns them
into textures in T64.TR, which holds UW2's wall and floor textures alike.

Block layout (0x86 = 134 bytes):
- 0x00: 64 x Int16 texture numbers (indices into T64.TR)
    entries 0-15 are shared by floors and walls (a tile's floor index is 0-15)
    entries 16-63 are wall-only
    entry 32 (0x20) textures the ceiling
- 0x80: 6 x Int8 door texture numbers (indices into DOORS.GR)
"""

import struct
from dataclasses import dataclass, field
from typing import List

NUM_TEXTURE_ENTRIES = 64
NUM_FLOOR_ENTRIES = 16
CEILING_ENTRY = 0x20
NUM_DOOR_ENTRIES = 6
TEXTURE_MAPPING_SIZE = NUM_TEXTURE_ENTRIES * 2 + NUM_DOOR_ENTRIES  # 0x86


@dataclass
class TextureMapping:
    """A level's texture mapping."""
    textures: List[int] = field(default_factory=list)  # 64 T64.TR indices
    doors: List[int] = field(default_factory=list)     # 6 DOORS.GR indices

    def wall(self, wall_index: int) -> int:
        """T64.TR texture for a tile's wall texture index (0-63)."""
        if 0 <= wall_index < len(self.textures):
            return self.textures[wall_index]
        return 0

    def floor(self, floor_index: int) -> int:
        """T64.TR texture for a tile's floor texture index (0-15)."""
        if 0 <= floor_index < min(NUM_FLOOR_ENTRIES, len(self.textures)):
            return self.textures[floor_index]
        return 0

    @property
    def ceiling(self) -> int:
        """T64.TR texture used for the ceiling."""
        return self.wall(CEILING_ENTRY)

    def to_dict(self) -> dict:
        """The mapping as the walls/floors/doors lists the map and web exporters use."""
        return {
            'walls': list(self.textures),
            'floors': list(self.textures[:NUM_FLOOR_ENTRIES]),
            'ceiling': self.ceiling,
            'doors': list(self.doors),
        }


def parse_texture_mapping(data: bytes) -> TextureMapping:
    """Parse a level's texture mapping block (missing data reads as texture 0)."""
    data = data or b''
    textures = []
    for i in range(NUM_TEXTURE_ENTRIES):
        offset = i * 2
        textures.append(struct.unpack_from('<H', data, offset)[0] if offset + 2 <= len(data) else 0)
    door_start = NUM_TEXTURE_ENTRIES * 2
    doors = [data[door_start + i] if door_start + i < len(data) else 0 for i in range(NUM_DOOR_ENTRIES)]
    return TextureMapping(textures=textures, doors=doors)
