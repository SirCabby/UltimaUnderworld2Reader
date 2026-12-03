# Ultima Underworld II Binary File Formats

This document describes the binary file formats used by Ultima Underworld II: Labyrinth of Worlds (1993),
as this toolkit reads them. Most of UW2's formats are UW1's; the main differences are compressed ARK
archives, 80 level slots grouped into worlds, one texture file for walls and floors, and a new critter
animation format.

## Overview

The game stores data in several proprietary binary formats:

| File | Description |
|------|-------------|
| `STRINGS.PAK` | Huffman-compressed game text |
| `LEV.ARK` | Level data (tilemaps, objects), compressed |
| `CNV.ARK` | Conversation scripts (bytecode VM), compressed |
| `OBJECTS.DAT` | Object class properties |
| `COMOBJ.DAT` | Common object properties |
| `SCD.ARK` | NPC schedules (UW2 only) |
| `T64.TR` | Wall and floor textures, 64x64 |
| `TERRAIN.DAT` | Terrain type of each texture |

These are in the game's `DATA` folder, or inside `game.gog` in GOG's release (see below).

## game.gog - GOG's CD Image

GOG's release doesn't install the data files. It runs the game from `game.gog`, an ISO 9660 image of the
"Ultima Underworld I & II" CD (volume `UW12`, 2048-byte sectors), which DOSBox mounts as drive D:. Both
GOG games ship the same image, and its files are identical to a CD install's.

| Folder in the image | Content |
|---------------------|---------|
| `UW2/DATA` | UW2 data files (all 69 files of a CD install's `DATA` folder) |
| `UW2/CRIT` | UW2 NPC animations |
| `UW2/CUTS`, `UW2/SOUND` | UW2 cutscenes and sound |
| `UW/...` | Ultima Underworld I |

The install folder itself only holds the game's settings (`UNDEROM2/DATA/UW.CFG`) and `UNDEROM2/CUTS`. DOSBox
mounts `cloud_saves` over drive C:, so saves land in `cloud_saves/UNDEROM2/SAVE1`-`SAVE4`.

`src/parsers/iso_parser.py` reads the image (raw 2352-byte-sector `.bin` images too), and
`src/game_files.py` finds the UW2 `DATA` folder in it: the folder with the required files and `SCD.ARK`,
which only UW2 has.

## ARK Archives (UW2)

UW2's `.ark` files (`LEV.ARK`, `CNV.ARK`, `SCD.ARK`, `BYT.ARK`, and a save game's `LEV.ARK`) share one
format, read by `src/parsers/ark_parser.py`:

```
Offset    Size    Description
0x0000    2       Block count (N)
0x0002    4       Unknown (always 0)
0x0006    N×4     Block offsets (0 = empty block)
          N×4     Flags: bit 0 should compress, bit 1 is compressed, bit 2 has extra space
          N×4     Size of the block on disk
          N×4     Space available for the block in the file
```

A compressed block starts with an Int32 giving its uncompressed size, followed by LZSS-style data: a
flag byte whose bits (LSB first) say whether each of the next 8 records is a literal byte (1) or a copy
record (0). A copy record is 2 bytes:

```
byte 0:      position bits 0-7
byte 1:      bits 0-3 count, bits 4-7 position bits 8-11
```

It copies `count + 3` bytes from `position + 18`, taken in the 4 KB window just behind the output.
Bytes before the start of the output read as 0. In the game's `LEV.ARK`, texture mappings that wouldn't
shrink are stored raw (flags bit 1 clear).

## STRINGS.PAK - Game Text

Huffman-compressed text strings organized into blocks (the same format as UW1).

### Header Structure

```
Offset  Size  Description
0x0000  2     Node count (N)
0x0002  N×4   Huffman tree nodes
        2     Block count (M)
        M×6   Block directory (block_num:2, offset:4)
```

### String Blocks

| Block | Content |
|-------|---------|
| 1 | UI strings; 74-83 world names ("You are in ..."); 370-398 race names |
| 2 | Character creation, skill names |
| 3 | Book/scroll text |
| 4 | Object names (512 entries) |
| 5 | Object conditions (groups of 6), attitudes (96-99), key descriptions (100+) |
| 6 | Spell names |
| 7 | Barter phrases (0-16), conversation partners' names (16 + slot), creature names (256+) |
| 8 | Wall/sign/gravestone text |
| 9 | Trap messages (text string trap: quality × 32 + owner) |
| 10 | Wall/floor texture descriptions |
| 0x0C00+ | Cutscene text |
| 0x0E00+ | Conversation dialogue (0x0E00 + slot) |

Object name format in Block 4: `article_name&plural` (e.g., `a_sword&swords`)

## LEV.ARK - Level Data

A compressed ARK with 320 blocks: 80 level slots × 4 block types.

| Blocks | Content |
|--------|---------|
| 0-79 | Level data (0x7E08 bytes each) |
| 80-159 | Texture mapping (0x86 bytes each) |
| 160-239 | Automap data |
| 240-319 | Map notes |

### Level Slots and Worlds

There are 8 slots per world: slot = world × 8 + level − 1. 42 slots hold a level:

| World | Slots | String block 1 |
|-------|-------|----------------|
| 0 Britannia | 0-4 | 75 |
| 1 The Prison Tower | 8-15 | 76 |
| 2 Killorn Keep | 16-17 | 77 |
| 3 The Ice Caverns | 24-25 | 78 |
| 4 Talorus | 32-33 | 79 |
| 5 The Scintillus Academy | 40-47 | 80 |
| 6 The Tomb of Praecor Loth | 48-51 | 81 |
| 7 The Pits of Carnage | 56-58 | 82 |
| 8 The Ethereal Void | 64-68, 70-71 | 83 |
| 9 (an alternate dimension) | 72 | 74 |

The game names a world with string block 1, string 75 + world ("You are in the Ice Caverns"), and uses
string 74, "an alternate dimension", beyond them.

Slot 66 is the Scintillus Academy's secure vault. A scroll on the Academy's eighth level says the council had it
built in the Ethereal Void, and the game treats it as part of the Void ("You are in the Ethereal Void"), but its
only way in is the teleport trap on slot 47 at (46, 26), and its exits lead back to slot 47. The toolkit lists it
with the Academy, as the Scintillus Secure Vault (`NAMED_LEVELS` in `src/constants/levels.py`).

Slot 72 is an unused copy of slot 50, the Tomb of Praecor Loth's third level. Its tilemap is nearly the same
and it has the same teleport traps back to slots 48, 49 and 51, but its textures and objects differ. No
teleport trap (`z_pos` 73) or conversation `teleport_player` call leads to it, and saves keep it as shipped.
The toolkit's exports and viewer leave it out.

### Level Data Block Layout (0x7E08 bytes)

The first 0x7C08 bytes are laid out like a UW1 level:

| Offset | Size | Content |
|--------|------|---------|
| 0x0000 | 16384 | Tilemap (64×64 tiles, 4 bytes each) |
| 0x4000 | 6912 | Mobile objects (256 × 27 bytes) |
| 0x5B00 | 6144 | Static objects (768 × 8 bytes) |
| 0x7300 | 508 | Mobile free list |
| 0x74FC | 1536 | Static free list |
| 0x7AFC | 260 | Unknown |
| 0x7C06 | 2 | Magic marker 'uw' (0x7775) |
| 0x7C08 | 384 | Animation overlay table (64 × 6 bytes; UW1 kept it in its own block) |
| 0x7D88 | 128 | Unknown |

### Tile Format (4 bytes)

```
Word 0:
  bits 0-3:   Tile type (0=solid, 1=open, 2-5=diagonal, 6-9=slope)
  bits 4-7:   Floor height (0-15)
  bit 8:      Special light feature (lit/dark areas, see DL.DAT)
  bits 10-13: Floor texture (index into the texture mapping, 0-15)
  bit 14:     No-magic zone
  bit 15:     Door present

Word 1:
  bits 0-5:   Wall texture (index into the texture mapping, 0-63)
  bits 6-15:  First object index in tile
```

### Object Format (8 bytes base, 27 for mobile)

```
Word 0 (item_id/flags):
  bits 0-8:   Object ID (0-511)
  bits 9-12:  Flags (bit 12: enchanted)
  bit 13:     Door direction
  bit 14:     Invisible
  bit 15:     is_quantity flag

Word 1 (position):
  bits 0-6:   Z position
  bits 7-9:   Heading (0-7, ×45°)
  bits 10-12: Y within tile (0-7)
  bits 13-15: X within tile (0-7)

Word 2 (quality/chain):
  bits 0-5:   Quality
  bits 6-15:  Next object index

Word 3 (link/special):
  bits 0-5:   Owner
  bits 6-15:  Quantity OR special link
```

Mobile objects (NPCs) have 19 additional bytes containing HP, goals, attitude, home position,
conversation slot, etc. (see NPC Data below).

### Texture Mapping (0x86 bytes)

```
0x00  64 × Int16   Texture numbers in T64.TR
                   entries 0-15 are shared by floors and walls (a tile's floor index is 4 bits)
                   entries 16-63 are wall-only; entry 32 (0x20) textures the ceiling
0x80  6 × Int8     Door textures (DOORS.GR)
```

`src/parsers/texture_mapping.py` parses it. Special tmap objects (0x16E, 0x16F) name their wall texture
by an entry of this table in their owner field.

### TERRAIN.DAT

0x200 bytes: one Int16 per T64.TR texture. 0x10/0x40 families are water (0x40 waterfalls), 0x20/0x80 lava
(0x80 lavafalls), 0xC0 and up ice; 3 and 4 mark stairs textures.

## CNV.ARK - Conversations

A compressed ARK with up to 256 conversation slots (UW2 uses 102, slots 1-168). Each conversation is
bytecode for the same virtual machine as UW1's.

### Conversation Header

| Offset | Size | Content |
|--------|------|---------|
| 0x0000 | 2 | Unknown (0x0828) |
| 0x0004 | 2 | Code size in words |
| 0x000A | 2 | String block number (0x0E00 + slot) |
| 0x000C | 2 | Variable count |
| 0x000E | 2 | Import count |

The partner's name is string block 7, string 16 + slot.

### Key Opcodes

| Opcode | Name | Description |
|--------|------|-------------|
| 0x27 | SAY_OP | NPC speaks (string index on stack) |
| 0x16 | PUSHI | Push immediate value |
| CALLI 0, 1 | babl_menu(), babl_fmenu() | Player response selection |

UW2 has 63 intrinsic functions, 12 more than UW1, and renumbers most of them (`get_quest` is 0x12, not
0x0F). Each conversation's import table names the functions it calls, so look them up by name.

## OBJECTS.DAT - Class Properties

The same layout as UW1's (0xDE2 bytes):

| Offset | Count | Size | Content |
|--------|-------|------|---------|
| 0x0002 | 16 | 8 | Melee weapons (slash, bash, stab, ..., skill, durability) |
| 0x0082 | 16 | 3 | Ranged weapons |
| 0x00B2 | 32 | 4 | Armor (protection, durability, ?, slot) |
| 0x0132 | 64 | 48 | Creatures (byte 9: race) |
| 0x0D32 | 16 | 3 | Containers (capacity, accepts, slots; accepts 4 = keys) |
| 0x0D62 | 16 | 2 | Light sources (duration, light level) |
| 0x0D82 | 16 | 1 | Food nutrition (0xF0 and up: drinks) |
| 0x0D92 | 16 | 1 | Jewelry value |
| 0x0DA2 | 16 | 4 | Animations |

Light sources store their burn time first, then their light level: a lit candle is 1, a torch 2, a
lantern 4 and a light-sphere 6, the light levels of uw-formats.txt section 3.10.1.

## COMOBJ.DAT - Common Properties

11 bytes per object (512 objects, after a 2-byte header):

| Byte | Content |
|------|---------|
| 0 | Height |
| 1-2 | bits 0-2 radius, bit 3 3D/animated, bits 4-15 mass in 0.1 stones |
| 3 | bit 5: can be picked up; bit 7: container |
| 4-5 | Value in gold |
| 6 | bits 2-3: quality class |
| 7 | bits 1-4: type; bit 7: can have an owner |
| 10 | bits 0-3: quality type (15 = none); bit 4: printable "look" description |

An item's condition text is block 5, string quality type × 6 + (quality offset 0-5).

## Object ID Ranges

| Range | Category |
|-------|----------|
| 0x000-0x00F | Melee weapons (0x0F: fist) |
| 0x010-0x01F | Ammunition, missiles, launchers |
| 0x020-0x03F | Armor, crowns, rings (0x35-0x3A), shields (0x3B-0x3F) |
| 0x040-0x07F | NPCs/Creatures |
| 0x080-0x08F | Containers (0x8C key ring, 0x8D quiver, 0x8E bowl, 0x8F rune bag) |
| 0x090-0x097 | Light sources (0x94-0x97 lit) |
| 0x098-0x09F | Wands, broken wands |
| 0x0A0-0x0AF | Treasure |
| 0x0B0-0x0BF | Food (0xBB-0xBD ale, water, wine) |
| 0x0C0-0x0DF | Scenery |
| 0x0E0 | Blank runestone |
| 0x0E1-0x0E7 | Potions |
| 0x0E8-0x0FF | Runestones (An to Ylem) |
| 0x100-0x10F | Curious implement, lockpick, keys, lock |
| 0x110-0x11F | Quest items (0x118-0x11F blackrock gems) |
| 0x120-0x12F | Spell object, misc items |
| 0x130-0x13F | Books (0x130-0x133, 0x138), scrolls (0x134-0x137), maps (0x139-0x13A), misc |
| 0x140-0x14F | Doors |
| 0x150-0x15F | Furniture (0x15A moongate) |
| 0x160-0x16F | Pillar, lever, switch, painting, bridge, gravestone, writing, bed, large blackrock gem, shelf, force field, tmap objects |
| 0x170-0x17F | Switches |
| 0x180-0x19F | Traps |
| 0x1A0-0x1BF | Triggers (0x1B0-0x1BC repeat 0x1A0-0x1AC) |
| 0x1C0-0x1CF | Animations |

## Traps and Triggers

Triggers hold their target tile in quality (x) and owner (y), and link to the trap they set off.

| Trap | Fields |
|------|--------|
| 0x181 teleport | quality = x, owner = y, z_pos = destination level slot + 1 (0 = this level) |
| 0x185 change terrain | tile type = quality bit 0 + heading << 1 (10+: unchanged), floor texture = quality bits 1-4, wall texture = owner (63: unchanged), height = z_pos |
| 0x186 spell | spell = quality << 4 \| owner (block 6) |
| 0x182 arrow | object = quality << 5 \| owner |
| 0x190 text string | block 9, string quality × 32 + owner |

## Ownership

An item's owner field is the race of the creatures it belongs to: the creature table's byte 9 (race)
of the owners, named by string block 1, 370 + race (" a human" = race 28). Only object types whose
COMOBJ.DAT byte 7 bit 7 is set can belong to anyone.

## Enchantment Encoding

UW2 decodes enchantments like UW1 (`src/resolvers/enchantment_resolver.py`, mirrored for save games in
`web/js/enchantment.js`):

```
Where the spell is:
  is_quantity set:   on the object itself, if its enchanted flag (word 0 bit 12) is set
                     and it isn't a door/furniture/world object (0x140-0x17F);
                     value = link field & 0x1FF (quantity - 512)
  link to an object: on the first spell object (0x120) down that chain (wands,
                     sceptres); value = the spell object's link & 0x1FF,
                     and its quality is the charges left

Spell name (string block 6 index), by flag bit 2 (word 0 bit 11) of the object holding the value:
  set:   0-63 -> 256 + value; 64+ -> ((value >> 6) + 12) * 16 + (value & 63)
         (64 -> 208, "Altara")
  clear: the value itself, except 192-199 / 200-207 = accuracy / damage (448-463)
         on weapons, protection / toughness (464-479) on armour (minor class 2-3)

A potion (0xE1-0xE7) with no spell that links to a damage trap (0x180) is poisoned.
```

## NPC Data (Mobile Objects)

Mobile objects have 19 extra bytes after the base 8:

| Offset | Content |
|--------|---------|
| 0 | HP |
| 3-4 | goal (bits 0-3), gtarg (bits 4-11) |
| 5-6 | level (bits 0-3), talkedto (bit 13), attitude (bits 14-15: hostile, upset, peaceful, friendly) |
| 14-15 | yhome (bits 4-9), xhome (bits 10-15) |
| 17 | hunger (bits 0-6) |
| 18 | npc_whoami (conversation slot) |

## Save Games

A save folder (`SAVE1`-`SAVE4`) holds:

| File | Content |
|------|---------|
| `LEV.ARK` | All 80 level slots, in the base game's (compressed) format |
| `PLAYER.DAT` | The avatar and inventory, encrypted (uw-formats.txt 9.2.2) |
| `BGLOBALS.DAT` | Conversation variables |
| `SCD.ARK` | NPC schedules |
| `DESC` | The save's name |

The web viewer reads `LEV.ARK` and `DESC`.

## Known Quirks

1. **Quality 63** usually means "undefined" (placeholder)
2. **Objects at tile (0,0)** are templates, not actually placed
3. **Block 7 strings 0-16** are barter phrases; slot 0 means no conversation
4. **Wands** store their spell in a linked object (item_id 0x120), not directly
5. **Container odd IDs** (0x81-0x8B) are "open" versions
6. **Higher level numbers are deeper** in most worlds; the Prison Tower climbs

## References

- [Underworld Adventures Project](https://vividos.github.io/UnderworldAdventures/) - `uw-formats.txt`
- The Ultima Underworld II manual - spells, runes, skills
- Level coordinate system: (0,0) is SW corner, Y increases north, X increases east
