#!/usr/bin/env python3
"""
Ultima Underworld II Data Extraction Toolkit

A comprehensive toolkit to extract and analyze game data from
Ultima Underworld II: Labyrinth of Worlds.

Usage:
    python main.py <game_files> [output_folder]

<game_files> is the game's DATA folder or install folder (CD install), or GOG's
install folder or its game.gog (a CD image the files are read from).

Example:
    python main.py Input/UW2 Output
    python main.py Input/UW2 Output --xlsx  # Also generate Excel file
    python main.py "C:/GOG Games/Ultima Underworld 2" Output
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

from src.game_files import find_game_data, GameDataNotFound
from src.parsers import StringsParser, ObjectsParser, CommonObjectsParser, LevelParser, ConversationParser
from src.extractors import ItemExtractor, NPCExtractor, SpellExtractor, SecretFinder
from src.exporters import JsonExporter, XLSX_AVAILABLE
from src.constants import is_unused_level

if XLSX_AVAILABLE:
    from src.exporters import XlsxExporter


def print_header():
    """Print application header."""
    print("=" * 60)
    print("  Ultima Underworld II Data Extraction Toolkit")
    print("  Extracts comprehensive game data from UW2")
    print("=" * 60)
    print()


def extract_all(data_path: Path, output_path: Path, export_xlsx: bool = False) -> None:
    """Extract all game data and export to JSON (and optionally XLSX)."""
    
    print(f"Output folder: {output_path}")
    print()
    
    # Initialize exporter
    exporter = JsonExporter(output_path)
    
    # Storage for xlsx export
    extracted_data = {}
    
    # 1. Extract strings
    print("[1/8] Extracting game strings...")
    strings = StringsParser(data_path / "STRINGS.PAK")
    strings.parse()
    exporter.export_all_strings(strings)
    extracted_data['strings'] = strings
    print(f"       Extracted {len(strings.blocks)} string blocks")
    
    # 2. Extract items
    print("[2/8] Extracting items...")
    items = ItemExtractor(data_path)
    items.extract()
    exporter.export_items(items.item_types, items.placed_items)
    extracted_data['items'] = items
    print(f"       Found {len(items.item_types)} item types")
    print(f"       Found {len(items.placed_items)} placed objects")
    
    # 3. Extract NPCs
    print("[3/8] Extracting NPCs...")
    npcs = NPCExtractor(data_path)
    npcs.extract()
    exporter.export_npcs(npcs.npcs, npcs.npc_names)
    extracted_data['npcs'] = npcs
    print(f"       Found {len(npcs.npcs)} NPCs")
    
    # 4. Extract spells (UW2 has no mantras; the skills are exported with the spells)
    print("[4/8] Extracting spells...")
    spells = SpellExtractor(data_path)
    spells.extract()
    exporter.export_spells(
        spells.spells, 
        spells.mantras, 
        spells.get_rune_names(),
        spells.get_spell_runes()
    )
    extracted_data['spells'] = spells
    print(f"       Found {len(spells.spells)} spells")
    
    # 5. Extract conversations
    print("[5/8] Extracting conversations...")
    convs = ConversationParser(data_path / "CNV.ARK")
    convs.parse()
    exporter.export_conversations(convs.conversations, strings)
    extracted_data['conversations'] = convs
    print(f"       Found {len(convs.conversations)} conversations")
    
    # 6. Extract secrets
    print("[6/8] Finding secrets and traps...")
    secrets = SecretFinder(data_path)
    secrets.analyze()
    exporter.export_secrets(secrets.secrets)
    extracted_data['secrets'] = secrets
    summary = secrets.get_summary()
    print(f"       Found {summary['total']} secrets/traps")
    
    # 7. Export map data
    print("[7/8] Exporting map data...")
    levels = LevelParser(data_path / "LEV.ARK")
    levels.parse()
    # The game's levels: LEV.ARK also holds an unused copy of one (constants/levels.py)
    game_levels = {slot: level for slot, level in levels.levels.items() if not is_unused_level(slot)}
    exporter.export_map_data(game_levels)
    extracted_data['levels'] = levels
    print(f"       Exported data for {len(game_levels)} levels")
    
    # 8. Export web map viewer data
    print("[8/8] Exporting web map viewer data...")
    
    # Scan for existing images from all extracted sources
    # 1. OBJECTS.GR sprites (general objects)
    image_paths = {}
    web_images_dir = Path("web/images/extracted/objects")
    if web_images_dir.exists():
        for img_file in web_images_dir.glob("object_*.png"):
            try:
                obj_id_str = img_file.stem.replace("object_", "")
                obj_id = int(obj_id_str, 10)
                image_paths[obj_id] = f"images/extracted/objects/{img_file.name}"
            except ValueError:
                continue
    
    # 2. TMOBJ.GR textures (writings, gravestones, levers, etc.)
    tmobj_image_paths = {}
    web_tmobj_dir = Path("web/images/extracted/tmobj")
    if web_tmobj_dir.exists():
        for img_file in web_tmobj_dir.glob("tmobj_*.png"):
            try:
                idx_str = img_file.stem.replace("tmobj_", "")
                idx = int(idx_str, 10)
                tmobj_image_paths[idx] = f"images/extracted/tmobj/{img_file.name}"
            except ValueError:
                continue
    
    # 3. T64.TR wall and floor textures (for special tmap objects and bridges)
    wall_image_paths = {}
    web_walls_dir = Path("web/images/extracted/walls")
    if web_walls_dir.exists():
        for img_file in web_walls_dir.glob("wall_*.png"):
            try:
                idx_str = img_file.stem.replace("wall_", "")
                idx = int(idx_str, 10)
                wall_image_paths[idx] = f"images/extracted/walls/{img_file.name}"
            except ValueError:
                continue
    
    # 4. NPC images from the CRIT folder's critter animations
    npc_image_paths = {}
    web_npc_dir = Path("web/images/extracted/npcs")
    if web_npc_dir.exists():
        for img_file in web_npc_dir.glob("npc_*.png"):
            try:
                # npc_XX.png where XX is hex NPC ID
                npc_id_str = img_file.stem.replace("npc_", "")
                npc_id = int(npc_id_str, 16)
                npc_image_paths[npc_id] = f"images/extracted/npcs/{img_file.name}"
            except ValueError:
                continue
    
    web_map_path = exporter.export_web_map_data(
        placed_items=items.placed_items, 
        npcs=npcs.npcs, 
        npc_names=npcs.npc_names,
        item_types=items.item_types,
        levels=game_levels,
        strings_parser=strings,
        secrets=secrets.secrets,
        conversations=convs.conversations,
        image_paths=image_paths,
        npc_image_paths=npc_image_paths,
        door_image_paths=None,  # Not yet implemented
        tmobj_image_paths=tmobj_image_paths,
        wall_image_paths=wall_image_paths,
        lev_ark_path=data_path / "LEV.ARK"
    )
    print(f"       Exported web map data to {web_map_path.name}")
    
    # Export to xlsx if requested
    if export_xlsx:
        print()
        print("Generating Excel workbook...")
        export_to_xlsx(data_path, output_path, extracted_data)
    
    print()
    print("=" * 60)
    print("  Extraction Complete!")
    print("=" * 60)
    print()
    print("Generated files:")
    for f in sorted(output_path.glob("*.json")):
        size = f.stat().st_size
        print(f"  {f.name}: {size:,} bytes")
    
    if export_xlsx:
        for f in sorted(output_path.glob("*.xlsx")):
            size = f.stat().st_size
            print(f"  {f.name}: {size:,} bytes")
    
    print()
    print("Summary:")
    print(f"  - {len(items.item_types)} unique item types")
    print(f"  - {len(items.placed_items)} placed objects across {len(game_levels)} levels")
    print(f"  - {len(npcs.npcs)} NPCs with {len([n for n in npcs.npcs if n.conversation_slot > 0])} having conversations")
    print(f"  - {len(spells.spells)} spells in 8 circles")
    print(f"  - {len(convs.conversations)} conversation scripts")
    print(f"  - {summary['total']} triggers, traps, and secrets")


def export_to_xlsx(data_path: Path, output_path: Path, extracted_data: dict) -> None:
    """Export all extracted data to an Excel workbook."""
    if not XLSX_AVAILABLE:
        print("  Warning: openpyxl not installed, skipping xlsx export")
        print("  Install with: pip install openpyxl")
        return
    
    xlsx = XlsxExporter(output_path)
    
    items = extracted_data['items']
    npcs = extracted_data['npcs']
    spells = extracted_data['spells']
    secrets = extracted_data['secrets']
    convs = extracted_data['conversations']
    strings = extracted_data['strings']
    levels = extracted_data['levels']
    
    # Load parsers for detailed item info
    objects_parser = ObjectsParser(data_path / "OBJECTS.DAT")
    objects_parser.parse()
    
    common_parser = CommonObjectsParser(data_path / "COMOBJ.DAT")
    common_parser.parse()
    
    # Extract images for embedding in sheets
    print("  - Extracting images for Excel embedding...")
    try:
        from src.extractors import ImageExtractor
        image_extractor = ImageExtractor(data_path)
        
        # Extract object images
        image_extractor.extract()
        image_extractor.replace_placeholder_sprites()
        
        # Extract NPC images
        image_extractor.extract_npc_images()
        
        # Pass image extractor to xlsx exporter
        xlsx.set_image_extractor(image_extractor)
    except ImportError:
        print("    PIL/Pillow not available, Excel will not include images")
    except Exception as e:
        print(f"    Warning: Could not extract images: {e}")
    
    # Export all sheets
    print("  - Items sheet (with weights)...")
    xlsx.export_items(items.item_types, items.placed_items)
    
    print("  - Weapons sheet...")
    xlsx.export_weapons(items.item_types, objects_parser)
    
    print("  - Armor sheet...")
    xlsx.export_armor(items.item_types, objects_parser)
    
    print("  - Containers sheet (carryable only)...")
    xlsx.export_containers(items.item_types, objects_parser, common_parser)
    
    print("  - Food sheet (with nutrition values)...")
    xlsx.export_food(items.item_types, strings)
    
    print("  - Light Sources sheet (with spells)...")
    xlsx.export_light_sources(items.item_types, objects_parser, strings)
    
    print("  - NPCs sheet (with inventory)...")
    xlsx.export_npcs(npcs.npcs, npcs.npc_names, strings, levels)
    
    print("  - NPC Names sheet (filtered)...")
    xlsx.export_npc_names(npcs.npc_names, strings)
    
    print("  - Spells sheet (with descriptions and mana costs)...")
    xlsx.export_spells(spells.spells, spells.get_spell_runes())
    
    print("  - Runes sheet...")
    xlsx.export_runes(spells.get_rune_names())
    
    print("  - Skills sheet...")
    xlsx.export_skills()
    
    print("  - Conversations sheet (structured with NPC/Player distinction)...")
    xlsx.export_conversations_structured(convs.conversations, strings, npcs.npc_names)
    
    print("  - Placed Objects sheet (with descriptions and enchantments)...")
    xlsx.export_placed_objects(items.placed_items, items.item_types, strings, levels)
    
    print("  - Unused Items sheet...")
    xlsx.export_unused_items(items.item_types, items.placed_items, strings)
    
    filepath = xlsx.save()
    print(f"  Saved: {filepath}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Extract game data from Ultima Underworld II"
    )
    parser.add_argument(
        "data_path",
        help="Game files: the DATA folder or install folder (CD install), "
             "or GOG's install folder or its game.gog"
    )
    parser.add_argument(
        "output_path",
        nargs="?",
        default="Output",
        help="Output folder for extracted data (default: Output)"
    )
    parser.add_argument(
        "--xlsx", "-x",
        action="store_true",
        help="Also generate Excel workbook (.xlsx) with all data"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    
    args = parser.parse_args()
    
    print_header()
    
    output_path = Path(args.output_path)
    
    try:
        game_data = find_game_data(args.data_path)
    except GameDataNotFound as e:
        print(f"Error: {e}")
        sys.exit(1)
    print(f"Game files: {game_data}")
    
    if args.xlsx and not XLSX_AVAILABLE:
        print("Warning: --xlsx specified but openpyxl not installed")
        print("Install with: pip install openpyxl")
        print()
    
    try:
        with game_data.open() as data_path:
            extract_all(data_path, output_path, export_xlsx=args.xlsx)
    except Exception as e:
        print(f"\nError during extraction: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
