"""
Level and world constants for Ultima Underworld II.

UW2's LEV.ARK has 80 level slots: 8 per world, so a level's slot is
world * 8 + its level within the world. Only 42 slots hold a level. Teleport
traps, the player's save data and the conversation variable dungeon_level all
use these slot numbers.

The world names come from the game's own "You are in ..." strings (string block
1, strings 74-83), which the game picks by world number.
"""

from typing import Dict, List, Optional

LEVELS_PER_WORLD = 8
NUM_LEVEL_SLOTS = 80

# String block 1: 75 + world gives "You are in <world>" for worlds 0-8, and
# string 74 ("an alternate dimension") covers anything beyond them.
WORLD_NAME_STRING_BASE = 75
ALTERNATE_DIMENSION_STRING = 74

# Fallback world names, used when STRINGS.PAK isn't available.
# Short names are the abbreviations from uw-formats.txt.
WORLDS: Dict[int, Dict[str, str]] = {
    0: {"name": "Britannia", "short": "BR"},
    1: {"name": "The Prison Tower", "short": "PT"},
    2: {"name": "Killorn Keep", "short": "KK"},
    3: {"name": "the Ice Caverns", "short": "IC"},
    4: {"name": "Talorus", "short": "TA"},
    5: {"name": "the Scintillus Academy Final Exam", "short": "SA"},
    6: {"name": "the Tomb of Praecor Loth", "short": "LT"},
    7: {"name": "the Pits of Carnage", "short": "PC"},
    8: {"name": "the Ethereal Void", "short": "EV"},
    9: {"name": "an alternate dimension", "short": "AD"},
}

# Shorter display names for the viewer's world tabs (the game's own strings
# start with "the" and the Academy's names its final exam).
WORLD_DISPLAY_NAMES: Dict[int, str] = {
    0: "Britannia",
    1: "Prison Tower",
    2: "Killorn Keep",
    3: "Ice Caverns",
    4: "Talorus",
    5: "Scintillus Academy",
    6: "Tomb of Praecor Loth",
    7: "Pits of Carnage",
    8: "Ethereal Void",
    9: "Alternate Dimension",
}


def world_of(level_slot: int) -> int:
    """The world a level slot belongs to."""
    return level_slot // LEVELS_PER_WORLD


def level_in_world(level_slot: int) -> int:
    """A level slot's 1-based level number within its world."""
    return level_slot % LEVELS_PER_WORLD + 1


def get_world_name(world: int, block1: Optional[List[str]] = None) -> str:
    """
    The game's name for a world ("the Ice Caverns"), from string block 1 when given.
    """
    if block1:
        index = WORLD_NAME_STRING_BASE + world if world <= 8 else ALTERNATE_DIMENSION_STRING
        if index < len(block1) and block1[index].strip():
            return block1[index].strip()
    return WORLDS.get(world, {"name": f"World {world}"})["name"]


def get_world_display_name(world: int) -> str:
    """A short name for a world, for tabs and labels ("Ice Caverns")."""
    return WORLD_DISPLAY_NAMES.get(world, f"World {world}")


def get_world_short_name(world: int) -> str:
    """Two-letter abbreviation for a world ("IC")."""
    return WORLDS.get(world, {"short": f"W{world}"})["short"]


def get_level_name(level_slot: int) -> str:
    """Display name for a level slot, e.g. "Ice Caverns 2"."""
    return f"{get_world_display_name(world_of(level_slot))} {level_in_world(level_slot)}"


def get_level_short_name(level_slot: int) -> str:
    """Short label for a level slot, e.g. "IC2"."""
    return f"{get_world_short_name(world_of(level_slot))}{level_in_world(level_slot)}"


def describe_level(level_slot: int, block1: Optional[List[str]] = None) -> Dict[str, object]:
    """Everything the exporters need to label a level slot."""
    world = world_of(level_slot)
    return {
        "level": level_slot,
        "world": world,
        "world_level": level_in_world(level_slot),
        "world_name": get_world_display_name(world),
        "world_game_name": get_world_name(world, block1),
        "name": get_level_name(level_slot),
        "short_name": get_level_short_name(level_slot),
    }
