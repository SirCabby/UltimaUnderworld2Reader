"""
Rune constants for Ultima Underworld II spell casting.

Runes are magical syllables used to cast spells. Each rune has a name
and an associated meaning. Combining runes in the correct order casts spells.

The 24 runestones are object IDs 0xE8 (An) to 0xFF (Ylem); 0xE0 is a blank
runestone. The meanings are the ones on the manual's "Runes of Magic" page.
"""

# Rune names by ID (rune item object = 0xE8 + ID)
# These are the 24 runestones the player can collect
RUNE_NAMES = {
    0: "An",      # Negate
    1: "Bet",     # Small
    2: "Corp",    # Death
    3: "Des",     # Down
    4: "Ex",      # Freedom
    5: "Flam",    # Flame
    6: "Grav",    # Energy/Field
    7: "Hur",     # Wind
    8: "In",      # Create/Make
    9: "Jux",     # Danger/Harm
    10: "Kal",    # Summon/Invoke
    11: "Lor",    # Light
    12: "Mani",   # Life/Heal
    13: "Nox",    # Poison
    14: "Ort",    # Magic
    15: "Por",    # Movement
    16: "Quas",   # Illusion
    17: "Rel",    # Change
    18: "Sanct",  # Protection
    19: "Tym",    # Time
    20: "Uus",    # Up
    21: "Vas",    # Great
    22: "Wis",    # Knowledge
    23: "Ylem",   # Matter
}

# Rune meanings - what each syllable represents
RUNE_MEANINGS = {
    "An": "Negate",
    "Bet": "Small",
    "Corp": "Death",
    "Des": "Down",
    "Ex": "Freedom",
    "Flam": "Flame",
    "Grav": "Energy",
    "Hur": "Wind",
    "In": "Cause",
    "Jux": "Harm",
    "Kal": "Summon",
    "Lor": "Light",
    "Mani": "Life",
    "Nox": "Poison",
    "Ort": "Magic",
    "Por": "Movement",
    "Quas": "Illusion",
    "Rel": "Change",
    "Sanct": "Protection",
    "Tym": "Time",
    "Uus": "Raise",
    "Vas": "Great",
    "Wis": "Knowledge",
    "Ylem": "Matter",
}
