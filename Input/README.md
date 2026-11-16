# Input Folder - Game Data Files

This folder holds the game files from **Ultima Underworld II: Labyrinth of Worlds** (1993). The scripts read them from `Input/UW2/` by default, from either version of the game:

- **CD install**: the game's `DATA` folder, plus its `CRIT` folder (NPC animations).
- **GOG**: `game.gog`, the copy of the game's CD that GOG's version runs from. The scripts read the files straight out of it, so there's nothing to unpack.

You can also point the scripts at the game's install folder instead of copying anything here (see [Using the Install Folder Directly](#using-the-install-folder-directly)).

## Required Structure

```
Input/
└── UW2/
    ├── DATA/             # CD install: the game's DATA folder
    │   ├── COMOBJ.DAT    # Common object properties
    │   ├── CNV.ARK       # Conversation scripts (compressed)
    │   ├── LEV.ARK       # Level data (tilemaps, objects; compressed)
    │   ├── OBJECTS.DAT   # Object class properties
    │   ├── SCD.ARK       # NPC schedules (marks the folder as UW2's)
    │   ├── STRINGS.PAK   # Game text strings (Huffman compressed)
    │   └── ...           # Graphics (*.GR, T64.TR), palettes, TERRAIN.DAT
    ├── CRIT/             # CD install: NPC animations (for NPC images)
    └── game.gog          # or, for GOG: the CD image from the install folder
```

## Where to Get the Game Files

You need a legal copy of Ultima Underworld II. The game is available from:

- **GOG.com**: [Ultima Underworld 1+2](https://www.gog.com/game/ultima_underworld_1_2)
- **Original CD-ROM**: If you have the original media

### From a CD Install

Copy the game's `DATA` and `CRIT` folders into `Input/UW2/`.

### From GOG

GOG's version doesn't install the game's data files. It runs the game from `game.gog` in the install folder, an image of the "Ultima Underworld I & II" CD. The install's own `UNDEROM2/DATA` folder only holds your settings (`UW.CFG`), so copying it gets you nothing.

Copy `game.gog` into `Input/UW2/` instead. The install folder is, for example:

- `C:\GOG Games\Ultima Underworld 2` (Windows)
- `~/Games/Heroic/Ultima Underworld 2` (Heroic Games Launcher on Linux)

Both GOG games (Ultima Underworld and Ultima Underworld 2) ship the same image, so either one's `game.gog` works.

## Using the Install Folder Directly

Instead of copying files here, give the scripts the install folder (CD or GOG), its `DATA` folder, or `game.gog`:

```bash
make web DATA_PATH="C:/GOG Games/Ultima Underworld 2"
python main.py "C:/GOG Games/Ultima Underworld 2" Output --xlsx
```

## Verification

The scripts print where they found the game files (`Game files: ...`) and name any that are missing.

For a CD install, `Input/UW2/DATA/` should hold at least these files (sizes from the CD and GOG releases):
- `STRINGS.PAK` (~421 KB)
- `LEV.ARK` (~359 KB)
- `CNV.ARK` (~275 KB)
- `OBJECTS.DAT` (~3.5 KB)
- `COMOBJ.DAT` (~5.5 KB)
- `SCD.ARK` (~9 KB)

GOG's `game.gog` is about 33 MB.

## Running the Extraction

Once you have the game files in place:

```bash
# Extract all data to JSON and Excel
make extract

# Generate web map viewer
make web
```

## Legal Notice

The game data files are copyrighted material owned by Electronic Arts / Origin Systems. This toolkit only extracts and displays data from legally obtained copies of the game. Do not distribute the game files.

## Troubleshooting

**"No Ultima Underworld II game files found" errors**: The scripts look in the folder you give, in a `DATA` folder inside it, and for a `game.gog` there (or up to two folders above it, so a GOG install's `UNDEROM2/DATA` folder works too). The message says which files are missing.

**"holds Ultima Underworld I's files"**: the folder is the first game's `DATA` folder (it has no `SCD.ARK`). Use the [UltimaUnderworldReader](https://github.com/SirCabby/UltimaUnderworldReader) toolkit for UW1.

**Case sensitivity**: On Linux/Mac, file names are case-sensitive. Keep the original uppercase DOS names (e.g., `STRINGS.PAK`): the scripts don't find `strings.pak`.
