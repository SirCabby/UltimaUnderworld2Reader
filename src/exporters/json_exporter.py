"""
JSON Exporter for Ultima Underworld II extracted data.

Exports all extracted game data to JSON files.
"""

import json
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


def _same_apart_from_generated_time(path_a: Path, path_b: Path) -> bool:
    """Whether two exported JSON files hold the same data, apart from metadata.generated."""
    def load(path: Path):
        data = json.loads(path.read_text(encoding='utf-8'))
        data.get('metadata', {}).pop('generated', None)
        return data
    try:
        return load(path_a) == load(path_b)
    except (OSError, ValueError, AttributeError):
        return False


class JsonExporter:
    """
    Exports game data to JSON files.
    
    Usage:
        exporter = JsonExporter("output_folder")
        exporter.export_items(item_types, placed_items)
        exporter.export_npcs(npcs)
        exporter.export_spells(spells, mantras)
        exporter.export_secrets(secrets)
    """
    
    def __init__(self, output_path: str | Path):
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
    
    def _write_json(self, filename: str, data: Any) -> Path:
        """Write data to a JSON file."""
        filepath = self.output_path / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return filepath
    
    def export_items(self, item_types: Dict, placed_items: List, image_paths: Dict[int, str] = None) -> None:
        """Export item data."""
        # Export item types
        items_list = []
        for item in item_types.values():
            item_dict = item.to_dict()
            # Add image path if available
            if image_paths and item.item_id in image_paths:
                item_dict['image_path'] = image_paths[item.item_id]
            items_list.append(item_dict)
        
        types_data = {
            'metadata': {
                'type': 'item_types',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'count': len(item_types)
            },
            'items': items_list
        }
        self._write_json('items.json', types_data)
        
        # Export placed items
        placed_data = {
            'metadata': {
                'type': 'placed_objects',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'count': len(placed_items)
            },
            'objects': [item.to_dict() for item in placed_items]
        }
        self._write_json('placed_objects.json', placed_data)
    
    def export_npcs(self, npcs: List, npc_names: Dict = None) -> None:
        """Export NPC data."""
        npc_data = {
            'metadata': {
                'type': 'npcs',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'count': len(npcs)
            },
            'npc_names': npc_names or {},
            'npcs': [npc.to_dict() for npc in npcs]
        }
        self._write_json('npcs.json', npc_data)
    
    def export_spells(self, spells: List, mantras: List, runes: Dict, spell_runes: Dict) -> None:
        """Export spell data, with the skills (UW2 has no mantras)."""
        from ..constants import SKILLS, ATTRIBUTE_NAMES
        spell_data = {
            'metadata': {
                'type': 'magic',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat()
            },
            'runes': runes,
            'spell_runes': spell_runes,
            'spells': [s.to_dict() for s in spells],
            'mantras': [m.to_dict() for m in mantras],
            'skills': [
                {'name': name, 'attribute': attr, 'attribute_name': ATTRIBUTE_NAMES.get(attr, attr),
                 'description': desc}
                for name, attr, desc in SKILLS
            ],
        }
        self._write_json('spells.json', spell_data)
    
    def export_secrets(self, secrets: List) -> None:
        """Export secrets data."""
        secrets_data = {
            'metadata': {
                'type': 'secrets',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'count': len(secrets)
            },
            'secrets': [s.to_dict() for s in secrets]
        }
        self._write_json('secrets.json', secrets_data)
    
    def export_conversations(self, conversations: Dict, strings_parser) -> None:
        """Export conversation data."""
        conv_data = {
            'metadata': {
                'type': 'conversations',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'count': len(conversations)
            },
            'conversations': []
        }
        
        for slot, conv in conversations.items():
            # Get dialogue strings from the conversation's string block
            strings = strings_parser.get_block(conv.string_block) or []
            
            conv_entry = {
                'slot': slot,
                'string_block': conv.string_block,
                'num_variables': conv.num_variables,
                'imports': [
                    {
                        'name': imp.name,
                        'id': imp.id_or_addr,
                        'is_function': imp.is_function
                    }
                    for imp in conv.imports
                ],
                'code_size': len(conv.code),
                'strings': strings[:50]  # First 50 strings
            }
            conv_data['conversations'].append(conv_entry)
        
        self._write_json('conversations.json', conv_data)
    
    def export_map_data(self, levels: Dict) -> None:
        """Export map/level data."""
        map_data = {
            'metadata': {
                'type': 'maps',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'levels': len(levels)
            },
            'levels': []
        }
        
        for level_num, level in levels.items():
            # Summarize tile types
            tile_counts = {}
            for row in level.tiles:
                for tile in row:
                    tt = tile.tile_type.name
                    tile_counts[tt] = tile_counts.get(tt, 0) + 1
            
            from ..constants import describe_level
            level_entry = {
                'level': level_num,
                'name': describe_level(level_num)['name'],
                'world': describe_level(level_num)['world_name'],
                'size': '64x64',
                'tile_counts': tile_counts,
                'object_count': len(level.objects),
                'mobile_count': len(level.mobile_objects),
                'static_count': len(level.static_objects),
                'npc_count': len(level.get_all_npcs())
            }
            map_data['levels'].append(level_entry)
        
        self._write_json('map_data.json', map_data)
    
    def export_all_strings(self, strings_parser) -> None:
        """Export all game strings."""
        all_blocks = strings_parser.get_all_blocks()
        
        strings_data = {
            'metadata': {
                'type': 'strings',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'block_count': len(all_blocks)
            },
            'blocks': {}
        }
        
        block_names = {
            1: 'ui',
            2: 'chargen',
            3: 'books_scrolls',
            4: 'object_names',
            5: 'object_conditions',
            6: 'spell_names',
            7: 'npc_names',
            8: 'wall_text',
            9: 'trap_messages',
            10: 'wall_floor_desc',
            24: 'debug'
        }

        for block_num, strings in all_blocks.items():
            block_name = block_names.get(block_num, f'block_{block_num}')
            if block_num >= 0x0E00:
                block_name = f'conversation_{block_num:04X}'
            elif block_num >= 0x0C00:
                block_name = f'cutscene_{block_num:04X}'

            strings_data['blocks'][str(block_num)] = {
                'name': block_name,
                'count': len(strings),
                'strings': strings
            }
        
        self._write_json('strings.json', strings_data)

    def export_web_map_data(self, placed_items: List, npcs: List, npc_names: Dict, 
                            item_types: Dict = None, levels: Dict = None,
                            strings_parser = None, secrets: List = None,
                            conversations: Dict = None, image_paths: Dict[int, str] = None,
                            npc_image_paths: Dict[int, str] = None,
                            door_image_paths: Dict[int, str] = None,
                            tmobj_image_paths: Dict[int, str] = None,
                            wall_image_paths: Dict[int, str] = None,
                            lev_ark_path: Path = None) -> Path:
        """Export optimized data for the interactive web map viewer.
        
        Creates a single JSON file with all placed objects and NPCs,
        filtered to exclude template objects (those at tile 0,0).
        
        Args:
            placed_items: List of placed GameObjectInfo objects
            npcs: List of NPCInfo objects
            npc_names: Dict mapping conversation slots to NPC names
            item_types: Dict of ItemInfo objects for looking up item names
            levels: Dict of Level objects for following container chains
            strings_parser: StringsParser for looking up text (books, scrolls, keys, spells)
            secrets: List of Secret objects (illusory walls, secret doors, etc.)
            conversations: Dict of conversation slot -> Conversation (to verify dialogue exists)
            image_paths: Dict mapping object_id -> image_path for object images
            npc_image_paths: Dict mapping npc_object_id -> image_path for NPC images
            door_image_paths: Dict mapping door_texture_idx -> image_path for door images
            tmobj_image_paths: Dict mapping tmobj_sprite_idx -> image_path for TMOBJ images
            wall_image_paths: Dict mapping wall_texture_idx -> image_path for wall textures
            lev_ark_path: LEV.ARK to read the levels' texture mappings from (for tmap object wall textures)
        """
        from ..constants import SPELL_DESCRIPTIONS, SPECIAL_WANDS, QUEST_BOOK_TEXT_INDICES
        from ..resolvers.enchantment_resolver import (
            describe_item_effect,
            describe_potion,
            get_wand_spell_and_charges as resolve_wand_spell_and_charges,
        )
        import struct

        # Get string blocks for rich descriptions
        block3 = strings_parser.get_block(3) or [] if strings_parser else []  # Book/scroll text
        block4 = strings_parser.get_block(4) or [] if strings_parser else []  # Object names
        block5 = strings_parser.get_block(5) or [] if strings_parser else []  # Quality descriptions
        spell_names_list = strings_parser.get_block(6) or [] if strings_parser else []
        block8 = strings_parser.get_block(8) or [] if strings_parser else []  # Wall/sign text (for writing/gravestones)
        block9 = strings_parser.get_block(9) or [] if strings_parser else []  # Trap messages
        
        # Load texture mapping tables for each level (needed for tmap object wall textures)
        # The texture mapping maps a level's texture indices to T64.TR textures
        texture_mappings = {}  # level_num -> list of T64.TR indices (64 entries)
        try:
            from ..parsers.ark_parser import LevArkParser
            from ..parsers.texture_mapping import parse_texture_mapping
            
            if lev_ark_path:
                ark = LevArkParser(lev_ark_path)
                ark.parse()
                for level_num in ark.get_level_numbers():
                    tex_data = ark.get_texture_mapping(level_num)
                    if tex_data:
                        texture_mappings[level_num] = parse_texture_mapping(tex_data).textures
        except Exception as e:
            # If texture mapping loading fails, tmap objects will fall back to OBJECTS.GR
            print(f"       Warning: could not read texture mappings from {lev_ark_path}: {e}")
        
        # Build spell names dict for lookups
        spell_names = {}
        for i, name in enumerate(spell_names_list):
            if name and name.strip():
                spell_names[i] = name.strip()

        def level_objects(level_num: int) -> dict:
            """Raw level objects by index, used to follow links (empty if levels weren't passed)."""
            level = levels.get(level_num) if levels else None
            return level.objects if level else {}

        def get_wand_spell_and_charges(item, level_num: int) -> tuple[str, int]:
            """
            Resolve wand spell name and remaining charges.

            Wands (0x98-0x9B) link to a spell object (0x120) whose quality is the
            charges left; see enchantment_resolver for the decoding.
            """
            return resolve_wand_spell_and_charges(item, level_objects(level_num), spell_names)

        def get_item_description(item, object_id: int, is_enchanted: bool, is_quantity: bool, 
                                 quantity: int, quality: int, owner: int,
                                 special_link: int, level_num: int) -> str:
            """Get item description based on type (books, scrolls, keys, wands, etc.).
            
            Note: Spell scrolls (enchanted books/scrolls) don't have readable text -
            they cast spells instead. Only non-enchanted books/scrolls have readable content.
            """
            link_value = quantity if is_quantity else special_link
            
            # Keys (0x102-0x10E) and the lockpick (0x101)
            if 0x101 <= object_id <= 0x10E:
                if owner > 0:
                    desc_idx = 100 + owner
                    if desc_idx < len(block5) and block5[desc_idx]:
                        return block5[desc_idx].strip()
                if object_id == 0x101:
                    return "A lockpick"
                return ""
            
            # Books (0x130-0x133, 0x138) and scrolls (0x134-0x137) - only readable if NOT
            # enchanted (spell scrolls don't have text)
            if 0x130 <= object_id <= 0x138:
                if is_enchanted:
                    return ""
                if is_quantity and link_value >= 512:
                    text_idx = link_value - 512
                    if text_idx < len(block3) and block3[text_idx]:
                        return block3[text_idx].strip()
                return ""
            
            # Writing (0x166) and Gravestone (0x165) - use quantity or special_link offset by 512 as index into block 8 (wall/sign text)
            # Writing/gravestones can have is_quantity=True with quantity >= 512, or is_quantity=False with special_link >= 512
            if object_id in (0x165, 0x166):
                if link_value > 0 and link_value >= 512:
                    # Offset by 512 to get actual index into block 8 (wall/sign text, not block 3)
                    text_idx = link_value - 512
                    if text_idx >= 0 and text_idx < len(block8):
                        desc = block8[text_idx]
                        if desc and desc.strip():
                            return desc.strip()
                return ""
            
            # Wands (0x98-0x9B)
            if 0x98 <= object_id <= 0x9B:
                # Check for special wands with unique spells or incorrect mappings first
                from ..constants import get_special_wand_info
                tile_x = getattr(item, 'tile_x', 0)
                tile_y = getattr(item, 'tile_y', 0)
                special_wand = get_special_wand_info(level_num, tile_x, tile_y)
                spell, charges = get_wand_spell_and_charges(item, level_num)
                if special_wand:
                    return f"{special_wand['name']} ({charges} charges)"
                if spell:
                    return f"Wand of {spell}"
                # If spell can't be resolved, at least show charges.
                return f"Wand ({charges} charges)"

            # Map (0x13A) and pieces of maps (0x139)
            if object_id == 0x13A:
                return "Shows explored areas"
            if object_id == 0x139:
                return "A piece of a map"

            # Potions (0xE1-0xE7): any colour can hold any spell, or be poisoned
            if 0xE1 <= object_id <= 0xE7:
                return describe_potion(item, level_objects(level_num), spell_names)

            # Coins
            if object_id == 0xA0:
                if is_quantity:
                    return f"{quantity} gold pieces"
                return "Gold coin"
            
            # Arrows/bolts - show stack count
            if object_id in (0x10, 0x11, 0x12):
                if is_quantity and quantity > 1:
                    return f"Stack of {quantity}"
                return ""
            
            # Switches (0x170-0x17F), the lever 0x161 and switch 0x162 - follow link chain to describe effect
            if (0x170 <= object_id <= 0x17F) or object_id in (0x161, 0x162):
                from ..constants.switches import describe_switch_effect
                from ..constants.traps import is_trap, is_trigger
                
                # Get switch coordinates for finding nearby doors
                switch_x = getattr(item, 'tile_x', 0)
                switch_y = getattr(item, 'tile_y', 0)
                
                # Switches link to triggers which link to traps
                # Chain: Switch -> Trigger -> Trap -> Effect
                if special_link > 0 and levels:
                    level = levels.get(level_num)
                    if level and special_link in level.objects:
                        target = level.objects[special_link]
                        
                        # Check if switch links directly to a trigger
                        if is_trigger(target.item_id):
                            # Follow trigger to its trap
                            trap_link = target.quantity_or_link
                            if trap_link > 0 and trap_link in level.objects:
                                trap_obj = level.objects[trap_link]
                                if is_trap(trap_obj.item_id):
                                    # Get target object for create_object_trap
                                    target_obj = None
                                    target_link = trap_obj.quantity_or_link if not trap_obj.is_quantity else 0
                                    if target_link > 0 and target_link in level.objects:
                                        target_obj = level.objects[target_link]
                                    
                                    return describe_switch_effect(
                                        trap_obj.item_id, trap_obj.quality, trap_obj.owner,
                                        target.quality, target.owner, level_num,
                                        block4, target_obj,
                                        switch_x, switch_y, level.objects,
                                        trap_messages=block9,
                                        spell_names=spell_names_list,
                                        trap=trap_obj
                                    )
                            return ""
                        
                        # Check if switch links directly to a trap
                        elif is_trap(target.item_id):
                            # Get target object for delete_object_trap or create_object_trap
                            target_obj = None
                            target_link = target.quantity_or_link if not target.is_quantity else 0
                            if target_link > 0 and target_link in level.objects:
                                target_obj = level.objects[target_link]
                            
                            return describe_switch_effect(
                                target.item_id, target.quality, target.owner,
                                target.tile_x, target.tile_y, level_num,
                                block4, target_obj,
                                switch_x, switch_y, level.objects,
                                trap_messages=block9,
                                spell_names=spell_names_list,
                                trap=target
                            )
                
                return ""
            
            # Traps (0x180-0x19F) - use detailed descriptions
            if 0x180 <= object_id <= 0x19F:
                from ..constants.traps import describe_trap_effect
                # Get level objects for following links
                level_objs = None
                if levels:
                    level = levels.get(level_num)
                    if level:
                        level_objs = level.objects
                
                return describe_trap_effect(
                    object_id, quality, owner, 
                    getattr(item, 'z_pos', 0) if hasattr(item, 'z_pos') else item.to_dict().get('position', {}).get('z', 0),
                    getattr(item, 'tile_x', 0), getattr(item, 'tile_y', 0),
                    level_num,
                    is_quantity=is_quantity,
                    quantity_or_link=special_link if not is_quantity else quantity,
                    level_objects=level_objs,
                    object_names=block4,
                    trap_messages=block9,
                    spell_names=spell_names_list,
                    heading=getattr(item, 'heading', 0),
                    x_pos=getattr(item, 'x_pos', 0),
                    y_pos=getattr(item, 'y_pos', 0),
                )
            
            # Triggers (0x1A0-0x1BF) - show what trap they link to
            if 0x1A0 <= object_id <= 0x1BF:
                from ..constants.traps import get_trigger_name, describe_trap_effect, is_trap
                
                # Check if trigger links to a trap
                # Note: For triggers, special_link is always the trap link
                # (is_quantity flag doesn't apply to triggers the same way)
                if special_link > 0 and levels:
                    level = levels.get(level_num)
                    if level and special_link in level.objects:
                        target = level.objects[special_link]
                        if is_trap(target.item_id):
                            # Traps linked from triggers are usually templates at (0,0):
                            # the trigger's target tile (quality, owner) is where they act
                            trigger_x = getattr(item, 'tile_x', 0)
                            trigger_y = getattr(item, 'tile_y', 0)
                            use_x = target.tile_x if target.tile_x > 0 else (quality or trigger_x)
                            use_y = target.tile_y if target.tile_y > 0 else (owner or trigger_y)
                            effect = describe_trap_effect(
                                target.item_id, target.quality, target.owner,
                                target.z_pos, use_x, use_y,
                                level_num,
                                is_quantity=target.is_quantity,
                                quantity_or_link=target.quantity_or_link,
                                level_objects=level.objects,
                                object_names=block4,
                                trap_messages=block9,
                                spell_names=spell_names_list,
                                heading=target.heading,
                                x_pos=target.x_pos,
                                y_pos=target.y_pos,
                            )
                            # Return just the effect description without trap type prefix
                            return effect
                
                # For move_trigger with no linked trap, show destination
                if object_id in (0x1A0, 0x1B0):
                    return f"Move to ({quality}, {owner})"
                return ""
            
            return ""
        
        # Object types whose enchanted flag the browser's save parser trusts
        # (ENCHANTABLE_RANGES in web/js/save-parser.js): the base export marks the
        # same objects, so the save comparison doesn't flag them as changed
        ENCHANTABLE_RANGES = ((0x000, 0x01F), (0x020, 0x03F), (0x098, 0x09B), (0x0A0, 0x0AF), (0x130, 0x138))
        
        def has_enchanted_flag(item, level_num: int) -> bool:
            """Whether the object's enchanted flag is set, for the types the save parser checks."""
            if not any(low <= item.object_id <= high for low, high in ENCHANTABLE_RANGES):
                return False
            raw = level_objects(level_num).get(item.index)
            return bool(raw.is_enchanted) if raw is not None else bool(item.is_enchanted)
        
        def get_item_effect(item, level_num: int) -> str:
            """Get enchantment/effect description for an item (see enchantment_resolver)."""
            return describe_item_effect(item, level_objects(level_num), spell_names)
        
        # OBJECTS.GR draws these as text placeholders ("be d", "ge m", "Force FIELD"):
        # the bed, the large blackrock gem and the force field get no image
        PLACEHOLDER_SPRITE_IDS = {0x167, 0x168, 0x16D}
        
        # Category mapping for objects - maps base/detailed categories to web categories
        category_map = {
            # Weapons
            'melee_weapon': 'weapons',
            'ranged_weapon': 'weapons',
            # Armor
            'armor': 'armor',
            # Containers - portable (bags, packs) vs static (barrels, chests)
            'container': 'containers',
            'storage': 'storage',
            # Keys
            'key': 'keys',
            # Consumables
            'food': 'food',
            'drink': 'food',
            'potion': 'potions',
            # Books & Scrolls - combined into single category
            'scroll': 'books_scrolls',
            'book': 'books_scrolls',
            'books_scrolls': 'books_scrolls',
            'readable_scroll': 'books_scrolls',
            'readable_book': 'books_scrolls',
            'quest_book': 'quest',
            'spell_scroll': 'spell_scrolls',
            'map': 'books_scrolls',  # Maps shown with books & scrolls
            # Light sources
            'light_source': 'light',
            # Runes
            'rune': 'runes',
            # Wands
            'wand': 'wands',
            'broken_wand': 'misc',  # Broken wands can't cast spells, not magical
            'spell': 'misc',  # Internal spell objects
            # Treasure
            'treasure': 'treasure',
            # Doors - split by type
            'door': 'doors_unlocked',
            'door_locked': 'doors_locked',
            'door_unlocked': 'doors_unlocked',
            'secret_door': 'secret_doors',
            'portcullis': 'doors_unlocked',  # Unlocked portcullis = unlocked door
            'portcullis_locked': 'doors_locked',
            'open_portcullis': 'doors_unlocked',
            'moongate': 'moongates',
            # Traps & Triggers
            'trap': 'traps',
            'trigger': 'triggers',
            # Special objects
            'special_tmap': 'texture_objects',
            'switch': 'switches',
            'furniture': 'furniture',
            'shrine': 'shrines',
            'boulder': 'boulders',
            'decal': 'scenery',
            'painting': 'paintings',
            'force_field': 'force_fields',
            'bridge': 'bridges',
            'gravestones': 'gravestones',
            'writings': 'writings',
            'scenery': 'scenery',
            'useless_item': 'useless_item',
            'animation': 'animations',
            # Quest & misc
            'quest_item': 'quest',
            'misc_item': 'misc',
        }
        
        # Build index lookup for items by level and index
        items_by_level_index = {}
        creature_type_by_level_index = {}
        
        for item in placed_items:
            level = item.level
            index = item.index
            if level not in items_by_level_index:
                items_by_level_index[level] = {}
                creature_type_by_level_index[level] = {}
            items_by_level_index[level][index] = item
            
            # Store creature type name for NPCs
            if 0x40 <= item.object_id <= 0x7F:
                creature_type_by_level_index[level][index] = item.name or ""
        
        def get_item_name(obj_id: int) -> str:
            """Get item name from item_types if available."""
            if item_types and obj_id in item_types:
                return item_types[obj_id].name
            return ""
        
        def get_item_stats(obj_id: int) -> dict:
            """Get item stats (damage, weight, protection, durability, nutrition) from item_types if available."""
            from ..constants import FOOD_NUTRITION, FOOD_IDS
            
            stats = {}
            if item_types and obj_id in item_types:
                item_type = item_types[obj_id]
                
                # Add weapon damage and durability for melee weapons (0x00-0x0F)
                if obj_id <= 0x0F and item_type.properties:
                    props = item_type.properties
                    if 'slash_damage' in props:
                        stats['slash_damage'] = props['slash_damage']
                    if 'bash_damage' in props:
                        stats['bash_damage'] = props['bash_damage']
                    if 'stab_damage' in props:
                        stats['stab_damage'] = props['stab_damage']
                    if 'durability' in props:
                        stats['durability'] = props['durability']
                
                # Add durability for ranged weapons (0x10-0x1F)
                if 0x10 <= obj_id <= 0x1F and item_type.properties:
                    props = item_type.properties
                    if 'durability' in props:
                        stats['durability'] = props['durability']
                
                # Add armor stats for armor items (0x20-0x3F)
                if 0x20 <= obj_id <= 0x3F and item_type.properties:
                    props = item_type.properties
                    if 'protection' in props:
                        stats['protection'] = props['protection']
                    if 'durability' in props:
                        stats['durability'] = props['durability']
                
                # Add container capacity for containers (0x80-0x8F)
                if 0x80 <= obj_id <= 0x8F and item_type.properties:
                    props = item_type.properties
                    if 'capacity' in props:
                        stats['capacity'] = props['capacity']
                    if 'accepts' in props:
                        stats['accepts'] = props['accepts']
                
                # Add nutrition for food items (OBJECTS.DAT's food table)
                if obj_id in FOOD_IDS:
                    nutrition = FOOD_NUTRITION.get(obj_id)
                    if nutrition is not None:
                        stats['nutrition'] = nutrition
                
                # Add weight for all items that have mass > 0
                if item_type.mass > 0:
                    stats['weight'] = item_type.mass / 10.0  # Convert to stones
            
            return stats
        
        def is_valid_npc_name(name: str) -> bool:
            """Check if an NPC name is valid (a real name, not empty)."""
            return bool(name and name.strip())
        
        # Ownership: an item's owner field is the race of the creatures it belongs
        # to (OBJECTS.DAT creature table byte 9); string block 1, 370 + race, names
        # the race (" a human"). Only item types that COMOBJ.DAT allows to have an
        # owner show it.
        from ..constants import RACE_NAME_STRING_BASE
        block1 = strings_parser.get_block(1) or [] if strings_parser else []
        plural_by_singular = {}
        for type_id in range(0x40, 0x80):
            raw_name = block4[type_id] if type_id < len(block4) else ''
            if '&' in raw_name:
                singular, plural = raw_name.split('&', 1)
                plural_by_singular[singular.split('_', 1)[-1].strip().lower()] = plural.strip()
        
        def pluralize(name: str) -> str:
            lower = name.lower()
            if lower in plural_by_singular:
                return plural_by_singular[lower]
            if ' of ' in name:  # "denizen of the area" -> "denizens of the area"
                head, tail = name.split(' of ', 1)
                return f"{pluralize(head)} of {tail}"
            if lower.endswith('y') and not lower.endswith(('ay', 'ey', 'oy', 'uy')):
                return name[:-1] + 'ies'
            if lower.endswith(('s', 'sh', 'ch', 'x')):
                return name + 'es'
            return name + 's'
        
        # The race names run from string 370 (race 0, "a denizen of the area") to the
        # first empty string; the strings after that are ordinals ("first", ...).
        # Owner 0 means no owner.
        owner_names: Dict[int, str] = {}
        for race in range(1, 64):
            idx = RACE_NAME_STRING_BASE + race
            text = block1[idx].strip() if idx < len(block1) else ''
            if not text:
                break
            for article in ('a ', 'an ', 'the '):
                if text.lower().startswith(article):
                    text = text[len(article):]
                    break
            owner_names[race] = pluralize(text)
        
        def get_owner_name(owner_value: int, object_id: int, level_num: int = None, npcs: List[Any] = None) -> str:
            """Get the name of the race an item belongs to ("humans"), or "" if it belongs to no one.
            
            Args:
                owner_value: The owner field value (the owning race)
                object_id: The item's object ID (only types that can be owned have an owner)
                level_num: Unused (kept for the same call shape as before)
                npcs: Unused
            """
            if owner_value <= 0:
                return ""
            if item_types and object_id in item_types and not item_types[object_id].can_be_owned:
                return ""
            return owner_names.get(owner_value, "")
        
        def get_container_contents(level_num: int, container_link: int, 
                                   visited: set = None) -> List[Dict]:
            """Follow the object chain to get container contents."""
            from ..constants import STATIC_CONTAINERS, CARRYABLE_CONTAINERS
            if visited is None:
                visited = set()
            
            contents = []
            current_idx = container_link
            
            while current_idx > 0 and current_idx not in visited:
                visited.add(current_idx)
                
                if level_num in items_by_level_index:
                    item = items_by_level_index[level_num].get(current_idx)
                    if item:
                        # Skip lock objects (0x10F) - they're not container contents
                        if item.object_id == 0x10F:
                            # Lock object - follow its next_index to get actual contents
                            current_idx = item.next_index
                            continue
                        
                        item_dict = item.to_dict()
                        detailed_cat = item_dict.get('detailed_category', '')
                        obj_class = item_dict.get('object_class', 'unknown')
                        
                        # Check if this is a quest book (e.g., Book of Honesty) in container
                        cont_category = category_map.get(detailed_cat, category_map.get(obj_class, 'misc'))
                        if 0x130 <= item.object_id <= 0x137 and item.is_quantity and item.quantity >= 512:
                            from ..constants import is_quest_book
                            text_idx = item.quantity - 512
                            if is_quest_book(text_idx):
                                cont_category = 'quest'
                        
                        # Get rich description and effect for this item
                        item_desc = get_item_description(
                            item, item.object_id, item.is_enchanted, item.is_quantity,
                            item.quantity, item.quality, 
                            getattr(item, 'owner', 0),
                            item.special_link, level_num
                        )
                        item_effect = get_item_effect(item, level_num)
                        
                        # Determine actual quantity (not enchantment data)
                        # If is_quantity and quantity >= 512, it's actually enchantment data
                        actual_quantity = 1
                        if item.is_quantity:
                            if item.quantity < 512:
                                actual_quantity = item.quantity
                            # else: quantity >= 512 is enchantment data, show as 1
                        
                        content_item = {
                            # Object index, so a save game can match the same object in the base game
                            'id': item.index,
                            'object_id': item.object_id,
                            'name': item.name or get_item_name(item.object_id),
                            'category': cont_category,
                            'quantity': actual_quantity,
                        }
                        # Add image path if available
                        if image_paths and item.object_id in image_paths and item.object_id not in PLACEHOLDER_SPRITE_IDS:
                            content_item['image_path'] = image_paths[item.object_id]
                        # Only include description and effect if they have meaningful values
                        if item_desc:
                            content_item['description'] = item_desc
                        if item_effect:
                            content_item['effect'] = item_effect

                        # Wands: export numeric charges (from linked spell object)
                        if 0x98 <= item.object_id <= 0x9B:
                            _, charges = get_wand_spell_and_charges(item, level_num)
                            content_item['charges'] = charges
                        
                        # Add owner information for items inside containers
                        item_owner = getattr(item, 'owner', 0)
                        cont_owner_name = get_owner_name(item_owner, item.object_id, level_num, npcs)
                        if cont_owner_name:
                            content_item['owner'] = item_owner
                            content_item['owner_name'] = cont_owner_name
                        
                        # Add item stats (weapon damage, armor stats, weight, nutrition, intoxication) for contained items
                        cont_item_stats = get_item_stats(item.object_id)
                        if cont_item_stats:
                            if 'slash_damage' in cont_item_stats:
                                content_item['slash_damage'] = cont_item_stats['slash_damage']
                            if 'bash_damage' in cont_item_stats:
                                content_item['bash_damage'] = cont_item_stats['bash_damage']
                            if 'stab_damage' in cont_item_stats:
                                content_item['stab_damage'] = cont_item_stats['stab_damage']
                            if 'protection' in cont_item_stats:
                                content_item['protection'] = cont_item_stats['protection']
                            if 'durability' in cont_item_stats:
                                # max_durability: from OBJECTS.DAT - the item type's maximum durability
                                content_item['max_durability'] = cont_item_stats['durability']
                                # quality: from placed object data (bits 0-5 of word 2, range 0-63)
                                if item.object_id <= 0x3F:  # Weapons and Armor
                                    content_item['quality'] = item.quality
                            if 'weight' in cont_item_stats:
                                content_item['weight'] = cont_item_stats['weight']
                            if 'nutrition' in cont_item_stats:
                                content_item['nutrition'] = cont_item_stats['nutrition']
                        
                        # If this item is also a container, get its contents recursively
                        # Check for both portable containers and static ones (barrel, chest, urn, etc.)
                        is_nested_container = (item.object_id in CARRYABLE_CONTAINERS) or (item.object_id in STATIC_CONTAINERS)
                        if is_nested_container and item.special_link > 0:
                            nested_contents = get_container_contents(
                                level_num, item.special_link, visited.copy()
                            )
                            if nested_contents:
                                content_item['contents'] = nested_contents
                        
                        contents.append(content_item)
                        current_idx = item.next_index
                    else:
                        break
                else:
                    break
            
            return contents
        
        # Levels to export: every level slot LEV.ARK holds (see constants/levels.py)
        from ..constants import describe_level
        from ..constants.traps import get_stairs_direction, teleport_destination_level
        if levels:
            level_numbers = sorted(levels.keys())
        else:
            level_numbers = sorted({item.level for item in placed_items} | {npc.level for npc in npcs})
        
        # Process placed objects - filter out templates at (0,0) and NPCs
        objects_by_level = {i: [] for i in level_numbers}
        
        for item in placed_items:
            item_dict = item.to_dict()
            pos = item_dict.get('position', {})
            tile_x = pos.get('tile_x', 0)
            tile_y = pos.get('tile_y', 0)
            
            # Skip objects at origin (templates)
            if tile_x == 0 and tile_y == 0:
                continue
            
            # Get object class to determine if we should show invisible objects
            obj_class = item_dict.get('object_class', 'unknown')
            
            # Skip invisible objects EXCEPT for traps and triggers
            # (traps/triggers are typically invisible game mechanics we want to show on the map)
            if item_dict.get('is_invisible', False):
                if obj_class not in ('trap', 'trigger'):
                    continue
            
            # Skip NPCs - they are exported separately
            obj_id = item_dict.get('object_id', 0)
            if 0x40 <= obj_id <= 0x7F:
                continue
            
            # Skip secret doors - they are exported in the secrets array
            if obj_id == 0x147:
                continue
                
            level = item_dict.get('level', 0)
            # Use detailed_category if available, otherwise fall back to object_class
            detailed_cat = item_dict.get('detailed_category', '')
            obj_class = item_dict.get('object_class', 'unknown')
            # First try detailed category, then base category
            category = category_map.get(detailed_cat, category_map.get(obj_class, 'misc'))
            
            # Check if this is a quest book (e.g., Book of Honesty)
            obj_id = item.object_id
            if 0x130 <= obj_id <= 0x137 and item.is_quantity and item.quantity >= 512:
                from ..constants import is_quest_book
                text_idx = item.quantity - 512
                if is_quest_book(text_idx):
                    category = 'quest'
                    detailed_cat = 'quest_book'
            
            # Get rich description and effect for this item
            is_quantity = item.is_quantity
            quantity = item.quantity
            quality = item.quality
            owner = item.owner
            special_link = item.special_link
            is_enchanted = item.is_enchanted
            
            # Move triggers that link to a teleport trap to another level are stairs
            # (another level of the same world) or portals (another world: the
            # way back to the blackrock gem, the Ethereal Void, ...)
            stairs_dest_level = None  # Destination level slot
            stairs_direction = ''
            if obj_id in (0x1A0, 0x1B0):  # move triggers
                from ..constants.traps import is_level_transition_teleport
                TELEPORT_TRAP_ID = 0x181
                if special_link > 0 and levels:
                    level_obj = levels.get(level)
                    if level_obj and special_link in level_obj.objects:
                        target = level_obj.objects[special_link]
                        if target.item_id == TELEPORT_TRAP_ID and is_level_transition_teleport(
                            target.quality, target.owner, tile_x, tile_y, target.z_pos, level
                        ):
                            stairs_dest_level = teleport_destination_level(target.z_pos, level)
                            stairs_direction = get_stairs_direction(level, stairs_dest_level)
                            category = 'stairs' if stairs_direction else 'portals'
            
            item_desc = get_item_description(
                item, obj_id, is_enchanted, is_quantity, quantity, quality, owner, special_link, level
            )
            item_effect = get_item_effect(item, level)
            
            # Create simplified object for web
            # Use name from placed item, but prefer item_types name for quest/enchanted items
            # (item_types should have the identified names)
            item_name = item_dict.get('name', '')
            
            if not item_name and item_types and obj_id in item_types:
                item_name = item_types[obj_id].name
            
            web_obj = {
                'id': item_dict.get('index', 0),
                'object_id': obj_id,
                'name': item_name,
                'tile_x': tile_x,
                'tile_y': tile_y,
                'z': pos.get('z', 0),
                'category': category,
                'object_class': obj_class,
                'detailed_category': detailed_cat,
            }
            # Add image path if available
            # Different object types use different image sources (uw-formats.txt 6.1):
            # - Most objects: OBJECTS.GR sprites
            # - Pillars (0x160): TMOBJ.GR at index (flags)
            # - Levers (0x161): TMOBJ.GR at index ((flags & 0x07) + 4)
            # - Switches (0x162): TMOBJ.GR at index (12 + (flags & 0x07))
            # - Writings (0x166): TMOBJ.GR at index (flags + 20)
            # - Gravestones (0x165): TMOBJ.GR at index (flags + 28)
            # - Shelves (0x169): TMOBJ.GR at index (flags + 36)
            # - Paintings (0x163): TMOBJ.GR at index (flags + 42)
            # - Bridges (0x164): flags 0-1 TMOBJ.GR at index (30 + flags); flags 2 and up
            #   the level's texture mapping entry (flags - 2), a T64.TR texture
            # - Tmap objects (0x16E, 0x16F): T64.TR texture from the level's
            #   texture mapping, at index (owner)
            # A texture that doesn't exist falls back to the OBJECTS.GR sprite.
            item_flags = getattr(item, 'flags', 0) or 0
            
            def mapped_wall_image(entry: int):
                """The T64.TR image for an entry of this level's texture mapping, or None."""
                if not wall_image_paths or level not in texture_mappings:
                    return None
                if 0 <= entry < len(texture_mappings[level]):
                    return wall_image_paths.get(texture_mappings[level][entry])
                return None
            
            tmobj_idx = None
            if obj_id == 0x166:  # Writing (8 textures, tmobj 20-27)
                tmobj_idx = (item_flags & 0x07) + 20
            elif obj_id == 0x165:  # Gravestone (tmobj 28-29)
                tmobj_idx = (item_flags & 0x07) + 28
            elif obj_id == 0x161:  # Lever (an 8-position dial, tmobj 4-11)
                tmobj_idx = (item_flags & 0x07) + 4
            elif obj_id == 0x160:  # Pillar (tmobj 0-3; 4 and up are the levers)
                tmobj_idx = item_flags if item_flags <= 3 else None
            elif obj_id == 0x162:  # Switch (tmobj 12-19)
                tmobj_idx = 12 + (item_flags & 0x07)
            elif obj_id == 0x169:  # Shelf (tmobj 36-41)
                tmobj_idx = 36 + (item_flags & 0x0F)
            elif obj_id == 0x163:  # Painting (tmobj 42-47)
                tmobj_idx = 42 + (item_flags & 0x0F)
            elif obj_id == 0x164 and item_flags < 2:  # Bridge (tmobj 30-31)
                tmobj_idx = 30 + item_flags
            
            if tmobj_idx is not None and tmobj_image_paths and tmobj_idx in tmobj_image_paths:
                web_obj['image_path'] = tmobj_image_paths[tmobj_idx]
            elif obj_id == 0x164 and item_flags >= 2 and mapped_wall_image(item_flags - 2):
                web_obj['image_path'] = mapped_wall_image(item_flags - 2)
            elif obj_id in (0x16E, 0x16F) and wall_image_paths:  # Tmap objects
                # Owner field is an index into the level's texture mapping table (0-63),
                # which gives the actual T64.TR texture index
                image = mapped_wall_image(owner)
                if image:
                    web_obj['image_path'] = image
            elif image_paths and obj_id in image_paths and obj_id not in PLACEHOLDER_SPRITE_IDS:
                web_obj['image_path'] = image_paths[obj_id]  # Default: OBJECTS.GR
            
            # Only include description and effect if they have meaningful values
            if item_desc:
                web_obj['description'] = item_desc
            if item_effect:
                web_obj['effect'] = item_effect
            if has_enchanted_flag(item, level):
                web_obj['is_enchanted'] = True

            # Wands: export numeric charges (from linked spell object)
            if 0x98 <= obj_id <= 0x9B:
                _, charges = get_wand_spell_and_charges(item, level)
                web_obj['charges'] = charges
            
            # Add the destination of stairs and portals
            if stairs_dest_level is not None:
                web_obj['stairs_dest_level'] = stairs_dest_level  # Level slot
                web_obj['stairs_dest_name'] = describe_level(stairs_dest_level)['name']
                if stairs_direction:
                    web_obj['stairs_direction'] = stairs_direction
            
            # Add quantity for stackable items
            # is_quantity flag means the quantity_or_link field holds a count
            # quantity >= 512 means it's enchantment data, not a real quantity
            
            # Items that always have quantity (gems, coins):
            from ..constants import QUANTITY_CAPABLE_ITEMS
            can_have_quantity = obj_id in QUANTITY_CAPABLE_ITEMS
            
            if is_quantity and quantity > 0 and quantity < 512:
                web_obj['quantity'] = quantity
            # Coins (0xA0) always have quantity - default to 1
            elif obj_id == 0xA0:
                web_obj['quantity'] = 1
            # For quantity-capable items, always include quantity
            # These items can have quantity even when is_quantity is False or quantity is 0/1
            elif can_have_quantity:
                # If quantity is 0, it means quantity is 1 (default single item)
                # If quantity is already set (from item_extractor fix), use it
                web_obj['quantity'] = quantity if quantity > 0 else 1
            
            # Add owner information (for items that belong to a race)
            # Keys use owner for lock ID, which is already shown in effect/description;
            # texture map objects, traps and triggers use it as a parameter
            from ..constants import is_special_tmap
            from ..constants.traps import is_trap, is_trigger
            if (
                owner > 0
                and not (0x100 <= obj_id <= 0x10E)
                and not is_special_tmap(obj_id)
                and not is_trap(obj_id)
                and not is_trigger(obj_id)
            ):
                owner_name = get_owner_name(owner, obj_id, level, npcs)
                if owner_name:
                    web_obj['owner'] = owner
                    web_obj['owner_name'] = owner_name
            
            # For traps and triggers, store quality and owner for debugging and message lookup
            # These are needed for text_string_trap and tell_trap message index calculation
            if is_trap(obj_id) or is_trigger(obj_id):
                # Export these as raw fields to avoid UI misinterpreting them as ownership.
                web_obj['quality_raw'] = quality
                web_obj['owner_raw'] = owner
            
            # Include extra_info for special object types (potions, doors, etc.)
            extra_info = item_dict.get('extra_info', {})
            if extra_info:
                web_obj['extra_info'] = extra_info
            
            # Add item stats (weapon damage, armor stats, weight, nutrition, intoxication)
            item_stats = get_item_stats(obj_id)
            if item_stats:
                if 'slash_damage' in item_stats:
                    web_obj['slash_damage'] = item_stats['slash_damage']
                if 'bash_damage' in item_stats:
                    web_obj['bash_damage'] = item_stats['bash_damage']
                if 'stab_damage' in item_stats:
                    web_obj['stab_damage'] = item_stats['stab_damage']
                if 'protection' in item_stats:
                    web_obj['protection'] = item_stats['protection']
                if 'durability' in item_stats:
                    # max_durability: from OBJECTS.DAT - the item type's maximum durability
                    web_obj['max_durability'] = item_stats['durability']
                    # quality: from placed object data (bits 0-5 of word 2, range 0-63)
                    # This represents the item's current condition as a percentage (0=destroyed, 63=pristine)
                    if obj_id <= 0x3F:  # Weapons (0x00-0x1F) and Armor (0x20-0x3F)
                        web_obj['quality'] = quality
                # Don't add weight or capacity for storage items (barrels, chests)
                # Storage items should not display these stats in the UI
                from ..constants import STATIC_CONTAINERS
                is_storage = obj_id in STATIC_CONTAINERS
                # Don't add weight for things that can't be picked up (scenery, campfire,
                # fountain, banner, ...); useless items (skulls, bones) keep theirs
                is_scenery = detailed_cat in ('scenery', 'force_field')
                if 'weight' in item_stats and not is_storage and not is_scenery:
                    web_obj['weight'] = item_stats['weight']
                if 'capacity' in item_stats and not is_storage:
                    web_obj['capacity'] = item_stats['capacity']
                if 'accepts' in item_stats:
                    web_obj['accepts'] = item_stats['accepts']
                if 'nutrition' in item_stats:
                    web_obj['nutrition'] = item_stats['nutrition']
            
            # For containers (both portable and static like barrels/chests), add their contents
            special_link = item_dict.get('special_link', 0)
            obj_id = item.object_id
            # Check if this is any type of container
            from ..constants import STATIC_CONTAINERS, CARRYABLE_CONTAINERS
            is_container_item = (obj_id in CARRYABLE_CONTAINERS) or (obj_id in STATIC_CONTAINERS)
            if is_container_item and special_link > 0:
                # Check if special_link points to a lock object (0x10F) - if so, follow lock's next_index
                if level in items_by_level_index:
                    link_obj = items_by_level_index[level].get(special_link)
                    if link_obj and link_obj.object_id == 0x10F:
                        # special_link points to lock, contents are in lock's next_index chain
                        if link_obj.next_index > 0:
                            contents = get_container_contents(level, link_obj.next_index)
                        else:
                            contents = []
                    else:
                        # special_link points directly to contents
                        contents = get_container_contents(level, special_link)
                else:
                    contents = get_container_contents(level, special_link)
                
                if contents:
                    web_obj['contents'] = contents
            
            objects_by_level[level].append(web_obj)
        
        # Process NPCs - merge with creature type data
        npcs_by_level = {i: [] for i in level_numbers}
        
        for npc in npcs:
            npc_dict = npc.to_dict()
            pos = npc_dict.get('position', {})
            tile_x = pos.get('tile_x', 0)
            tile_y = pos.get('tile_y', 0)
            
            # Skip NPCs at origin (templates)
            if tile_x == 0 and tile_y == 0:
                continue
                
            level = npc_dict.get('level', 0)
            npc_index = npc_dict.get('index', 0)
            
            # Get creature type name from the placed items data
            creature_type = ""
            if level in creature_type_by_level_index:
                creature_type = creature_type_by_level_index[level].get(npc_index, "")
            
            if not creature_type:
                obj_id = npc_dict.get('object_id', 0)
                creature_type = get_item_name(obj_id)
            
            # Creature types 0x7C and 0x7D (in the Ethereal Void) have no name in the game's strings
            if not creature_type:
                creature_type = f"unnamed creature 0x{npc_dict.get('object_id', 0):02X}"
            
            conv_slot = npc_dict.get('conversation', {}).get('slot', 0)
            npc_name = npc_dict.get('name', '')
            
            if not is_valid_npc_name(npc_name) and conv_slot > 0 and conv_slot in npc_names:
                npc_name = npc_names.get(conv_slot, '')
            
            if is_valid_npc_name(npc_name):
                display_name = npc_name
            else:
                display_name = creature_type
            
            obj_id = npc_dict.get('object_id', 0)
            web_npc = {
                'id': npc_index,
                'object_id': obj_id,
                'name': display_name,
                'creature_type': creature_type,
                'tile_x': tile_x,
                'tile_y': tile_y,
                'z': pos.get('z', 0),
                'hp': npc_dict.get('stats', {}).get('hp', 0),
                'level': npc_dict.get('stats', {}).get('level', 0),
                'attitude': npc_dict.get('behavior', {}).get('attitude_name', 'unknown'),
                'attitude_raw': npc_dict.get('behavior', {}).get('attitude', 0),  # Store raw value (0-3)
                'has_conversation': conv_slot > 0 and (conversations is not None and conv_slot in conversations),
                'conversation_slot': conv_slot,
            }
            
            # Add NPC image path if available
            # NPCs use sprites from CRIT animation files (the actual in-game sprites)
            if npc_image_paths and obj_id in npc_image_paths:
                web_npc['image_path'] = npc_image_paths[obj_id]
            elif image_paths and obj_id in image_paths:
                # Fall back to OBJECTS.GR icon if no CRIT image available
                web_npc['image_path'] = image_paths[obj_id]
            
            # Add NPC inventory if they have items (using special_link)
            special_link = npc.special_link
            if special_link > 0:
                inventory = get_container_contents(level, special_link)
                if inventory:
                    web_npc['inventory'] = inventory
            
            npcs_by_level[level].append(web_npc)
        
        # Build object types lookup table (all 512 object types with names)
        # Use category_map to convert Python categories to web categories
        object_types = {}
        if item_types:
            for obj_id, item_info in item_types.items():
                # Map Python category to web category using the same category_map
                web_category = category_map.get(item_info.category, 'misc')
                entry = {
                    'name': item_info.name,
                    'category': web_category
                }
                
                # Door type metadata (used by browser save-game parser/UI)
                from ..constants import is_door
                if is_door(obj_id):
                    props = item_info.properties or {}
                    if 'door_variant' in props:
                        entry['door_variant'] = props.get('door_variant', '')
                    if 'door_variant_id' in props:
                        entry['door_variant_id'] = props.get('door_variant_id', obj_id)
                    if 'door_variant_id_hex' in props:
                        entry['door_variant_id_hex'] = props.get('door_variant_id_hex', f"0x{obj_id:03X}")
                
                object_types[obj_id] = entry
        
        # Worlds, for the viewer's world/level tabs, in the viewer's order (WORLD_DISPLAY_ORDER).
        # A level listed with another world than its slot's (the Academy's vault, see
        # NAMED_LEVELS) goes with that world.
        from ..constants import get_world_display_name, get_world_name, listed_world_of, world_display_rank
        worlds = {}
        for level_num in level_numbers:
            world = listed_world_of(level_num)
            if world not in worlds:
                worlds[world] = {
                    'world': world,
                    'name': get_world_display_name(world),
                    'game_name': get_world_name(world, block1),
                    'levels': [],
                }
            worlds[world]['levels'].append(level_num)
        
        # Build final data structure
        web_data = {
            'metadata': {
                'type': 'web_map_data',
                'game': 'Ultima Underworld II',
                'generated': datetime.now().isoformat(),
                'grid_size': 64,
                'num_levels': len(level_numbers),
            },
            'worlds': sorted(worlds.values(), key=lambda w: world_display_rank(w['world'])),
            'object_types': object_types,
            # Owner field value -> race name, for the browser's save-game parser
            'owner_names': {str(race): name for race, name in owner_names.items()},
            # Object types COMOBJ.DAT allows to have an owner
            'ownable_object_ids': sorted(
                obj_id for obj_id, info in (item_types or {}).items() if info.can_be_owned
            ),
            # Lookups the browser's save-game parser uses to describe enchantments
            # the same way this export does (see web/js/enchantment.js)
            'spells': {
                'names': {str(idx): name for idx, name in spell_names.items()},
                'descriptions': {
                    name: SPELL_DESCRIPTIONS[name]
                    for name in sorted(set(spell_names.values())) if SPELL_DESCRIPTIONS.get(name)
                },
            },
            'special_wands': [
                {'level': lvl, 'tile_x': x, 'tile_y': y, 'name': info['name']}
                for (lvl, x, y), info in sorted(SPECIAL_WANDS.items())
            ],
            'quest_book_text_indices': sorted(QUEST_BOOK_TEXT_INDICES),
            'categories': [
                # Weapons & Armor
                {'id': 'weapons', 'name': 'Weapons', 'color': '#e03131'},
                {'id': 'armor', 'name': 'Armor', 'color': '#5c7cfa'},
                # Keys & Containers
                {'id': 'keys', 'name': 'Keys', 'color': '#fab005'},
                {'id': 'containers', 'name': 'Containers', 'color': '#f08c00'},
                {'id': 'storage', 'name': 'Storage', 'color': '#d9480f'},
                # Food & Potions
                {'id': 'food', 'name': 'Food', 'color': '#a9e34b'},
                {'id': 'potions', 'name': 'Potions', 'color': '#f783ac'},
                # Books & Scrolls
                {'id': 'books_scrolls', 'name': 'Books & Scrolls', 'color': '#e8d4b8'},
                {'id': 'spell_scrolls', 'name': 'Spell Scrolls', 'color': '#da77f2'},
                {'id': 'writings', 'name': 'Writings', 'color': '#d4c4a8'},
                {'id': 'gravestones', 'name': 'Gravestones', 'color': '#c4a484'},
                # Magic Items - split by type
                {'id': 'runes', 'name': 'Runestones', 'color': '#9775fa'},
                {'id': 'wands', 'name': 'Wands', 'color': '#7950f2'},
                # Treasure & Light
                {'id': 'treasure', 'name': 'Treasure', 'color': '#fcc419'},
                {'id': 'light', 'name': 'Light Sources', 'color': '#ffe066'},
                # Doors
                {'id': 'doors_locked', 'name': 'Locked Doors', 'color': '#ff6b6b'},
                {'id': 'doors_unlocked', 'name': 'Unlocked Doors', 'color': '#69db7c'},
                {'id': 'secret_doors', 'name': 'Secret Doors', 'color': '#ffd43b'},
                {'id': 'moongates', 'name': 'Moongates', 'color': '#4dabf7'},
                # Mechanics
                {'id': 'switches', 'name': 'Switches & Levers', 'color': '#ffa94d'},
                {'id': 'traps', 'name': 'Traps', 'color': '#ff8787'},
                {'id': 'triggers', 'name': 'Triggers', 'color': '#748ffc'},
                {'id': 'stairs', 'name': 'Stairs', 'color': '#6c757d'},
                {'id': 'portals', 'name': 'Portals', 'color': '#3bc9db'},
                {'id': 'illusory_walls', 'name': 'Illusory Walls', 'color': '#ff00ff'},
                # Special Objects
                {'id': 'texture_objects', 'name': 'Texture Map Objects', 'color': '#845ef7'},
                {'id': 'furniture', 'name': 'Furniture', 'color': '#b197a8'},
                {'id': 'shrines', 'name': 'Shrines', 'color': '#d4a574'},
                {'id': 'boulders', 'name': 'Boulders', 'color': '#8b7355'},
                {'id': 'bridges', 'name': 'Bridges', 'color': '#8B5A2B'},
                {'id': 'paintings', 'name': 'Paintings', 'color': '#e599f7'},
                {'id': 'force_fields', 'name': 'Force Fields', 'color': '#74c0fc'},
                {'id': 'scenery', 'name': 'Scenery', 'color': '#a9a9a9'},
                {'id': 'useless_item', 'name': 'Useless Items', 'color': '#868e96'},
                {'id': 'animations', 'name': 'Animations', 'color': '#20c997'},
                {'id': 'quest', 'name': 'Quest Items', 'color': '#22b8cf'},
                {'id': 'misc', 'name': 'Miscellaneous', 'color': '#868e96'},
            ],
            'levels': []
        }
        
        # Process secrets into per-level lists
        # First pass: collect all illusory walls (these take priority)
        secrets_by_level = {i: [] for i in level_numbers}
        illusory_wall_coords = {i: set() for i in level_numbers}  # Track coords with illusory walls
        
        if secrets:
            # First pass: add illusory walls
            for secret in secrets:
                secret_dict = secret.to_dict()
                level = secret_dict.get('level', 0)
                pos = secret_dict.get('position', {})
                secret_type = secret_dict.get('type', '')
                
                # Only process illusory walls in first pass
                if secret_type != 'illusory_wall':
                    continue
                
                # Skip secrets at origin (templates)
                tile_x = pos.get('x', 0)
                tile_y = pos.get('y', 0)
                if tile_x == 0 and tile_y == 0:
                    continue
                
                coord = (tile_x, tile_y)
                if coord in illusory_wall_coords[level]:
                    continue  # Skip duplicate
                
                illusory_wall_coords[level].add(coord)
                
                web_secret = {
                    'id': f"secret_{level}_{tile_x}_{tile_y}",
                    'type': secret_type,
                    'tile_x': tile_x,
                    'tile_y': tile_y,
                    'description': secret_dict.get('description', ''),
                    'category': 'illusory_walls',  # Illusory walls get their own category
                }
                
                details = secret_dict.get('details', {})
                if details:
                    web_secret['details'] = details
                
                secrets_by_level[level].append(web_secret)
            
            # Second pass: add secret doors only where there's no illusory wall
            for secret in secrets:
                secret_dict = secret.to_dict()
                level = secret_dict.get('level', 0)
                pos = secret_dict.get('position', {})
                secret_type = secret_dict.get('type', '')
                
                # Only process secret doors in second pass
                if secret_type != 'secret_door':
                    continue
                
                tile_x = pos.get('x', 0)
                tile_y = pos.get('y', 0)
                if tile_x == 0 and tile_y == 0:
                    continue
                
                coord = (tile_x, tile_y)
                # Skip if there's already an illusory wall at this location
                if coord in illusory_wall_coords[level]:
                    continue
                
                # Also skip if we already have a secret door at this coord
                existing_coords = {(s['tile_x'], s['tile_y']) for s in secrets_by_level[level]}
                if coord in existing_coords:
                    continue
                
                web_secret = {
                    'id': f"secret_{level}_{tile_x}_{tile_y}",
                    'type': secret_type,
                    'tile_x': tile_x,
                    'tile_y': tile_y,
                    'description': secret_dict.get('description', ''),
                    'category': 'secret_doors',  # Secret doors go with other secret doors
                }
                
                details = secret_dict.get('details', {})
                if details:
                    web_secret['details'] = details
                
                secrets_by_level[level].append(web_secret)
        
        for level_num in level_numbers:
            level_info = describe_level(level_num, block1)
            level_entry = {
                'level': level_num,
                'name': level_info['name'],
                'short_name': level_info['short_name'],
                'world': level_info['world'],
                'world_name': level_info['world_name'],
                'world_level': level_info['world_level'],
                'map_image': f"maps/level{level_num:02d}.png",
                'objects': objects_by_level[level_num],
                'npcs': npcs_by_level[level_num],
                'secrets': secrets_by_level[level_num],
                'object_count': len(objects_by_level[level_num]),
                'npc_count': len(npcs_by_level[level_num]),
                'secret_count': len(secrets_by_level[level_num]),
            }
            if 'tab_label' in level_info:
                level_entry['tab_label'] = level_info['tab_label']
            web_data['levels'].append(level_entry)
        
        output_file = self._write_json('web_map_data.json', web_data)
        
        # Also copy to web/data/ folder for the web viewer. That copy is committed (GitHub
        # Pages serves it), so leave it alone when only the generation time would change.
        import shutil
        web_data_dir = self.output_path.parent / 'web' / 'data'
        if web_data_dir.exists():
            web_file = web_data_dir / 'web_map_data.json'
            if not _same_apart_from_generated_time(web_file, output_file):
                shutil.copy(output_file, web_file)
        
        return output_file
