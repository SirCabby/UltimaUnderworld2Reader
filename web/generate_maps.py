#!/usr/bin/env python3
"""
Generate clean map images from Ultima Underworld II level data.
These maps will have no annotations or text overlays.

One map is drawn per level, named after the level's slot in LEV.ARK
(world * 8 + level within the world): web/maps/level00.png (Britannia 1) to
web/maps/level72.png. Floors are colored by the terrain type TERRAIN.DAT gives
their T64.TR texture (water, lava, ice), found through the level's texture
mapping, instead of hardcoded texture indices.

The Ethereal Void (world 8) is drawn in its own dark theme, with every floor in
its texture's color: its regions and paths are told apart by color (red, yellow,
blue, purple, ...), which a plain floor color would hide.

Usage:
    python web/generate_maps.py [game_files]

game_files is the game's DATA folder or install folder (CD install), or GOG's
install folder or its game.gog. Default: Input/UW2
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from PIL import Image, ImageDraw, ImageStat
from src.parsers.level_parser import LevelParser, TileType
from src.parsers.palette_parser import PaletteParser
from src.parsers.terrain_parser import TerrainParser
from src.parsers.texture_parser import TextureParser
from src.parsers.texture_mapping import TextureMapping, parse_texture_mapping
from src.constants.levels import get_level_name, is_unused_level, world_of
from src.game_files import find_game_data, GameDataNotFound
from src.utils import save_png

# Configuration
TILE_SIZE = 10  # Pixels per tile
MAP_SIZE = 64   # 64x64 tiles
IMAGE_SIZE = TILE_SIZE * MAP_SIZE  # 640x640 pixels

# Secrets (illusory walls, secret doors) are drawn by the web viewer as interactive
# markers, so the maps leave them out. Set to True to draw them into the images.
DRAW_SECRETS = False

# Color scheme - dungeon theme
COLORS = {
    # Walls and solid areas
    TileType.SOLID: (40, 35, 30),        # Dark brown/gray for walls

    # Open/walkable areas
    TileType.OPEN: (120, 100, 80),       # Tan/brown for floors

    # Diagonal walls (half-open tiles)
    TileType.DIAG_SE: (90, 75, 60),      # Slightly darker
    TileType.DIAG_SW: (90, 75, 60),
    TileType.DIAG_NE: (90, 75, 60),
    TileType.DIAG_NW: (90, 75, 60),

    # Slopes
    TileType.SLOPE_N: (100, 85, 70),
    TileType.SLOPE_S: (100, 85, 70),
    TileType.SLOPE_E: (100, 85, 70),
    TileType.SLOPE_W: (100, 85, 70),

    # Special colors for features
    'water': (60, 80, 140),              # Blue for water
    'lava': (180, 60, 40),               # Red/orange for lava
    'ice': (150, 180, 200),              # Pale blue for ice
    'door': (100, 70, 50),               # Brown for doors
    'illusory_wall': (180, 140, 255),    # Light purple for illusory walls (Reveal spell targets)
    'secret_door': (255, 200, 100),      # Gold/yellow for secret doors
}

# The Ethereal Void (world 8, slots 64-71) - its floors take their texture's color
VOID_WORLD = 8
ETHEREAL_COLORS = {
    TileType.SOLID: (15, 10, 25),        # Deep void black
    TileType.OPEN: (35, 30, 50),         # Dark void base
    TileType.DIAG_SE: (30, 25, 45),
    TileType.DIAG_SW: (30, 25, 45),
    TileType.DIAG_NE: (30, 25, 45),
    TileType.DIAG_NW: (30, 25, 45),
    TileType.SLOPE_N: (40, 35, 55),      # Slightly lighter for slopes
    TileType.SLOPE_S: (40, 35, 55),
    TileType.SLOPE_E: (40, 35, 55),
    TileType.SLOPE_W: (40, 35, 55),
    'door': (100, 80, 140),
    'edge': (70, 64, 96),                # Edge highlight color
    'illusory_wall': (200, 160, 255),    # Light purple for illusory walls
    'secret_door': (255, 220, 120),      # Gold/yellow for secret doors
    'void_floor': (45, 40, 62),          # Added to near-black floor textures
}
# Floor textures darker than this (in every channel) would vanish against the
# void's walls; they are lifted by the void floor color
DARK_TEXTURE_LIMIT = 32


class TerrainClassifier:
    """
    Classifies floor textures as water, lava, ice or normal based on TERRAIN.DAT.
    """

    def __init__(self, terrain_parser: TerrainParser):
        self.terrain_parser = terrain_parser
        # Cache the T64.TR texture indices of each terrain
        self.water_textures = terrain_parser.get_water_textures()
        self.lava_textures = terrain_parser.get_lava_textures()
        self.ice_textures = terrain_parser.get_ice_textures()

    def get_terrain_type(self, texture_index: int) -> str:
        """
        Get terrain type for a T64.TR texture index.
        Returns: 'water', 'lava', 'ice', or 'normal'
        """
        if texture_index in self.lava_textures:
            return 'lava'
        if texture_index in self.water_textures:
            return 'water'
        if texture_index in self.ice_textures:
            return 'ice'
        return 'normal'


def load_texture_colors(data_dir: Path) -> Dict[int, Tuple[int, int, int]]:
    """The average color of every T64.TR texture (drawn with palette #0)."""
    pals_path = data_dir / "PALS.DAT"
    t64_path = data_dir / "T64.TR"
    if not pals_path.exists() or not t64_path.exists():
        print("  Warning: PALS.DAT or T64.TR not found, the Ethereal Void gets plain floors")
        return {}
    palette_parser = PaletteParser(pals_path)
    palette_parser.parse()
    palette = palette_parser.get_palette(0)
    texture_parser = TextureParser(t64_path)
    texture_parser.parse()
    colors = {}
    for index, texture in texture_parser.get_all_textures().items():
        image = texture_parser.texture_to_image(texture, palette)
        if image:
            colors[index] = tuple(int(v) for v in ImageStat.Stat(image.convert('RGB')).mean)
    return colors


def get_tile_color(tile, texture_mapping: TextureMapping,
                   terrain_classifier: TerrainClassifier,
                   texture_colors: Optional[Dict[int, Tuple[int, int, int]]] = None) -> tuple:
    """
    Determine the color for a tile based on its properties.

    texture_colors is given for the Ethereal Void: its floors take their texture's color.
    """
    color_scheme = ETHEREAL_COLORS if texture_colors is not None else COLORS
    base_color = color_scheme.get(tile.tile_type, color_scheme[TileType.SOLID])

    # Only apply floor textures to non-solid tiles
    if tile.tile_type != TileType.SOLID:
        # The tile's floor index (0-15) picks a T64.TR texture through the mapping
        texture_index = texture_mapping.floor(tile.floor_texture)

        if texture_colors is not None:
            color = texture_colors.get(texture_index)
            if color is None:
                color = base_color
            elif max(color) < DARK_TEXTURE_LIMIT:
                color = tuple(min(255, b + c) for b, c in zip(color_scheme['void_floor'], color))
            height_factor = 1.0 + (tile.floor_height - 8) * 0.04
            return tuple(min(255, max(0, int(c * height_factor))) for c in color)

        terrain_type = terrain_classifier.get_terrain_type(texture_index)
        if terrain_type in ('water', 'lava', 'ice'):
            return color_scheme[terrain_type]

        # Adjust brightness based on floor height for normal floors
        height_factor = 1.0 + (tile.floor_height - 8) * 0.02
        base_color = tuple(min(255, max(0, int(c * height_factor))) for c in base_color)

    return base_color


def draw_diagonal_tile(draw, x, y, tile_type, color, wall_color):
    """Draw a diagonal tile with the open portion filled."""
    px = x * TILE_SIZE
    py = y * TILE_SIZE

    # Fill base with wall color
    draw.rectangle([px, py, px + TILE_SIZE - 1, py + TILE_SIZE - 1], fill=wall_color)

    # Draw the open (walkable) portion
    if tile_type == TileType.DIAG_SE:
        # Open in south-east: triangle with vertices at (0,0), (SIZE,0), (SIZE,SIZE)
        points = [(px + TILE_SIZE, py), (px + TILE_SIZE, py + TILE_SIZE), (px, py + TILE_SIZE)]
        draw.polygon(points, fill=color)
    elif tile_type == TileType.DIAG_SW:
        # Open in south-west: triangle with vertices at (SIZE,0), (0,0), (0,SIZE)
        points = [(px, py), (px, py + TILE_SIZE), (px + TILE_SIZE, py + TILE_SIZE)]
        draw.polygon(points, fill=color)
    elif tile_type == TileType.DIAG_NE:
        # Open in north-east
        points = [(px, py), (px + TILE_SIZE, py), (px + TILE_SIZE, py + TILE_SIZE)]
        draw.polygon(points, fill=color)
    elif tile_type == TileType.DIAG_NW:
        # Open in north-west
        points = [(px, py), (px + TILE_SIZE, py), (px, py + TILE_SIZE)]
        draw.polygon(points, fill=color)


def generate_level_map(level, texture_mapping: TextureMapping,
                       terrain_classifier: TerrainClassifier,
                       texture_colors: Optional[Dict[int, Tuple[int, int, int]]] = None):
    """
    Generate a map image for a single level.

    texture_colors is given for the Ethereal Void, see get_tile_color().
    """
    is_ethereal = texture_colors is not None
    color_scheme = ETHEREAL_COLORS if is_ethereal else COLORS

    # Create image with wall color background
    img = Image.new('RGB', (IMAGE_SIZE, IMAGE_SIZE), color_scheme[TileType.SOLID])
    draw = ImageDraw.Draw(img)

    # Draw each tile
    # Note: Game coordinates have Y=0 at south (bottom), but image Y=0 is top
    # So we flip Y: image_y = (MAP_SIZE - 1 - game_y)
    for game_y in range(MAP_SIZE):
        for game_x in range(MAP_SIZE):
            tile = level.tiles[game_y][game_x]
            image_y = MAP_SIZE - 1 - game_y  # Flip Y for image coordinates

            color = get_tile_color(tile, texture_mapping, terrain_classifier, texture_colors)

            if tile.tile_type == TileType.SOLID:
                # Wall - already filled with background color
                continue
            elif tile.tile_type in {TileType.DIAG_SE, TileType.DIAG_SW,
                                    TileType.DIAG_NE, TileType.DIAG_NW}:
                # Diagonal tile
                draw_diagonal_tile(draw, game_x, image_y, tile.tile_type,
                                  color, color_scheme[TileType.SOLID])
            else:
                # Regular open or slope tile
                px = game_x * TILE_SIZE
                py = image_y * TILE_SIZE
                draw.rectangle([px, py, px + TILE_SIZE - 1, py + TILE_SIZE - 1], fill=color)

            # Add subtle door indicator if present
            if tile.has_door:
                px = game_x * TILE_SIZE
                py = image_y * TILE_SIZE
                # Draw a small marker
                draw.rectangle([px + 3, py + 3, px + TILE_SIZE - 4, py + TILE_SIZE - 4],
                              outline=color_scheme['door'], width=1)

    # For the ethereal realm, add edge highlighting to show elevation changes
    if is_ethereal:
        add_ethereal_edges(draw, level, color_scheme)

    return img


def add_ethereal_edges(draw, level, color_scheme):
    """
    Add edge highlighting to the ethereal realm map to show elevation changes.
    This makes the vast open spaces more readable by showing where heights differ.
    """
    edge_color = color_scheme['edge']

    for game_y in range(MAP_SIZE):
        for game_x in range(MAP_SIZE):
            tile = level.tiles[game_y][game_x]
            if tile.tile_type == TileType.SOLID:
                continue

            image_y = MAP_SIZE - 1 - game_y
            px = game_x * TILE_SIZE
            py = image_y * TILE_SIZE

            # Check for height differences with neighbors
            current_height = tile.floor_height

            # Check right neighbor
            if game_x < MAP_SIZE - 1:
                right_tile = level.tiles[game_y][game_x + 1]
                if right_tile.tile_type != TileType.SOLID:
                    height_diff = abs(current_height - right_tile.floor_height)
                    if height_diff >= 2:  # Significant height difference
                        draw.line([(px + TILE_SIZE - 1, py), (px + TILE_SIZE - 1, py + TILE_SIZE - 1)],
                                 fill=edge_color, width=1)

            # Check bottom neighbor (remember Y is flipped)
            if game_y > 0:
                bottom_tile = level.tiles[game_y - 1][game_x]
                if bottom_tile.tile_type != TileType.SOLID:
                    height_diff = abs(current_height - bottom_tile.floor_height)
                    if height_diff >= 2:
                        draw.line([(px, py + TILE_SIZE - 1), (px + TILE_SIZE - 1, py + TILE_SIZE - 1)],
                                 fill=edge_color, width=1)

            # Check for transition to solid (walls)
            # Right wall edge
            if game_x < MAP_SIZE - 1:
                right_tile = level.tiles[game_y][game_x + 1]
                if right_tile.tile_type == TileType.SOLID:
                    draw.line([(px + TILE_SIZE - 1, py), (px + TILE_SIZE - 1, py + TILE_SIZE - 1)],
                             fill=edge_color, width=2)

            # Top wall edge (in game coords)
            if game_y < MAP_SIZE - 1:
                top_tile = level.tiles[game_y + 1][game_x]
                if top_tile.tile_type == TileType.SOLID:
                    draw.line([(px, py), (px + TILE_SIZE - 1, py)],
                             fill=edge_color, width=2)


def draw_secrets(draw, level_slot: int, secrets: list):
    """
    Draw secret locations on the map.

    Marks illusory walls (Reveal spell targets) and secret doors with
    distinctive colored markers.
    """
    for secret in secrets:
        if secret.level != level_slot:
            continue

        game_x = secret.tile_x
        game_y = secret.tile_y
        image_y = MAP_SIZE - 1 - game_y  # Flip Y for image coordinates

        px = game_x * TILE_SIZE
        py = image_y * TILE_SIZE

        if secret.secret_type == 'illusory_wall':
            # Draw illusory wall marker - VERY BRIGHT colored tile with X pattern
            # Fill the tile with a bright background to make it unmissable
            bg_color = (200, 50, 200)  # Bright purple background
            draw.rectangle([px, py, px + TILE_SIZE - 1, py + TILE_SIZE - 1], fill=bg_color)

            # Draw an X pattern on top with white for contrast
            draw.line([(px + 1, py + 1), (px + TILE_SIZE - 2, py + TILE_SIZE - 2)],
                     fill=(255, 255, 255), width=2)
            draw.line([(px + TILE_SIZE - 2, py + 1), (px + 1, py + TILE_SIZE - 2)],
                     fill=(255, 255, 255), width=2)

            # Add bright border to make it even more visible
            draw.rectangle([px, py, px + TILE_SIZE - 1, py + TILE_SIZE - 1],
                          outline=(255, 255, 0), width=1)  # Yellow border
        elif secret.secret_type == 'secret_door':
            # Draw secret door marker - filled diamond shape with bright yellow
            color = (255, 255, 0)  # Bright yellow
            center_x = px + TILE_SIZE // 2
            center_y = py + TILE_SIZE // 2
            size = TILE_SIZE // 2 - 1  # Larger diamond
            points = [
                (center_x, center_y - size),      # Top
                (center_x + size, center_y),      # Right
                (center_x, center_y + size),      # Bottom
                (center_x - size, center_y),      # Left
            ]
            draw.polygon(points, outline=(255, 255, 255), fill=color)


def find_secrets(data_dir: Path) -> List:
    """
    The levels' secrets (illusory walls, secret doors, ...), keyed by level slot.

    Maps don't need them, so a failure here is only reported.
    """
    try:
        from src.extractors.secret_finder import SecretFinder
        secret_finder = SecretFinder(data_dir)
        secret_finder.analyze()
        return list(secret_finder.secrets)
    except Exception as e:
        print(f"  Warning: could not find secrets ({type(e).__name__}: {e}); continuing without them")
        return []


def main():
    """Generate all level maps."""
    script_dir = Path(__file__).parent
    project_root = script_dir.parent

    arg_parser = argparse.ArgumentParser(description="Generate level map images for the web viewer")
    arg_parser.add_argument(
        "data_path", nargs="?", default=project_root / "Input" / "UW2",
        help="Game files: the DATA folder or install folder (CD install), "
             "or GOG's install folder or its game.gog (default: Input/UW2)")
    args = arg_parser.parse_args()

    try:
        game_data = find_game_data(args.data_path)
    except GameDataNotFound as e:
        print(f"Error: {e}")
        sys.exit(1)
    print(f"Game files: {game_data}")

    with game_data.open() as data_dir:
        generate_maps(data_dir, script_dir / "maps")


def map_filename(level_slot: int) -> str:
    """A level's map image name, from its slot (level00.png ... level79.png)."""
    return f"level{level_slot:02d}.png"


def generate_maps(data_dir: Path, output_dir: Path):
    """Generate all level maps from the game files in data_dir."""
    lev_ark_path = data_dir / "LEV.ARK"
    terrain_path = data_dir / "TERRAIN.DAT"

    if not terrain_path.exists():
        print(f"Error: TERRAIN.DAT not found at {terrain_path}")
        sys.exit(1)

    # Create output directory
    output_dir.mkdir(exist_ok=True)

    # Parse terrain data for water/lava/ice classification
    print(f"Parsing terrain data from {terrain_path}...")
    terrain_parser = TerrainParser(terrain_path)
    terrain_parser.parse()
    terrain_classifier = TerrainClassifier(terrain_parser)

    print(f"  Water textures: {sorted(terrain_classifier.water_textures)}")
    print(f"  Lava textures: {sorted(terrain_classifier.lava_textures)}")
    print(f"  Ice textures: {sorted(terrain_classifier.ice_textures)}")

    # Texture colors for the Ethereal Void's floors
    texture_colors = load_texture_colors(data_dir)

    # Find secrets (illusory walls, secret doors, etc.)
    print("Finding secrets and illusory walls...")
    secrets = find_secrets(data_dir)
    if secrets:
        illusory_count = len([s for s in secrets if s.secret_type == 'illusory_wall'])
        secret_door_count = len([s for s in secrets if s.secret_type == 'secret_door'])
        print(f"  Found {illusory_count} illusory walls (Reveal spell targets)")
        print(f"  Found {secret_door_count} secret doors")

    # Parse level data (and, through its LEV.ARK, the texture mappings)
    print(f"Parsing level data from {lev_ark_path}...")
    level_parser = LevelParser(lev_ark_path)
    level_parser.parse()
    level_slots = [slot for slot in level_parser.get_level_numbers() if not is_unused_level(slot)]

    print(f"Generating maps for {len(level_slots)} levels...")

    written = set()
    for level_slot in level_slots:
        level = level_parser.get_level(level_slot)
        print(f"  {level_slot:2d} {get_level_name(level_slot)}...", end=" ")

        texture_mapping = parse_texture_mapping(level_parser.get_texture_mapping(level_slot))
        is_ethereal = world_of(level_slot) == VOID_WORLD and bool(texture_colors)
        img = generate_level_map(level, texture_mapping, terrain_classifier,
                                 texture_colors if is_ethereal else None)

        if DRAW_SECRETS:
            draw_secrets(ImageDraw.Draw(img), level_slot, secrets)

        # Save as PNG for better quality (left alone when the map hasn't changed)
        output_path = output_dir / map_filename(level_slot)
        written.add(output_path.name)
        if save_png(img, output_path):
            print(f"saved to {output_path}")
        else:
            print(f"unchanged: {output_path}")

    # Remove maps of levels that no longer exist (or older names)
    stale = [f for f in output_dir.glob("level*.png") if f.name not in written]
    for f in stale:
        try:
            f.unlink()
            print(f"  Removed {f.name} (no longer produced)")
        except OSError as e:
            print(f"  Warning: could not remove {f}: {e}")

    print("\nDone! Clean maps generated.")
    print("Note: These maps use the following color scheme:")
    print("  - Dark brown/gray: Walls")
    print("  - Tan/brown: Walkable floors (lighter = higher)")
    print("  - Blue: Water")
    print("  - Red/orange: Lava")
    print("  - Pale blue: Ice")
    print("  - The Ethereal Void (levels 64-71) uses a dark theme with each floor in its texture's color")
    print("  - Secrets (illusory walls, secret doors) are shown as interactive markers in the web viewer")


if __name__ == '__main__':
    main()
