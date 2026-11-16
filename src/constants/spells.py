"""
Spell constants for Ultima Underworld II.

Spells are organized into 8 circles of increasing power. The player can cast
the 50 spells listed in the game manual ("The Eight Circles of Runic Magic"),
by putting their runes on the rune shelf in order. The other names in the
game's spell list (STRINGS.PAK block 6) are effects of items, potions, traps
and creatures' spells.

From the manual:
- A spell costs 3 Mana per circle (a First Circle spell costs 3).
- To cast a spell, the character's level, halved and rounded up, must equal
  or exceed the spell's circle (a Fourth Circle spell needs level 7).

Data from:
- Ultima Underworld II manual, pages 30-32 (spells, runes, descriptions)
- STRINGS.PAK block 6 (spell names and internal IDs)
"""

from typing import Dict, List, Set

# Rune combinations of the player's spells, as printed in the manual
SPELL_RUNES: Dict[str, List[str]] = {
    # First Circle
    "Create Food": ["In", "Mani", "Ylem"],
    "Detect Trap": ["Wis", "Jux"],
    "Light": ["In", "Lor"],
    "Luck": ["Bet", "Ort", "In"],
    "Magic Arrow": ["Ort", "Jux"],
    "Resist Blows": ["Bet", "In", "Sanct"],

    # Second Circle
    "Cause Fear": ["Quas", "Corp"],
    "Deadly Seeker": ["Ort", "Wis", "Jux"],
    "Leaping": ["Uus", "Por"],          # "Jump" in the manual
    "Lesser Heal": ["In", "Bet", "Mani"],
    "Rune of Flame": ["In", "Flam", "Jux"],
    "Slow Fall": ["Rel", "Des", "Por"],

    # Third Circle
    "Bleeding": ["Jux", "Mani"],
    "Cure Poison": ["An", "Nox"],
    "Dispel Rune": ["An", "Jux", "Ort"],
    "Lightning": ["Ort", "Grav"],
    "Night Vision": ["Quas", "Lor"],
    "Speed": ["Rel", "Tym", "Por"],
    "Water Walk": ["Ylem", "Por"],

    # Fourth Circle
    "Flameproof": ["Sanct", "Flam"],
    "Heal": ["In", "Mani"],
    "Missile Protection": ["Grav", "Sanct", "Por"],
    "Poison Weapon": ["Nox", "Jux", "Ylem"],
    "Remove Trap": ["An", "Jux"],
    "Study Monster": ["Wis", "Mani"],

    # Fifth Circle
    "Fireball": ["Por", "Flam"],
    "Levitate": ["Uus", "Hur", "Por"],
    "Name Enchantment": ["Ort", "Wis", "Ylem"],
    "Open": ["Ex", "Ylem"],
    "Smite Undead": ["An", "Corp", "Mani"],
    "Telekinesis": ["Ort", "Por", "Ylem"],

    # Sixth Circle
    "Charm": ["Quas", "Rel", "Wis"],
    "Daylight": ["Vas", "In", "Lor"],
    "Gate Travel": ["Vas", "Rel", "Por"],
    "Greater Heal": ["Vas", "In", "Mani"],
    "Invisibility": ["Vas", "Sanct", "Lor"],
    "Paralyze": ["An", "Ex", "Por"],
    "Sheet Lightning": ["Vas", "Ort", "Grav"],

    # Seventh Circle
    "Magic Satellite": ["Ort", "Por", "Grav"],
    "Mass Confusion": ["Vas", "An", "Wis"],
    "Portal": ["Vas", "Ex", "Ylem"],
    "Reveal": ["Ort", "An", "Quas"],
    "Shockwave": ["Jux", "Hur"],

    # Eighth Circle
    "Flame Wind": ["Flam", "Hur"],
    "Fly": ["Vas", "Hur", "Por"],
    "Freeze Time": ["An", "Tym"],
    "Iron Flesh": ["In", "Vas", "Sanct"],
    "Restoration": ["Vas", "Mani"],
    "Roaming Sight": ["Ort", "Por", "Wis"],
}

# Spell circle assignments (manual)
SPELL_CIRCLES: Dict[str, int] = {
    # First Circle
    "Create Food": 1,
    "Detect Trap": 1,
    "Light": 1,
    "Luck": 1,
    "Magic Arrow": 1,
    "Resist Blows": 1,

    # Second Circle
    "Cause Fear": 2,
    "Deadly Seeker": 2,
    "Leaping": 2,
    "Lesser Heal": 2,
    "Rune of Flame": 2,
    "Slow Fall": 2,

    # Third Circle
    "Bleeding": 3,
    "Cure Poison": 3,
    "Dispel Rune": 3,
    "Lightning": 3,
    "Night Vision": 3,
    "Speed": 3,
    "Water Walk": 3,

    # Fourth Circle
    "Flameproof": 4,
    "Heal": 4,
    "Missile Protection": 4,
    "Poison Weapon": 4,
    "Remove Trap": 4,
    "Study Monster": 4,

    # Fifth Circle
    "Fireball": 5,
    "Levitate": 5,
    "Name Enchantment": 5,
    "Open": 5,
    "Smite Undead": 5,
    "Telekinesis": 5,

    # Sixth Circle
    "Charm": 6,
    "Daylight": 6,
    "Gate Travel": 6,
    "Greater Heal": 6,
    "Invisibility": 6,
    "Paralyze": 6,
    "Sheet Lightning": 6,

    # Seventh Circle
    "Magic Satellite": 7,
    "Mass Confusion": 7,
    "Portal": 7,
    "Reveal": 7,
    "Shockwave": 7,

    # Eighth Circle
    "Flame Wind": 8,
    "Fly": 8,
    "Freeze Time": 8,
    "Iron Flesh": 8,
    "Restoration": 8,
    "Roaming Sight": 8,
}

# Mana cost per circle (manual: triple the circle)
SPELL_MANA_COSTS: Dict[int, int] = {circle: circle * 3 for circle in range(1, 9)}

# Minimum character level per circle (manual: level halved and rounded up >= circle)
SPELL_MIN_LEVELS: Dict[int, int] = {circle: circle * 2 - 1 for circle in range(1, 9)}

# Spell descriptions. The player's spells use the manual's wording; the others
# describe what the game's other spell effects do.
SPELL_DESCRIPTIONS: Dict[str, str] = {
    # First Circle
    "Create Food": "Causes a helping of food to appear (instantaneous)",
    "Detect Trap": "Informs the caster of any non-magical traps on an object (targeted)",
    "Light": "Provides illumination (duration)",
    "Luck": "In combat, improves the odds in the caster's favor (duration)",
    "Magic Arrow": "Fires a magic arrow at an opponent (missile)",
    "Resist Blows": "Offers the same protection as a suit of head-to-toe armor (duration)",

    # Second Circle
    "Cause Fear": "Can cause an opponent to lose heart and flee (targeted)",
    "Deadly Seeker": "Releases a projectile that tracks down and strikes an opponent (missile)",
    "Leaping": "Increases the height and distance of the caster's jumping ability (duration)",
    "Lesser Heal": "Heals the caster's minor wounds (instantaneous)",
    "Rune of Flame": "Creates a floating rune that explodes into flame if disturbed (lasts until disturbed)",
    "Slow Fall": "Briefly allows the caster to float in the air like a feather (duration)",

    # Third Circle
    "Bleeding": "Drains blood from a selected creature (targeted)",
    "Cure Poison": "Acts as an antidote to any poison in the caster's system (instantaneous)",
    "Dispel Rune": "Dispels any magical runes (targeted)",
    "Lightning": "Hurls a bolt of arcane energy at an opponent (missile)",
    "Night Vision": "Allows the caster to see without benefit of torch or candle (duration)",
    "Speed": "Accelerates the caster's thought and movement (duration)",
    "Water Walk": "Allows the caster to walk on water (duration)",

    # Fourth Circle
    "Flameproof": "Briefly grants a partial resistance to damage from flame (duration)",
    "Heal": "Heals the caster of even grievous wounds (instantaneous)",
    "Missile Protection": "Renders the caster invulnerable to most missiles, and protects from others (duration)",
    "Poison Weapon": "Envenoms the caster's weapons (duration)",
    "Remove Trap": "Negates a non-magical trap (targeted)",
    "Study Monster": "Gives the caster knowledge about a creature (targeted)",

    # Fifth Circle
    "Fireball": "Hurls a flaming missile at an opponent (missile)",
    "Levitate": "Briefly allows the caster to rise vertically into the air (duration)",
    "Name Enchantment": "Reveals the true nature of the object it is cast on (targeted)",
    "Open": "Unlocks a locked door or chest (targeted)",
    "Smite Undead": "Destroys an undead creature (targeted)",
    "Telekinesis": "Allows the caster to pick up a single item and use it from a distance (duration)",

    # Sixth Circle
    "Charm": "Causes the target to become friendly toward the caster (targeted)",
    "Daylight": "Provides bright illumination for extended periods of time (duration)",
    "Gate Travel": "Cast on one moonstone, takes the caster instantly to another moonstone",
    "Greater Heal": "Brings the caster back to full Vitality (instantaneous)",
    "Invisibility": "Makes the caster nearly impossible to detect by normal means (duration)",
    "Paralyze": "Prevents the target from moving (targeted)",
    "Sheet Lightning": "A cone of lightning bolts erupts from the caster's hands (instantaneous)",

    # Seventh Circle
    "Magic Satellite": "Creates an object that orbits the caster and explodes on contact with any creature",
    "Mass Confusion": "Causes foes to become disoriented (instantaneous)",
    "Portal": "Transports the caster forward some distance, regardless of intervening objects",
    "Reveal": "Reveals hidden objects and concealed exits near the caster (instantaneous)",
    "Shockwave": "A devastating shockwave expands outward from the caster's body (instantaneous)",

    # Eighth Circle
    "Flame Wind": "Unleashes a storm of fireballs in front of the caster (instantaneous)",
    "Fly": "Allows the caster to fly for a time, then glide gently to the ground (duration)",
    "Freeze Time": "Stops the flow of time for all save the caster (duration)",
    "Iron Flesh": "Greatly increases resistance to damage (duration)",
    "Restoration": "Restores the caster to full health, wakefulness and satiation (instantaneous)",
    "Roaming Sight": "Lets the caster move his or her point of view at will (duration)",

    # Light levels (spell IDs 0-7)
    "Darkness": "Removes light, level 0",
    "Burning Match": "Minimal light, level 1",
    "Candlelight": "Low light, level 2",
    "Magic Lantern": "Moderate light, level 4",
    "Sunlight": "Maximum light, level 7",

    # Healing and mana tiers (spell IDs 64-79 and 160-175)
    "Enhanced Heal": "Restores a large amount of Vitality",
    "Increase Mana": "Small mana restoration",
    "Mana Boost": "Moderate mana restoration",
    "Regain Mana": "Large mana restoration",
    "Restore Mana": "Full mana restoration",
    "Regeneration": "Vitality regenerates over time",
    "Mana Regeneration": "Mana regenerates over time",

    # Item and creature effects
    "Stealth": "Reduces the noise the wearer makes",
    "Conceal": "Low-level invisibility",
    "Poison Resistance": "Resistance to poison",
    "Magic Protection": "Protection against magic",
    "Greater Magic Protection": "Strong protection against magic",
    "Valor": "Bolsters courage in combat",
    "Thick Skin": "Resistance to damage",
    "Bouncing": "Falls bounce instead of hurting",
    "Locate": "Shows where the caster is",
    "Dispel Hunger": "Removes hunger",
    "Repel Undead": "Drives undead away",
    "Frost": "Freezing attack",
    "Rune of Stasis": "Creates a rune that paralyzes whoever disturbs it",
    "Mending": "Repairs an item",
    "Map Area": "Maps the surrounding area",
    "Enchantment": "Enchants an item",
    "Summon Demon": "Summons a demon",
    "Tremor": "Earthquake effect",
    "Smite Foe": "Strikes down an opponent",
    "Armageddon": "Destroys almost all objects and creatures in the area",
    "Mass Paralyze": "Paralyzes all creatures nearby",
    "Acid": "Acid attack",
    "Acid Spit": "Spits acid at a target",
    "Local Teleport": "Teleports a short distance",
    "Snowballs": "Hurls snowballs",
    "Electrical Bolt": "Electrical attack",
    "Mind Blast": "Psychic attack",
    "Basilisk Oil": "Basilisk oil effect",
    "Hallucination": "Causes hallucinations",
    "Altara": "Altara's effect",
    "Curse": "Curses the target",
    "Cursed": "The item is cursed",
    "Summon Monster": "Summons a creature",

    # Weapon and armour enchantments (spell IDs 448-479)
    "Minor Accuracy": "Weapon accuracy +1",
    "Major Accuracy": "Weapon accuracy +2",
    "Great Accuracy": "Weapon accuracy +3",
    "Unsurpassed Accuracy": "Weapon accuracy +4",
    "Minor Damage": "Weapon damage +1",
    "Major Damage": "Weapon damage +2",
    "Great Damage": "Weapon damage +3",
    "Unsurpassed Damage": "Weapon damage +4",
    "LifeStealer": "Drains life from the target",
    "Undead Bane": "Extra damage against undead",
    "Fire Doom": "Extra fire damage",
    "Stone Strike": "Extra damage against stone creatures",
    "Minor Protection": "Armor protection +1",
    "Protection": "Armor protection +2",
    "Additional Protection": "Armor protection +3",
    "Major Protection": "Armor protection +4",
    "Great Protection": "Armor protection +5",
    "Very Great Protection": "Armor protection +6",
    "Tremendous Protection": "Armor protection +7",
    "Unsurpassed Protection": "Armor protection +8",
    "Minor Toughness": "Item durability +1",
    "Toughness": "Item durability +2",
    "Additional Toughness": "Item durability +3",
    "Major Toughness": "Item durability +4",
    "Great Toughness": "Item durability +5",
    "Very Great Toughness": "Item durability +6",
    "Tremendous Toughness": "Item durability +7",
    "Unsurpassed Toughness": "Item durability +8",
}

# UW2's manual lists every spell the player can cast, so none are undocumented
UNDOCUMENTED_SPELLS: Set[str] = set()

# Effects in the game's spell list that the player can't cast from runes
# (light tiers, healing/mana tiers and other item or creature effects)
NPC_ONLY_SPELLS: Set[str] = {
    "Darkness",
    "Burning Match",
    "Candlelight",
    "Magic Lantern",
    "Sunlight",
    "Enhanced Heal",
    "Increase Mana",
    "Mana Boost",
    "Regain Mana",
    "Restore Mana",
    "Regeneration",
    "Mana Regeneration",
    "Poison Resistance",
    "Magic Protection",
    "Greater Magic Protection",
}

# Player-castable spells with known rune combinations
PLAYER_SPELLS: Set[str] = set(SPELL_RUNES.keys())

# Protection spells
PROTECTION_SPELL_TIERS: Dict[str, Dict] = {
    "Resist Blows": {"tier": "small"},   # Circle 1
    "Iron Flesh": {"tier": "major"},     # Circle 8
}

# Light spell intensity levels (internal spell IDs 0-7)
LIGHT_SPELL_LEVELS: Dict[str, int] = {
    "Darkness": 0,
    "Burning Match": 1,
    "Candlelight": 2,
    "Light": 3,          # Player castable
    "Magic Lantern": 4,
    "Night Vision": 5,
    "Daylight": 6,       # Player castable
    "Sunlight": 7,
}

# Healing spell tiers (internal spell IDs 64-79, four potencies each)
HEALING_SPELL_TIERS: Dict[str, Dict] = {
    "Lesser Heal": {"ids": (64, 67)},
    "Heal": {"ids": (68, 71)},
    "Enhanced Heal": {"ids": (72, 75)},
    "Greater Heal": {"ids": (76, 79)},
}

# Enchantment spell ranges (internal spell IDs 448-479)
# Used for weapon/armor enchantments
ENCHANTMENT_SPELL_RANGES: Dict[str, tuple] = {
    "Accuracy": (448, 451),     # Minor to Unsurpassed Accuracy
    "Damage": (452, 455),       # Minor to Unsurpassed Damage
    "Weapon Specials": (456, 463),  # LifeStealer, Undead Bane, Fire Doom, Stone Strike, ...
    "Protection": (464, 471),   # Minor to Unsurpassed Protection
    "Toughness": (472, 479),    # Minor to Unsurpassed Toughness
}


def get_spell_mana_cost(spell_name: str) -> int:
    """Get the mana cost for a spell."""
    circle = SPELL_CIRCLES.get(spell_name, 0)
    return SPELL_MANA_COSTS.get(circle, 0)


def get_spell_min_level(spell_name: str) -> int:
    """Get the minimum player level required for a spell."""
    circle = SPELL_CIRCLES.get(spell_name, 0)
    return SPELL_MIN_LEVELS.get(circle, 0)


def is_undocumented_spell(spell_name: str) -> bool:
    """Check if a spell is undocumented (not in original manual)."""
    return spell_name in UNDOCUMENTED_SPELLS


def get_spell_info(spell_name: str) -> Dict:
    """Get complete information about a spell."""
    circle = SPELL_CIRCLES.get(spell_name, 0)
    return {
        "name": spell_name,
        "circle": circle,
        "mana_cost": SPELL_MANA_COSTS.get(circle, 0),
        "min_level": SPELL_MIN_LEVELS.get(circle, 0),
        "runes": SPELL_RUNES.get(spell_name, []),
        "description": SPELL_DESCRIPTIONS.get(spell_name, ""),
        "undocumented": spell_name in UNDOCUMENTED_SPELLS,
        "npc_only": spell_name in NPC_ONLY_SPELLS,
    }
