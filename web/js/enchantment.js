/**
 * Enchantment decoding for Ultima Underworld II objects (browser side)
 *
 * Decodes the spell an object carries the way the Underworld engine does (UW2
 * encodes enchantments like UW1) and builds
 * the same effect text as the base game export, so a save game describes its
 * objects itself instead of borrowing the base game's text for the same slot.
 *
 * Mirrors src/resolvers/enchantment_resolver.py; keep the two in step.
 *
 * Objects are raw save objects from save-parser.js (item_id, flags,
 * is_enchanted, is_quantity, quantity_or_link, next_index, quality, owner,
 * tile_x, tile_y), and `objects` is the level's objects by index.
 */
(function initEnchantment(global) {
    'use strict';

    const A_SPELL_ID = 0x120;       // Spell object: carries a wand's (or sceptre's) spell and charges
    const DAMAGE_TRAP_ID = 0x180;   // Damage trap: linked from poisoned potions
    const LOCK_ID = 0x10F;          // Lock object: linked from locked doors and containers

    // String block 6 index of the first weapon bonus (Minor Accuracy); armour bonuses start 16 later
    const WEAPON_BONUS_STRINGS = 448;
    const ARMOR_BONUS_OFFSET = 16;

    /**
     * Find the first object of a type reachable from an object index: each object,
     * then the objects it links to (its contents), then the next object in the chain.
     * @returns {Object|null}
     */
    function findInObjectChain(head, itemId, objects, seen = new Set()) {
        while (head && !seen.has(head)) {
            seen.add(head);
            const obj = objects[head];
            if (!obj) return null;
            if (obj.item_id === itemId) return obj;
            if (!obj.is_quantity && obj.quantity_or_link) {
                const found = findInObjectChain(obj.quantity_or_link, itemId, objects, seen);
                if (found) return found;
            }
            head = obj.next_index;
        }
        return null;
    }

    /**
     * Decode the spell an object carries.
     * @returns {{stringIndex: number, spellObject: Object|null}|null} String block 6 index of the
     *   spell's name and the linked spell object (null when the spell is on the object itself)
     */
    function getEnchantment(obj, objects) {
        const majorClass = obj.item_id >> 6;
        if (majorClass === 6) return null;  // Traps and triggers

        let source;
        let spellObject = null;
        if (obj.is_quantity || !obj.quantity_or_link) {
            // The spell is stored on the object itself
            if (!obj.is_quantity || !obj.is_enchanted || majorClass === 5) return null;
            source = obj;
        } else {
            // The object links to a spell object (wands, sceptres, some gems)
            if (!objects) return null;
            spellObject = findInObjectChain(obj.quantity_or_link, A_SPELL_ID, objects);
            if (!spellObject) return null;
            source = spellObject;
        }

        const value = source.quantity_or_link & 0x1FF;
        let stringIndex;
        if (source.flags & 0x4) {
            const major = value >> 6;
            const minor = value & 0x3F;
            stringIndex = major === 0 ? 256 + minor : ((major + 12) << 4) + minor;
        } else if ((value >> 4) === 0xC) {
            // Accuracy/damage bonus, or protection/toughness on armour (minor class 2-3)
            const isArmor = ((obj.item_id & 0x30) >> 4) >= 2;
            stringIndex = WEAPON_BONUS_STRINGS + (isArmor ? ARMOR_BONUS_OFFSET : 0) + (value & 0xF);
        } else {
            stringIndex = value;
        }
        return { stringIndex, spellObject };
    }

    /** The damage trap a poisoned potion links to, or null. */
    function findPoisonTrap(obj, objects) {
        if (obj.is_quantity || !obj.quantity_or_link || !objects) return null;
        return findInObjectChain(obj.quantity_or_link, DAMAGE_TRAP_ID, objects);
    }

    /**
     * Whether an object type can show an enchantment of its own: carried items and
     * fixtures such as fountains, but not creatures or containers (what they hold
     * carries the enchantments), world objects, traps, triggers, locks or spell objects.
     */
    function canCarryEnchantment(itemId) {
        if (itemId >= 0x140) return false;
        if ((itemId >= 0x40 && itemId <= 0x7F) || (itemId >= 0x80 && itemId <= 0x8F)) return false;
        return itemId !== LOCK_ID && itemId !== A_SPELL_ID;
    }

    function getItemEnchantment(obj, objects) {
        if (!canCarryEnchantment(obj.item_id)) return null;
        return getEnchantment(obj, objects);
    }

    /**
     * Spell names, descriptions and special wands from the base game data
     * (web_map_data.json `spells` and `special_wands`).
     */
    function createSpellBook(baseData) {
        const spells = (baseData && baseData.spells) || {};
        const names = spells.names || {};
        const descriptions = spells.descriptions || {};
        const specialWands = new Map(
            ((baseData && baseData.special_wands) || []).map(w => [`${w.level},${w.tile_x},${w.tile_y}`, w.name])
        );
        return {
            name: (index) => names[index] || '',
            format: (name) => {
                if (!name) return '';
                const desc = descriptions[name];
                return desc ? `${name} (${desc})` : name;
            },
            specialWand: (levelNum, tileX, tileY) => specialWands.get(`${levelNum},${tileX},${tileY}`) || null,
        };
    }

    /**
     * A wand's spell name and charges left: the linked spell object's quality,
     * or the wand's own quality when it holds its spell directly.
     * @returns {{spell: string, charges: number}}
     */
    function getWandSpellAndCharges(obj, objects, book) {
        const enchantment = getItemEnchantment(obj, objects);
        if (!enchantment) return { spell: '', charges: obj.quality };
        const charges = enchantment.spellObject ? enchantment.spellObject.quality : obj.quality;
        return { spell: book.name(enchantment.stringIndex), charges };
    }

    function enchantmentText(enchantment, book) {
        const name = book.name(enchantment.stringIndex);
        return name ? book.format(name) : `Enchantment #${enchantment.stringIndex}`;
    }

    /**
     * Effect text for an item: wand spell and charges, key lock, spell scroll or
     * book text reference, potion (including poisoned ones), or any other enchantment.
     * @returns {string} Effect text, or '' if the item has none
     */
    function describeItemEffect(obj, objects, levelNum, book) {
        const id = obj.item_id;

        // Wands: spell and charges left
        if (id >= 0x98 && id <= 0x9B) {
            const { spell, charges } = getWandSpellAndCharges(obj, objects, book);
            const special = book.specialWand(levelNum, obj.tile_x, obj.tile_y);
            if (special) return `${special} (${charges} charges)`;
            if (spell) return `${book.format(spell)} (${charges} charges)`;
            return charges > 0 ? `Unknown spell (${charges} charges)` : 'Empty';
        }

        // Keys: the lock they open
        if (id >= 0x102 && id <= 0x10E) {
            return obj.owner > 0 ? `Opens lock #${obj.owner}` : '';
        }

        const enchantment = getItemEnchantment(obj, objects);

        // Books and scrolls (not the map): a spell scroll casts its spell, other books point at their text
        if (id >= 0x130 && id <= 0x138) {
            if (enchantment) {
                const name = book.name(enchantment.stringIndex);
                return name ? `Spell: ${book.format(name)}` : `Spell #${enchantment.stringIndex}`;
            }
            if (obj.is_quantity && obj.quantity_or_link >= 512) return `Text #${obj.quantity_or_link - 512}`;
            return '';
        }

        if (enchantment) return enchantmentText(enchantment, book);

        // A potion with no spell may be poisoned
        if (id >= 0xE1 && id <= 0xE7 && findPoisonTrap(obj, objects)) return book.format('Poison');
        return '';
    }

    /**
     * Description text that depends on the spell: potions ("Potion of Heal") and
     * wands ("Wand of Fireball"). Returns null for other objects, whose
     * description doesn't come from the spell.
     * @returns {string|null}
     */
    function describeSpellItem(obj, objects, levelNum, book) {
        const id = obj.item_id;
        if (id >= 0x98 && id <= 0x9B) {
            const { spell, charges } = getWandSpellAndCharges(obj, objects, book);
            const special = book.specialWand(levelNum, obj.tile_x, obj.tile_y);
            if (special) return `${special} (${charges} charges)`;
            if (spell) return `Wand of ${spell}`;
            return `Wand (${charges} charges)`;
        }
        if (id >= 0xE1 && id <= 0xE7) {
            const enchantment = getItemEnchantment(obj, objects);
            if (enchantment) {
                const name = book.name(enchantment.stringIndex);
                return name ? `Potion of ${name}` : `Potion (effect #${enchantment.stringIndex})`;
            }
            return findPoisonTrap(obj, objects) ? 'Potion of Poison' : '';
        }
        return null;
    }

    global.Enchantment = Object.freeze({
        getEnchantment,
        getItemEnchantment,
        findInObjectChain,
        findPoisonTrap,
        canCarryEnchantment,
        createSpellBook,
        getWandSpellAndCharges,
        describeItemEffect,
        describeSpellItem,
    });
})(window);
