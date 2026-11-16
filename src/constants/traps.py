"""
Trap and Trigger constants for Ultima Underworld II.

The game uses a two-level system:
- TRIGGERS (0x1A0-0x1BF) detect player actions and activate traps
- TRAPS (0x180-0x19F) perform actual game effects

UW2 has more of both than UW1 (uw-formats.txt, section 6.1.2):
- Triggers 0x1A0-0x1AC: move, pick up, use, look, pressure, pressure release,
  enter, exit, unlock, timer, open, close and scheduled. 0x1B0-0x1BC repeat
  them (same object class, different sub-class).
- Traps 0x180-0x198, plus the flam (0x19E) and tym (0x19F) runes.

Key encoding for triggers:
- quality/owner hold the trigger's target tile (x, y) for the effect
- quantity_or_link points to the trap to execute

Key encoding for traps:
- quality often encodes the effect magnitude (damage amount, spell ID, etc.)
- owner often encodes secondary parameters
- quantity_or_link points to the next trap in a chain, or to a target object

Teleport traps (0x181): quality = destination x, owner = destination y and
z_pos = destination level slot + 1 (0 = the current level). Moving between
worlds (back to the blackrock gem, into the Ethereal Void, ...) uses the same
traps with a slot in another world.

Text string traps (0x190) print STRINGS.PAK block 9 string quality * 32 + owner.
"""

from typing import Dict, Optional, NamedTuple

from .levels import get_level_name, world_of, level_in_world

# Trap ID range: 0x180-0x19F
TRAP_ID_MIN = 0x180
TRAP_ID_MAX = 0x19F

# Trigger ID range: 0x1A0-0x1BF
TRIGGER_ID_MIN = 0x1A0
TRIGGER_ID_MAX = 0x1BF

TELEPORT_TRAP_ID = 0x181
TEXT_STRING_TRAP_ID = 0x190


class TrapInfo(NamedTuple):
    """Information about a trap type."""
    name: str
    description: str
    quality_meaning: str  # What the quality field encodes
    owner_meaning: str    # What the owner field encodes
    link_meaning: str     # What the link field points to


class TriggerInfo(NamedTuple):
    """Information about a trigger type."""
    name: str
    description: str
    activation: str       # How the trigger is activated
    quality_meaning: str  # What quality encodes (often target x)
    owner_meaning: str    # What owner encodes (often target y)


# Trap types (0x180-0x19F)
TRAP_TYPES: Dict[int, TrapInfo] = {
    0x180: TrapInfo("damage_trap", "Damages the player (or poisons, if owner is set)",
                    "Damage amount", "Non-zero: poison", "Next trap"),
    0x181: TrapInfo("teleport_trap", "Teleports the player",
                    "Destination X", "Destination Y", "Next trap"),
    0x182: TrapInfo("arrow_trap", "Throws an object",
                    "Object ID bits 5-9", "Object ID bits 0-4", "Next trap"),
    0x183: TrapInfo("hack_trap", "Multi-purpose trap run by the game engine",
                    "Command", "Value", "Next trap"),
    0x184: TrapInfo("special_effects_trap", "Visual effects such as earthquakes or blurred vision",
                    "Effect type", "Parameter", "Next trap"),
    0x185: TrapInfo("change_terrain_trap", "Changes tiles (type, height, textures)",
                    "Bit 0: tile type bit 0, bits 1-4: floor texture", "Wall texture", "Next trap"),
    0x186: TrapInfo("spell_trap", "Casts a spell",
                    "Spell ID bits 4-9", "Spell ID bits 0-3", "Next trap"),
    0x187: TrapInfo("create_object_trap", "Creates a copy of a template object",
                    "Chance (created when random 0-63 exceeds it)", "Unused", "Template object"),
    0x188: TrapInfo("door_trap", "Opens, closes or toggles a door",
                    "1 open, 2 close, 3 toggle", "Unused", "Template lock"),
    0x189: TrapInfo("ward_trap", "Ward", "Power", "Unknown", "Next trap"),
    0x18A: TrapInfo("skill_trap", "Checks or changes a skill", "Unknown", "Unknown", "Next trap"),
    0x18B: TrapInfo("delete_object_trap", "Deletes an object",
                    "Target X", "Target Y", "Object to delete"),
    0x18C: TrapInfo("inventory_trap", "Sets off its trigger if an item is in the inventory",
                    "Item ID bits 5-9", "Item ID bits 0-4", "Trigger to set off"),
    0x18D: TrapInfo("set_variable_trap", "Sets a game variable",
                    "Value bits 8-13", "Value bits 3-7", "Next trap"),
    0x18E: TrapInfo("check_variable_trap", "Checks game variables",
                    "Value bits 8-13", "Value bits 3-7", "Trap to set off when not equal"),
    0x18F: TrapInfo("null_trap", "Does nothing (chains to the next trap)", "", "", "Next trap"),
    0x190: TrapInfo("text_string_trap", "Prints a message",
                    "Message index / 32", "Message index % 32", "Next trap"),
    0x191: TrapInfo("experience_trap", "Increases or decreases experience",
                    "Amount", "Amount", "Next trap"),
    0x192: TrapInfo("jump_trap", "Throws the player upwards",
                    "Upward velocity (24 = a standing jump)", "Unknown", "Next trap"),
    0x193: TrapInfo("change_from_trap", "Changes tiles from one state (paired with change to)",
                    "Unknown", "Unknown", "Next trap"),
    0x194: TrapInfo("change_to_trap", "Changes tiles to another state (paired with change from)",
                    "Unknown", "Unknown", "Next trap"),
    0x195: TrapInfo("oscillator_trap", "Moves a tile's floor up and down",
                    "Lower height", "Upper height", "Next trap"),
    0x196: TrapInfo("proximity_trap", "Sets off when the player comes near", "Unknown", "Unknown", "Next trap"),
    0x197: TrapInfo("pit_trap", "Changes a tile's height and floor texture",
                    "Unknown", "Height", "Next trap"),
    0x198: TrapInfo("bridge_trap", "Creates a bridge at the target tile",
                    "Length", "Texture", "Next trap"),
    0x19E: TrapInfo("flam_rune", "Rune of Flame (explodes when disturbed)", "", "", ""),
    0x19F: TrapInfo("tym_rune", "Rune of Stasis (paralyzes when disturbed)", "", "", ""),
}

for _trap_id in range(TRAP_ID_MIN, TRAP_ID_MAX + 1):
    TRAP_TYPES.setdefault(_trap_id, TrapInfo(f"unknown_0x{_trap_id:03X}", "Unknown trap function", "", "", ""))

# Trigger types (0x1A0-0x1AC, repeated at 0x1B0-0x1BC)
_TRIGGERS = [
    ("move_trigger", "Activates when the player enters the tile", "Player movement"),
    ("pick_up_trigger", "Activates when the attached object is picked up", "Picking up"),
    ("use_trigger", "Activates when the attached object is used", "Using"),
    ("look_trigger", "Activates when the attached object is looked at", "Looking"),
    ("pressure_trigger", "Activates when weight is put on the tile", "Pressure"),
    ("pressure_release_trigger", "Activates when weight is taken off the tile", "Pressure release"),
    ("enter_trigger", "Activates when the player enters an area", "Entering"),
    ("exit_trigger", "Activates when the player leaves an area", "Leaving"),
    ("unlock_trigger", "Activates when a lock is unlocked", "Unlocking"),
    ("timer_trigger", "Activates after a time delay", "Timer"),
    ("open_trigger", "Activates when something is opened", "Opening"),
    ("close_trigger", "Activates when something is closed", "Closing"),
    ("scheduled_trigger", "Activates at a game time", "Game clock"),
]

TRIGGER_TYPES: Dict[int, TriggerInfo] = {}
for _base in (0x1A0, 0x1B0):
    for _offset, (_name, _desc, _activation) in enumerate(_TRIGGERS):
        TRIGGER_TYPES[_base + _offset] = TriggerInfo(
            name=_name, description=_desc, activation=_activation,
            quality_meaning="Target X", owner_meaning="Target Y")

for _trigger_id in range(TRIGGER_ID_MIN, TRIGGER_ID_MAX + 1):
    TRIGGER_TYPES.setdefault(_trigger_id, TriggerInfo(
        f"unknown_0x{_trigger_id:03X}", "Unknown trigger function", "Unknown", "", ""))


def is_trap(item_id: int) -> bool:
    """Check if an object ID is a trap."""
    return TRAP_ID_MIN <= item_id <= TRAP_ID_MAX


def is_trigger(item_id: int) -> bool:
    """Check if an object ID is a trigger."""
    return TRIGGER_ID_MIN <= item_id <= TRIGGER_ID_MAX


def is_move_trigger(item_id: int) -> bool:
    """Check if an object ID is a move trigger (0x1A0 or its 0x1B0 twin)."""
    return item_id in (0x1A0, 0x1B0)


def get_trap_info(item_id: int) -> Optional[TrapInfo]:
    """Get trap information for an object ID."""
    return TRAP_TYPES.get(item_id)


def get_trigger_info(item_id: int) -> Optional[TriggerInfo]:
    """Get trigger information for an object ID."""
    return TRIGGER_TYPES.get(item_id)


def get_trap_name(item_id: int) -> str:
    """Get the trap type name for an object ID."""
    info = TRAP_TYPES.get(item_id)
    return info.name if info else f"trap_0x{item_id:03X}"


def get_trigger_name(item_id: int) -> str:
    """Get the trigger type name for an object ID."""
    info = TRIGGER_TYPES.get(item_id)
    return info.name if info else f"trigger_0x{item_id:03X}"


def teleport_destination_level(z_pos: int, current_level: int) -> int:
    """The level slot a teleport trap leads to (z_pos 0 means the current level)."""
    return z_pos - 1 if z_pos > 0 else current_level


def describe_teleport(quality: int, owner: int, z_pos: int,
                      trap_x: int = -1, trap_y: int = -1,
                      current_level: int = -1) -> str:
    """
    Describe a teleport trap's destination.

    Args:
        quality: Destination X coordinate
        owner: Destination Y coordinate
        z_pos: Destination level slot + 1 (0 = current level)
        trap_x: Source X coordinate
        trap_y: Source Y coordinate
        current_level: Current level slot

    Returns:
        Human-readable description of the teleport effect
    """
    dest_x, dest_y = quality, owner
    dest_level = teleport_destination_level(z_pos, current_level)

    if current_level < 0 or dest_level == current_level:
        return f"Warp to ({dest_x}, {dest_y}) [same level]"

    dest_name = get_level_name(dest_level)
    if world_of(dest_level) == world_of(current_level):
        return f"Stairs to {dest_name} at ({dest_x}, {dest_y})"
    return f"Teleport to {dest_name} at ({dest_x}, {dest_y})"


def describe_damage(quality: int, owner: int = 0) -> str:
    """Describe a damage trap's effect."""
    if owner:
        return f"Poisons ({quality})"
    return f"Deals {quality} damage"


TILE_TYPE_NAMES = {
    0: "SOLID",
    1: "OPEN",
    2: "DIAG_SE",
    3: "DIAG_SW",
    4: "DIAG_NE",
    5: "DIAG_NW",
    6: "SLOPE_N",
    7: "SLOPE_S",
    8: "SLOPE_E",
    9: "SLOPE_W",
}


def describe_change_terrain(quality: int, owner: int, heading: int = 0,
                            z_pos: int = 0, x_pos: int = 0, y_pos: int = 0) -> str:
    """
    Describe a change terrain trap's effect.

    Tile type: bit 0 from quality bit 0, bits 1-3 from heading (10 and above
    leave the type alone). Floor texture: quality bits 1-4 (15 = unchanged).
    Wall texture: owner (63 = unchanged). Height: z_pos.
    x_pos/y_pos give the size of the area changed.
    """
    tile_type = (quality & 1) | ((heading & 7) << 1)
    floor_texture = (quality >> 1) & 0xF
    if tile_type in TILE_TYPE_NAMES:
        parts = [f"Changes tiles to {TILE_TYPE_NAMES[tile_type]}", f"height {z_pos >> 3}"]
    else:
        parts = [f"Changes tiles (type unchanged)", f"height {z_pos >> 3}"]
    if floor_texture != 0xF:
        parts.append(f"floor texture {floor_texture}")
    if owner != 63:
        parts.append(f"wall texture {owner}")
    if x_pos or y_pos:
        parts.append(f"area {x_pos + 1}x{y_pos + 1}")
    return ", ".join(parts)


def _clean_object_name(raw_name: str) -> str:
    """Clean object name by removing article prefix and plural suffix."""
    if not raw_name:
        return ""
    if "_" in raw_name:
        name = raw_name.split("_", 1)[1]
    else:
        name = raw_name
    if "&" in name:
        name = name.split("&")[0]
    return name


def _get_direction_name(direction: int) -> str:
    """Get compass direction name from a heading value (0-7, x45 degrees)."""
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return directions[direction % 8]


# Set/check variable trap operations (the trap's heading field)
VARIABLE_OPERATIONS = {
    0: "add",
    1: "subtract",
    2: "set",
    3: "and",
    4: "or",
    5: "xor",
    6: "shift left",
}

# Known game variables (none are documented for UW2)
GAME_VARIABLES: Dict[int, str] = {}


def _get_variable_name(var_id: int) -> str:
    """Get descriptive name for a game variable."""
    return GAME_VARIABLES.get(var_id, f"var_{var_id}")


def variable_trap_value(quality: int, owner: int, y_pos: int) -> int:
    """The value set or checked by a set/check variable trap."""
    return ((quality & 0x3F) << 8) | ((owner & 0x1F) << 3) | (y_pos & 7)


def get_text_trap_message(quality: int, owner: int, trap_messages: list) -> str:
    """The message a text string trap prints (STRINGS.PAK block 9, quality * 32 + owner)."""
    index = quality * 32 + owner
    if trap_messages and index < len(trap_messages):
        msg = trap_messages[index] or ""
        msg = msg.replace('\n', ' ').replace('\r', ' ').strip()
        while '  ' in msg:
            msg = msg.replace('  ', ' ')
        return msg
    return ""


def describe_trap_effect(trap_id: int, quality: int, owner: int, z_pos: int = 0,
                         trap_x: int = -1, trap_y: int = -1,
                         current_level: int = -1,
                         # Optional context for enhanced descriptions
                         is_quantity: bool = False,
                         quantity_or_link: int = 0,
                         level_objects: dict = None,
                         object_names: list = None,
                         trap_messages: list = None,
                         spell_names: list = None,
                         heading: int = 0,
                         x_pos: int = 0,
                         y_pos: int = 0) -> str:
    """
    Generate a human-readable description of a trap's effect.

    Args:
        trap_id: The trap object ID (0x180-0x19F)
        quality: The trap's quality field
        owner: The trap's owner field
        z_pos: The trap's z_pos field (used by teleports for the destination level)
        trap_x: The trap's (or its trigger's) tile X coordinate
        trap_y: The trap's (or its trigger's) tile Y coordinate
        current_level: The level slot the trap is on
        is_quantity: Whether quantity_or_link is a quantity (True) or link (False)
        quantity_or_link: The trap's quantity/link field
        level_objects: Dict of object index -> GameObject for following links
        object_names: List of object names from STRINGS.PAK block 4
        trap_messages: List of trap messages from STRINGS.PAK block 9
        spell_names: List of spell names from STRINGS.PAK block 6
        heading, x_pos, y_pos: The trap's other position fields (parameters)

    Returns:
        Human-readable effect description
    """
    def get_linked_object():
        if is_quantity or quantity_or_link <= 0 or not level_objects:
            return None
        return level_objects.get(quantity_or_link)

    def get_obj_name(item_id: int) -> str:
        if object_names and item_id < len(object_names):
            return _clean_object_name(object_names[item_id])
        return f"object #{item_id}"

    if trap_id == 0x180:
        return describe_damage(quality, owner)

    if trap_id == 0x181:
        return describe_teleport(quality, owner, z_pos, trap_x, trap_y, current_level)

    if trap_id == 0x182:
        object_id = ((quality & 0x1F) << 5) | (owner & 0x1F)
        return f"Throws {get_obj_name(object_id)} {_get_direction_name(heading)}"

    if trap_id == 0x183:
        return f"Engine action {quality} (value {owner})"

    if trap_id == 0x184:
        return f"Special effect {quality} (param {owner})"

    if trap_id == 0x185:
        return describe_change_terrain(quality, owner, heading, z_pos, x_pos, y_pos)

    if trap_id == 0x186:
        spell_id = ((quality & 0x3F) << 4) | (owner & 0x0F)
        direction = _get_direction_name(heading)
        if spell_names and spell_id < len(spell_names) and spell_names[spell_id].strip():
            return f"Casts {spell_names[spell_id].strip()} {direction}"
        return f"Casts spell #{spell_id} {direction}"

    if trap_id == 0x187:
        linked = get_linked_object()
        if linked:
            return f"Creates {get_obj_name(linked.item_id)}"
        return "Creates object"

    if trap_id == 0x188:
        operations = {1: "Opens", 2: "Closes", 3: "Toggles"}
        op = operations.get(quality, "Toggles")

        # Find the door at the trap's (or trigger's) tile, or the nearest one
        if trap_x > 0 and trap_y > 0 and level_objects:
            nearest_door = None
            min_distance = 999
            for obj in level_objects.values():
                if 0x140 <= obj.item_id <= 0x14F and (obj.tile_x or obj.tile_y):
                    distance = abs(obj.tile_x - trap_x) + abs(obj.tile_y - trap_y)
                    if distance < min_distance:
                        min_distance = distance
                        nearest_door = obj
            if nearest_door and min_distance <= 15:
                door_name = get_obj_name(nearest_door.item_id)
                return f"{op} {door_name} at ({nearest_door.tile_x}, {nearest_door.tile_y})"
        return f"{op} door"

    if trap_id == 0x189:
        return f"Activates ward (power {quality})"

    if trap_id == 0x18A:
        return f"Skill check (quality {quality}, owner {owner})"

    if trap_id == 0x18B:
        linked = get_linked_object()
        if linked:
            return f"Removes {get_obj_name(linked.item_id)}"
        return "Removes object"

    if trap_id == 0x18C:
        item_id = ((quality & 0x1F) << 5) | (owner & 0x1F)
        return f"Checks the inventory for {get_obj_name(item_id)}"

    if trap_id == 0x18D:
        value = variable_trap_value(quality, owner, y_pos)
        op = VARIABLE_OPERATIONS.get(heading, f"op {heading}")
        if z_pos == 0:
            return f"Bit flag {value}: {op}"
        return f"Variable {_get_variable_name(z_pos)}: {op} {value}"

    if trap_id == 0x18E:
        value = variable_trap_value(quality, owner, y_pos)
        count = max(heading, 1)
        names = ", ".join(_get_variable_name(z_pos + i) for i in range(count))
        mode = "sum" if x_pos else "digits"
        return f"Checks {names} ({mode}) == {value}"

    if trap_id == 0x18F:
        return "Passes on to the next trap"

    if trap_id == 0x190:
        msg = get_text_trap_message(quality, owner, trap_messages)
        if msg:
            return f'Message: "{msg}"'
        return f"Shows message #{quality * 32 + owner}"

    if trap_id == 0x191:
        return f"Changes experience (quality {quality}, owner {owner})"

    if trap_id == 0x192:
        return f"Jump (velocity {quality})"

    if trap_id == 0x193:
        return "Changes tiles from their current state"

    if trap_id == 0x194:
        return "Changes tiles to a new state"

    if trap_id == 0x195:
        return f"Moves the floor between heights {quality} and {owner}"

    if trap_id == 0x196:
        return "Sets off when the player comes near"

    if trap_id == 0x197:
        floor_texture = (x_pos & 7) | ((y_pos & 2) << 2)
        return f"Changes a tile's height ({owner}) and floor texture ({floor_texture})"

    if trap_id == 0x198:
        return f"Creates a bridge (length {quality}, heading {_get_direction_name(heading)}, texture {owner})"

    if trap_id == 0x19E:
        return "Rune of Flame: explodes when disturbed"

    if trap_id == 0x19F:
        return "Rune of Stasis: paralyzes when disturbed"

    return f"Activates {get_trap_name(trap_id)}"


# Special purpose classifications
class TrapPurpose:
    """High-level purpose of a trap for categorization."""
    DAMAGE = "damage"        # Hurts the player
    TELEPORT = "teleport"    # Moves the player
    TERRAIN = "terrain"      # Changes the map
    OBJECT = "object"        # Creates/modifies objects
    MESSAGE = "message"      # Shows text
    DOOR = "door"            # Operates doors
    VARIABLE = "variable"    # Game state
    SPELL = "spell"          # Casts spells
    UNKNOWN = "unknown"


def get_trap_purpose(item_id: int) -> str:
    """Get the high-level purpose of a trap type."""
    purpose_map = {
        0x180: TrapPurpose.DAMAGE,
        0x181: TrapPurpose.TELEPORT,
        0x182: TrapPurpose.DAMAGE,      # Arrow trap
        0x183: TrapPurpose.UNKNOWN,     # Hack trap - varies
        0x184: TrapPurpose.UNKNOWN,     # Special effects
        0x185: TrapPurpose.TERRAIN,
        0x186: TrapPurpose.SPELL,
        0x187: TrapPurpose.OBJECT,      # Create object
        0x188: TrapPurpose.DOOR,
        0x189: TrapPurpose.SPELL,       # Ward
        0x18A: TrapPurpose.VARIABLE,    # Skill trap
        0x18B: TrapPurpose.OBJECT,      # Delete object
        0x18C: TrapPurpose.OBJECT,      # Inventory
        0x18D: TrapPurpose.VARIABLE,
        0x18E: TrapPurpose.VARIABLE,
        0x18F: TrapPurpose.UNKNOWN,     # Null trap
        0x190: TrapPurpose.MESSAGE,
        0x191: TrapPurpose.VARIABLE,    # Experience
        0x192: TrapPurpose.TELEPORT,    # Jump
        0x193: TrapPurpose.TERRAIN,
        0x194: TrapPurpose.TERRAIN,
        0x195: TrapPurpose.TERRAIN,     # Oscillator
        0x196: TrapPurpose.UNKNOWN,     # Proximity
        0x197: TrapPurpose.TERRAIN,     # Pit
        0x198: TrapPurpose.TERRAIN,     # Bridge
        0x19E: TrapPurpose.SPELL,
        0x19F: TrapPurpose.SPELL,
    }
    return purpose_map.get(item_id, TrapPurpose.UNKNOWN)


# Worlds whose levels go up as their numbers rise (the rest go down, like the
# castle's cellar and sewers below Britannia 1)
ASCENDING_WORLDS = {1}  # The Prison Tower


def is_level_transition_teleport(quality: int, owner: int,
                                 trap_x: int, trap_y: int,
                                 z_pos: int = -1, current_level: int = -1) -> bool:
    """
    Check if a teleport trap moves the player to another level.

    UW2's teleport traps name their destination level outright (z_pos is the
    level slot + 1, 0 = the same level).
    """
    if z_pos is None or z_pos <= 0 or current_level < 0:
        return False
    return teleport_destination_level(z_pos, current_level) != current_level


def get_stairs_direction(current_level: int, dest_level: int) -> str:
    """
    'up' or 'down' for stairs between two levels of the same world, '' otherwise.
    """
    if dest_level == current_level or world_of(dest_level) != world_of(current_level):
        return ''
    going_higher = level_in_world(dest_level) > level_in_world(current_level)
    if world_of(current_level) in ASCENDING_WORLDS:
        return 'up' if going_higher else 'down'
    return 'down' if going_higher else 'up'
