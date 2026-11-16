"""
Food constants for Ultima Underworld II.

Food items are in the ID range 0x0B0-0x0BF (0x0BB-0x0BD are drinks, see
drinks.py). Nutrition values are the game's own, from the food nutrition table
in OBJECTS.DAT (offset 0x0D82, one byte per item 0x0B0-0x0BF). Values of 0xF0
and above mark drinks rather than nutrition.

Hunger matters: a hungry avatar rests badly and regains less Vitality and Mana
while sleeping.
"""

from typing import Dict, Optional

# Nutrition values from OBJECTS.DAT's food table (higher = more filling)
FOOD_NUTRITION: Dict[int, int] = {
    0xB0: 64,   # Piece of meat
    0xB1: 64,   # Piece of meat (second variety)
    0xB2: 12,   # Piece of cheese
    0xB3: 8,    # Apple
    0xB4: 12,   # Ear of corn
    0xB5: 16,   # Loaf of bread
    0xB6: 48,   # Fish
    0xB7: 2,    # Popcorn - least filling
    0xB8: 3,    # Pastry
    0xB9: 0,    # Mushroom - no nutrition
    0xBA: 3,    # Honeycomb
    0xBE: 10,   # Meat-on-a-stick
    0xBF: 64,   # Nutritious wafer
}

# Food item names for reference (from STRINGS.PAK block 4)
FOOD_NAMES: Dict[int, str] = {
    0xB0: "piece of meat",
    0xB1: "piece of meat",
    0xB2: "piece of cheese",
    0xB3: "apple",
    0xB4: "ear of corn",
    0xB5: "loaf of bread",
    0xB6: "fish",
    0xB7: "popcorn",
    0xB8: "pastry",
    0xB9: "mushroom",
    0xBA: "honeycomb",
    0xBE: "meat-on-a-stick",
    0xBF: "nutritious wafer",
}

# Notes about each food item
FOOD_NOTES: Dict[int, str] = {
    0xB0: "Most filling food, with the nutritious wafer",
    0xB1: "Most filling food, with the nutritious wafer",
    0xB2: "Light food",
    0xB3: "Light snack",
    0xB4: "Light food",
    0xB5: "Common food, moderate nutrition",
    0xB6: "Very filling",
    0xB7: "Least filling food in the game",
    0xB8: "Light snack",
    0xB9: "Provides no nutrition",
    0xBA: "Light snack",
    0xBE: "Found in quantity in Killorn Keep",
    0xBF: "Most filling food, with the pieces of meat",
}

# Food ID range constants
FOOD_ID_MIN = 0xB0
FOOD_ID_MAX = 0xBF

# All food IDs (for quick lookup)
FOOD_IDS = set(FOOD_NUTRITION.keys())


def is_food(item_id: int) -> bool:
    """Check if an item ID is a food item."""
    return item_id in FOOD_IDS


def get_food_nutrition(item_id: int) -> Optional[int]:
    """
    Get the nutrition value for a food item.

    Args:
        item_id: The object type ID

    Returns:
        Nutrition value, or None if not a food item
    """
    return FOOD_NUTRITION.get(item_id)


def get_food_note(item_id: int) -> str:
    """
    Get a note/description for a food item.

    Args:
        item_id: The object type ID

    Returns:
        Note string, or empty string if not a food item
    """
    return FOOD_NOTES.get(item_id, "")
