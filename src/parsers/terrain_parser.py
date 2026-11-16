"""
Terrain Parser for Ultima Underworld II TERRAIN.DAT

TERRAIN.DAT gives every texture in T64.TR (UW2's one texture file, used for walls
and floors alike) a terrain type: one Int16 per texture, 256 entries (0x200 bytes).
A level's tiles name their textures through its texture mapping, so look a tile's
texture up there first (TextureMapping.floor() / .wall()).

Low values mark special walls:
- 0x0000 = Normal (solid) wall or floor
- 0x0002 = Ankh mural (shrines)
- 0x0003 = Stairs up
- 0x0004 = Stairs down
- 0x0005 = Pipe
- 0x0006 = Grating
- 0x0007 = Drain
- 0x0008 = Chained-up princess
- 0x0009 = Window
- 0x000a = Tapestry
- 0x000b = Textured door

In UW2 the top two bits give a liquid or ice family; the bits below them tell
textures of a family apart:
- 0x40 family = water: 0x40 water and waterfalls, 0x48/0x50/0x58/0x60 other water
  (0x50 includes the Ethereal Void's purple fluid)
- 0x80 family = lava (lava floors and lavafalls)
- 0xC0 family = ice: 0xC0 ice, 0xC8 with a hole, 0xD8 cracked, 0xE8 smooth,
  0xF8 cracked ice floor

Values without a family bit also count as water with bit 0x10 and as lava with
bit 0x20 (the spec's basic types; UW2's file doesn't use them).
"""

import struct
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Dict, Optional, Set


class TerrainType(IntEnum):
    """Terrain values of special walls, and the UW2 liquid/ice families."""
    NORMAL = 0x0000
    ANKH_MURAL = 0x0002
    STAIRS_UP = 0x0003
    STAIRS_DOWN = 0x0004
    PIPE = 0x0005
    GRATING = 0x0006
    DRAIN = 0x0007
    CHAINED_PRINCESS = 0x0008
    WINDOW = 0x0009
    TAPESTRY = 0x000A
    TEXTURED_DOOR = 0x000B
    BASIC_WATER = 0x0010
    BASIC_LAVA = 0x0020
    WATER = 0x0040
    LAVA = 0x0080
    ICE = 0x00C0


FAMILY_MASK = 0x00C0

SPECIAL_TERRAIN_NAMES = {
    TerrainType.ANKH_MURAL: "ankh_mural",
    TerrainType.STAIRS_UP: "stairs_up",
    TerrainType.STAIRS_DOWN: "stairs_down",
    TerrainType.PIPE: "pipe",
    TerrainType.GRATING: "grating",
    TerrainType.DRAIN: "drain",
    TerrainType.CHAINED_PRINCESS: "chained_princess",
    TerrainType.WINDOW: "window",
    TerrainType.TAPESTRY: "tapestry",
    TerrainType.TEXTURED_DOOR: "textured_door",
}


@dataclass
class TerrainData:
    """Terrain data for a single texture."""
    texture_index: int
    raw_value: int

    @property
    def family(self) -> int:
        """The UW2 family bits (0x40 water, 0x80 lava, 0xC0 ice, 0 none)."""
        return self.raw_value & FAMILY_MASK

    @property
    def is_water(self) -> bool:
        """Water, waterfalls and other liquids (0x40 family, or the 0x10 bit)."""
        if self.family:
            return self.family == TerrainType.WATER
        return bool(self.raw_value & TerrainType.BASIC_WATER)

    @property
    def is_lava(self) -> bool:
        """Lava and lavafalls (0x80 family, or the 0x20 bit)."""
        if self.family:
            return self.family == TerrainType.LAVA
        return bool(self.raw_value & TerrainType.BASIC_LAVA)

    @property
    def is_ice(self) -> bool:
        """Ice (0xC0 family)."""
        return self.family == TerrainType.ICE

    @property
    def terrain_name(self) -> str:
        """A short name: "water", "lava", "ice", a special wall's name, or "normal"."""
        if self.is_water:
            return "water"
        if self.is_lava:
            return "lava"
        if self.is_ice:
            return "ice"
        return SPECIAL_TERRAIN_NAMES.get(self.raw_value, "normal")


class TerrainParser:
    """
    Parser for TERRAIN.DAT terrain type data (one entry per T64.TR texture).

    Usage:
        parser = TerrainParser("path/to/TERRAIN.DAT")
        parser.parse()

        # Check a floor tile's texture (a T64.TR index, from the level's texture mapping)
        if parser.is_water(mapping.floor(tile.floor_texture)):
            print("The tile is water")

        terrain = parser.get_terrain(177)
        print(f"Texture 177: {terrain.terrain_name}")   # lava
    """

    NUM_TEXTURES = 256

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        self.terrain: Dict[int, TerrainData] = {}
        self._parsed = False

    def parse(self) -> None:
        """Parse the TERRAIN.DAT file."""
        with open(self.filepath, 'rb') as f:
            data = f.read()

        self.terrain = {}
        for i in range(min(self.NUM_TEXTURES, len(data) // 2)):
            value = struct.unpack_from('<H', data, i * 2)[0]
            self.terrain[i] = TerrainData(texture_index=i, raw_value=value)

        self._parsed = True

    def get_terrain(self, texture_index: int) -> Optional[TerrainData]:
        """Get terrain data for a T64.TR texture index."""
        if not self._parsed:
            self.parse()
        return self.terrain.get(texture_index)

    def is_water(self, texture_index: int) -> bool:
        """Check if a texture is water."""
        terrain = self.get_terrain(texture_index)
        return terrain.is_water if terrain else False

    def is_lava(self, texture_index: int) -> bool:
        """Check if a texture is lava."""
        terrain = self.get_terrain(texture_index)
        return terrain.is_lava if terrain else False

    def is_ice(self, texture_index: int) -> bool:
        """Check if a texture is ice."""
        terrain = self.get_terrain(texture_index)
        return terrain.is_ice if terrain else False

    def get_water_textures(self) -> Set[int]:
        """All texture indices that are water."""
        if not self._parsed:
            self.parse()
        return {idx for idx, terrain in self.terrain.items() if terrain.is_water}

    def get_lava_textures(self) -> Set[int]:
        """All texture indices that are lava."""
        if not self._parsed:
            self.parse()
        return {idx for idx, terrain in self.terrain.items() if terrain.is_lava}

    def get_ice_textures(self) -> Set[int]:
        """All texture indices that are ice."""
        if not self._parsed:
            self.parse()
        return {idx for idx, terrain in self.terrain.items() if terrain.is_ice}

    def dump_terrain_info(self) -> str:
        """Return a summary of terrain types found."""
        if not self._parsed:
            self.parse()

        lines = [
            "TERRAIN.DAT Summary",
            "=" * 50,
            "",
            "Textures with special terrain:",
        ]

        for idx, terrain in sorted(self.terrain.items()):
            if terrain.raw_value != 0:
                lines.append(f"  Texture {idx:3d}: 0x{terrain.raw_value:04X} ({terrain.terrain_name})")

        return '\n'.join(lines)


def main():
    """Test the terrain parser."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python terrain_parser.py <path_to_TERRAIN.DAT>")
        sys.exit(1)

    parser = TerrainParser(sys.argv[1])
    parser.parse()

    print(parser.dump_terrain_info())

    print("\n" + "=" * 50)
    print("Water textures:", sorted(parser.get_water_textures()))
    print("Lava textures:", sorted(parser.get_lava_textures()))
    print("Ice textures:", sorted(parser.get_ice_textures()))


if __name__ == '__main__':
    main()
