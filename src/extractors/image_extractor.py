"""
Image Extractor for Ultima Underworld II

Extracts images from the game files and saves them as PNG files:
- OBJECTS.GR: object sprites; sprite N is object id N (0x000-0x1CF)
- TMOBJ.GR: textures of 3D objects and wall decals (pillars, levers, switches,
  writings, gravestones, bridges, tables, shelves, paintings)
- TMFLAT.GR: textures of buttons, switches and pull chains (objects 0x170-0x17F)
- T64.TR: wall and floor textures (UW2 has one texture file for both)
- DOORS.GR: door textures
- CRIT folder (beside DATA): creature animations, see parsers/critter_parser.py

Everything is drawn with palette #0 of PALS.DAT; 4-bit .GR images map their
pixels through the auxiliary palettes in ALLPALS.DAT.
"""

from pathlib import Path
from typing import Dict, List, Optional, Set
import sys

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    Image = None

from ..parsers.image_parser import GrFileParser
from ..parsers.palette_parser import PaletteParser
from ..parsers.aux_palette_parser import AuxPaletteParser
from ..parsers.critter_parser import (
    CritterParser,
    ACTION_STANDING,
    ACTION_WALKING,
    ANGLE_FRONT,
    ANGLE_FRONT_LEFT,
    ANGLE_FRONT_RIGHT,
    ANGLE_LEFT,
    ANGLE_RIGHT,
)
from ..parsers.texture_parser import TextureParser
from ..utils import save_png

# Where generate_images.py puts the images, relative to the web viewer (web/)
WEB_IMAGES_PREFIX = "images/extracted"

# OBJECTS.GR draws these objects as developer placeholders (the text "pn tng",
# "rip", "sh lf", "tmap c", a scribble...). They are 3D objects or wall decals
# textured from TMOBJ.GR, whose image depends on the object's flags:
#   painting flags + 42, bridge 30 + flags (flags < 2; higher flags use the level's
#   texture mapping entry flags - 2), gravestone flags + 28, writing flags + 20,
#   shelf flags + 36.
# The tmap objects take a wall texture from the level's texture mapping (owner);
# for the type as a whole they get the plain stone plaque.
# These are the images with flags 0, for the object types as a whole.
PLACEHOLDER_TMOBJ_IMAGES = {
    0x163: 42,  # a_painting
    0x164: 30,  # a_bridge (wooden)
    0x165: 28,  # a_gravestone
    0x166: 20,  # some_writing
    0x169: 36,  # a_shelf
    0x16E: 20,  # special tmap obj (tmap_c)
    0x16F: 20,  # special tmap obj (tmap_s)
}

# Buttons, switches and pull chains (0x170-0x17F) are null records in OBJECTS.GR.
# They are textured from TMFLAT.GR, by the low 4 bits of the object id (8-15 are
# the pressed versions of 0-7).
FIRST_TMFLAT_OBJECT = 0x170
TMFLAT_OBJECT_COUNT = 16

# Where to look for a creature's picture, best first: standing and facing the
# player, then turned a little, then walking towards the player.
CREATURE_PICTURE_SEQUENCES = [
    (ACTION_STANDING, ANGLE_FRONT),
    (ACTION_STANDING, ANGLE_FRONT_RIGHT),
    (ACTION_STANDING, ANGLE_FRONT_LEFT),
    (ACTION_STANDING, ANGLE_RIGHT),
    (ACTION_STANDING, ANGLE_LEFT),
    (ACTION_WALKING, ANGLE_FRONT),
]


class ImageExtractor:
    """
    Extracts object, texture and creature images from the game files.

    Usage:
        extractor = ImageExtractor("path/to/DATA")
        extractor.extract()
        extractor.replace_placeholder_sprites()
        extractor.save_images("web/images/extracted/objects/")
    """

    NUM_OBJECT_TYPES = 512

    def __init__(self, data_path: str | Path):
        self.data_path = Path(data_path)
        self.objects_gr: Optional[GrFileParser] = None
        self.tmobj_gr: Optional[GrFileParser] = None
        self.tmflat_gr: Optional[GrFileParser] = None
        self.palette: Optional[List[tuple]] = None
        self.aux_palette_parser: Optional[AuxPaletteParser] = None
        self.extracted_images: Dict[int, Image.Image] = {}
        self.extracted_npc_images: Dict[int, Image.Image] = {}  # One picture per creature id
        # Frames of the animation each picture comes from: {npc_id: {frame number: image}}
        self.extracted_npc_frames: Dict[int, Dict[int, Image.Image]] = {}
        self._extracted = False
        self.critter_parser: Optional[CritterParser] = None
        # Door images: door_texture_index -> image
        self.extracted_door_images: Dict[int, Image.Image] = {}
        self.doors_gr: Optional[GrFileParser] = None
        # TMOBJ images: sprite_index -> image (for writings, gravestones, etc.)
        self.extracted_tmobj_images: Dict[int, Image.Image] = {}
        # T64.TR textures: texture_index -> image (walls and floors)
        self.extracted_wall_textures: Dict[int, Image.Image] = {}
        self.wall_texture_parser: Optional[TextureParser] = None

    def _prepare_palettes(self, what: str) -> None:
        """Load palette #0 and the aux palettes if not loaded yet."""
        if not self.palette:
            self._load_palette()
            if not self.palette:
                print(f"  Warning: Could not load palette for {what}, using a grayscale palette")
                self.palette = [(i, i, i) for i in range(256)]
        if not self.aux_palette_parser:
            self._load_aux_palettes()

    def _load_gr(self, name: str) -> Optional[GrFileParser]:
        """Parse a .GR file from the DATA folder (None if missing or unreadable)."""
        path = self.data_path / name
        if not path.exists():
            print(f"  {name} not found")
            return None
        try:
            parser = GrFileParser(path)
            parser.parse()
            return parser
        except Exception as e:
            print(f"  Error parsing {name}: {e}")
            return None

    def _sprite_image(self, gr: GrFileParser, index: int) -> Optional['Image.Image']:
        """One image of a parsed .GR file, or None. .GR images are stored top to bottom."""
        sprite = gr.get_all_sprites().get(index)
        if sprite is None:
            return None
        try:
            return gr.sprite_to_image(sprite, self.palette, self.aux_palette_parser, flip_vertical=False)
        except Exception as e:
            print(f"    Warning: Failed to convert image {index} of {gr.filepath.name}: {e}")
            return None

    def extract(self) -> bool:
        """
        Extract the object sprites from OBJECTS.GR (sprite N is object id N).

        Returns:
            True if extraction was successful, False otherwise
        """
        if not PIL_AVAILABLE:
            print("Warning: PIL/Pillow not available, cannot extract images")
            return False

        self._prepare_palettes("object images")
        print(f"  Palette: {len(self.palette)} colors")

        print("  Parsing OBJECTS.GR...")
        self.objects_gr = self._load_gr("OBJECTS.GR")
        if not self.objects_gr:
            return False
        sprites = self.objects_gr.get_all_sprites()
        print(f"    Found {len(sprites)} sprites")

        extracted_count = 0
        for object_id in sorted(sprites):
            if object_id >= self.NUM_OBJECT_TYPES:
                continue
            img = self._sprite_image(self.objects_gr, object_id)
            if img:
                self.extracted_images[object_id] = img
                extracted_count += 1

        print(f"  Extracted {extracted_count} object images")
        self._extracted = True
        return extracted_count > 0

    def replace_placeholder_sprites(self) -> int:
        """
        Replace OBJECTS.GR's placeholder sprites with the textures the game draws.

        - Paintings, bridges, gravestones, writings, shelves and the special tmap
          objects get their TMOBJ.GR texture (see PLACEHOLDER_TMOBJ_IMAGES)
        - Buttons, switches and pull chains (0x170-0x17F) get their TMFLAT.GR texture

        Returns:
            Number of sprites replaced
        """
        if not PIL_AVAILABLE:
            return 0

        self._prepare_palettes("TMOBJ.GR/TMFLAT.GR textures")
        if not self.tmobj_gr:
            self.tmobj_gr = self._load_gr("TMOBJ.GR")
        if not self.tmflat_gr:
            self.tmflat_gr = self._load_gr("TMFLAT.GR")

        replacements = []  # (object_id, parser, image index)
        if self.tmobj_gr:
            replacements += [(obj_id, self.tmobj_gr, idx) for obj_id, idx in PLACEHOLDER_TMOBJ_IMAGES.items()]
        if self.tmflat_gr:
            replacements += [(FIRST_TMFLAT_OBJECT + i, self.tmflat_gr, i) for i in range(TMFLAT_OBJECT_COUNT)]

        replaced_count = 0
        for obj_id, gr, idx in replacements:
            img = self._sprite_image(gr, idx)
            if img:
                self.extracted_images[obj_id] = img
                replaced_count += 1

        print(f"  Replaced {replaced_count} placeholder sprites with TMOBJ.GR/TMFLAT.GR textures")
        return replaced_count

    def _load_palette(self) -> None:
        """Load palette #0 (the game's main palette) from PALS.DAT."""
        pals_path = self.data_path / "PALS.DAT"
        if pals_path.exists():
            try:
                parser = PaletteParser(pals_path)
                parser.parse()
                self.palette = parser.get_palette(0)
            except Exception as e:
                print(f"  Warning: Could not load PALS.DAT: {e}")

    def _load_aux_palettes(self) -> None:
        """Load the 16-color auxiliary palettes of 4-bit images (ALLPALS.DAT)."""
        allpals_path = self.data_path / "ALLPALS.DAT"
        if allpals_path.exists():
            try:
                self.aux_palette_parser = AuxPaletteParser(allpals_path)
                self.aux_palette_parser.parse()
                print(f"  Loaded auxiliary palette file with {len(self.aux_palette_parser.get_all_aux_palettes())} palettes")
            except Exception as e:
                print(f"  Warning: Could not load auxiliary palette file: {e}")

    def save_images(self, output_dir: str | Path, object_ids_filter: Optional[Set[int]] = None) -> Dict[int, str]:
        """
        Save extracted images to PNG files.

        Args:
            output_dir: Directory to save images to
            object_ids_filter: Optional set of object IDs to save. If provided,
                only images for these object IDs will be saved. If None, all
                extracted images will be saved.

        Returns:
            Dictionary mapping object_id -> image_path (relative to web/)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        image_paths = {}
        skipped_count = 0
        changed = 0

        for object_id, img in sorted(self.extracted_images.items()):
            # Skip if filter is provided and this object ID is not in the filter
            if object_ids_filter is not None and object_id not in object_ids_filter:
                skipped_count += 1
                continue

            filename = f"object_{object_id:03d}.png"
            filepath = output_path / filename

            try:
                changed += save_png(img, filepath)
                image_paths[object_id] = f"{WEB_IMAGES_PREFIX}/objects/{filename}"
            except Exception as e:
                print(f"    Warning: Failed to save {filename}: {e}")

        if skipped_count > 0:
            print(f"  Skipped {skipped_count} unused object images (not placed in game)")
        if image_paths:
            print(f"  Saved {len(image_paths)} object images ({changed} changed)")

        return image_paths

    def get_image_path(self, object_id: int) -> Optional[str]:
        """
        Get the image path for an object ID.

        Args:
            object_id: Object ID (0-511)

        Returns:
            Image path string or None if no image available
        """
        if object_id in self.extracted_images:
            return f"{WEB_IMAGES_PREFIX}/objects/object_{object_id:03d}.png"
        return None

    def has_image(self, object_id: int) -> bool:
        """Check if an image exists for an object ID."""
        return object_id in self.extracted_images

    def _find_crit_dir(self) -> Optional[Path]:
        """The CRIT folder: beside the DATA folder (or, failing that, inside it)."""
        for crit_dir in (self.data_path.parent / "CRIT", self.data_path / "CRIT"):
            if crit_dir.is_dir():
                return crit_dir
        return None

    def extract_npc_images(self) -> bool:
        """
        Extract a picture of each creature type (object IDs 0x40-0x7F) from the CRIT folder.

        AS.AN gives each creature's critter file and auxiliary palette. Its picture is
        a frame of its standing animation seen from the front (CR.AN), so the creature
        faces the viewer: the fullest one, as flying creatures flap their wings and
        some frames show them edge-on. The animation's frames go to extracted_npc_frames.

        Returns:
            True if any NPC images were successfully extracted, False otherwise
        """
        if not PIL_AVAILABLE:
            print("Warning: PIL/Pillow not available, cannot extract NPC images")
            return False

        self._prepare_palettes("NPC images")

        crit_dir = self._find_crit_dir()
        if crit_dir is None:
            print("  Error: CRIT folder not found, cannot extract NPC animations")
            print(f"    Looked in: {self.data_path.parent / 'CRIT'}")
            print(f"    Looked in: {self.data_path / 'CRIT'}")
            return False
        print(f"  Using CRIT folder: {crit_dir}")

        if not self.critter_parser:
            try:
                self.critter_parser = CritterParser(crit_dir)
                self.critter_parser.parse()
            except Exception as e:
                print(f"  Error parsing the CRIT folder's AS.AN/CR.AN/PG.MP: {e}")
                return False
        critters = self.critter_parser
        infos = critters.get_all_animation_infos()
        if not infos:
            print("  Error: AS.AN not found or empty, cannot map creatures to animations")
            return False
        print(f"  AS.AN maps {len(infos)} creature types to critter animations")

        for npc_id, info in sorted(infos.items()):
            frames = {}
            for action, angle in CREATURE_PICTURE_SEQUENCES:
                for frame_number in critters.get_sequence(info.critter, action, angle):
                    if frame_number in frames:
                        continue
                    frame = critters.get_frame(info.critter, frame_number)
                    img = critters.frame_to_image(frame, self.palette, info.aux_palette) if frame else None
                    if img is not None and img.getbbox():
                        frames[frame_number] = img
                if frames:
                    break
            if not frames:
                print(f"    NPC 0x{npc_id:02X}: no frames found in {info.file_prefix}")
                continue
            self.extracted_npc_frames[npc_id] = frames
            # The frame with the most opaque pixels (the first of them on a tie)
            self.extracted_npc_images[npc_id] = max(
                frames.values(), key=lambda img: img.getchannel('A').histogram()[255])

        missing = [f"0x{i:02X}" for i in range(0x40, 0x80) if i not in self.extracted_npc_images]
        print(f"  Extracted pictures of {len(self.extracted_npc_images)} creature types"
              + (f" (none for {', '.join(missing)})" if missing else ""))
        return bool(self.extracted_npc_images)

    def save_npc_images(self, output_dir: str | Path) -> Dict[int, str]:
        """
        Save each creature's picture as npc_XX.png (2-digit hex creature id).

        Args:
            output_dir: Directory to save images to

        Returns:
            Dictionary mapping NPC object ID to image file path (relative to web/)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        image_paths = {}
        changed = 0

        for npc_id, img in sorted(self.extracted_npc_images.items()):
            filename = f"npc_{npc_id:02X}.png"
            try:
                changed += save_png(img, output_path / filename)
                image_paths[npc_id] = f"{WEB_IMAGES_PREFIX}/npcs/{filename}"
            except Exception as e:
                print(f"    Warning: Failed to save NPC 0x{npc_id:02X} image: {e}")

        if image_paths:
            print(f"  Saved {len(image_paths)} NPC images ({changed} changed)")

        return image_paths

    def get_npc_image_path(self, npc_id: int) -> Optional[str]:
        """
        Get the image path for an NPC object ID.

        Args:
            npc_id: NPC object ID (0x40-0x7F)

        Returns:
            Image path string or None if no image available
        """
        if npc_id in self.extracted_npc_images:
            return f"{WEB_IMAGES_PREFIX}/npcs/npc_{npc_id:02X}.png"
        return None

    def has_npc_image(self, npc_id: int) -> bool:
        """Check if an NPC image exists for an NPC object ID."""
        return npc_id in self.extracted_npc_images

    def extract_door_images(self) -> bool:
        """
        Extract door texture images from DOORS.GR.

        DOORS.GR contains 13 door textures (32x64 pixels each). A level's texture
        mapping picks the textures of its doors (6 entries).
        Door object IDs are 0x140-0x14F:
        - 0x140-0x145: Closed doors (different styles)
        - 0x146: Portcullis
        - 0x147: Secret door
        - 0x148-0x14F: Open versions of the above

        Returns:
            True if any door images were successfully extracted, False otherwise
        """
        if not PIL_AVAILABLE:
            print("Warning: PIL/Pillow not available, cannot extract door images")
            return False

        self._prepare_palettes("door images")

        print("  Parsing DOORS.GR...")
        self.doors_gr = self._load_gr("DOORS.GR")
        if not self.doors_gr:
            return False
        sprites = self.doors_gr.get_all_sprites()
        print(f"    Found {len(sprites)} door textures")

        for sprite_idx in sorted(sprites):
            img = self._sprite_image(self.doors_gr, sprite_idx)
            if img:
                self.extracted_door_images[sprite_idx] = img

        print(f"  Extracted {len(self.extracted_door_images)} door texture images")
        return bool(self.extracted_door_images)

    def save_door_images(self, output_dir: str | Path) -> Dict[int, str]:
        """
        Save extracted door images to PNG files.

        Args:
            output_dir: Directory to save images to

        Returns:
            Dictionary mapping door texture index to image file path (relative to web/)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        image_paths = {}
        changed = 0

        for door_idx, img in sorted(self.extracted_door_images.items()):
            filename = f"door_{door_idx:02d}.png"
            try:
                changed += save_png(img, output_path / filename)
                image_paths[door_idx] = f"{WEB_IMAGES_PREFIX}/doors/{filename}"
            except Exception as e:
                print(f"    Warning: Failed to save {filename}: {e}")

        if image_paths:
            print(f"  Saved {len(image_paths)} door images ({changed} changed)")

        return image_paths

    def get_door_image_path(self, door_texture_idx: int) -> Optional[str]:
        """
        Get the image path for a door texture index.

        Args:
            door_texture_idx: Door texture index (0-12)

        Returns:
            Image path string or None if no image available
        """
        if door_texture_idx in self.extracted_door_images:
            return f"{WEB_IMAGES_PREFIX}/doors/door_{door_texture_idx:02d}.png"
        return None

    def has_door_image(self, door_texture_idx: int) -> bool:
        """Check if a door image exists for a texture index."""
        return door_texture_idx in self.extracted_door_images

    def extract_tmobj_images(self) -> bool:
        """
        Extract the textures in TMOBJ.GR (54 images) for 3D objects and wall decals:

        - Pillars (0x160): image flags (0-3)
        - Levers (0x161): image flags + 4 (4-11)
        - Switches (0x162): image flags + 12 (12-19)
        - Writings (0x166): image flags + 20 (20-27)
        - Gravestones (0x165): image flags + 28 (28-29)
        - Bridges (0x164): image 30 + flags, for flags < 2 (30-31)
        - Tables (0x158): image 32
        - Shelves (0x169): image flags + 36
        - Chairs (0x15C): image 38
        - Paintings (0x163): image flags + 42 (42-47)
        - 48: a door texture

        Returns:
            True if any images were successfully extracted, False otherwise
        """
        if not PIL_AVAILABLE:
            print("Warning: PIL/Pillow not available, cannot extract TMOBJ images")
            return False

        self._prepare_palettes("TMOBJ images")

        print("  Parsing TMOBJ.GR...")
        if not self.tmobj_gr:
            self.tmobj_gr = self._load_gr("TMOBJ.GR")
        if not self.tmobj_gr:
            return False
        sprites = self.tmobj_gr.get_all_sprites()
        print(f"    Found {len(sprites)} textures")

        for sprite_idx in sorted(sprites):
            img = self._sprite_image(self.tmobj_gr, sprite_idx)
            if img:
                self.extracted_tmobj_images[sprite_idx] = img

        print(f"  Extracted {len(self.extracted_tmobj_images)} TMOBJ texture images")
        return bool(self.extracted_tmobj_images)

    def save_tmobj_images(self, output_dir: str | Path) -> Dict[int, str]:
        """
        Save extracted TMOBJ images to PNG files (tmobj_NN.png, decimal index).

        Args:
            output_dir: Directory to save images to

        Returns:
            Dictionary mapping sprite index to image file path (relative to web/)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        image_paths = {}
        changed = 0

        for sprite_idx, img in sorted(self.extracted_tmobj_images.items()):
            filename = f"tmobj_{sprite_idx:02d}.png"
            try:
                changed += save_png(img, output_path / filename)
                image_paths[sprite_idx] = f"{WEB_IMAGES_PREFIX}/tmobj/{filename}"
            except Exception as e:
                print(f"    Warning: Failed to save {filename}: {e}")

        if image_paths:
            print(f"  Saved {len(image_paths)} TMOBJ images ({changed} changed)")

        return image_paths

    def _tmobj_image_path(self, texture_idx: int) -> Optional[str]:
        if texture_idx in self.extracted_tmobj_images:
            return f"{WEB_IMAGES_PREFIX}/tmobj/tmobj_{texture_idx:02d}.png"
        return None

    def get_writing_image_path(self, flags: int) -> Optional[str]:
        """
        Get the image path for a writing object (0x166) based on flags.

        Writings use TMOBJ.GR texture at index flags+20.

        Args:
            flags: The flags value from the object (determines texture variant)

        Returns:
            Image path string or None if no image available
        """
        return self._tmobj_image_path(flags + 20)

    def get_gravestone_image_path(self, flags: int) -> Optional[str]:
        """
        Get the image path for a gravestone object (0x165) based on flags.

        Gravestones use TMOBJ.GR texture at index flags+28.

        Args:
            flags: The flags value from the object (determines texture variant)

        Returns:
            Image path string or None if no image available
        """
        return self._tmobj_image_path(flags + 28)

    def get_lever_image_path(self, flags: int) -> Optional[str]:
        """
        Get the image path for a lever object (0x161) based on flags.

        Levers use TMOBJ.GR texture at index (flags & 0x07)+4.

        Args:
            flags: The flags value from the object (lower 3 bits determine texture)

        Returns:
            Image path string or None if no image available
        """
        return self._tmobj_image_path((flags & 0x07) + 4)

    def get_pillar_image_path(self, flags: int) -> Optional[str]:
        """
        Get the image path for a pillar object (0x160) based on flags.

        Pillars use TMOBJ.GR texture at index flags (lower byte).

        Args:
            flags: The flags value from the object

        Returns:
            Image path string or None if no image available
        """
        return self._tmobj_image_path(flags & 0xFF)

    def has_tmobj_image(self, sprite_idx: int) -> bool:
        """Check if a TMOBJ image exists for a sprite index."""
        return sprite_idx in self.extracted_tmobj_images

    def extract_wall_textures(self) -> bool:
        """
        Extract the textures in T64.TR (256 textures, 64x64), UW2's wall and floor textures.

        Levels pick their textures through their texture mapping: entries 0-15 are
        shared by floors and walls, 16-63 are walls only. The special tmap objects
        (0x16E, 0x16F) are textured with the mapping entry their "owner" field names.

        Returns:
            True if any textures were successfully extracted, False otherwise
        """
        if not PIL_AVAILABLE:
            print("Warning: PIL/Pillow not available, cannot extract wall textures")
            return False

        self._prepare_palettes("wall textures")

        t64_path = self.data_path / "T64.TR"
        if not t64_path.exists():
            print("  Error: T64.TR not found, cannot extract wall textures")
            return False

        try:
            print("  Parsing T64.TR...")
            self.wall_texture_parser = TextureParser(t64_path)
            self.wall_texture_parser.parse()
            textures = self.wall_texture_parser.get_all_textures()
            resolution = self.wall_texture_parser.resolution
            print(f"    Found {len(textures)} textures ({resolution}x{resolution})")
        except Exception as e:
            print(f"    Error parsing T64.TR: {e}")
            return False

        for texture_idx, texture in sorted(textures.items()):
            try:
                img = self.wall_texture_parser.texture_to_image(texture, self.palette)
                if img:
                    self.extracted_wall_textures[texture_idx] = img
            except Exception as e:
                print(f"    Warning: Failed to extract texture {texture_idx}: {e}")

        print(f"  Extracted {len(self.extracted_wall_textures)} texture images")
        return bool(self.extracted_wall_textures)

    def save_wall_textures(self, output_dir: str | Path,
                          texture_indices: Optional[Set[int]] = None) -> Dict[int, str]:
        """
        Save extracted T64.TR textures to PNG files (wall_NNN.png, decimal index).

        Args:
            output_dir: Directory to save images to
            texture_indices: Optional set of texture indices to save.
                           If None, saves all textures.

        Returns:
            Dictionary mapping texture index to image file path (relative to web/)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        image_paths = {}
        skipped = 0
        changed = 0

        for texture_idx, img in sorted(self.extracted_wall_textures.items()):
            if texture_indices is not None and texture_idx not in texture_indices:
                skipped += 1
                continue

            filename = f"wall_{texture_idx:03d}.png"
            try:
                changed += save_png(img, output_path / filename)
                image_paths[texture_idx] = f"{WEB_IMAGES_PREFIX}/walls/{filename}"
            except Exception as e:
                print(f"    Warning: Failed to save {filename}: {e}")

        if image_paths:
            print(f"  Saved {len(image_paths)} texture images ({changed} changed)")
        if skipped > 0:
            print(f"  Skipped {skipped} unused textures")

        return image_paths

    def get_special_tmap_image_path(self, owner_field: int) -> Optional[str]:
        """
        Get the image path of a T64.TR texture, e.g. for a special tmap object (0x16E, 0x16F).

        A tmap object's owner field is an entry of its level's texture mapping (0-63);
        look it up there (TextureMapping.wall(owner)) to get the T64.TR index to pass.

        Args:
            owner_field: The T64.TR texture index

        Returns:
            Image path string or None if no image available
        """
        texture_idx = owner_field
        if texture_idx in self.extracted_wall_textures:
            return f"{WEB_IMAGES_PREFIX}/walls/wall_{texture_idx:03d}.png"
        return None

    def has_wall_texture(self, texture_idx: int) -> bool:
        """Check if a wall texture exists for an index."""
        return texture_idx in self.extracted_wall_textures
