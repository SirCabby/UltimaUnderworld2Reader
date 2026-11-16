"""
Shared utility functions for Ultima Underworld II data extraction.

These functions are used across multiple extractors and exporters.
"""

from pathlib import Path
from typing import Tuple, Optional, Dict, Any, List


def parse_item_name(raw_name: str) -> Tuple[str, str, str]:
    """
    Parse item name format from STRINGS.PAK block 4.
    
    Format: 'article_name&plural'
    Examples:
        'a_sword&swords' -> ('sword', 'a', 'swords')
        'an_apple&apples' -> ('apple', 'an', 'apples')
        'some_gold&gold' -> ('gold', 'some', 'gold')
    
    Args:
        raw_name: Raw string from STRINGS.PAK block 4
        
    Returns:
        Tuple of (name, article, plural)
    """
    article = "a"
    name = raw_name
    plural = ""
    
    if '_' in raw_name:
        parts = raw_name.split('_', 1)
        article = parts[0]
        name = parts[1]
    
    if '&' in name:
        parts = name.split('&', 1)
        name = parts[0]
        plural = parts[1]
    
    return name, article, plural


def extract_name_only(raw_name: str) -> str:
    """
    Extract just the name portion from a raw object name string.
    
    Args:
        raw_name: Raw string from STRINGS.PAK block 4
        
    Returns:
        The name without article or plural suffix
    """
    name, _, _ = parse_item_name(raw_name)
    return name


def format_hex_id(value: int, width: int = 3) -> str:
    """
    Format an integer as a hex string with leading zeros.
    
    Args:
        value: Integer value to format
        width: Number of hex digits (default 3 for object IDs)
        
    Returns:
        Hex string like '0x00F' or '0x1A0'
    """
    return f"0x{value:0{width}X}"


def clamp(value: int, min_val: int, max_val: int) -> int:
    """
    Clamp a value to a range.
    
    Args:
        value: Value to clamp
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        
    Returns:
        Value clamped to [min_val, max_val]
    """
    return max(min_val, min(max_val, value))


def quality_to_offset(quality: int) -> int:
    """
    Convert quality value (0-63) to description offset (0-5).
    
    Quality descriptions in STRINGS.PAK block 5 are organized in groups of 6.
    This converts the raw quality value to an offset within a description group.
    
    Mapping:
        0-9   -> 0
        10-19 -> 1
        20-29 -> 2
        30-39 -> 3
        40-49 -> 4
        50-63 -> 5
    
    Args:
        quality: Quality value from object data (0-63)
        
    Returns:
        Offset into description group (0-5)
    """
    return min(5, quality // 10)


# COMOBJ.DAT quality type that means "no condition to describe"
NO_QUALITY_TYPE = 15


def get_quality_description(
    object_id: int,
    quality: int,
    block5: List[str],
    quality_type: Optional[int] = None,
) -> str:
    """
    Get the condition description for an item ("worn", "fresh", "half burned").

    Each object type's quality type (COMOBJ.DAT byte 10, bits 0-3) picks a
    group of 6 condition strings in STRINGS.PAK block 5, from worst to best;
    quality type 15 means the object has no condition. The quality value
    (0-63) picks the string within the group (see quality_to_offset).

    Args:
        object_id: The object type ID (unused; the quality type decides)
        quality: Quality value from object data (0-63)
        block5: List of strings from STRINGS.PAK block 5
        quality_type: The object type's quality type (ItemInfo.quality_type)

    Returns:
        Condition description string, or empty string if not applicable
    """
    if quality_type is None or quality_type >= NO_QUALITY_TYPE:
        return ""
    desc_idx = quality_type * 6 + quality_to_offset(quality)
    if desc_idx < len(block5) and block5[desc_idx]:
        return block5[desc_idx].strip()
    return ""


def get_door_condition(health: int, max_health: int = 40) -> str:
    """
    Get door condition description based on health value.
    
    Args:
        health: Current door health (0-40)
        max_health: Maximum door health (default 40)
    
    Returns:
        Condition string: 'broken', 'badly damaged', 'damaged', 
        'undamaged', or 'sturdy'
    """
    if health <= 0:
        return 'broken'
    elif health <= max_health // 3:
        return 'badly damaged'
    elif health <= 2 * max_health // 3:
        return 'damaged'
    elif health == max_health:
        return 'sturdy'
    else:
        return 'undamaged'


def is_massive_door(item_id: int, quality: int) -> bool:
    """
    Check if a door is massive (unbreakable).
    
    Massive doors include (as in UW1):
    - Door style 5 (0x145) and its open version (0x14D)
    - Portcullis (0x146) and open portcullis (0x14E)
    - Any door with quality=63
    
    Args:
        item_id: The door object type ID
        quality: The door's quality value
    
    Returns:
        True if the door is massive/unbreakable
    """
    massive_door_ids = {0x145, 0x14D, 0x146, 0x14E}
    return item_id in massive_door_ids or quality == 63


def save_png(image, path: str | Path) -> bool:
    """
    Save a PIL image as a PNG, unless the file already holds the same picture.

    A PNG's bytes depend on the Pillow and zlib versions that wrote it, so saving an
    unchanged image again can still change the file. The web viewer's images are
    committed (GitHub Pages serves them from the repo), so rewriting them would show
    every image as changed in git.

    Returns:
        True if the file was written, False if it already held the same picture
    """
    from PIL import Image

    path = Path(path)
    try:
        with Image.open(path) as existing:
            if (existing.format == 'PNG'
                    and existing.mode == image.mode
                    and existing.size == image.size
                    and existing.getpalette() == image.getpalette()
                    and existing.info.get('transparency') == image.info.get('transparency')
                    and existing.tobytes() == image.tobytes()):
                return False
    except (OSError, ValueError):
        pass  # Missing or unreadable: write it
    image.save(path, 'PNG')
    return True
