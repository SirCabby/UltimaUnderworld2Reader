"""
NPC constants for Ultima Underworld II.

NPCs use object IDs 0x40-0x7F (64 creature types; names from STRINGS.PAK
block 4). Several creature types share a name: two goblins, three liches, and
many humans (the humans differ in appearance). Each type has a race (OBJECTS.DAT
creature table, byte 9) whose name is STRINGS.PAK block 1, string 370 + race;
an item's owner field holds the race of the creatures it belongs to.

Mobile objects (indices 0-255) contain NPC-specific data like HP, goals, attitudes.
"""

from typing import Dict

# NPC type names by object ID (0x40-0x7F)
NPC_TYPES: Dict[int, str] = {
    0x40: "rotworm",
    0x41: "cave_bat",
    0x42: "vampire_bat",
    0x43: "giant_tan_rat",
    0x44: "giant_grey_rat",
    0x45: "flesh_slug",
    0x46: "acid_slug",
    0x47: "mongbat",
    0x48: "skeleton",
    0x49: "goblin",
    0x4A: "goblin_4a",
    0x4B: "imp",
    0x4C: "giant_spider",
    0x4D: "lurker",
    0x4E: "bloodworm",
    0x4F: "stickman",
    0x50: "white_worm",
    0x51: "snow_cat",
    0x52: "yeti",
    0x53: "headless",
    0x54: "talorid",
    0x55: "ghost",
    0x56: "wolf_spider",
    0x57: "trilkhun",
    0x58: "brain_creature",
    0x59: "deep_lurker",
    0x5A: "dread_spider",
    0x5B: "human",
    0x5C: "great_troll",
    0x5D: "spectre",
    0x5E: "hordling",
    0x5F: "earth_golem",
    0x60: "fire_elemental",
    0x61: "ice_golem",
    0x62: "dire_ghost",
    0x63: "reaper",
    0x64: "despoiler",
    0x65: "metal_golem",
    0x66: "haunt",
    0x67: "dire_reaper",
    0x68: "destroyer",
    0x69: "liche",
    0x6A: "liche_6a",
    0x6B: "liche_6b",
    0x6C: "human_6c",
    0x6D: "vorz",
    0x6E: "fighter",
    0x6F: "gazer",
    0x70: "human_70",
    0x71: "human_71",
    0x72: "human_72",
    0x73: "human_73",
    0x74: "human_74",
    0x75: "human_75",
    0x76: "human_76",
    0x77: "human_77",
    0x78: "human_78",
    0x79: "human_79",
    0x7A: "human_7a",
    0x7B: "human_7b",
    0x7C: "unused_7c",
    0x7D: "unused_7d",
    0x7E: "human_7e",
    0x7F: "adventurer",  # The avatar as a creature (not placed in levels)
}

# NPC goal values (from mobile object data)
# Goal determines what action the NPC is trying to perform
NPC_GOALS: Dict[int, str] = {
    0: "Stand guard",
    1: "Attack target",
    2: "Flee",
    3: "Goto XY position",
    4: "Wander randomly",
    5: "Attack player",
    6: "Go home",
    7: "Unknown (7)",
}

# NPC attitude values: 0=hostile, 1=upset, 2=peaceful, 3=friendly
# (UW2's names, from STRINGS.PAK block 5 strings 96-99; UW1 said "mellow")
NPC_ATTITUDES: Dict[int, str] = {
    0: "hostile",
    1: "upset",
    2: "peaceful",
    3: "friendly",
}

# Race names start at this string in STRINGS.PAK block 1 (race 0 = "a denizen of the area")
RACE_NAME_STRING_BASE = 370


def get_npc_type_name(object_id: int) -> str:
    """Get the type name for an NPC object ID."""
    return NPC_TYPES.get(object_id, f"npc_0x{object_id:02X}")
