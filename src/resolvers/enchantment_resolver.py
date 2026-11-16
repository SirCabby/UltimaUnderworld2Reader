"""
Enchantment resolution for weapons, armor, and other items.

Decodes the spell an object carries the way the Underworld engine does it, and
turns it into the effect text the exports show. UW2 encodes enchantments the
same way UW1 does.

The decoding follows the engine as reconstructed in the UnderworldGodot project
(MagicEnchantment.GetSpellEnchantment and NameEnchantment):

- An object stores its spell itself when its "is_quantity" flag is set: its
  enchant flag must be set too, and doors, furniture and other world objects
  (major class 5) never carry one.
- Otherwise an object that links to other objects (a wand, a sceptre) carries
  the spell of the first spell object (0x120) found down that link chain; the
  spell object's quality holds the charges left.
- The spell's value is the low 9 bits of the link field. Flag bit 2 (bit 11 of
  word 0) chooses how it maps onto the spell names in string block 6:
    - set: values 0-63 name spells 256-319, and higher values name spells from
      208 up (64 -> 208), so 64 is "Altara" and 68 is "Hallucination"
    - clear: the value is the string index itself, except that 192-207 name
      the weapon and armour bonuses at 448-479 (Minor Accuracy ... Unsurpassed
      Toughness), with armour 16 higher than weapons
- A potion with no spell that links to a damage trap is a poison potion.

UW2's potions are object types 0xE1-0xE7 (seven colours); any colour can hold
any spell.
"""

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from ..constants import SPELL_DESCRIPTIONS, get_special_wand_info
from .spell_resolver import get_spell_names

A_SPELL_ID = 0x120       # Spell object: carries a wand's (or sceptre's) spell and charges
DAMAGE_TRAP_ID = 0x180   # Damage trap: linked from poisoned potions
LOCK_ID = 0x10F          # Lock object: linked from locked doors and containers
POTION_IDS = range(0xE1, 0xE8)   # Black, purple, yellow, green, red, colorless, brown
KEY_IDS = range(0x102, 0x10F)    # Keys (0x101 is the lockpick)
BOOK_SCROLL_IDS = range(0x130, 0x139)  # Books 0x130-0x133 and 0x138, scrolls 0x134-0x137

# String block 6 index of the first weapon bonus (Minor Accuracy); armour bonuses start 16 later
WEAPON_BONUS_STRINGS = 448
ARMOR_BONUS_OFFSET = 16


@dataclass(frozen=True)
class Enchantment:
    """A spell an object carries, as the game engine decodes it."""
    string_index: int            # Index of the spell's name in string block 6
    spell_object: Any = None     # The linked spell object (0x120), when the spell isn't on the object itself


def find_in_object_chain(head: int, item_id: int, objects: Mapping[int, Any],
                         _seen: Optional[set] = None) -> Optional[Any]:
    """
    Find the first object of a given type reachable from an object index.

    Searches the way the engine's FindMatchInObjectChain does: each object,
    then the objects it links to (its contents), then the next object in the
    chain.

    Args:
        head: Index of the first object to check
        item_id: Object type to find
        objects: The level's objects by index (raw level parser objects)

    Returns:
        The matching object, or None
    """
    seen = set() if _seen is None else _seen
    while head and head not in seen:
        seen.add(head)
        obj = objects.get(head)
        if obj is None:
            return None
        if obj.item_id == item_id:
            return obj
        if not obj.is_quantity and obj.quantity_or_link:
            found = find_in_object_chain(obj.quantity_or_link, item_id, objects, seen)
            if found is not None:
                return found
        head = obj.next_index
    return None


def get_enchantment(obj, objects: Optional[Mapping[int, Any]] = None) -> Optional[Enchantment]:
    """
    Decode the spell an object carries.

    Args:
        obj: Raw level parser object (item_id, flags, is_enchanted, is_quantity,
             quantity_or_link, next_index)
        objects: The level's objects by index, to follow links to spell objects

    Returns:
        The enchantment, or None if the object carries no spell
    """
    major_class = obj.item_id >> 6
    if major_class == 6:  # Traps and triggers
        return None

    if obj.is_quantity or not obj.quantity_or_link:
        # The spell is stored on the object itself
        if not obj.is_quantity or not obj.is_enchanted or major_class == 5:
            return None
        source, spell_object = obj, None
    else:
        # The object links to a spell object (wands, sceptres, some gems)
        if objects is None:
            return None
        spell_object = find_in_object_chain(obj.quantity_or_link, A_SPELL_ID, objects)
        if spell_object is None:
            return None
        source = spell_object

    value = source.quantity_or_link & 0x1FF
    if source.flags & 0x4:
        major, minor = value >> 6, value & 0x3F
        string_index = 256 + minor if major == 0 else ((major + 12) << 4) + minor
    elif value >> 4 == 0xC:
        # Accuracy/damage bonus, or protection/toughness on armour (minor class 2-3)
        is_armor = ((obj.item_id & 0x30) >> 4) >= 2
        string_index = WEAPON_BONUS_STRINGS + (ARMOR_BONUS_OFFSET if is_armor else 0) + (value & 0xF)
    else:
        string_index = value
    return Enchantment(string_index, spell_object)


def find_poison_trap(obj, objects: Optional[Mapping[int, Any]]) -> Optional[Any]:
    """Return the damage trap a poisoned potion links to, or None."""
    if obj.is_quantity or not obj.quantity_or_link or objects is None:
        return None
    return find_in_object_chain(obj.quantity_or_link, DAMAGE_TRAP_ID, objects)


def can_carry_enchantment(item_id: int) -> bool:
    """
    Whether an object type can show an enchantment of its own.

    That covers carried items and fixtures such as fountains. Creatures and
    containers are left out, since what they hold carries the enchantments.
    Doors, furniture, switches, traps, triggers, locks and spell objects
    themselves are left out too.
    """
    if item_id >= 0x140:
        return False
    if 0x40 <= item_id <= 0x7F or 0x80 <= item_id <= 0x8F:
        return False
    return item_id not in (LOCK_ID, A_SPELL_ID)


def format_spell(spell_name: str) -> str:
    """Format a spell name with its description, e.g. "Heal (Restores 10-20 HP randomly)"."""
    if not spell_name:
        return ""
    desc = SPELL_DESCRIPTIONS.get(spell_name, "")
    return f"{spell_name} ({desc})" if desc else spell_name


def get_item_enchantment(item, objects: Optional[Mapping[int, Any]]) -> Optional[Enchantment]:
    """
    Decode the enchantment of a placed item (GameObjectInfo) from its level's raw objects.

    Args:
        item: Placed item with object_id and index
        objects: The level's raw objects by index

    Returns:
        The enchantment, or None
    """
    if not objects or not can_carry_enchantment(item.object_id):
        return None
    raw = objects.get(item.index)
    if raw is None:
        return None
    return get_enchantment(raw, objects)


def get_wand_spell_and_charges(item, objects: Optional[Mapping[int, Any]],
                               spell_names: Dict[int, str]) -> Tuple[str, int]:
    """
    Resolve a wand's spell name and remaining charges.

    The charges are the quality of the linked spell object. A wand that holds
    its spell directly has no spell object, so its own quality is reported.

    Returns:
        (spell name or "", charges)
    """
    enchantment = get_item_enchantment(item, objects)
    if enchantment is None:
        return "", item.quality
    charges = enchantment.spell_object.quality if enchantment.spell_object is not None else item.quality
    return spell_names.get(enchantment.string_index, ""), charges


def _enchantment_text(enchantment: Enchantment, spell_names: Dict[int, str]) -> str:
    name = spell_names.get(enchantment.string_index, "")
    return format_spell(name) if name else f"Enchantment #{enchantment.string_index}"


def describe_item_effect(item, objects: Optional[Mapping[int, Any]],
                         spell_names: Dict[int, str]) -> str:
    """
    Describe the effect of a placed item, as shown in the exports.

    Covers wand spells and charges, key locks, spell scrolls and book text
    references, potions (including poisoned ones) and the enchantment on any
    other item.

    Args:
        item: Placed item (GameObjectInfo)
        objects: The item's level's raw objects by index
        spell_names: Spell names from string block 6, by index

    Returns:
        Effect text, or "" if the item has none
    """
    object_id = item.object_id

    # Wands: spell and charges left
    if 0x98 <= object_id <= 0x9B:
        spell, charges = get_wand_spell_and_charges(item, objects, spell_names)
        special_wand = get_special_wand_info(item.level, item.tile_x, item.tile_y)
        if special_wand:
            return f"{special_wand['name']} ({charges} charges)"
        if spell:
            return f"{format_spell(spell)} ({charges} charges)"
        return f"Unknown spell ({charges} charges)" if charges > 0 else "Empty"

    # Keys: the lock they open
    if object_id in KEY_IDS:
        return f"Opens lock #{item.owner}" if item.owner > 0 else ""

    enchantment = get_item_enchantment(item, objects)

    # Books and scrolls: a spell scroll casts its spell, other books point at their text
    if object_id in BOOK_SCROLL_IDS:
        if enchantment is not None:
            name = spell_names.get(enchantment.string_index, "")
            return f"Spell: {format_spell(name)}" if name else f"Spell #{enchantment.string_index}"
        if item.is_quantity and item.quantity >= 512:
            return f"Text #{item.quantity - 512}"
        return ""

    if enchantment is not None:
        return _enchantment_text(enchantment, spell_names)

    # A potion with no spell may be poisoned
    if object_id in POTION_IDS and objects:
        raw = objects.get(item.index)
        if raw is not None and find_poison_trap(raw, objects) is not None:
            return format_spell("Poison")
    return ""


def describe_potion(item, objects: Optional[Mapping[int, Any]], spell_names: Dict[int, str]) -> str:
    """Describe a potion by its spell, e.g. "Potion of Heal", or "" if it has none."""
    enchantment = get_item_enchantment(item, objects)
    if enchantment is not None:
        name = spell_names.get(enchantment.string_index, "")
        return f"Potion of {name}" if name else f"Potion (effect #{enchantment.string_index})"
    raw = objects.get(item.index) if objects else None
    if raw is not None and find_poison_trap(raw, objects) is not None:
        return "Potion of Poison"
    return ""


class EnchantmentResolver:
    """
    Resolves enchantment effects for items, with spell names from the game strings.

    Usage:
        resolver = EnchantmentResolver(strings_parser)
        effect = resolver.get_effect(item, level.objects)
    """

    def __init__(self, strings_parser):
        """
        Initialize the enchantment resolver.

        Args:
            strings_parser: Parsed StringsParser with game strings
        """
        self.spell_names = get_spell_names(strings_parser)

    def format_spell_with_description(self, spell_name: str) -> str:
        """Format a spell name with its description if one is known."""
        return format_spell(spell_name)

    def get_enchantment_name(self, obj, objects: Optional[Mapping[int, Any]] = None) -> str:
        """
        Name the spell a raw level object carries.

        Args:
            obj: Raw level parser object
            objects: The level's objects by index, to follow links to spell objects

        Returns:
            The spell name, or "" if the object carries no named spell
        """
        enchantment = get_enchantment(obj, objects)
        if enchantment is None:
            return ""
        return self.spell_names.get(enchantment.string_index, "")

    def get_effect(self, item, objects: Optional[Mapping[int, Any]]) -> str:
        """Describe a placed item's effect (see describe_item_effect)."""
        return describe_item_effect(item, objects, self.spell_names)


def get_item_effect(item, strings_parser, level_parser=None) -> str:
    """
    Get the enchantment/effect description for any placed item.

    Args:
        item: Placed item (GameObjectInfo)
        strings_parser: Parsed StringsParser with game strings
        level_parser: Level parser, to follow links to spell objects and traps

    Returns:
        Effect description string
    """
    objects = None
    if level_parser is not None:
        level = level_parser.get_level(item.level)
        objects = level.objects if level else None
    return describe_item_effect(item, objects, get_spell_names(strings_parser))
