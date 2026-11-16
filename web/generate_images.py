#!/usr/bin/env python3
"""
Extract object images from Ultima Underworld II game files for the web viewer.

This script extracts images from multiple sources:
- OBJECTS.GR: Object sprites (object_NNN.png, decimal object id), with the
  placeholder sprites of 3D objects and wall decals replaced by their TMOBJ.GR
  texture and buttons/switches (0x170-0x17F) by their TMFLAT.GR texture
- TMOBJ.GR: 3D object and wall decal textures (tmobj_NN.png: writings,
  gravestones, levers, paintings, etc.)
- T64.TR: Wall and floor textures (wall_NNN.png, decimal T64.TR index; for the
  special tmap objects and anything else textured from the levels' mappings)
- CRIT folder: Creature pictures (npc_XX.png, hex creature id)

Each source is extracted to a separate folder, and the JSON exporter maps
each object instance to the correct image based on its properties (flags, owner).

Run 'make extract' before 'make images' to generate web_map_data.json: object
images are then limited to the objects the levels use. Without it, every object
image is extracted.

Usage:
    python web/generate_images.py [game_files]

game_files is the game's DATA folder or install folder (CD install), or GOG's
install folder or its game.gog. Default: Input/UW2
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Set

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.extractors import ImageExtractor
from src.game_files import find_game_data, GameDataNotFound

# Default paths
DEFAULT_GAME_PATH = Path("Input/UW2")
WEB_IMAGES_DIR = Path("web/images/extracted/objects")
WEB_TMOBJ_DIR = Path("web/images/extracted/tmobj")
WEB_WALLS_DIR = Path("web/images/extracted/walls")
WEB_NPC_DIR = Path("web/images/extracted/npcs")
WEB_DATA_PATH = Path("web/data/web_map_data.json")


def collect_object_ids(entries: list, ids: Set[int]) -> None:
    """Add the object ids of web map entries and of everything they contain."""
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        if 'object_id' in entry:
            ids.add(entry['object_id'])
        collect_object_ids(entry.get('contents'), ids)
        collect_object_ids(entry.get('inventory'), ids)


def get_placed_object_ids() -> Optional[Set[int]]:
    """
    Get the set of object IDs that are actually used in the web viewer
    (None to extract every object image).
    """
    if not WEB_DATA_PATH.exists():
        print(f"  Note: {WEB_DATA_PATH} not found, extracting every object image")
        print("  (run 'make extract' first to limit them to the objects the levels use)")
        return None

    print("Reading web_map_data.json for object IDs used in web viewer...")

    try:
        with open(WEB_DATA_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        print(f"  Warning: could not read {WEB_DATA_PATH} ({e}), extracting every object image")
        return None

    levels = data.get('levels', [])
    if isinstance(levels, dict):
        levels = list(levels.values())

    placed_object_ids: Set[int] = set()
    for level in levels:
        if isinstance(level, dict):
            collect_object_ids(level.get('objects'), placed_object_ids)
            collect_object_ids(level.get('npcs'), placed_object_ids)

    if not placed_object_ids:
        print("  Warning: no objects found in web_map_data.json, extracting every object image")
        return None

    print(f"  Found {len(placed_object_ids)} unique object IDs used in web viewer")
    return placed_object_ids


def remove_stale_images(directory: Path, pattern: str, image_paths: dict):
    """
    Delete images matching pattern that this run didn't produce.

    Images are rewritten only when they change (they're committed for GitHub Pages),
    so old ones are removed afterwards instead of clearing the folder first.
    """
    keep = {Path(path).name for path in image_paths.values()}
    stale = [f for f in directory.glob(pattern) if f.name not in keep]
    for f in stale:
        try:
            f.unlink()
        except OSError as e:
            print(f"  Warning: could not remove {f}: {e}")
    if stale:
        print(f"  Removed {len(stale)} image{'s' if len(stale) != 1 else ''} no longer produced from {directory.name}/")


def main():
    """Extract object images for web viewer."""
    arg_parser = argparse.ArgumentParser(description="Extract object and NPC images for the web viewer")
    arg_parser.add_argument(
        "data_path", nargs="?", default=DEFAULT_GAME_PATH,
        help="Game files: the DATA folder or install folder (CD install), "
             "or GOG's install folder or its game.gog (default: Input/UW2)")
    args = arg_parser.parse_args()

    print("=" * 60)
    print("  Extracting Game Images for Web Viewer")
    print("=" * 60)
    print()

    try:
        game_data = find_game_data(args.data_path)
    except GameDataNotFound as e:
        print(f"Error: {e}")
        sys.exit(1)

    print(f"Game files: {game_data}")
    print()

    with game_data.open() as data_path:
        extract_images(data_path)

    print()


def extract_images(data_path: Path):
    """Extract the web viewer's images from the game files in data_path."""
    try:
        # Pre-scan level data to get placed object IDs
        placed_object_ids = get_placed_object_ids()
        print()

        image_extractor = ImageExtractor(data_path)

        # ========================================
        # 1. Extract OBJECTS.GR sprites
        # ========================================
        print("-" * 40)
        print("1. Extracting OBJECTS.GR sprites")
        print("   (placeholders replaced from TMOBJ.GR/TMFLAT.GR)")
        print("-" * 40)

        if image_extractor.extract():
            image_extractor.replace_placeholder_sprites()
            image_paths = image_extractor.save_images(WEB_IMAGES_DIR, object_ids_filter=placed_object_ids)
            remove_stale_images(WEB_IMAGES_DIR, "object_*.png", image_paths)
            print(f"  Extracted {len(image_paths)} object images")
        else:
            print("  Failed to extract OBJECTS.GR")
        print()

        # ========================================
        # 2. Extract TMOBJ.GR sprites
        # ========================================
        print("-" * 40)
        print("2. Extracting TMOBJ.GR textures")
        print("   (writings, gravestones, levers, paintings, etc.)")
        print("-" * 40)

        if image_extractor.extract_tmobj_images():
            tmobj_paths = image_extractor.save_tmobj_images(WEB_TMOBJ_DIR)
            remove_stale_images(WEB_TMOBJ_DIR, "tmobj_*.png", tmobj_paths)
            print(f"  Extracted {len(tmobj_paths)} TMOBJ textures")
        else:
            print("  Failed to extract TMOBJ.GR")
        print()

        # ========================================
        # 3. Extract T64.TR wall/floor textures
        # ========================================
        print("-" * 40)
        print("3. Extracting T64.TR wall and floor textures")
        print("   (for special tmap objects)")
        print("-" * 40)

        if image_extractor.extract_wall_textures():
            wall_paths = image_extractor.save_wall_textures(WEB_WALLS_DIR)
            remove_stale_images(WEB_WALLS_DIR, "wall_*.png", wall_paths)
            print(f"  Extracted {len(wall_paths)} textures")
        else:
            print("  Failed to extract T64.TR")
        print()

        # ========================================
        # 4. Extract CRIT creature pictures
        # ========================================
        print("-" * 40)
        print("4. Extracting CRIT creature pictures")
        print("   (critter/monster sprites)")
        print("-" * 40)

        if image_extractor.extract_npc_images():
            npc_paths = image_extractor.save_npc_images(WEB_NPC_DIR)
            remove_stale_images(WEB_NPC_DIR, "npc_*.png", npc_paths)
            print(f"  Extracted {len(npc_paths)} NPC images")
        else:
            print("  Failed to extract NPC images from CRIT folder")
        print()

        # ========================================
        # Summary
        # ========================================
        print("=" * 60)
        print("  Image Extraction Complete")
        print("=" * 60)
        print(f"  Objects: {WEB_IMAGES_DIR}")
        print(f"  TMOBJ:   {WEB_TMOBJ_DIR}")
        print(f"  Walls:   {WEB_WALLS_DIR}")
        print(f"  NPCs:    {WEB_NPC_DIR}")

    except Exception as e:
        print()
        print(f"Error during image extraction: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
