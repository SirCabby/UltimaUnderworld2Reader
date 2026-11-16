"""
Drink constants for Ultima Underworld II.

The drinks are the bottles of ale (0x0BB), water (0x0BC) and wine (0x0BD).
In OBJECTS.DAT's food table they have values of 0xF0 and above (ale 0xFB,
water 0xFF, wine 0xFD) instead of a nutrition value. Ale and wine make the
avatar drunk; the game doesn't document how much, so no intoxication numbers
are given here.

Potions (0x0E1-0x0E7) are separate; see objects.py.
"""

from typing import Dict, Optional

# The game's food-table values for the drinks (raw bytes from OBJECTS.DAT)
DRINK_TABLE_VALUES: Dict[int, int] = {
    0xBB: 0xFB,  # Bottle of ale
    0xBC: 0xFF,  # Bottle of water
    0xBD: 0xFD,  # Bottle of wine
}

# Drink item IDs and names
DRINK_IDS: Dict[int, str] = {
    0xBB: "bottle of ale",
    0xBC: "bottle of water",
    0xBD: "bottle of wine",
}

# Drinks give no nutrition
DRINK_NUTRITION: Dict[int, int] = {
    0xBB: 0,
    0xBC: 0,
    0xBD: 0,
}

# Intoxication amounts aren't known for UW2 (see the module docstring)
DRINK_INTOXICATION: Dict[int, int] = {}

# Alcoholic drinks
ALCOHOLIC_DRINKS = {0xBB, 0xBD}

# Notes about each drink
DRINK_NOTES: Dict[int, str] = {
    0xBB: "Alcoholic - makes you drunk",
    0xBC: "No effect",
    0xBD: "Alcoholic - makes you drunk",
}

# Drink ID range constants
DRINK_ID_MIN = 0xBB
DRINK_ID_MAX = 0xBD

# IDs that are actually beverages
ACTUAL_DRINK_IDS = {0xBB, 0xBC, 0xBD}

# Consumable beverages
CONSUMABLE_DRINK_IDS = {0xBB, 0xBC, 0xBD}


def is_drink(item_id: int) -> bool:
    """Check if an item ID is a drink (excluding potions)."""
    return item_id in ACTUAL_DRINK_IDS


def is_alcoholic(item_id: int) -> bool:
    """Check if a drink is alcoholic (causes intoxication)."""
    return item_id in ALCOHOLIC_DRINKS


def get_drink_nutrition(item_id: int) -> Optional[int]:
    """Get the nutrition value for a drink item (None if not a drink)."""
    return DRINK_NUTRITION.get(item_id)


def get_drink_intoxication(item_id: int) -> Optional[int]:
    """Get the intoxication value for a drink item (unknown in UW2, so None)."""
    return DRINK_INTOXICATION.get(item_id)


def get_drink_note(item_id: int) -> str:
    """Get a note/description for a drink item."""
    return DRINK_NOTES.get(item_id, "")
