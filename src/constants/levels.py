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

# Level slots that hold an unused copy of another level, and the level they copy.
# Slot 72, the only level in world 9, is a copy of the Tomb of Praecor Loth's third
# level (slot 50): nearly the same tilemap and the same teleports back to the tomb's
# other levels, but other textures and objects. No teleport trap or conversation
# leads to it, and saves keep it as shipped. "An alternate dimension" is only the
# game's name for a world past the Ethereal Void, not a place in the game.
# The extractors, the map generator and the save parser leave these slots out
# (is_unused_level); LevelParser still reads them, for the debug tools.
UNUSED_LEVEL_COPIES: Dict[int, int] = {72: 50}

# Levels the exports and the viewer list with another world than their slot's, under
# their own name: slot -> name, short name, viewer tab label and the world listing them.
# Slot 66 is the Scintillus Academy's secure vault. The Academy's council had it built in
# the Ethereal Void (a scroll on the Academy's eighth level says so), so its slot is in
# the Void's world and the game says "You are in the Ethereal Void" there. Its one way in
# is the teleport past the "Secure vault" sign on the Academy's eighth level (slot 47),
# and its exits lead back there, so it's listed with the Academy. (A small storeroom in
# its corner, with a moongate to the Void's fifth level, has no way in.) Teleports, stairs
# and its map's colours still go by the slot's world (world_of).
NAMED_LEVELS: Dict[int, Dict[str, object]] = {
    66: {"name": "Scintillus Secure Vault", "short": "SV", "tab": "Vault", "world": 5},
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

# The order the viewer lists the worlds in: the order the game opens them. That's world
# number order, except that the Pits of Carnage, which open with Talorus and the Academy,
# come before the Tomb of Praecor Loth, which opens after them.
WORLD_DISPLAY_ORDER: List[int] = [0, 1, 2, 3, 4, 5, 7, 6, 8]


def world_of(level_slot: int) -> int:
    """The world a level slot belongs to."""
    return level_slot // LEVELS_PER_WORLD


def listed_world_of(level_slot: int) -> int:
    """The world the exports and the viewer list a level slot with (see NAMED_LEVELS)."""
    named = NAMED_LEVELS.get(level_slot)
    return named["world"] if named else world_of(level_slot)


def world_display_rank(world: int) -> int:
    """A world's place in WORLD_DISPLAY_ORDER; worlds it doesn't list go last."""
    return WORLD_DISPLAY_ORDER.index(world) if world in WORLD_DISPLAY_ORDER else len(WORLD_DISPLAY_ORDER)


def is_unused_level(level_slot: int) -> bool:
    """Whether a level slot holds an unused copy of another level, which the exports leave out."""
    return level_slot in UNUSED_LEVEL_COPIES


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
    named = NAMED_LEVELS.get(level_slot)
    if named:
        return named["name"]
    original = UNUSED_LEVEL_COPIES.get(level_slot)
    if original is not None:
        return f"Unused copy of {get_level_name(original)}"
    return f"{get_world_display_name(world_of(level_slot))} {level_in_world(level_slot)}"


def get_level_short_name(level_slot: int) -> str:
    """Short label for a level slot, e.g. "IC2"."""
    named = NAMED_LEVELS.get(level_slot)
    if named:
        return named["short"]
    return f"{get_world_short_name(world_of(level_slot))}{level_in_world(level_slot)}"


def describe_level(level_slot: int, block1: Optional[List[str]] = None) -> Dict[str, object]:
    """
    Everything the exporters need to label a level slot. "world" is the world it's
    listed with, and "world_level" its number there (None for a named level, whose
    viewer tab shows "tab_label"); "world_game_name" is where the game says you are.
    """
    world = listed_world_of(level_slot)
    named = NAMED_LEVELS.get(level_slot)
    info = {
        "level": level_slot,
        "world": world,
        "world_level": None if named else level_in_world(level_slot),
        "world_name": get_world_display_name(world),
        "world_game_name": get_world_name(world_of(level_slot), block1),
        "name": get_level_name(level_slot),
        "short_name": get_level_short_name(level_slot),
    }
    if named:
        info["tab_label"] = named["tab"]
    return info
