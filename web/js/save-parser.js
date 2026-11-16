/**
 * Client-side Save Game Parser for Ultima Underworld II
 * 
 * Parses lev.ark files directly in the browser using the File API.
 * This enables save game loading on static hosting (GitHub Pages) without a server.
 * 
 * UW2's LEV.ARK is a compressed ARK with 80 level slots (world * 8 + level);
 * a save's levels are returned in the base data's order, each with its slot.
 * 
 * Ported from Python: src/parsers/ark_parser.py and src/parsers/level_parser.py
 */

// ============================================================================
// Constants
// ============================================================================

const SaveParser = {
    // Level data layout constants
    NUM_LEVELS: 80,          // Level slots (8 per world); only some hold a level
    LEVELS_PER_WORLD: 8,
    TILEMAP_SIZE: 64,
    TILEMAP_BYTES: 64 * 64 * 4,  // 0x4000
    
    MOBILE_OBJECT_COUNT: 256,
    MOBILE_OBJECT_SIZE: 27,  // 8 + 19 bytes
    
    STATIC_OBJECT_COUNT: 768,
    STATIC_OBJECT_SIZE: 8,
    
    // Offsets within level data block
    OFFSET_TILEMAP: 0x0000,
    OFFSET_MOBILE: 0x4000,
    OFFSET_STATIC: 0x5B00,
    
    // ARK block layout for LEV.ARK
    LEVEL_DATA_START: 0,
    
    // Object ID constants for stairs detection
    MOVE_TRIGGER_ID: 0x1A0,  // 416 - move_trigger
    MOVE_TRIGGER_IDS: [0x1A0, 0x1B0],  // UW2 repeats its triggers at 0x1B0-0x1BC
    TELEPORT_TRAP_ID: 0x181, // 385 - teleport_trap
    
    // Worlds whose levels go up as their numbers rise (the Prison Tower);
    // elsewhere higher levels are deeper (src/constants/traps.py ASCENDING_WORLDS)
    ASCENDING_WORLDS: [1],
    
    // Tile types
    TileType: {
        SOLID: 0,
        OPEN: 1,
        DIAG_SE: 2,
        DIAG_SW: 3,
        DIAG_NE: 4,
        DIAG_NW: 5,
        SLOPE_N: 6,
        SLOPE_S: 7,
        SLOPE_E: 8,
        SLOPE_W: 9
    },
    
    // NPC attitude values (0=hostile, 1=upset, 2=peaceful, 3=friendly; UW2's names)
    NPC_ATTITUDES: {
        0: 'hostile',
        1: 'upset',
        2: 'peaceful',
        3: 'friendly'
    }
};

// ============================================================================
// ARK Container Parsing
// ============================================================================

/**
 * Decompress a UW2 compressed ARK block (src/parsers/ark_parser.py decompress_uw2)
 *
 * The block starts with an Int32 holding the uncompressed size. Then a flag byte's
 * bits (LSB first) say whether each of the next 8 records is a literal byte (1) or
 * a 2-byte copy record (0): a 12-bit position and 4-bit count, copying count + 3
 * bytes from position + 18 in the current 4 KB window of the output.
 * @param {Uint8Array} bytes - The whole ARK file
 * @param {number} offset - Offset of the compressed block
 * @returns {Uint8Array} - The uncompressed block
 */
function decompressUw2(bytes, offset) {
    if (offset + 4 > bytes.length) return new Uint8Array(0);
    const size = (bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16) | (bytes[offset + 3] << 24)) >>> 0;
    const out = new Uint8Array(size);
    let outPos = 0;
    let pos = offset + 4;
    const end = bytes.length;

    while (outPos < size && pos < end) {
        let bits = bytes[pos++];
        for (let r = 0; r < 8; r++) {
            if (outPos >= size || pos >= end) break;
            if (bits & 1) {
                out[outPos++] = bytes[pos++];
            } else {
                if (pos + 1 >= end) {
                    pos = end;
                    break;
                }
                let position = bytes[pos] | ((bytes[pos + 1] & 0xF0) << 4);
                let count = (bytes[pos + 1] & 0x0F) + 3;
                pos += 2;

                // Relative to the current 4 KB window, offset by 18
                position += 18;
                if (position > outPos) position -= 0x1000;
                while (position < outPos - 0x1000) position += 0x1000;

                while (count-- > 0 && outPos < size) {
                    out[outPos++] = (position >= 0 && position < outPos) ? out[position] : 0;
                    position++;
                }
            }
            bits >>= 1;
        }
    }
    return out;
}

/**
 * Parse a UW2 ARK container file to extract block data
 *
 * Header: Int16 block count (N), Int32 unknown, then four tables of N Int32s:
 * offsets (0 = empty), flags (bit 1 = compressed), data sizes and available space.
 * @param {ArrayBuffer} buffer - The raw file data
 * @returns {Object} - Block data indexed by block number
 */
function parseArkContainer(buffer) {
    const view = new DataView(buffer);
    const bytes = new Uint8Array(buffer);
    
    // Read number of blocks (first 2 bytes, little-endian)
    const numBlocks = view.getUint16(0, true);
    const tableStart = 6;
    if (tableStart + numBlocks * 16 > buffer.byteLength) {
        throw new Error('Not an Ultima Underworld II LEV.ARK (the header is cut short)');
    }
    
    const blocks = {};
    for (let i = 0; i < numBlocks; i++) {
        const offset = view.getUint32(tableStart + i * 4, true);
        const flags = view.getUint32(tableStart + (numBlocks + i) * 4, true);
        const size = view.getUint32(tableStart + (numBlocks * 2 + i) * 4, true);
        if (offset === 0 || offset >= buffer.byteLength) continue;
        
        const compressed = (flags & 0x02) !== 0;
        const data = compressed
            ? decompressUw2(bytes, offset)
            : new Uint8Array(buffer, offset, Math.min(size, buffer.byteLength - offset));
        
        blocks[i] = {
            index: i,
            offset: offset,
            size: size,
            compressed: compressed,
            data: data
        };
    }
    
    return {
        numBlocks,
        blocks
    };
}

/**
 * Get level data block from parsed ARK
 * @param {Object} ark - Parsed ARK container
 * @param {number} level - Level slot (0-79)
 * @returns {Uint8Array|null} - Level data or null
 */
function getLevelData(ark, level) {
    if (level < 0 || level >= SaveParser.NUM_LEVELS) {
        return null;
    }
    const blockIdx = SaveParser.LEVEL_DATA_START + level;
    return ark.blocks[blockIdx]?.data || null;
}

// ============================================================================
// Level Data Parsing
// ============================================================================

/**
 * Parse the tilemap from level data
 * @param {Uint8Array} data - Level data block
 * @returns {Array} - 64x64 grid of tile objects
 */
function parseTilemap(data) {
    const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
    const tiles = [];
    
    for (let y = 0; y < SaveParser.TILEMAP_SIZE; y++) {
        const row = [];
        for (let x = 0; x < SaveParser.TILEMAP_SIZE; x++) {
            const offset = SaveParser.OFFSET_TILEMAP + (y * SaveParser.TILEMAP_SIZE + x) * 4;
            const word0 = view.getUint16(offset, true);
            const word1 = view.getUint16(offset + 2, true);
            
            row.push({
                x: x,
                y: y,
                tileType: word0 & 0xF,
                floorHeight: (word0 >> 4) & 0xF,
                floorTexture: (word0 >> 10) & 0xF,
                wallTexture: word1 & 0x3F,
                noMagic: Boolean(word0 & 0x4000),
                hasDoor: Boolean(word0 & 0x8000),
                firstObjectIndex: (word1 >> 6) & 0x3FF
            });
        }
        tiles.push(row);
    }
    
    return tiles;
}

/**
 * Parse a single object entry
 * @param {number} index - Object index
 * @param {Uint8Array} data - Level data block
 * @param {number} offset - Offset within data
 * @param {boolean} isMobile - Whether this is a mobile (NPC) object
 * @returns {Object} - Parsed object
 */
function parseObject(index, data, offset, isMobile) {
    const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
    
    // Read the 4 words of general object info
    const word0 = view.getUint16(offset, true);
    const word1 = view.getUint16(offset + 2, true);
    const word2 = view.getUint16(offset + 4, true);
    const word3 = view.getUint16(offset + 6, true);
    
    const itemId = word0 & 0x1FF;
    
    const obj = {
        index: index,
        item_id: itemId,
        flags: (word0 >> 9) & 0xF,
        is_enchanted: Boolean(word0 & 0x1000),
        door_dir: Boolean(word0 & 0x2000),
        is_invisible: Boolean(word0 & 0x4000),
        is_quantity: Boolean(word0 & 0x8000),
        z_pos: word1 & 0x7F,
        heading: (word1 >> 7) & 0x7,
        y_pos: (word1 >> 10) & 0x7,
        x_pos: (word1 >> 13) & 0x7,
        quality: word2 & 0x3F,
        next_index: (word2 >> 6) & 0x3FF,
        owner: word3 & 0x3F,
        quantity_or_link: (word3 >> 6) & 0x3FF,
        is_mobile: isMobile,
        tile_x: 0,
        tile_y: 0,
        // NPC-specific fields
        npc_hp: 0,
        npc_goal: 0,
        npc_gtarg: 0,
        npc_level: 0,
        npc_talkedto: false,
        npc_attitude: 0,
        npc_xhome: 0,
        npc_yhome: 0,
        npc_hunger: 0,
        npc_whoami: 0
    };
    
    // Check if this is an NPC (object IDs 0x40-0x7F)
    obj.is_npc = (itemId >= 0x40 && itemId <= 0x7F);
    
    // Parse mobile object extra info if present
    if (isMobile) {
        const extraOffset = offset + 8;
        
        if (extraOffset + 19 <= data.byteLength) {
            obj.npc_hp = data[extraOffset];
            
            // Word at offset 3-4: goal and gtarg
            const goalWord = view.getUint16(extraOffset + 3, true);
            obj.npc_goal = goalWord & 0xF;
            obj.npc_gtarg = (goalWord >> 4) & 0xFF;
            
            // Word at offset 5-6: level, talkedto, attitude
            const levelWord = view.getUint16(extraOffset + 5, true);
            obj.npc_level = levelWord & 0xF;
            obj.npc_talkedto = Boolean(levelWord & 0x2000);
            obj.npc_attitude = (levelWord >> 14) & 0x3;
            
            // Word at offset 14-15: home coordinates
            const homeWord = view.getUint16(extraOffset + 14, true);
            obj.npc_yhome = (homeWord >> 4) & 0x3F;
            obj.npc_xhome = (homeWord >> 10) & 0x3F;
            
            // Byte at offset 17: hunger
            obj.npc_hunger = data[extraOffset + 17] & 0x7F;
            
            // Byte at offset 18: npc_whoami (conversation slot)
            obj.npc_whoami = data[extraOffset + 18];
        }
    }
    
    return obj;
}

/**
 * Parse all objects from level data
 * @param {Uint8Array} data - Level data block
 * @returns {Object} - Objects indexed by their index
 */
function parseObjects(data) {
    const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
    const objects = {};
    
    // Parse mobile objects (indices 0-255)
    for (let i = 0; i < SaveParser.MOBILE_OBJECT_COUNT; i++) {
        const offset = SaveParser.OFFSET_MOBILE + i * SaveParser.MOBILE_OBJECT_SIZE;
        
        // Check if slot is completely empty (all zeros) before parsing
        const word0 = view.getUint16(offset, true);
        const word1 = view.getUint16(offset + 2, true);
        const word2 = view.getUint16(offset + 4, true);
        const word3 = view.getUint16(offset + 6, true);
        
        if (word0 !== 0 || word1 !== 0 || word2 !== 0 || word3 !== 0) {
            objects[i] = parseObject(i, data, offset, true);
        }
    }
    
    // Parse static objects (indices 256-1023)
    for (let i = 0; i < SaveParser.STATIC_OBJECT_COUNT; i++) {
        const idx = i + 256;
        const offset = SaveParser.OFFSET_STATIC + i * SaveParser.STATIC_OBJECT_SIZE;
        
        // Check if slot is completely empty
        const word0 = view.getUint16(offset, true);
        const word1 = view.getUint16(offset + 2, true);
        const word2 = view.getUint16(offset + 4, true);
        const word3 = view.getUint16(offset + 6, true);
        
        if (word0 !== 0 || word1 !== 0 || word2 !== 0 || word3 !== 0) {
            objects[idx] = parseObject(idx, data, offset, false);
        }
    }
    
    return objects;
}

/**
 * Assign tile coordinates to objects by walking tile chains
 * @param {Array} tiles - 64x64 tile grid
 * @param {Object} objects - Objects indexed by index
 */
function assignTileCoords(tiles, objects) {
    for (let y = 0; y < tiles.length; y++) {
        for (let x = 0; x < tiles[y].length; x++) {
            const tile = tiles[y][x];
            if (tile.firstObjectIndex === 0) {
                continue;
            }
            
            let idx = tile.firstObjectIndex;
            const visited = new Set();
            
            while (idx !== 0 && !visited.has(idx)) {
                visited.add(idx);
                if (objects[idx]) {
                    objects[idx].tile_x = x;
                    objects[idx].tile_y = y;
                    idx = objects[idx].next_index;
                } else {
                    break;
                }
            }
        }
    }
}

/**
 * Parse a single level from level data
 * @param {number} levelNum - Level number
 * @param {Uint8Array} data - Level data block
 * @returns {Object} - Parsed level
 */
function parseLevel(levelNum, data) {
    const tiles = parseTilemap(data);
    const objects = parseObjects(data);
    assignTileCoords(tiles, objects);
    
    return {
        level_num: levelNum,
        tiles: tiles,
        objects: objects
    };
}

// ============================================================================
// Main API
// ============================================================================

/**
 * Parse a lev.ark file and return save game data in web format
 * @param {File} file - The lev.ark file to parse
 * @param {Object} baseData - The base game data (web_map_data.json) for category lookup
 * @returns {Promise<Object>} - Save game data in web map format
 */
async function parseLevArk(file, baseData) {
    const buffer = await file.arrayBuffer();
    return parseLevArkBuffer(buffer, baseData);
}

/**
 * Parse a lev.ark file from an ArrayBuffer (for URL-based loading)
 * This is a variant of parseLevArk that accepts an ArrayBuffer directly
 * instead of a File object, useful for loading saves fetched via fetch()
 * @param {ArrayBuffer} buffer - The raw lev.ark file data
 * @param {Object} baseData - Base game data for category mapping
 * @returns {Object} - Save game data in web map format
 */
function parseLevArkBuffer(buffer, baseData) {
    const ark = parseArkContainer(buffer);

    // Lookups from the base data: categories, names, spells, per-type stats
    const context = buildSaveContext(baseData);

    // Parse the levels the base data has, in its order (each keeps its LEV.ARK slot)
    const baseLevels = (baseData && baseData.levels && baseData.levels.length)
        ? baseData.levels
        : Object.keys(ark.blocks).map(Number).filter(n => n < SaveParser.NUM_LEVELS).map(n => ({ level: n }));
    const levels = [];
    
    for (const baseLevel of baseLevels) {
        const levelNum = baseLevel.level;
        const name = baseLevel.name || `Level slot ${levelNum}`;
        const levelData = getLevelData(ark, levelNum);
        if (!levelData || levelData.length < SaveParser.OFFSET_STATIC + SaveParser.STATIC_OBJECT_COUNT * SaveParser.STATIC_OBJECT_SIZE) {
            levels.push({
                level: levelNum,
                name: name,
                objects: [],
                npcs: []
            });
            continue;
        }
        
        const level = parseLevel(levelNum, levelData);
        
        // Convert to web format
        const webLevel = convertLevelToWebFormat(levelNum, level, context);
        webLevel.name = name;
        levels.push(webLevel);
    }
    
    return { levels };
}

/**
 * Map Python/internal categories to web UI categories
 * This handles cases where object_types has internal category names
 */
const CATEGORY_MAPPING = {
    // Weapons
    'melee_weapon': 'weapons',
    'ranged_weapon': 'weapons',
    // Armor
    'armor': 'armor',
    // Keys & Containers
    'key': 'keys',
    'container': 'containers',
    'static_container': 'storage',
    // Consumables
    'food': 'food',
    'drink': 'food',
    'potion': 'potions',
    // Books & Scrolls
    'book': 'books_scrolls',
    'scroll': 'books_scrolls',
    'spell_scroll': 'spell_scrolls',
    // Magic Items
    'rune': 'runes',
    'wand': 'wands',
    // Treasure & Light
    'treasure': 'treasure',
    'light': 'light',
    // Doors
    'door': 'doors_unlocked',
    'door_locked': 'doors_locked',
    'door_unlocked': 'doors_unlocked',
    'open_door': 'doors_unlocked',
    'secret_door': 'secret_doors',
    'portcullis': 'doors_unlocked',
    'portcullis_locked': 'doors_locked',
    'open_portcullis': 'doors_unlocked',
    // Mechanics
    'switch': 'switches',
    'trap': 'traps',
    'trigger': 'triggers',
    // Environment
    'moongate': 'moongates',
    'painting': 'paintings',
    'force_field': 'force_fields',
    'shrine': 'shrines',
    'bridge': 'bridges',
    'boulder': 'boulders',
    'furniture': 'furniture',
    'scenery': 'scenery',
    'useless_item': 'useless_item',
    'animation': 'animations',
    'special_tmap': 'texture_objects',
    'writing': 'writings',
    'gravestone': 'gravestones',
    // Quest items
    'quest': 'quest',
    'talisman': 'quest',
    // Misc
    'misc': 'misc',
    'unknown': 'misc'
};

/**
 * Build a category lookup map from base game data
 * @param {Object} baseData - The base game data (web_map_data.json)
 * @returns {Map} - Map from object_id to category
 */
function buildCategoryMap(baseData) {
    const categoryMap = new Map();
    
    if (!baseData) {
        return categoryMap;
    }
    
    // First, use object_types table if available (complete list of all 512 object types)
    if (baseData.object_types) {
        for (const [idStr, typeInfo] of Object.entries(baseData.object_types)) {
            const objId = parseInt(idStr, 10);
            if (!isNaN(objId) && typeInfo.category) {
                // Map internal category to web category
                const webCategory = CATEGORY_MAPPING[typeInfo.category] || typeInfo.category;
                categoryMap.set(objId, webCategory);
            }
        }
    }
    
    // Fall back to scanning placed objects if object_types is not present
    if (!baseData.levels) {
        return categoryMap;
    }
    
    // Scan all base game objects to build category map (fills any gaps)
    // These already have web categories applied
    for (const level of baseData.levels) {
        if (level.objects) {
            for (const obj of level.objects) {
                if (obj.object_id !== undefined && obj.category) {
                    // Use first occurrence of each object_id's category
                    if (!categoryMap.has(obj.object_id)) {
                        categoryMap.set(obj.object_id, obj.category);
                    }
                }
            }
        }
    }
    
    return categoryMap;
}

/**
 * Build a name lookup map from base game data
 * @param {Object} baseData - The base game data (web_map_data.json)
 * @returns {Map} - Map from object_id to name
 */
function buildNameMap(baseData) {
    const nameMap = new Map();
    
    if (!baseData) {
        return nameMap;
    }
    
    // First, use object_types table if available (complete list of all 512 object types)
    if (baseData.object_types) {
        for (const [idStr, typeInfo] of Object.entries(baseData.object_types)) {
            const objId = parseInt(idStr, 10);
            if (!isNaN(objId) && typeInfo.name) {
                nameMap.set(objId, typeInfo.name);
            }
        }
    }
    
    // Fall back to scanning placed objects if object_types is not present
    if (!baseData.levels) {
        return nameMap;
    }
    
    // Scan all base game objects to build name map (fills any gaps)
    for (const level of baseData.levels) {
        if (level.objects) {
            for (const obj of level.objects) {
                if (obj.object_id !== undefined && obj.name) {
                    if (!nameMap.has(obj.object_id)) {
                        nameMap.set(obj.object_id, obj.name);
                    }
                }
            }
        }
        if (level.npcs) {
            for (const npc of level.npcs) {
                if (npc.object_id !== undefined && npc.creature_type) {
                    if (!nameMap.has(npc.object_id)) {
                        nameMap.set(npc.object_id, npc.creature_type);
                    }
                }
            }
        }
    }
    
    return nameMap;
}

function isDoorObjectId(objId) {
    return objId >= 0x140 && objId <= 0x14F;
}

function doorConditionFromHealth(health) {
    // Door-specific vocabulary (avoid cloth-like terms such as "tattered")
    if (health <= 0) return 'broken';
    if (health <= 13) return 'badly damaged';
    if (health <= 26) return 'damaged';
    return 'undamaged';
}

/**
 * Build door extra_info (lock + health + type) to match base-game export.
 * @param {Object} obj - Parsed object from lev.ark
 * @param {Object} levelObjects - Map of index -> parsed object
 * @param {Map} doorTypeMap - Map of object_id -> door metadata
 * @returns {Object} extra_info object
 */
function buildDoorExtraInfo(obj, levelObjects) {
    const objId = obj.item_id;
    const extra = {};

    extra.is_secret = (objId === 0x147 || objId === 0x14F);
    extra.is_open = ((objId >= 0x148 && objId <= 0x14E) || objId === 0x14F);

    // Doors are locked if they have a non-zero special link (to lock 0x10F) or non-zero owner (template doors)
    const specialLink = (!obj.is_quantity) ? (obj.quantity_or_link || 0) : 0;
    const owner = obj.owner || 0;

    if (specialLink !== 0 || owner !== 0) {
        extra.is_locked = true;

        // Try to decode lock id from linked lock object (0x10F)
        let lockId = undefined;
        let lockQuality = undefined;

        if (specialLink !== 0 && levelObjects && levelObjects[specialLink]) {
            const lockObj = levelObjects[specialLink];
            if (lockObj && lockObj.item_id === 0x10F) {
                const lockQuantity = lockObj.is_quantity ? (lockObj.quantity_or_link || 0) : 0;
                if (lockQuantity >= 512) {
                    lockId = lockQuantity - 512;
                }
                lockQuality = lockObj.quality;
            }
        }

        // Fallback: template doors store lock id in owner field
        if (lockId === undefined && owner !== 0) {
            lockId = owner;
        }

        if (lockId !== undefined) {
            extra.lock_id = lockId;
            extra.lock_type = 'keyed';
        } else {
            extra.lock_type = 'special';
        }

        if (lockQuality !== undefined) {
            extra.is_pickable = (lockQuality === 40);
        } else {
            extra.is_pickable = false;
        }
    } else {
        extra.is_locked = false;
    }

    // Health/type
    // Determine if this door is massive (unbreakable):
    // - object_id 0x145 (door_style_5) is inherently massive regardless of quality
    // - object_id 0x14D (open door_style_5) is inherently massive regardless of quality
    // - object_id 0x146 (portcullis) is inherently massive regardless of quality
    // - object_id 0x14E (open_portcullis) is inherently massive regardless of quality
    // - quality==63 on any door type also indicates massive
    const rawQuality = (obj.quality !== undefined) ? obj.quality : 0;
    const isMassiveDoor = (objId === 0x145) || (objId === 0x14D) || (objId === 0x146) || (objId === 0x14E) || (rawQuality === 63);
    
    const doorMax = 40;
    const doorHealth = isMassiveDoor ? doorMax : Math.max(0, Math.min(doorMax, rawQuality));
    extra.door_health = doorHealth;
    extra.door_max_health = doorMax;
    extra.door_condition = doorConditionFromHealth(doorHealth);

    // Override condition based on massive determination
    if (isMassiveDoor) {
        extra.door_condition = 'massive';
    } else if (doorHealth === doorMax) {
        extra.door_condition = 'sturdy';
    }

    const statusParts = [];
    statusParts.push(extra.door_condition);
    statusParts.push(extra.is_open ? 'open' : 'closed');
    if (extra.is_locked) statusParts.push('locked');
    if (extra.is_secret) statusParts.push('secret');
    extra.door_status = statusParts.join(', ');

    return extra;
}

/**
 * Check if a teleport trap moves the player to another level
 *
 * UW2's teleport traps name their destination: z_pos is the level slot + 1,
 * and 0 means the current level (src/constants/traps.py is_level_transition_teleport).
 * @param {number} zPos - z_pos field from teleport trap
 * @param {number} currentLevel - Current level slot
 * @returns {boolean} - True if this is a level transition
 */
function isLevelTransitionTeleport(zPos, currentLevel) {
    return zPos > 0 && currentLevel >= 0 && (zPos - 1) !== currentLevel;
}

/**
 * 'up' or 'down' for stairs between two levels of the same world, '' otherwise
 * (src/constants/traps.py get_stairs_direction)
 */
function stairsDirection(currentLevel, destLevel) {
    const perWorld = SaveParser.LEVELS_PER_WORLD;
    const world = Math.floor(currentLevel / perWorld);
    if (destLevel === currentLevel || Math.floor(destLevel / perWorld) !== world) return '';
    const goingHigher = (destLevel % perWorld) > (currentLevel % perWorld);
    if (SaveParser.ASCENDING_WORLDS.includes(world)) return goingHigher ? 'up' : 'down';
    return goingHigher ? 'down' : 'up';
}

/**
 * Check if a move_trigger links to a teleport trap that changes levels: stairs (to
 * another level of the same world) or a portal (to another world)
 * 
 * @param {Object} obj - The move_trigger object
 * @param {Object} allObjects - All objects in the level, indexed by index
 * @param {number} currentLevel - Current level slot
 * @returns {Object|null} - { isStairs, destLevel, direction } or null if not a level change
 */
function checkForStairs(obj, allObjects, currentLevel) {
    // Only check move_trigger objects
    if (!SaveParser.MOVE_TRIGGER_IDS.includes(obj.item_id)) {
        return null;
    }
    
    // Get the linked object index from quantity_or_link field
    const linkedIndex = obj.quantity_or_link;
    if (linkedIndex <= 0) {
        return null;
    }
    
    // Look up the linked object
    const linkedObj = allObjects[linkedIndex];
    if (!linkedObj || linkedObj.item_id !== SaveParser.TELEPORT_TRAP_ID) {
        return null;
    }
    
    if (!isLevelTransitionTeleport(linkedObj.z_pos, currentLevel)) {
        return null;
    }
    
    const destLevel = linkedObj.z_pos - 1;
    const direction = stairsDirection(currentLevel, destLevel);
    return {
        isStairs: direction !== '',
        destLevel: destLevel,
        direction: direction
    };
}

/**
 * Build a map of NPC names by their object id (index) for a specific level
 * This allows save game NPCs to inherit their proper names from base data
 * @param {Object} baseData - The base game data (web_map_data.json)
 * @param {number} levelNum - Level number
 * @returns {Map} - Map from NPC id (index) to {name, creature_type}
 */
function buildNpcNameMapForLevel(baseData, levelNum) {
    const npcNameMap = new Map();
    
    if (!baseData || !baseData.levels) {
        return npcNameMap;
    }
    
    // Find the base level
    const baseLevel = baseData.levels.find(l => l.level === levelNum);
    if (!baseLevel || !baseLevel.npcs) {
        return npcNameMap;
    }
    
    // Build map from NPC id to their name and creature_type
    for (const npc of baseLevel.npcs) {
        if (npc.id !== undefined) {
            npcNameMap.set(npc.id, {
                name: npc.name,
                creature_type: npc.creature_type
            });
        }
    }
    
    return npcNameMap;
}

// ============================================================================
// Save-derived item details (enchantments, contents)
// ============================================================================

// Objects that hold other objects: carryable containers plus the barrel and chest
// (CARRYABLE_CONTAINERS and STATIC_CONTAINERS in src/constants/objects.py)
const CONTAINER_OBJECT_IDS = new Set([
    0x80, 0x82, 0x84, 0x86, 0x88, 0x8A, 0x8C, 0x8D, 0x8E, 0x8F,
    0x15B, 0x15D
]);
const LOCK_OBJECT_ID = 0x10F;

// Per-type stats the base export gives items, copied by object type onto save items
const CONTENT_STAT_FIELDS = [
    'slash_damage', 'bash_damage', 'stab_damage', 'protection', 'max_durability',
    'weight', 'nutrition', 'intoxication'
];
const OBJECT_STAT_FIELDS = [...CONTENT_STAT_FIELDS, 'capacity', 'accepts'];

/**
 * Collect what every object of a type shares from the base game data: its stats
 * and image. Any base instance of a type has the same values, wherever it is.
 * @param {Object} baseData - The base game data (web_map_data.json)
 * @returns {Map} - Map from object_id to {stats, image_path}
 */
function buildTypeDetailsMap(baseData) {
    const details = new Map();
    const visit = (items) => {
        for (const item of items || []) {
            if (item.object_id === undefined) continue;
            let entry = details.get(item.object_id);
            if (!entry) {
                entry = { stats: {}, image_path: null };
                details.set(item.object_id, entry);
            }
            for (const field of OBJECT_STAT_FIELDS) {
                if (item[field] !== undefined && entry.stats[field] === undefined) {
                    entry.stats[field] = item[field];
                }
            }
            if (!entry.image_path && item.image_path) entry.image_path = item.image_path;
            visit(item.contents);
            visit(item.inventory);
        }
    };
    for (const level of (baseData && baseData.levels) || []) {
        visit(level.objects);
        visit(level.npcs);
    }
    return details;
}

/**
 * Owner names: an item's owner field is the race of the creatures it belongs to,
 * named by STRINGS.PAK block 1 (the base export's owner_names). Only object types
 * COMOBJ.DAT lets have an owner (ownable_object_ids) show one.
 * @param {Object} baseData - The base game data (web_map_data.json)
 * @returns {Map} - Map from owner value to race name ("humans")
 */
function buildOwnerNameMap(baseData) {
    const ownerNames = new Map();
    for (const [owner, name] of Object.entries((baseData && baseData.owner_names) || {})) {
        ownerNames.set(Number(owner), name);
    }
    return ownerNames;
}

/**
 * The race an object belongs to, or null if it belongs to no one
 * (src/exporters/json_exporter.py get_owner_name)
 */
function saveOwnerName(objectId, owner, context) {
    if (!(owner > 0)) return null;
    if (context.ownableIds.size > 0 && !context.ownableIds.has(objectId)) return null;
    return context.ownerNames.get(owner) || null;
}

/**
 * Index a base level's items by object index, including items inside containers
 * and NPC inventories, so a save item can find the base item in its slot
 * @param {Object} baseData - The base game data (web_map_data.json)
 * @param {number} levelNum - Level number
 * @returns {Map} - Map from object index to base item
 */
function buildBaseItemIndex(baseData, levelNum) {
    const index = new Map();
    const baseLevel = baseData && baseData.levels ? baseData.levels.find(l => l.level === levelNum) : null;
    const visit = (items, nested) => {
        for (const item of items || []) {
            if (nested && item.id !== undefined && !index.has(item.id)) index.set(item.id, item);
            visit(item.contents, true);
            visit(item.inventory, true);
        }
    };
    if (baseLevel) {
        for (const obj of baseLevel.objects || []) index.set(obj.id, obj);
        visit(baseLevel.objects, false);
        visit(baseLevel.npcs, false);
    }
    return index;
}

/**
 * Everything the save parser needs from the base game data, built once per save
 * @param {Object} baseData - The base game data (web_map_data.json)
 */
function buildSaveContext(baseData) {
    return {
        baseData,
        categoryMap: buildCategoryMap(baseData),
        nameMap: buildNameMap(baseData),
        spellBook: window.Enchantment ? window.Enchantment.createSpellBook(baseData) : null,
        typeDetails: buildTypeDetailsMap(baseData),
        ownerNames: buildOwnerNameMap(baseData),
        ownableIds: new Set((baseData && baseData.ownable_object_ids) || []),
        questBookTextIndices: new Set((baseData && baseData.quest_book_text_indices) || [])
    };
}

/**
 * Category of a book or scroll, as the base export decides it: a quest book,
 * a spell scroll (enchanted), or a readable book/scroll
 * @returns {string|null} - The category, or null if the object isn't a book or scroll
 */
function saveBookCategory(obj, context) {
    const id = obj.item_id;
    // Books 0x130-0x133 and 0x138, scrolls 0x134-0x137
    if (id < 0x130 || id > 0x138) return null;
    if (obj.is_quantity && obj.quantity_or_link >= 512 &&
        context.questBookTextIndices.has(obj.quantity_or_link - 512)) {
        return 'quest';
    }
    return obj.is_enchanted ? 'spell_scrolls' : 'books_scrolls';
}

/**
 * Description text that comes from the object's own data (its spell or its count),
 * as the base export writes it
 * @returns {string|null} - The description ('' for none), or null when the object's
 *   description doesn't come from its data (book text, key labels), so the base
 *   game's description for the same object can be kept
 */
function saveDerivedDescription(obj, objects, levelNum, context) {
    const id = obj.item_id;
    if (context.spellBook) {
        const spellText = window.Enchantment.describeSpellItem(obj, objects, levelNum, context.spellBook);
        if (spellText !== null) return spellText;
    }
    if (id === 0xA0) {
        return obj.is_quantity ? `${obj.quantity_or_link} gold pieces` : 'Gold coin';
    }
    if (id >= 0x10 && id <= 0x12) {
        return (obj.is_quantity && obj.quantity_or_link > 1) ? `Stack of ${obj.quantity_or_link}` : '';
    }
    return null;
}

/**
 * Follow a container's (or NPC's) object chain and describe what it holds, the
 * way the base export does: lock objects are skipped, nested containers listed
 * inside their container
 * @param {number} levelNum - Level number
 * @param {number} firstIndex - Index of the first held object
 * @param {Object} objects - The level's objects by index
 * @param {Object} context - Save context (buildSaveContext)
 * @param {Map} baseItems - The base level's items by index (buildBaseItemIndex)
 * @param {Set} visited - Indices already listed, to stop on looped chains
 * @returns {Array} - Content items in base export format
 */
function buildSaveContents(levelNum, firstIndex, objects, context, baseItems, visited = new Set()) {
    const contents = [];
    let idx = firstIndex;
    while (idx > 0 && !visited.has(idx)) {
        visited.add(idx);
        const item = objects[idx];
        if (!item) break;
        if (item.item_id === LOCK_OBJECT_ID) {
            idx = item.next_index;
            continue;
        }
        contents.push(buildSaveContentItem(levelNum, item, objects, context, baseItems, visited));
        idx = item.next_index;
    }
    return contents;
}

/**
 * Describe one held object. Its enchantment, count, owner and contents come from
 * the save; text the save can't supply (book text, key labels) comes from the base
 * game item in the same slot when that slot still holds the same type of object.
 */
function buildSaveContentItem(levelNum, item, objects, context, baseItems, visited) {
    const objectId = item.item_id;
    const base = baseItems.get(item.index);
    const sameObject = Boolean(base) && base.object_id === objectId;
    const typeDetails = context.typeDetails.get(objectId);

    const entry = {
        id: item.index,
        object_id: objectId,
        name: context.nameMap.get(objectId) || `Object ${objectId}`,
        category: saveBookCategory(item, context) ||
            (sameObject && base.category) ||
            context.categoryMap.get(objectId) || 'misc',
        quantity: (item.is_quantity && item.quantity_or_link > 0 && item.quantity_or_link < 512)
            ? item.quantity_or_link : 1
    };

    const imagePath = (typeDetails && typeDetails.image_path) || (sameObject && base.image_path);
    if (imagePath) entry.image_path = imagePath;

    const derivedDescription = saveDerivedDescription(item, objects, levelNum, context);
    const description = derivedDescription !== null ? derivedDescription : (sameObject ? base.description : '');
    if (description) entry.description = description;

    if (context.spellBook) {
        const effect = window.Enchantment.describeItemEffect(item, objects, levelNum, context.spellBook);
        if (effect) entry.effect = effect;
        if (objectId >= 0x98 && objectId <= 0x9B) {
            entry.charges = window.Enchantment.getWandSpellAndCharges(item, objects, context.spellBook).charges;
        }
    }

    const ownerEligible = window.Ownership ? !window.Ownership.isNeverOwned(entry) : true;
    const ownerName = ownerEligible ? saveOwnerName(objectId, item.owner, context) : null;
    if (ownerName) {
        entry.owner = item.owner;
        entry.owner_name = ownerName;
    }

    if (typeDetails) {
        for (const field of CONTENT_STAT_FIELDS) {
            if (typeDetails.stats[field] !== undefined) entry[field] = typeDetails.stats[field];
        }
    }
    if (entry.max_durability !== undefined && objectId <= 0x3F) {
        entry.quality = item.quality;
    }

    if (CONTAINER_OBJECT_IDS.has(objectId) && !item.is_quantity && item.quantity_or_link > 0) {
        const nested = buildSaveContents(levelNum, item.quantity_or_link, objects, context, baseItems, new Set(visited));
        if (nested.length > 0) entry.contents = nested;
    }

    return entry;
}

/**
 * Convert a parsed level to web format
 * @param {number} levelNum - Level number
 * @param {Object} level - Parsed level data
 * @param {Object} context - Lookups from the base game data (buildSaveContext)
 * @returns {Object} - Level in web format
 */
function convertLevelToWebFormat(levelNum, level, context) {
    const { baseData, categoryMap, nameMap } = context;
    const npcNameMap = buildNpcNameMapForLevel(baseData, levelNum);
    const baseItems = buildBaseItemIndex(baseData, levelNum);
    const baseLevel = ((baseData && baseData.levels) || []).find(l => l.level === levelNum);
    const baseObjectsById = new Map(((baseLevel && baseLevel.objects) || []).map(o => [o.id, o]));
    const objects = [];
    const npcs = [];
    
    // Build set of objects that are actually linked to tiles (excluding tile 0,0)
    const linkedObjectIndices = new Set();
    for (let y = 0; y < level.tiles.length; y++) {
        for (let x = 0; x < level.tiles[y].length; x++) {
            // Skip tile (0,0) - typically contains templates
            if (x === 0 && y === 0) {
                continue;
            }
            
            const tile = level.tiles[y][x];
            if (tile.firstObjectIndex === 0) {
                continue;
            }
            
            let idx = tile.firstObjectIndex;
            const visited = new Set();
            
            while (idx !== 0 && !visited.has(idx)) {
                visited.add(idx);
                linkedObjectIndices.add(idx);
                if (level.objects[idx]) {
                    idx = level.objects[idx].next_index;
                } else {
                    break;
                }
            }
        }
    }
    
    // Process all objects
    for (const [idxStr, obj] of Object.entries(level.objects)) {
        const idx = parseInt(idxStr);
        
        // Skip empty objects
        if (obj.item_id === 0) {
            continue;
        }
        
        // Skip objects at origin (0,0) - these are usually templates
        if (obj.tile_x === 0 && obj.tile_y === 0) {
            continue;
        }
        
        // Skip static objects not linked to any tile (uninitialized/free list entries)
        if (!obj.is_mobile && !linkedObjectIndices.has(idx)) {
            continue;
        }
        
        // Get name from base data (type name)
        const typeName = nameMap.get(obj.item_id) || `Object ${obj.item_id}`;
        
        // Determine if this is an NPC
        const isNpc = obj.is_npc && obj.is_mobile;
        
        if (isNpc) {
            // For NPCs, try to get their specific name from base data first (by object id/index)
            // This preserves named NPCs like "Dr. Owl" instead of just showing "Human"
            const baseNpcInfo = npcNameMap.get(idx);
            const npcName = baseNpcInfo ? baseNpcInfo.name : typeName;
            const creatureType = baseNpcInfo ? baseNpcInfo.creature_type : typeName;
            
            // Get attitude name from constants (0=hostile, 1=upset, 2=peaceful, 3=friendly)
            const attitudeName = SaveParser.NPC_ATTITUDES[obj.npc_attitude] || `unknown(${obj.npc_attitude})`;
            
            // Process as NPC
            npcs.push({
                id: idx,
                object_id: obj.item_id,
                name: npcName,
                creature_type: creatureType,
                tile_x: obj.tile_x,
                tile_y: obj.tile_y,
                z: obj.z_pos,
                hp: obj.npc_hp,
                level: obj.npc_level,
                attitude: attitudeName,
                has_conversation: obj.npc_whoami > 0,
                conversation_slot: obj.npc_whoami,
                // What the NPC carries now (null: nothing, so the base game's inventory isn't kept)
                inventory: (() => {
                    const carried = (!obj.is_quantity && obj.quantity_or_link > 0)
                        ? buildSaveContents(levelNum, obj.quantity_or_link, level.objects, context, baseItems)
                        : [];
                    return carried.length > 0 ? carried : null;
                })()
            });
        } else {
            // Process as regular object
            let category = saveBookCategory(obj, context) || categoryMap.get(obj.item_id) || 'misc';
            let stairsDestLevel = null;
            
            // Check if this is a move_trigger that links to a level-changing teleport
            // (stairs within the world, a portal to another world)
            let stairsDirection = '';
            const stairsInfo = checkForStairs(obj, level.objects, levelNum);
            if (stairsInfo) {
                category = stairsInfo.isStairs ? 'stairs' : 'portals';
                stairsDestLevel = stairsInfo.destLevel;
                stairsDirection = stairsInfo.direction;
            }
            
            // Quantity handling - must match the Python exporter's logic
            // is_quantity flag means quantity_or_link holds a count
            // Values >= 512 are enchantment data, not real quantities
            const hasQuantity = obj.is_quantity && obj.quantity_or_link > 0 && obj.quantity_or_link < 512;
            
            // Items that always have quantity (gems; QUANTITY_CAPABLE_ITEMS in src/constants/objects.py):
            const QUANTITY_CAPABLE_ITEMS = [
                0x0A2,  // Ruby
                0x0A3,  // Red gem
                0x0A4,  // Small blue gem
                0x0A5,  // Large blue gem
                0x0A6,  // Sapphire
                0x0A7,  // Emerald
                0x0A8,  // Black pearl
            ];
            const isQuantityCapable = QUANTITY_CAPABLE_ITEMS.includes(obj.item_id);
            
            // Determine if item is truly enchanted
            // For some items, the is_enchanted flag is set incorrectly when quantity_or_link >= 512
            // Only trust is_enchanted for items that CAN be enchanted (weapons, armor, wands, rings, etc.)
            const ENCHANTABLE_RANGES = [
                [0x000, 0x01F],  // Weapons (melee and ranged)
                [0x020, 0x03F],  // Armor
                [0x098, 0x09B],  // Wands
                [0x0A0, 0x0AF],  // Treasure (can have enchantments)
                [0x130, 0x138],  // Books and scrolls (spell scrolls)
            ];
            const canBeEnchanted = ENCHANTABLE_RANGES.some(([min, max]) => obj.item_id >= min && obj.item_id <= max);
            const isEnchanted = canBeEnchanted && obj.is_enchanted;
            
            const objData = {
                id: idx,
                object_id: obj.item_id,
                name: typeName,
                tile_x: obj.tile_x,
                tile_y: obj.tile_y,
                z: obj.z_pos,
                category: category,
                is_enchanted: isEnchanted,
                quality: obj.quality,
                // Preserve raw values (owner/quality are used for multiple non-ownership purposes)
                quality_raw: obj.quality,
                owner_raw: obj.owner
            };

            // Only set semantic `owner` when eligible under centralized ownership rules.
            // (Prevents keys/traps/triggers/stairs/animations/etc from looking "owned".)
            // null means "no owner in this save", so the base game's owner isn't kept.
            const ownerEligible = (window.Ownership && typeof window.Ownership.isNeverOwned === 'function')
                ? !window.Ownership.isNeverOwned(objData)
                : true;  // Fallback (should not normally be used)
            objData.owner_name = ownerEligible ? saveOwnerName(obj.item_id, obj.owner, context) : null;
            objData.owner = objData.owner_name ? obj.owner : null;

            // Doors: add extra_info for lock + health/type/status (matches base export)
            if (isDoorObjectId(obj.item_id)) {
                objData.extra_info = buildDoorExtraInfo(obj, level.objects);
            }
            
            // Add the destination of stairs and portals (a level slot)
            if (stairsDestLevel !== null) {
                objData.stairs_dest_level = stairsDestLevel;
                const destBase = ((baseData && baseData.levels) || []).find(l => l.level === stairsDestLevel);
                if (destBase && destBase.name) objData.stairs_dest_name = destBase.name;
                if (stairsDirection) objData.stairs_direction = stairsDirection;
            }
            
            // Add quantity - matching Python exporter's logic
            if (hasQuantity) {
                objData.quantity = obj.quantity_or_link;
            } else if (obj.item_id === 0xA0) {
                // Coins always have quantity, default to 1
                objData.quantity = 1;
            } else if (isQuantityCapable) {
                // For quantity-capable items, only use quantity_or_link when is_quantity is true
                // When is_quantity is false, quantity_or_link contains a link value, not a quantity
                // Default to 1 for a single gem
                objData.quantity = 1;
            }

            // What the object is and holds comes from the save itself: objects the player
            // moved, dropped or put away often sit in a slot the base game used for
            // something else. null marks "none in this save" so the base value isn't kept.
            if (context.spellBook) {
                objData.effect = window.Enchantment.describeItemEffect(obj, level.objects, levelNum, context.spellBook) || null;
                if (obj.item_id >= 0x98 && obj.item_id <= 0x9B) {
                    objData.charges = window.Enchantment.getWandSpellAndCharges(obj, level.objects, context.spellBook).charges;
                }
            }
            const derivedDescription = saveDerivedDescription(obj, level.objects, levelNum, context);
            if (derivedDescription !== null) {
                objData.description = derivedDescription || null;
            }
            if (CONTAINER_OBJECT_IDS.has(obj.item_id)) {
                const contents = (!obj.is_quantity && obj.quantity_or_link > 0)
                    ? buildSaveContents(levelNum, obj.quantity_or_link, level.objects, context, baseItems)
                    : [];
                objData.contents = contents.length > 0 ? contents : null;
            }
            // Per-type stats, for an object the base game had nothing like in this slot
            // (otherwise the base game's own values are kept: some depend on the object,
            // e.g. scenery and storage show no weight)
            const baseSlot = baseObjectsById.get(idx);
            const typeDetails = context.typeDetails.get(obj.item_id);
            if (typeDetails && !(baseSlot && baseSlot.object_id === obj.item_id)) {
                for (const field of OBJECT_STAT_FIELDS) {
                    if (typeDetails.stats[field] !== undefined) objData[field] = typeDetails.stats[field];
                }
            }

            objects.push(objData);
        }
    }
    
    return {
        level: levelNum,
        name: `Level slot ${levelNum}`,  // parseLevArkBuffer names it from the base data
        objects: objects,
        npcs: npcs
    };
}

/**
 * Find lev.ark file from a list of uploaded files
 * @param {FileList} files - List of uploaded files
 * @returns {File|null} - The lev.ark file or null
 */
function findLevArkFile(files) {
    for (const file of files) {
        // Check the filename (may include path from webkitdirectory)
        const filename = file.name.toLowerCase();
        if (filename === 'lev.ark') {
            return file;
        }
        
        // Also check webkitRelativePath for nested files
        if (file.webkitRelativePath) {
            const pathParts = file.webkitRelativePath.toLowerCase().split('/');
            if (pathParts[pathParts.length - 1] === 'lev.ark') {
                return file;
            }
        }
    }
    return null;
}

/**
 * Extract save folder name from uploaded files
 * @param {FileList} files - List of uploaded files
 * @returns {string} - The save folder name
 */
function extractSaveFolderName(files) {
    for (const file of files) {
        if (file.webkitRelativePath) {
            const pathParts = file.webkitRelativePath.split('/');
            if (pathParts.length > 0) {
                return pathParts[0];
            }
        }
    }
    return 'Save Game';
}

/**
 * Find DESC file from a list of uploaded files
 * The DESC file contains the user-entered save game description/name.
 * @param {FileList} files - List of uploaded files
 * @returns {File|null} - The DESC file or null
 */
function findDescFile(files) {
    for (const file of files) {
        // Check the filename (may include path from webkitdirectory)
        const filename = file.name.toLowerCase();
        if (filename === 'desc') {
            return file;
        }
        
        // Also check webkitRelativePath for nested files
        if (file.webkitRelativePath) {
            const pathParts = file.webkitRelativePath.toLowerCase().split('/');
            if (pathParts[pathParts.length - 1] === 'desc') {
                return file;
            }
        }
    }
    return null;
}

/**
 * Parse DESC file to extract the save game name/description
 * 
 * The DESC file is a simple text file containing the user-entered
 * description for the save slot.
 * 
 * @param {File} file - The DESC file
 * @returns {Promise<string|null>} - The save game name or null on error
 */
async function parseSaveGameName(file) {
    try {
        const text = await file.text();
        
        // Trim whitespace and newlines
        const name = text.trim();
        
        return name || null;
    } catch (error) {
        console.error('Error parsing DESC file:', error);
        return null;
    }
}

// Export for use in app.js
window.SaveParser = {
    parseLevArk,
    parseLevArkBuffer,
    findLevArkFile,
    findDescFile,
    parseSaveGameName,
    extractSaveFolderName,
    parseArkContainer,
    buildCategoryMap,
    buildNameMap
};
