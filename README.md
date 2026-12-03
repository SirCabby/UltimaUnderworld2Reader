# Ultima Underworld II Data Extraction Toolkit

A Python toolkit for extracting and analyzing game data from **Ultima Underworld II: Labyrinth of Worlds** (1993).

**Live Demo:** [https://sircabby.github.io/UltimaUnderworld2Reader/](https://sircabby.github.io/UltimaUnderworld2Reader/)

The companion project for the first game is [UltimaUnderworldReader](https://github.com/SirCabby/UltimaUnderworldReader).

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Put the game files in Input/UW2/ (see below)

# 3. Extract all game data
make extract
```

## Features

- **Complete Data Extraction**: 512 item types, 42 levels in 10 worlds, 760+ NPCs, 100+ conversations
- **Binary Format Parsing**: Decodes UW2's compressed ARK archives, Huffman-compressed strings and level data
- **Multiple Export Formats**: JSON for programmatic use, XLSX for spreadsheet analysis
- **Interactive Web Viewer**: Browse every world and level, its objects and NPCs, and load save games to see what changed
- **Conversation Decompiler**: Parses the bytecode VM used for NPC dialogues

## Installation

### Requirements

- **Python 3.10+**
- **openpyxl** (optional, for Excel export)
- **Pillow** (optional, for image extraction)

```bash
pip install -r requirements.txt
```

### Game Files

The scripts read the game files from `Input/UW2/` by default. Either version of the game works:

- **CD install**: copy the game's `DATA` and `CRIT` folders into `Input/UW2/`.
- **GOG**: copy `game.gog` from the install folder into `Input/UW2/`. GOG's version runs the game from this CD image instead of installing the data files, so its own `DATA` folder only holds settings. The scripts read the files straight from the image.

Or point the scripts at the install folder instead: `make web DATA_PATH="/path/to/Ultima Underworld 2"`.

The required files (in the `DATA` folder, or inside `game.gog`):

| File | Description |
|------|-------------|
| `STRINGS.PAK` | Game text strings |
| `LEV.ARK` | Level data (compressed) |
| `CNV.ARK` | Conversation scripts (compressed) |
| `OBJECTS.DAT` | Object properties |
| `COMOBJ.DAT` | Common object properties |
| `SCD.ARK` | NPC schedules (only used to tell UW2's files from UW1's) |

**Optional files** for the web viewer:
- `OBJECTS.GR`, `TMOBJ.GR` - Object sprites
- `T64.TR` - Wall and floor textures
- `TERRAIN.DAT` - Terrain classification
- `CRIT/` - NPC animations

See [`Input/README.md`](Input/README.md) for how to get the game files from GOG or original media.

## Usage

### Command Line

```bash
# Extract to JSON
python main.py Input/UW2 Output

# Extract to JSON and Excel
python main.py Input/UW2 Output --xlsx

# Read the game files from an install folder (CD or GOG), a DATA folder, or game.gog
python main.py "C:/GOG Games/Ultima Underworld 2" Output
```

### Using Makefile

```bash
make extract    # Extract data to JSON/XLSX
make web        # Generate web viewer (maps, images, data)
make serve      # Start local web server
make clean      # Remove generated files
```

### Web Viewer

**Option 1: GitHub Pages** (no setup required)

Visit [https://sircabby.github.io/UltimaUnderworld2Reader/](https://sircabby.github.io/UltimaUnderworld2Reader/)

**Option 2: Local**

```bash
make web        # Generate all data
make serve      # Start server at http://localhost:8080
```

The level picker lists each world (Britannia, the Prison Tower, Killorn Keep, ...) with its levels, in the order the game opens them (so the Pits of Carnage come before the Tomb of Praecor Loth), with the Scintillus Academy's secure vault after the Academy's eighth level; keys 1-8 pick a level of the current world. **Load Save** reads a `SAVEn` folder (its `LEV.ARK` and `DESC`) and shows what changed from the base game.

## Output Files

### JSON Files (in `Output/`)

| File | Content |
|------|---------|
| `strings.json` | All game text by block |
| `items.json` | 512 item type definitions |
| `placed_objects.json` | All objects in levels |
| `npcs.json` | NPCs with stats and positions |
| `spells.json` | Spells, runes and skills |
| `conversations.json` | Decompiled conversations |
| `secrets.json` | Triggers, traps, secret doors, illusory walls |
| `map_data.json` | Level statistics |
| `web_map_data.json` | Everything the web viewer shows |

### Excel Workbook

`ultima_underworld_2_data.xlsx` contains multiple sheets:
- Items, Weapons, Armor, Containers, Food, Light Sources
- NPCs, NPC Names
- Spells, Runes, Skills
- Conversations, Placed Objects, Unused Items

---

## For Developers

### Project Structure

```
├── main.py                 # Main entry point
├── src/
│   ├── game_files.py       # Finds the game files (DATA folder, install folder, or GOG's game.gog)
│   ├── parsers/            # Binary file parsers
│   │   ├── ark_parser.py       # UW2's compressed ARK archives (LEV.ARK, CNV.ARK, ...)
│   │   ├── strings_parser.py   # STRINGS.PAK
│   │   ├── level_parser.py     # Level tilemaps and object lists
│   │   ├── texture_mapping.py  # Level texture mappings (into T64.TR)
│   │   ├── objects_parser.py   # OBJECTS.DAT
│   │   └── conversation_parser.py
│   ├── extractors/         # High-level extractors
│   │   ├── item_extractor.py
│   │   ├── npc_extractor.py
│   │   └── spell_extractor.py
│   ├── models/             # Data models
│   ├── exporters/          # JSON and XLSX export
│   ├── resolvers/          # Enchantment, lock, spell resolution
│   ├── constants/          # Game constants (levels and worlds, objects, spells, traps, ...)
│   ├── tools/              # Debug utilities
│   └── utils.py            # Shared utilities
├── web/                    # Web viewer
└── docs/                   # Technical documentation
```

### Levels and Worlds

UW2's `LEV.ARK` has 80 level slots, 8 per world: a level's slot is `world * 8 + level - 1`. 42 slots hold a level, and the 41 in the game are:

| World | Slots |
|-------|-------|
| Britannia (Castle British and its cellar and sewers) | 0-4 |
| The Prison Tower | 8-15 |
| Killorn Keep | 16-17 |
| The Ice Caverns | 24-25 |
| Talorus | 32-33 |
| Scintillus Academy | 40-47 |
| The Tomb of Praecor Loth | 48-51 |
| The Pits of Carnage | 56-58 |
| The Ethereal Void | 64-68, 70-71 |

The other, slot 72 (world 9, which the game would call "an alternate dimension"), is an unused copy of the Tomb of Praecor Loth's third level (slot 50) with other textures and objects. Nothing leads there, so the exports and the viewer leave it out.

Slot 66 is the Scintillus Academy's secure vault, which the Academy's council had built in the Ethereal Void. Its only way in is from the Academy's eighth level (slot 47), so the exports and the viewer list it with the Academy, as the Scintillus Secure Vault.

Everything keys levels by slot: `Level.level_num`, the exports' `level` fields, teleport traps (`z_pos` is the destination slot + 1) and save games. `src/constants/levels.py` names them.

### Architecture

**Parsers** (stateless after `.parse()`):
```python
parser = StringsParser("STRINGS.PAK")
parser.parse()
data = parser.get_block(4)  # Object names
```

**Extractors** (high-level, use dependency injection):
```python
extractor = ItemExtractor("path/to/DATA")
extractor.extract()
items = extractor.get_all_item_types()
```

### Adding New Features

**New Extractor:**
1. Create `src/extractors/new_extractor.py`
2. Use relative imports from `..parsers`, `..constants`
3. Export from `src/extractors/__init__.py`
4. Add export methods to JsonExporter/XlsxExporter

**New Constants:**
1. Add to appropriate file in `src/constants/`
2. Export from `src/constants/__init__.py`

### Testing Changes

```bash
# Regenerate all outputs
python main.py Input/UW2 Output --xlsx

# Regenerate web viewer
make web
```

### Binary Format Documentation

See [`docs/FORMATS.md`](docs/FORMATS.md) for detailed binary file format specifications.

---

## Credits

- Format documentation: [Underworld Adventures](https://vividos.github.io/UnderworldAdventures/) project (`uw-formats.txt`)
- Spells, runes and skills: the Ultima Underworld II manual
- Original game: Looking Glass Technologies / Origin Systems

## License

MIT License - See LICENSE file
