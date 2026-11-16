"""
Skill constants for Ultima Underworld II.

The avatar has 20 skills, each governed by an attribute: Strength (ST),
Dexterity (DX) or Intelligence (IQ). Skill names come from STRINGS.PAK block 2
(strings 31-50); attributes and descriptions from the game manual's skill list.
Experience levels give skill points, which trainers turn into skill increases.
"""

from typing import List, Tuple

# (skill, attribute, description)
SKILLS: List[Tuple[str, str, str]] = [
    ("Attack", "ST", "Offensive fighting: a bonus to your chance to hit when attacking"),
    ("Defense", "ST", "Defending yourself in combat: a penalty against foes trying to strike you"),
    ("Barehand", "ST", "Unarmed combat: a bonus to hit and to damage when fighting with only your fist"),
    ("Sword", "ST", "Swordsmanship: better defense, and a bonus to hit with swords and daggers"),
    ("Axe", "ST", "Axes: better defense, and a bonus to hit with any form of axe"),
    ("Mace", "ST", "Blunt weapons: better defense, and a bonus to hit with a mace or cudgel"),
    ("Missile", "ST", "Missile weapons: more damage with bows, crossbows and slings"),
    ("Mana", "IQ", "Manipulating magical energy: raises your maximum Mana"),
    ("Lore", "IQ", "Identifying items: more accurate information when you Look at an object"),
    ("Casting", "IQ", "The study of spells: better odds of casting a spell, and often stronger effects"),
    ("Traps", "DX", "Rendering traps harmless: automatically disarms any traps you find"),
    ("Search", "DX", "Heightened perception: better odds of spotting hidden doors and traps"),
    ("Track", "DX", "Perceiving animal tracks: tells you when creatures are near"),
    ("Stealth", "DX", "Moving quietly: creatures are less likely to notice you"),
    ("Repair", "DX", "Fixing weapons and armor: better odds of repairing items at an anvil"),
    ("Charisma", "DX", "Influencing others: better deals when bartering"),
    ("Picklock", "DX", "Using lock-picking tools: better odds of opening locked doors and chests"),
    ("Acrobat", "DX", "Tumbling: less damage from falls and collisions, and better jumping"),
    ("Appraise", "DX", "Perceiving the value of goods: helps you judge a deal offered in barter"),
    ("Swimming", "DX", "Speed and endurance swimming: faster in water, and postpones drowning"),
]

ATTRIBUTE_NAMES = {
    "ST": "Strength",
    "DX": "Dexterity",
    "IQ": "Intelligence",
}
