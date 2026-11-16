"""
Placed objects and related sheet exports for Excel exporter.
"""

from typing import Dict, List, Set

from ...constants import (
    CATEGORY_DISPLAY_NAMES,
    get_special_wand_info,
    get_level_name,
)
from ...resolvers.enchantment_resolver import (
    describe_item_effect,
    describe_potion,
    get_item_enchantment,
    get_wand_spell_and_charges,
)
from ...resolvers.spell_resolver import get_spell_names
from ...utils import parse_item_name, get_quality_description


class PlacedObjectsSheetsMixin:
    """Mixin providing placed objects sheet exports."""
    
    def export_placed_objects(self, placed_items: List, item_types: Dict, 
                             strings_parser, level_parser=None) -> None:
        """Export placed objects with actual locations, descriptions, and effects."""
        has_images = self._images_available
        
        if has_images:
            headers = [
                "Image", "Level", "Tile X", "Tile Y", "Item Name", "Item ID",
                "Category", "Description", "Enchantment/Effect"
            ]
        else:
            headers = [
                "Level", "Tile X", "Tile Y", "Item Name", "Item ID",
                "Category", "Description", "Enchantment/Effect"
            ]
        ws = self._create_sheet("Placed Objects", headers)
        
        if has_images:
            ws.column_dimensions['A'].width = 6
        
        obj_names = strings_parser.get_block(4) or []
        block3 = strings_parser.get_block(3) or []
        block5 = strings_parser.get_block(5) or []
        spell_names = get_spell_names(strings_parser)
        
        # Filter to objects with actual tile positions
        placed_with_coords = [i for i in placed_items if i.tile_x > 0 or i.tile_y > 0]
        sorted_items = sorted(placed_with_coords, key=lambda x: (x.level, x.tile_x, x.tile_y))
        
        row = 2
        for item in sorted_items:
            # Skip NPCs, doors, triggers, traps
            if 0x40 <= item.object_id <= 0x7F:  # NPCs
                continue
            if 0x140 <= item.object_id <= 0x17F:  # Doors
                continue
            if 0x180 <= item.object_id <= 0x1BF:  # Traps/triggers
                continue
            
            name, _, _ = parse_item_name(obj_names[item.object_id] if item.object_id < len(obj_names) else "")
            
            cat_raw = getattr(item, 'detailed_category', None) or item.object_class
            cat_raw = cat_raw if isinstance(cat_raw, str) else ""
            category = CATEGORY_DISPLAY_NAMES.get(cat_raw, cat_raw.replace('_', ' ').title() if cat_raw else "Unknown")
            
            item_type = item_types.get(item.object_id) if item_types else None
            quality_type = item_type.quality_type if item_type else None
            description = self._get_item_description(item, block3, block5, spell_names, level_parser,
                                                     quality_type=quality_type)
            effect = self._get_item_effect(item, strings_parser, level_parser)
            
            if has_images:
                values = [
                    "",  # Placeholder for image
                    get_level_name(item.level), item.tile_x, item.tile_y, name, f"0x{item.object_id:03X}",
                    category, description, effect
                ]
            else:
                values = [
                    get_level_name(item.level), item.tile_x, item.tile_y, name, f"0x{item.object_id:03X}",
                    category, description, effect
                ]
            self._add_row(ws, row, values, row % 2 == 0)
            
            # Add object image if available
            if has_images:
                pil_img = self._get_object_image(item.object_id)
                if pil_img:
                    self._add_image_to_cell(ws, pil_img, f'A{row}')
                    self._set_row_height_for_image(ws, row)
            
            row += 1
        self._auto_column_width(ws, skip_columns=['A'] if has_images else [])
    
    def _get_item_description(self, item, block3, block5, spell_names, level_parser=None,
                              quality_type=None) -> str:
        """Get item description based on type and quality/owner fields."""
        object_id = item.object_id
        link_value = item.quantity if item.is_quantity else item.special_link
        
        # Keys (0x102-0x10E) and the lockpick (0x101)
        if 0x101 <= object_id <= 0x10E:
            if item.owner > 0:
                desc_idx = 100 + item.owner
                if desc_idx < len(block5) and block5[desc_idx]:
                    return block5[desc_idx].strip()
            if object_id == 0x101:
                return "A lockpick"
            return ""
        
        # Books (0x130-0x133, 0x138) and scrolls (0x134-0x137)
        if 0x130 <= object_id <= 0x138:
            if item.is_quantity and link_value >= 512:
                text_idx = link_value - 512
                if text_idx < len(block3) and block3[text_idx]:
                    return block3[text_idx].strip()
            return ""
        
        # Wands (0x98-0x9B)
        if 0x98 <= object_id <= 0x9B:
            return self._get_wand_description(item, spell_names, level_parser)
        
        # Map (0x13A) and pieces of a map (0x139)
        if object_id == 0x13A:
            return "Shows explored areas"
        if object_id == 0x139:
            return "A piece of a map"
        
        # Potions (0xE1-0xE7): any colour can hold any spell, or be poisoned
        if 0xE1 <= object_id <= 0xE7:
            return describe_potion(item, self._level_objects(item, level_parser), spell_names)
        
        # Coins
        if object_id == 0xA0:
            if item.is_quantity:
                return f"{item.quantity} gold pieces"
            return "Gold coin"
        
        # Arrows/bolts
        if object_id in (0x10, 0x11, 0x12):
            if item.is_quantity:
                return f"Stack of {item.quantity}"
            return ""
        
        # Runes
        if 0xE8 <= object_id <= 0xFF or object_id == 0xE0:
            return ""
        
        # Rings (Guardian signet ring, copper, gold, silver and red rings)
        if object_id in (0x35, 0x37, 0x38, 0x39, 0x3A):
            enchantment = get_item_enchantment(item, self._level_objects(item, level_parser))
            spell = spell_names.get(enchantment.string_index, "") if enchantment else ""
            if spell:
                return f"Ring of {spell}"
        
        # Condition, from the object type's quality type (COMOBJ.DAT)
        return get_quality_description(object_id, item.quality, block5, quality_type)
    
    def _level_objects(self, item, level_parser) -> dict:
        """Raw objects of the item's level by index, to follow links (empty without a level parser)."""
        if level_parser is None:
            return {}
        level = level_parser.get_level(item.level)
        return level.objects if level else {}
    
    def _get_wand_description(self, item, spell_names, level_parser) -> str:
        """Get wand description with spell and charges."""
        spell, charges = get_wand_spell_and_charges(item, self._level_objects(item, level_parser), spell_names)
        special_wand = get_special_wand_info(item.level, item.tile_x, item.tile_y)
        if special_wand:
            return f"{special_wand['name']} ({charges} charges)"
        if spell:
            return f"Wand of {spell}"
        return f"Wand (unknown spell, {charges} charges)"
    
    def _get_item_effect(self, item, strings_parser, level_parser=None) -> str:
        """Get enchantment/effect description for an item (see enchantment_resolver)."""
        spell_names = get_spell_names(strings_parser) if strings_parser else {}
        return describe_item_effect(item, self._level_objects(item, level_parser), spell_names)
    
    def export_unused_items(self, item_types: Dict, placed_items: List, strings_parser) -> None:
        """Export items never placed in game."""
        has_images = self._images_available
        
        if has_images:
            headers = ["Image", "ID", "ID (Hex)", "Name", "Category", "Notes"]
        else:
            headers = ["ID", "ID (Hex)", "Name", "Category", "Notes"]
        ws = self._create_sheet("Unused Items", headers)
        
        if has_images:
            ws.column_dimensions['A'].width = 6
        
        obj_names = strings_parser.get_block(4) or []
        placed_ids: Set[int] = {item.object_id for item in placed_items}
        
        row = 2
        for item_id in sorted(item_types.keys()):
            if item_id not in placed_ids:
                item = item_types[item_id]
                
                name, _, _ = parse_item_name(obj_names[item_id] if item_id < len(obj_names) else "")
                if not name:
                    name = "(unnamed)"
                
                notes = ""
                if 0x1C0 <= item_id <= 0x1FF:
                    notes = "System object"
                elif not name or name == "(unnamed)":
                    notes = "Unused/padding"
                else:
                    notes = "Defined but never placed"
                
                if has_images:
                    values = ["", item_id, f"0x{item_id:03X}", name, item.category, notes]
                else:
                    values = [item_id, f"0x{item_id:03X}", name, item.category, notes]
                self._add_row(ws, row, values, row % 2 == 0)
                
                # Add object image if available
                if has_images:
                    pil_img = self._get_object_image(item_id)
                    if pil_img:
                        self._add_image_to_cell(ws, pil_img, f'A{row}')
                        self._set_row_height_for_image(ws, row)
                
                row += 1
        self._auto_column_width(ws, skip_columns=['A'] if has_images else [])
    
    def export_secrets(self, secrets: List) -> None:
        """Export secrets."""
        headers = ["Level", "Type", "Tile X", "Tile Y", "Object ID", "Description"]
        ws = self._create_sheet("Secrets & Traps", headers)
        
        sorted_secrets = sorted(secrets, key=lambda s: (s.level, s.secret_type, s.tile_x, s.tile_y))
        
        row = 2
        for secret in sorted_secrets:
            values = [
                get_level_name(secret.level), secret.secret_type, secret.tile_x, secret.tile_y,
                f"0x{secret.object_id:03X}" if secret.object_id else "",
                secret.description
            ]
            self._add_row(ws, row, values, row % 2 == 0)
            row += 1
        self._auto_column_width(ws)
