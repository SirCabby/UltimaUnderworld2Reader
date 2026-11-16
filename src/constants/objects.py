"""
Object constants for Ultima Underworld II.

The game has 512 object types (IDs 0x000-0x1FF), grouped by ID range like
UW1's, but many ranges hold different things: potions are 0xE1-0xE7 (UW1 kept
them with the food), 0xE8-0xFF are the 24 runestones, the blackrock gems are
0x118-0x11F, and so on. Names come from STRINGS.PAK block 4.
"""

from typing import Dict, Set, Tuple, Any, Optional

# Object category names by ID range
# Each tuple is (start_id, end_id): category_name
OBJECT_CATEGORIES: Dict[Tuple[int, int], str] = {
    (0x000, 0x00F): "melee_weapon",   # 0x0F is the fist (unarmed combat)
    (0x010, 0x01F): "ranged_weapon",  # Ammunition, launchers and missiles
    (0x020, 0x03F): "armor",          # Includes crowns, rings and shields
    (0x040, 0x07F): "npc",
    (0x080, 0x08F): "container",      # Odd IDs 0x81-0x8B are the open versions
    (0x090, 0x097): "light_source",
    (0x098, 0x09B): "wand",
    (0x09C, 0x09F): "broken_wand",
    (0x0A0, 0x0AF): "treasure",
    (0x0B0, 0x0BA): "food",
    (0x0BB, 0x0BD): "drink",          # Ale, water, wine
    (0x0BE, 0x0BF): "food",           # Meat-on-a-stick, nutritious wafer
    (0x0C0, 0x0DF): "scenery",
    (0x0E0, 0x0E0): "rune",           # Blank runestone
    (0x0E1, 0x0E7): "potion",         # Black, purple, yellow, green, red, colorless, brown
    (0x0E8, 0x0FF): "rune",           # Runestones An through Ylem
    (0x100, 0x100): "quest_item",     # Curious implement
    (0x101, 0x10F): "key",            # Lockpick, keys, lock
    (0x110, 0x11F): "quest_item",     # Eyeball, horn, rods, blackrock gems, ...
    (0x120, 0x120): "spell",          # Spell object (used by wands and enchantments)
    (0x121, 0x12F): "misc_item",      # Bedroll, instruments, moonstone, ...
    (0x130, 0x133): "book",
    (0x134, 0x137): "scroll",
    (0x138, 0x138): "book",
    (0x139, 0x13A): "map",            # Bit of a map, map
    (0x13B, 0x13C): "scenery",        # Dead plants
    (0x13D, 0x13F): "misc_item",      # Bottle, stick, resilient sphere
    (0x140, 0x145): "door",           # Closed doors
    (0x146, 0x146): "portcullis",
    (0x147, 0x147): "secret_door",
    (0x148, 0x14D): "open_door",
    (0x14E, 0x14E): "open_portcullis",
    (0x14F, 0x14F): "secret_door",    # Open secret door
    (0x150, 0x15F): "furniture",
    (0x160, 0x16D): "decal",
    (0x16E, 0x16F): "special_tmap",   # Special texture map objects
    (0x170, 0x17F): "switch",
    (0x180, 0x19F): "trap",
    (0x1A0, 0x1BF): "trigger",        # 0x1B0-0x1BC repeat 0x1A0-0x1AC
    (0x1C0, 0x1CF): "animation",
}

# Specific item IDs for easy reference
ITEM_IDS = {
    # Doors
    'SECRET_DOOR': 0x147,
    'SECRET_DOOR_OPEN': 0x14F,
    'PORTCULLIS': 0x146,
    'OPEN_PORTCULLIS': 0x14E,

    # Special objects
    'LOCKPICK': 0x101,
    'LOCK': 0x10F,
    'SPELL_OBJECT': 0x120,
    'MOONSTONE': 0x126,
    'MAP': 0x13A,
    'MOONGATE': 0x15A,
    'LARGE_BLACKROCK_GEM': 0x168,
    'SPECIAL_TMAP_1': 0x16E,
    'SPECIAL_TMAP_2': 0x16F,
}

# Blackrock gems: the eight gems that open the worlds of the blackrock gem in
# Castle British, one per world.
BLACKROCK_GEM_IDS = range(0x118, 0x120)

# Text indices (from STRINGS.PAK block 3) of books that are quest items.
# Text index is (quantity - 512) when the is_quantity flag is set.
# UW1 marked the Book of Honesty here; UW2 has no book that the game treats
# specially, so the set is empty (the exporters still honour it).
QUEST_BOOK_TEXT_INDICES: Set[int] = set()


def is_quest_book(text_idx: int) -> bool:
    """Check if a book's text index indicates it's a quest item."""
    return text_idx in QUEST_BOOK_TEXT_INDICES


# Scenery items (0x0C0-0x0DF) that can be picked up are "useless items";
# COMOBJ.DAT's pick-up flag (byte 3 bit 5) decides, see get_detailed_category.
SCENERY_PICKUPABLE_ITEMS: Set[int] = set()

# Items that use quantity for stacking (coins, arrows, etc.)
# For these, the quantity field holds the actual count, not a link
STACKABLE_ITEMS: Dict[int, str] = {
    0x10: "sling stone",
    0x11: "crossbow bolt",
    0x12: "arrow",
    0xA0: "coin",
}

# Gems are always shown with a count, even when the object holds a single one
QUANTITY_CAPABLE_ITEMS: Set[int] = {
    0x0A2,  # ruby
    0x0A3,  # red gem
    0x0A4,  # small blue gem
    0x0A5,  # large blue gem
    0x0A6,  # sapphire
    0x0A7,  # emerald
    0x0A8,  # black pearl
}

# Categories of items that can be carried by the player
CARRYABLE_CATEGORIES: Set[str] = {
    "melee_weapon",
    "ranged_weapon",
    "armor",
    "container",
    "light_source",
    "wand",
    "treasure",
    "food",
    "drink",
    "potion",
    "rune",
    "key",
    "quest_item",
    "misc_item",
    "book",
    "scroll",
    "map",
}

# Carryable container IDs (portable bags/packs the player can pick up)
# Odd IDs (0x81, 0x83, ... 0x8B) are the "open" versions - skipped here
CARRYABLE_CONTAINERS: Dict[int, str] = {
    0x80: "sack",
    0x82: "pack",
    0x84: "box",
    0x86: "pouch",
    0x88: "map case",
    0x8A: "gold coffer",
    0x8C: "key ring",
    0x8D: "quiver",
    0x8E: "bowl",
    0x8F: "rune bag",
}

# Static containers (non-carryable storage that can hold items).
# Barrels and chests link to their contents; nothing else in UW2's levels does.
STATIC_CONTAINERS: Dict[int, str] = {
    0x15B: "barrel",
    0x15D: "chest",
}


def is_container(item_id: int) -> bool:
    """Check if an item ID is any type of container (can hold other items)."""
    if 0x80 <= item_id <= 0x8F:
        return True
    return item_id in STATIC_CONTAINERS


def is_static_container(item_id: int) -> bool:
    """Check if an item ID is a static (non-carryable) container."""
    return item_id in STATIC_CONTAINERS


def is_carryable_container(item_id: int) -> bool:
    """Check if an item ID is a carryable container."""
    return item_id in CARRYABLE_CONTAINERS


# Category display names for UI
CATEGORY_DISPLAY_NAMES: Dict[str, str] = {
    "melee_weapon": "Melee Weapon",
    "ranged_weapon": "Ranged Weapon",
    "armor": "Armor",
    "npc": "NPC",
    "container": "Containers",      # Portable bags/packs
    "storage": "Storage",           # Static containers (barrels, chests)
    "light_source": "Light Source",
    "wand": "Wand",
    "broken_wand": "Broken Wand",
    "treasure": "Treasure",
    "food": "Food",
    "drink": "Drink",
    "potion": "Potion",
    "scenery": "Scenery",
    "useless_item": "Useless Item",
    "rune": "Runestone",
    "key": "Key",
    "quest_item": "Quest Item",
    "spell": "Spell",
    "misc_item": "Misc Item",
    "book": "Book",
    "scroll": "Scroll",
    "map": "Map",
    "readable_book": "Readable Book",
    "readable_scroll": "Readable Scroll",
    "books_scrolls": "Books & Scrolls",
    "spell_scroll": "Spell Scroll",
    "door": "Door",
    "door_locked": "Locked Door",
    "door_unlocked": "Unlocked Door",
    "portcullis": "Portcullis",
    "portcullis_locked": "Locked Portcullis",
    "open_door": "Open Door",
    "open_portcullis": "Open Portcullis",
    "secret_door": "Secret Door",
    "moongate": "Moongate",
    "furniture": "Furniture",
    "shrine": "Shrine",
    "boulder": "Boulder",
    "decal": "Decal",
    "painting": "Painting",
    "force_field": "Force Field",
    "bridge": "Bridge",
    "writings": "Writings",
    "gravestones": "Gravestones",
    "special_tmap": "Texture Map Object",
    "switch": "Switch",
    "trap": "Trap",
    "trigger": "Trigger",
    "animation": "Animated Object",
    "unknown": "Unknown",
}

# Potions: any colour can hold any spell (see enchantment_resolver); the
# colours themselves have no fixed effect in UW2.
POTION_IDS = range(0x0E1, 0x0E8)
POTION_EFFECTS: Dict[int, str] = {}

# Door ID ranges for categorization
CLOSED_DOOR_IDS = range(0x140, 0x146)
OPEN_DOOR_IDS = range(0x148, 0x14E)


def get_category(item_id: int) -> str:
    """Get the base category name for an item ID."""
    for (low, high), category in OBJECT_CATEGORIES.items():
        if low <= item_id <= high:
            return category
    return "unknown"


def get_detailed_category(item_id: int, is_enchanted: bool = False,
                          owner: int = 0, special_link: int = 0,
                          can_be_picked_up: bool = False) -> str:
    """
    Get a more detailed category for an item based on its ID and properties.

    Args:
        item_id: The object type ID
        is_enchanted: Whether the object has the enchanted flag set
        owner: The owner field (used for door lock status)
        special_link: The special_link field (used for door lock status)
        can_be_picked_up: Whether the object can be picked up (COMOBJ.DAT)

    Returns:
        A more specific category string
    """
    # Import here to avoid circular imports
    from .food import FOOD_IDS

    base_category = get_category(item_id)

    # Food that lives outside the food range (none in UW2's scenery are edible)
    if item_id in FOOD_IDS:
        return 'food'

    # Drinks are shown with the food
    if base_category == 'drink':
        return 'food'

    # Moonstone: gate travel target
    if item_id == 0x126:
        return 'quest_item'

    # Pieces of wood and the pole are crafting materials (pole + thread = fishing pole)
    if item_id in (0x0CC, 0x0CD, 0x0D8):
        return 'misc_item'

    # Campfire, fountain and banner are fixtures, not loot
    if item_id in (0x12A, 0x12E, 0x12F):
        return 'scenery'

    # Force fields (an item version and a world version)
    if item_id in (0x127, 0x16D):
        return 'force_field'

    # Levers and switches in the decal range work like the 0x170 switches
    if item_id in (0x161, 0x162):
        return 'switch'

    if item_id == 0x163:
        return 'painting'

    if item_id == 0x164:
        return 'bridge'

    if item_id == 0x165:
        return 'gravestones'
    if item_id == 0x166:
        return 'writings'

    # The large blackrock gem in Castle British
    if item_id == 0x168:
        return 'quest_item'

    if item_id == 0x157:
        return 'shrine'

    if item_id in (0x153, 0x154, 0x155, 0x156):
        return 'boulder'

    if item_id == 0x15A:
        return 'moongate'

    # Pillar, bed and shelf are furniture
    if item_id in (0x160, 0x167, 0x169):
        return 'furniture'

    # Scenery: items that can be picked up are "useless items"
    if base_category == 'scenery':
        if item_id in SCENERY_PICKUPABLE_ITEMS or can_be_picked_up:
            return 'useless_item'
        return 'scenery'

    # Static containers (barrel, chest) are "storage"
    if item_id in STATIC_CONTAINERS:
        return 'storage'

    # Carryable containers (and their open versions) stay as "container"
    if base_category == 'container':
        return 'container'

    # Books and scrolls: spell scrolls cast a spell, the rest can be read
    if base_category in ('book', 'scroll'):
        if is_enchanted:
            return 'spell_scroll'
        return 'books_scrolls'

    # Doors: distinguish locked from unlocked
    if base_category in ('door', 'open_door'):
        # A door is locked if it links to a lock object (0x10F), or has a
        # non-zero owner (template doors at 0,0)
        if special_link != 0 or owner != 0:
            return 'door_locked'
        return 'door_unlocked'

    # Portcullis: distinguish locked from unlocked
    if base_category == 'portcullis':
        if owner != 0 or special_link != 0:
            return 'portcullis_locked'
        return 'portcullis'

    return base_category


def get_potion_effect(item_id: int) -> Optional[str]:
    """Get a potion's fixed effect, if its type has one (none do in UW2)."""
    return POTION_EFFECTS.get(item_id)


def is_potion(item_id: int) -> bool:
    """Check if an item ID is a potion."""
    return item_id in POTION_IDS


def is_door(item_id: int) -> bool:
    """Check if an item ID is any type of door."""
    return 0x140 <= item_id <= 0x14F


def is_locked_door(item_id: int, owner: int = 0, special_link: int = 0) -> bool:
    """Check if a door is locked based on its ID, owner, and special_link.

    A door is locked if it has a non-zero special_link (pointing to a lock
    object 0x10F) or a non-zero owner (for template doors).
    """
    if not is_door(item_id):
        return False
    # Open doors and open portcullises are not locked
    if item_id in range(0x148, 0x14F):
        return False
    return special_link != 0 or owner != 0


def is_secret_door(item_id: int) -> bool:
    """Check if an item ID is a secret door."""
    return item_id in (0x147, 0x14F)


def is_special_tmap(item_id: int) -> bool:
    """Check if an item ID is a special texture map object."""
    return item_id in (0x16E, 0x16F)


def get_tmap_info(quality: int, owner: int) -> Dict[str, Any]:
    """
    Get information about a special tmap object.

    The special_tmap objects (0x16E, 0x16F) put a wall texture on a wall:
    the owner field is an index into the level's texture mapping. 0x16F is
    also solid (a thin wall).

    Args:
        quality: The quality field from the object
        owner: The owner field from the object

    Returns:
        Dictionary with decoded tmap information
    """
    info = {
        'texture_index': owner,
    }

    # Quality 40 is common for wall textures
    if quality == 40:
        info['type'] = 'wall_texture'
        info['texture_id'] = owner
    elif quality == 0:
        info['type'] = 'special'
    else:
        info['type'] = 'level_marker'
        info['marker_data'] = quality

    return info


# Special wands with spells that aren't in the spell table
# Key: (level slot, tile_x, tile_y) -> description dict
# (UW1 had the Bullfrog Wand; UW2's wands all hold normal spells.)
SPECIAL_WANDS: Dict[Tuple[int, int, int], Dict[str, str]] = {}


def get_special_wand_info(level: int, tile_x: int, tile_y: int) -> Optional[Dict[str, str]]:
    """
    Get information about a special wand at a specific location.

    Args:
        level: The level slot
        tile_x: X coordinate on the tilemap
        tile_y: Y coordinate on the tilemap

    Returns:
        Dictionary with wand info or None if not a special wand
    """
    return SPECIAL_WANDS.get((level, tile_x, tile_y))


# Location-based category overrides
# Key: (level slot, tile_x, tile_y, item_id) -> category string
# Note: item_id can be None to match any item at that location
LOCATION_CATEGORY_OVERRIDES: Dict[Tuple[int, int, int, Optional[int]], str] = {}


def get_location_category_override(level: int, tile_x: int, tile_y: int, item_id: int) -> Optional[str]:
    """Get a category override for an item at a specific location (none in UW2)."""
    exact_key = (level, tile_x, tile_y, item_id)
    if exact_key in LOCATION_CATEGORY_OVERRIDES:
        return LOCATION_CATEGORY_OVERRIDES[exact_key]
    any_key = (level, tile_x, tile_y, None)
    return LOCATION_CATEGORY_OVERRIDES.get(any_key)


# Location-based name overrides
# Key: (level slot, tile_x, tile_y, item_id) -> name string
LOCATION_NAME_OVERRIDES: Dict[Tuple[int, int, int, Optional[int]], str] = {}


def get_location_name_override(level: int, tile_x: int, tile_y: int, item_id: int) -> Optional[str]:
    """Get a name override for an item at a specific location (none in UW2)."""
    exact_key = (level, tile_x, tile_y, item_id)
    if exact_key in LOCATION_NAME_OVERRIDES:
        return LOCATION_NAME_OVERRIDES[exact_key]
    any_key = (level, tile_x, tile_y, None)
    return LOCATION_NAME_OVERRIDES.get(any_key)


def get_special_item_info(item_id: int, owner: int, base_name: str = "") -> Optional[Dict[str, str]]:
    """
    Get special item information based on intrinsic properties.

    UW1 used this to pick out Garamon's bones. UW2's unique items have object
    types of their own (blackrock gems, quest items), so nothing needs it.
    """
    return None
