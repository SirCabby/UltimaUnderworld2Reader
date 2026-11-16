# Ultima Underworld II Binary File Parsers
#
# Low-level parsers for the various binary file formats used by
# Ultima Underworld II.

from .strings_parser import StringsParser, HuffmanNode, StringBlock
from .ark_parser import ArkParser, LevArkParser, CnvArkParser, ArkBlock
from .level_parser import LevelParser, Level, Tile, GameObject, TileType
from .objects_parser import (
    ObjectsParser,
    CommonObjectsParser,
    MeleeWeaponProperties,
    RangedWeaponProperties,
    ArmourProperties,
    ContainerProperties,
    LightSourceProperties,
    CritterProperties,
    AnimationProperties,
    CommonObjectProperties,
    ObjectClass,
    WeaponSkillType,
    ArmourCategory,
)
from .conversation_parser import (
    ConversationParser,
    Conversation,
    Instruction,
    Import,
    Opcode,
)
from .terrain_parser import (
    TerrainParser,
    TerrainData,
    TerrainType,
)
from .critter_parser import (
    CritterParser,
    CritterFrame,
    CritterAnimationInfo,
)
from .texture_parser import (
    TextureParser,
    TextureData,
)
from .image_parser import (
    GrFileParser,
    BitmapType,
    BitmapHeader,
    SpriteImage,
)
from .palette_parser import PaletteParser
from .aux_palette_parser import AuxPaletteParser
from .save_game_parser import SaveGameParser
from .iso_parser import IsoImage, IsoEntry
from .save_game_comparator import SaveGameComparator, ObjectChange

__all__ = [
    # Strings
    'StringsParser',
    'HuffmanNode',
    'StringBlock',
    # ARK containers
    'ArkParser',
    'LevArkParser',
    'CnvArkParser',
    'ArkBlock',
    # Levels
    'LevelParser',
    'Level',
    'Tile',
    'GameObject',
    'TileType',
    # Objects
    'ObjectsParser',
    'CommonObjectsParser',
    'MeleeWeaponProperties',
    'RangedWeaponProperties',
    'ArmourProperties',
    'ContainerProperties',
    'LightSourceProperties',
    'CritterProperties',
    'AnimationProperties',
    'CommonObjectProperties',
    'ObjectClass',
    'WeaponSkillType',
    'ArmourCategory',
    # Conversations
    'ConversationParser',
    'Conversation',
    'Instruction',
    'Import',
    'Opcode',
    # Terrain
    'TerrainParser',
    'TerrainData',
    'TerrainType',
    # Images
    'GrFileParser',
    'BitmapType',
    'BitmapHeader',
    'SpriteImage',
    'PaletteParser',
    'AuxPaletteParser',
    # Critter animations (CRIT folder: AS.AN, CR.AN, PG.MP, CRxx.yy)
    'CritterParser',
    'CritterFrame',
    'CritterAnimationInfo',
    # Textures (.TR files)
    'TextureParser',
    'TextureData',
    # Save games
    'SaveGameParser',
    'SaveGameComparator',
    'ObjectChange',
    # Disc images (GOG's game.gog)
    'IsoImage',
    'IsoEntry',
]
