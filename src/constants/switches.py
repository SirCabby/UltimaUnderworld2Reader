"""
Switch constants for Ultima Underworld II.

Switches (0x170-0x17F) are interactive objects like buttons, levers,
and pull chains that activate triggers and traps when used.

The switch object's special_link field points to a trigger (0x1A0-0x1BF),
which in turn links to a trap (0x180-0x19F) that performs the actual effect.

Chain: Switch -> Trigger -> Trap -> Effect
"""

from typing import Dict, Optional, NamedTuple


# Switch ID range: 0x170-0x17F (16 types)
SWITCH_ID_MIN = 0x170
SWITCH_ID_MAX = 0x17F


class SwitchInfo(NamedTuple):
    """Information about a switch type."""
    name: str
    description: str
    visual_type: str  # "button", "lever", "pull_chain", "switch"


# Switch types (0x170-0x17F)
# The game has pairs of each type (likely for activated/deactivated states)
SWITCH_TYPES: Dict[int, SwitchInfo] = {
    0x170: SwitchInfo(
        name="button",
        description="A wall-mounted push button",
        visual_type="button"
    ),
    0x171: SwitchInfo(
        name="button",
        description="A wall-mounted push button",
        visual_type="button"
    ),
    0x172: SwitchInfo(
        name="button",
        description="A wall-mounted push button",
        visual_type="button"
    ),
    0x173: SwitchInfo(
        name="switch",
        description="A toggle switch",
        visual_type="switch"
    ),
    0x174: SwitchInfo(
        name="switch",
        description="A toggle switch",
        visual_type="switch"
    ),
    0x175: SwitchInfo(
        name="lever",
        description="A wall-mounted lever",
        visual_type="lever"
    ),
    0x176: SwitchInfo(
        name="pull_chain",
        description="A hanging pull chain",
        visual_type="pull_chain"
    ),
    0x177: SwitchInfo(
        name="pull_chain",
        description="A hanging pull chain",
        visual_type="pull_chain"
    ),
    0x178: SwitchInfo(
        name="button",
        description="A wall-mounted push button",
        visual_type="button"
    ),
    0x179: SwitchInfo(
        name="button",
        description="A wall-mounted push button",
        visual_type="button"
    ),
    0x17A: SwitchInfo(
        name="button",
        description="A wall-mounted push button",
        visual_type="button"
    ),
    0x17B: SwitchInfo(
        name="switch",
        description="A toggle switch",
        visual_type="switch"
    ),
    0x17C: SwitchInfo(
        name="switch",
        description="A toggle switch",
        visual_type="switch"
    ),
    0x17D: SwitchInfo(
        name="lever",
        description="A wall-mounted lever",
        visual_type="lever"
    ),
    0x161: SwitchInfo(
        name="lever",
        description="A wall-mounted lever",
        visual_type="lever"
    ),
    0x162: SwitchInfo(
        name="switch",
        description="A wall-mounted switch",
        visual_type="switch"
    ),
    0x17E: SwitchInfo(
        name="pull_chain",
        description="A hanging pull chain",
        visual_type="pull_chain"
    ),
    0x17F: SwitchInfo(
        name="pull_chain",
        description="A hanging pull chain",
        visual_type="pull_chain"
    ),
}


def is_switch(item_id: int) -> bool:
    """Check if an object ID is a switch."""
    # Include the lever (0x161) and switch (0x162) in the decal range, which work as switches
    return (SWITCH_ID_MIN <= item_id <= SWITCH_ID_MAX) or item_id in (0x161, 0x162)


def get_switch_info(item_id: int) -> Optional[SwitchInfo]:
    """Get switch information for an object ID."""
    return SWITCH_TYPES.get(item_id)


def get_switch_type(item_id: int) -> str:
    """Get the switch visual type (button, lever, pull_chain, switch)."""
    info = SWITCH_TYPES.get(item_id)
    return info.visual_type if info else "switch"


def get_switch_name(item_id: int) -> str:
    """Get the switch type name for an object ID."""
    info = SWITCH_TYPES.get(item_id)
    return info.name if info else f"switch_0x{item_id:03X}"


def _clean_object_name(raw_name: str) -> str:
    """Clean object name by removing article prefix and plural suffix."""
    if not raw_name:
        return ""
    # Remove article prefix (a_, an_, some_)
    if raw_name.startswith("a_"):
        name = raw_name[2:]
    elif raw_name.startswith("an_"):
        name = raw_name[3:]
    elif raw_name.startswith("some_"):
        name = raw_name[5:]
    else:
        name = raw_name
    # Remove plural suffix
    if "&" in name:
        name = name.split("&")[0]
    return name


# Trap descriptions are shared with the traps module
from .traps import describe_trap_effect, describe_change_terrain, TILE_TYPE_NAMES


def describe_switch_effect(trap_id: int, trap_quality: int, trap_owner: int,
                           trap_x: int, trap_y: int, level_num: int,
                           object_names: list = None, target_obj=None,
                           switch_x: int = -1, switch_y: int = -1,
                           level_objects: dict = None,
                           trap_messages: list = None,
                           spell_names: list = None,
                           trap=None) -> str:
    """
    Generate a clean, user-friendly description of what a switch does.

    Args:
        trap_id: The trap object ID (0x180-0x19F)
        trap_quality: The trap's quality field
        trap_owner: The trap's owner field
        trap_x: The trap's tile X coordinate (target location for terrain changes)
        trap_y: The trap's tile Y coordinate
        level_num: The level slot
        object_names: Optional list of object names for identifying created objects
        target_obj: Optional target object (for create/delete object traps)
        switch_x: The switch's tile X coordinate (for finding nearby doors)
        switch_y: The switch's tile Y coordinate
        level_objects: Dict of all objects on the level (for finding doors)
        trap_messages: Optional list of trap messages from STRINGS.PAK block 9
        spell_names: Optional list of spell names from STRINGS.PAK block 6
        trap: Optional trap object, for the fields beyond quality and owner

    Returns:
        Clean human-readable effect description
    """
    z_pos = getattr(trap, 'z_pos', 0) if trap is not None else 0
    heading = getattr(trap, 'heading', 0) if trap is not None else 0
    x_pos = getattr(trap, 'x_pos', 0) if trap is not None else 0
    y_pos = getattr(trap, 'y_pos', 0) if trap is not None else 0

    # Change terrain trap: say whether it opens or closes a passage
    if trap_id == 0x185:
        tile_type = (trap_quality & 1) | ((heading & 7) << 1)
        where = f" at ({trap_x}, {trap_y})" if trap_x > 0 or trap_y > 0 else ""
        if tile_type == 0:
            return f"Closes passage{where}"
        if tile_type == 1:
            return f"Opens passage{where}"
        if tile_type in TILE_TYPE_NAMES:
            return f"Creates {TILE_TYPE_NAMES[tile_type].lower()}{where}"
        return f"Changes terrain{where}"

    # Door traps: find the door nearest the switch
    door_x, door_y = (switch_x, switch_y) if trap_id == 0x188 else (trap_x, trap_y)

    description = describe_trap_effect(
        trap_id, trap_quality, trap_owner, z_pos,
        door_x, door_y, level_num,
        is_quantity=bool(getattr(trap, 'is_quantity', False)) if trap is not None else False,
        quantity_or_link=getattr(trap, 'quantity_or_link', 0) if trap is not None else 0,
        level_objects=level_objects,
        object_names=object_names,
        trap_messages=trap_messages,
        spell_names=spell_names,
        heading=heading, x_pos=x_pos, y_pos=y_pos,
    )
    if trap_id == 0x187 and target_obj is not None and object_names and target_obj.item_id < len(object_names):
        return f"Spawns {_clean_object_name(object_names[target_obj.item_id])}"
    if trap_id == 0x18B and target_obj is not None and object_names and target_obj.item_id < len(object_names):
        return f"Removes {_clean_object_name(object_names[target_obj.item_id])}"
    return description
