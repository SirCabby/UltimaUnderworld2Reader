"""
Mantra constants for Ultima Underworld II.

UW1's shrines raised skills when the avatar chanted a mantra. UW2 has no
shrines: experience levels give skill points, which trainers spend (see
skills.py). STRINGS.PAK block 2 still holds a few of UW1's mantras (INSAHN,
FANLO, SUMM RA, MU AHM, OM CAH) at strings 71-76, but UW2 never uses them.
"""

from typing import List, Tuple

# (mantra, skill(s) affected, effect description, point increase)
COMPLETE_MANTRAS: List[Tuple[str, str, str, str]] = []

# Mapping of mantras to skills for quick lookup
MANTRA_TO_SKILL = {mantra.lower(): skill for mantra, skill, _, _ in COMPLETE_MANTRAS}
