#!/usr/bin/env python3
"""
LEV.ARK Structure Analyzer (Ultima Underworld II)

Lists the blocks of a UW2 LEV.ARK (the game's or a save game's) and checks them
against the expected layout: 320 blocks, 80 level slots x 4 block types
(level data, texture mapping, automap, map notes).

Usage:
    python -m src.tools.analyze_lev_ark [game files or LEV.ARK]

The argument is anything main.py accepts (default Input/UW2), a save game
folder, or a LEV.ARK file.
"""

import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.parsers.ark_parser import LevArkParser
from src.constants.levels import get_level_name
from src.tools.game_path import lev_ark_file

LEVEL_BLOCK_SIZE = 0x7E08
TEXTURE_MAPPING_SIZE = 0x86
CATEGORIES = (
    (0, "Level"),
    (80, "Texture"),
    (160, "Automap"),
    (240, "MapNote"),
)


def block_category(index: int) -> str:
    """Name a block by its category and level slot, e.g. "Texture 24 (Ice Caverns 1)"."""
    for start, name in reversed(CATEGORIES):
        if index >= start:
            slot = index - start
            if slot < 80:
                return f"{name} {slot} ({get_level_name(slot)})"
    return "OTHER"


def analyze_lev_ark(filepath: Path) -> LevArkParser:
    """Analyze LEV.ARK structure in detail."""
    print("=" * 78)
    print("LEV.ARK Structure Analysis (Ultima Underworld II)")
    print("=" * 78)
    print(f"File: {filepath}")
    print(f"Size: {filepath.stat().st_size:,} bytes")
    print()

    parser = LevArkParser(filepath)
    parser.parse()

    print(f"Total block slots declared: {parser.num_blocks} (expected 320)")
    print(f"Non-empty blocks found: {len(parser.blocks)}")
    print()

    for start, name in CATEGORIES:
        present = [i - start for i in range(start, start + 80) if i in parser.blocks]
        print(f"  {name + ' blocks':<16} ({start}-{start + 79}): {len(present)} level slots: {present}")
    print()

    print("Block Details:")
    print("-" * 78)
    print(f"{'Index':<6} {'Offset':<12} {'Disk':>7} {'Data':>7}  {'Packed':<10} Category")
    print("-" * 78)
    problems = []
    for idx in sorted(parser.blocks):
        block = parser.blocks[idx]
        packed = "compressed" if block.compressed else "raw"
        category = block_category(idx)
        print(f"{idx:<6} 0x{block.offset:08X}  {block.size:>7} {len(block.data):>7}  {packed:<10} {category}")
        if idx < 80 and len(block.data) != LEVEL_BLOCK_SIZE:
            problems.append(f"Block {idx}: level data is {len(block.data)} bytes, expected {LEVEL_BLOCK_SIZE}")
        if 80 <= idx < 160 and len(block.data) != TEXTURE_MAPPING_SIZE:
            problems.append(f"Block {idx}: texture mapping is {len(block.data)} bytes, expected {TEXTURE_MAPPING_SIZE}")
    print()

    if problems:
        print("WARNING:")
        for problem in problems:
            print(f"  {problem}")
    else:
        print("OK: every level block is 0x7E08 bytes and every texture mapping 0x86 bytes")
    print()
    return parser


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else "Input/UW2"
    with lev_ark_file(path) as filepath:
        try:
            analyze_lev_ark(filepath)
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
