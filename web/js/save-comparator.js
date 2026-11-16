/**
 * Save Game Comparator for Ultima Underworld II
 * 
 * Compares save game data with base game data to identify changes:
 * - Removed: Objects present in base but missing in save (or replaced by different object)
 * - Added: Objects present in save but missing in base (or new in that slot)
 * - Moved: Objects with same ID that changed position
 * - Modified: Objects with same ID and position but different properties
 * 
 * Ported from Python: src/parsers/save_game_comparator.py
 */

// ============================================================================
// Change Types
// ============================================================================

const ChangeType = {
    REMOVED: 'removed',
    ADDED: 'added',
    MOVED: 'moved',
    MODIFIED: 'modified',
    UNCHANGED: 'unchanged'
};

// Human-readable property names for display
const PropertyDisplayNames = {
    'quality': 'Quality',
    'owner': 'Owner',
    'is_enchanted': 'Enchanted',
    'quantity': 'Quantity',
    'hp': 'HP',
    'level': 'Level',
    'attitude': 'Attitude',
    'tile_x': 'X Position',
    'tile_y': 'Y Position',
    'z': 'Z Position',
    'name': 'Name',
    'object_id': 'Object Type'
};

// ============================================================================
// Comparator Class
// ============================================================================

class SaveGameComparator {
    /**
     * Create a comparator for base and save game data
     * @param {Object} baseData - Base game data in web map format
     * @param {Object} saveData - Save game data in web map format
     */
    constructor(baseData, saveData) {
        this.baseData = baseData;
        this.saveData = saveData;
        this.changes = {};
        
        // Initialize changes structure for each level. Changes are keyed by the
        // level's index in the base data's levels array (the viewer's
        // state.currentLevel); levels are matched by their LEV.ARK slot (`level`).
        const levelCount = (baseData.levels || []).length;
        for (let level = 0; level < levelCount; level++) {
            this.changes[level] = {
                removed: [],
                added: [],
                moved: [],
                modified: [],
                unchanged: []
            };
        }
    }
    
    /**
     * Check if two object IDs represent the same object type (e.g., open/closed door pairs)
     * Returns true if the objects are functionally equivalent states of the same thing
     * @param {number} id1 - First object ID
     * @param {number} id2 - Second object ID
     * @returns {boolean} - True if same object type
     */
    _areSameObjectType(id1, id2) {
        if (id1 === id2) return true;
        
        // Normalize both IDs to their "base" type
        const norm1 = this._normalizeObjectId(id1);
        const norm2 = this._normalizeObjectId(id2);
        
        return norm1 === norm2;
    }
    
    /**
     * Normalize an object ID to its "base" type for comparison
     * This maps open/closed door pairs to the same ID, switch on/off states, etc.
     * @param {number} objId - Object ID
     * @returns {number} - Normalized object ID
     */
    _normalizeObjectId(objId) {
        // Closed doors (0x140-0x145) and open doors (0x148-0x14D) are pairs
        // Map closed door 0x140 -> 0x140, open door 0x148 -> 0x140
        // Closed door 0x141 -> 0x141, open door 0x149 -> 0x141, etc.
        if (objId >= 0x140 && objId <= 0x145) {
            return objId; // Keep closed door ID
        }
        if (objId >= 0x148 && objId <= 0x14D) {
            return objId - 8; // Map open door to closed door ID
        }
        
        // Portcullis: 0x146 (closed) and 0x14E (open)
        if (objId === 0x14E) {
            return 0x146;
        }
        
        // Secret doors: 0x147 (closed) and 0x14F (open)
        if (objId === 0x14F) {
            return 0x147;
        }
        
        // Switches/buttons (0x170-0x17F) come in pairs
        // The activated state is +8 from the deactivated state
        // 0x170-0x177 are deactivated, 0x178-0x17F are activated versions
        // Normalize to the deactivated (lower) ID
        if (objId >= 0x178 && objId <= 0x17F) {
            return objId - 8; // Map activated to deactivated
        }
        if (objId >= 0x170 && objId <= 0x177) {
            return objId; // Already deactivated
        }
        
        return objId;
    }
    
    /**
     * Get a human-readable state name for an object ID
     * Used for doors (open/closed) and switches (on/off)
     * @param {number} objId - Object ID
     * @returns {string} - State name
     */
    _getObjectStateName(objId) {
        // Doors
        if (objId >= 0x140 && objId <= 0x145) return 'Closed';
        if (objId >= 0x148 && objId <= 0x14D) return 'Open';
        if (objId === 0x146) return 'Closed';  // Portcullis
        if (objId === 0x14E) return 'Open';    // Portcullis
        if (objId === 0x147) return 'Closed';  // Secret door
        if (objId === 0x14F) return 'Open';    // Secret door
        
        // Switches - 0x178-0x17F are activated states of 0x170-0x177
        if (objId >= 0x178 && objId <= 0x17F) {
            return 'Activated';
        }
        if (objId >= 0x170 && objId <= 0x177) {
            return 'Deactivated';
        }
        
        return `State 0x${objId.toString(16).toUpperCase()}`;
    }
    
    /**
     * Normalize a property value to handle equivalent representations
     * (undefined, null, 'none', '' are treated as default values)
     * @param {*} value - The value to normalize
     * @param {string} property - The property name (for type-specific defaults)
     * @returns {*} - Normalized value
     */
    _normalizeValue(value, property) {
        // Treat undefined, null, 'none', '' as equivalent to default
        if (value === undefined || value === null || value === 'none' || value === '') {
            // Default values per property type
            switch (property) {
                case 'is_enchanted': return false;
                case 'owner': return 0;
                case 'quality': return 40;  // Default quality is 40 (game sets this on save)
                case 'quantity': return 1; // default quantity is 1
                case 'hp': return 0;
                case 'level': return 0;
                case 'attitude': return null;
                default: return null;
            }
        }
        // Convert boolean-like strings
        if (value === 'false') return false;
        if (value === 'true') return true;
        // Convert numeric strings
        if (typeof value === 'string' && !isNaN(value) && value.trim() !== '') {
            const numVal = Number(value);
            if (!isNaN(numVal)) return numVal;
        }
        return value;
    }
    
    /**
     * Check if a property should be ignored for a specific object type
     * Some objects have properties that change on save but are not meaningful
     * @param {number} objectId - The object ID
     * @param {string} property - The property name
     * @returns {boolean} - True if the property should be ignored
     */
    _shouldIgnoreProperty(objectId, property) {
        // Doors (0x140-0x145 closed, 0x148-0x14D open) - quality is lock/key info, changes on save
        // Portcullises (0x146-0x147 closed, 0x14E-0x14F open) - quality used internally
        if (objectId >= 0x140 && objectId <= 0x14F) {
            if (property === 'quality') return true;
        }
        
        // Furniture (0x150-0x15F) - quality used internally
        if (objectId >= 0x150 && objectId <= 0x15F) {
            if (property === 'quality') return true;
        }
        
        // Skulls (0x0C2-0x0C3) - quality used internally
        if (objectId === 0x0C2 || objectId === 0x0C3) {
            if (property === 'quality') return true;
        }
        
        // Levers and switches (0x161-0x162) - quality used internally
        if (objectId === 0x161 || objectId === 0x162) {
            if (property === 'quality') return true;
        }
        
        // Animations (0x1C0-0x1FF) - owner field is used internally and changes on save
        // These include fountains, animated objects, etc.
        if (objectId >= 0x1C0 && objectId <= 0x1FF) {
            if (property === 'owner') return true;
        }
        
        // Triggers (0x1A0-0x1BF) - owner/quality are used for targeting, not ownership
        if (objectId >= 0x1A0 && objectId <= 0x1BF) {
            if (property === 'owner' || property === 'quality') return true;
        }
        
        // Traps (0x180-0x19F) - owner/quality are trap parameters, not ownership
        if (objectId >= 0x180 && objectId <= 0x19F) {
            if (property === 'owner' || property === 'quality') return true;
        }
        
        // Switches (0x170-0x17F) - owner/quality used for linking, not ownership
        if (objectId >= 0x170 && objectId <= 0x17F) {
            if (property === 'owner') return true;
        }
        
        // Texture map objects (0x16E-0x16F) - owner/quality are texture parameters
        if (objectId >= 0x16E && objectId <= 0x16F) {
            if (property === 'owner' || property === 'quality') return true;
        }
        
        return false;
    }
    
    /**
     * Get changed properties between two objects
     * @param {Object} baseObj - Base game object
     * @param {Object} saveObj - Save game object
     * @returns {Array} - Array of {property, from, to} objects describing changes
     */
    _getChangedProperties(baseObj, saveObj) {
        const changes = [];
        const propsToCheck = [
            'quality', 'owner', 'is_enchanted', 'quantity',
            'hp', 'level', 'attitude'  // For NPCs
        ];
        
        // Get the object ID (prefer saveObj since it has the current state)
        const objectId = saveObj.object_id || baseObj.object_id || 0;
        
        for (const prop of propsToCheck) {
            // Skip properties that should be ignored for this object type
            if (this._shouldIgnoreProperty(objectId, prop)) {
                continue;
            }
            
            const baseVal = this._normalizeValue(baseObj[prop], prop);
            const saveVal = this._normalizeValue(saveObj[prop], prop);
            
            // Only report change if normalized values differ
            if (baseVal !== saveVal) {
                changes.push({
                    property: prop,
                    displayName: PropertyDisplayNames[prop] || prop,
                    from: baseObj[prop],  // Keep original values for display
                    to: saveObj[prop]
                });
            }
        }
        
        // Check extra_info for important changes (door lock status, etc.)
        const baseExtra = baseObj.extra_info || {};
        const saveExtra = saveObj.extra_info || {};
        
        // Check door/container lock status
        const baseLocked = baseExtra.is_locked;
        const saveLocked = saveExtra.is_locked;
        if (baseLocked !== saveLocked) {
            changes.push({
                property: 'is_locked',
                displayName: 'Lock Status',
                from: baseLocked ? 'Locked' : 'Unlocked',
                to: saveLocked ? 'Locked' : 'Unlocked'
            });
        }
        
        // Check door open status
        const baseOpen = baseExtra.is_open;
        const saveOpen = saveExtra.is_open;
        if (baseOpen !== saveOpen) {
            changes.push({
                property: 'is_open',
                displayName: 'Open Status',
                from: baseOpen ? 'Open' : 'Closed',
                to: saveOpen ? 'Open' : 'Closed'
            });
        }
        
        // Check lock_id if present (lock might have changed)
        const baseLockId = baseExtra.lock_id;
        const saveLockId = saveExtra.lock_id;
        if (baseLockId !== saveLockId && (baseLockId !== undefined || saveLockId !== undefined)) {
            changes.push({
                property: 'lock_id',
                displayName: 'Lock ID',
                from: baseLockId !== undefined ? baseLockId : 'none',
                to: saveLockId !== undefined ? saveLockId : 'none'
            });
        }

        // Doors: check door health/condition (stored in extra_info to avoid door quality semantics)
        const baseDoorHealth = baseExtra.door_health;
        const saveDoorHealth = saveExtra.door_health;
        if (baseDoorHealth !== saveDoorHealth && (baseDoorHealth !== undefined || saveDoorHealth !== undefined)) {
            const baseMax = baseExtra.door_max_health !== undefined ? baseExtra.door_max_health : 40;
            const saveMax = saveExtra.door_max_health !== undefined ? saveExtra.door_max_health : 40;
            const baseCond = baseExtra.door_condition ? ` (${baseExtra.door_condition})` : '';
            const saveCond = saveExtra.door_condition ? ` (${saveExtra.door_condition})` : '';
            changes.push({
                property: 'door_health',
                displayName: 'Door Health',
                from: (baseDoorHealth !== undefined) ? `${baseDoorHealth}/${baseMax}${baseCond}` : 'none',
                to: (saveDoorHealth !== undefined) ? `${saveDoorHealth}/${saveMax}${saveCond}` : 'none'
            });
        }

        // Door type is derived from health; don't compare a separate type field.
        
        return changes;
    }
    
    /**
     * Check if object position changed
     * @param {Object} baseObj - Base game object
     * @param {Object} saveObj - Save game object
     * @returns {Object|null} - Position change details or null if unchanged
     */
    _getPositionChange(baseObj, saveObj) {
        const baseX = baseObj.tile_x ?? 0;
        const baseY = baseObj.tile_y ?? 0;
        const baseZ = baseObj.z ?? (baseObj.z_pos ?? 0);
        
        const saveX = saveObj.tile_x ?? 0;
        const saveY = saveObj.tile_y ?? 0;
        const saveZ = saveObj.z ?? (saveObj.z_pos ?? 0);
        
        // Check if position changed at all
        if (baseX !== saveX || baseY !== saveY || baseZ !== saveZ) {
            return {
                from: { x: baseX, y: baseY, z: baseZ },
                to: { x: saveX, y: saveY, z: saveZ }
            };
        }
        
        return null;
    }
    
    /**
     * Compare two lists of objects and identify changes
     * Uses object index (id) as the primary key for matching
     * @param {number} levelNum - Level number
     * @param {Array} baseList - Base game objects
     * @param {Array} saveList - Save game objects
     * @param {boolean} isNpc - Whether these are NPC objects
     */
    /**
     * Create a position key for an object (used for exact position matching)
     * Includes: tile_x, tile_y, z, and object_id to ensure exact matching
     * @param {Object} obj - Object with position and type info
     * @returns {string} - Position key like "x,y,z,object_id"
     */
    _getPositionKey(obj) {
        const x = obj.tile_x !== undefined ? obj.tile_x : 0;
        const y = obj.tile_y !== undefined ? obj.tile_y : 0;
        const z = obj.z !== undefined ? obj.z : (obj.z_pos !== undefined ? obj.z_pos : 0);
        const objId = obj.object_id !== undefined ? obj.object_id : 0;
        return `${x},${y},${z},${objId}`;
    }
    
    /**
     * Check if an object ID represents a door (any door type)
     * @param {number} objectId - Object ID to check
     * @returns {boolean} - True if this is a door
     */
    _isDoor(objectId) {
        // Doors: 0x140-0x14F (all door types including portcullis and secret doors)
        return objectId >= 0x140 && objectId <= 0x14F;
    }
    
    /**
     * Check if an object ID represents a secret door
     * @param {number} objectId - Object ID to check
     * @returns {boolean} - True if this is a secret door
     */
    _isSecretDoor(objectId) {
        // Secret doors: 0x147 (closed), 0x14F (open), and 0x150-0x15F (various secret door types)
        return objectId === 0x147 || objectId === 0x14F || 
               (objectId >= 0x150 && objectId <= 0x15F);
    }
    
    /**
     * Check if a save object matches a secret in the base game
     * @param {Object} saveObj - Save game object
     * @param {Array} baseSecrets - Base game secrets array
     * @returns {Object|null} - Matching base secret or null
     */
    _findMatchingSecret(saveObj, baseSecrets) {
        if (!baseSecrets || !Array.isArray(baseSecrets)) {
            return null;
        }
        
        const objId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
        if (!this._isSecretDoor(objId)) {
            return null;
        }
        
        const saveX = saveObj.tile_x !== undefined ? saveObj.tile_x : 0;
        const saveY = saveObj.tile_y !== undefined ? saveObj.tile_y : 0;
        
        // Find a secret at the same tile position (x, y)
        // Secrets are map features and don't have z-coordinates in the same way as objects,
        // so we match by tile_x and tile_y only, ignoring z
        for (const secret of baseSecrets) {
            const secretX = secret.tile_x !== undefined ? secret.tile_x : 0;
            const secretY = secret.tile_y !== undefined ? secret.tile_y : 0;
            
            // Match by tile position only (x, y) - ignore z for secrets
            if (secretX === saveX && secretY === saveY) {
                // Check if it's a secret door type - be more flexible with matching
                const isSecretDoor = secret.type === 'secret_door' || 
                                    secret.category === 'secret_doors' ||
                                    secret.category === 'secret_door' ||
                                    (secret.type && secret.type.includes('secret'));
                
                if (isSecretDoor) {
                    return secret;
                }
            }
        }
        
        return null;
    }
    
    _compareObjectLists(levelNum, baseList, saveList, isNpc = false, baseSecrets = null) {
        // Create maps by object index (id) for efficient lookup
        const baseById = new Map();
        const saveById = new Map();
        
        // Create position-based maps for fallback matching (exact position: x,y,z,object_id)
        // Map structure: positionKey -> array of objects (multiple items can share position)
        const baseByPosition = new Map();
        const saveByPosition = new Map();
        
        for (const obj of baseList) {
            const id = obj.id;
            if (id !== undefined && id !== null) {
                baseById.set(id, obj);
                
                // Add to position map
                const posKey = this._getPositionKey(obj);
                if (!baseByPosition.has(posKey)) {
                    baseByPosition.set(posKey, []);
                }
                baseByPosition.get(posKey).push(obj);
            }
        }
        
        for (const obj of saveList) {
            const id = obj.id;
            if (id !== undefined && id !== null) {
                saveById.set(id, obj);
                
                // Add to position map
                const posKey = this._getPositionKey(obj);
                if (!saveByPosition.has(posKey)) {
                    saveByPosition.set(posKey, []);
                }
                saveByPosition.get(posKey).push(obj);
            }
        }
        
        // Track which save objects have been matched (by id or position) to prevent duplicate matches
        const matchedSaveIds = new Set();
        
        // Process all base objects
        for (const [id, baseObj] of baseById) {
            if (saveById.has(id)) {
                matchedSaveIds.add(id);
                const saveObj = saveById.get(id);
                
                // Check if the object type changed (different item in same slot)
                // Use normalized comparison for paired types (open/closed doors, switch states)
                const baseObjId = baseObj.object_id !== undefined ? baseObj.object_id : 0;
                const saveObjId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
                
                if (!this._areSameObjectType(baseObjId, saveObjId)) {
                    // Object was replaced with a different type - treat as removed + added
                    this.changes[levelNum].removed.push({
                        change_type: ChangeType.REMOVED,
                        object_id: baseObj.object_id || 0,
                        level: levelNum,
                        base_data: baseObj,
                        save_data: null,
                        base_index: id,
                        save_index: null,
                        is_npc: isNpc,
                        changed_properties: [{
                            property: 'object_id',
                            displayName: 'Object Type',
                            from: baseObj.object_id,
                            to: saveObj.object_id,
                            description: `Slot now contains different object type`
                        }]
                    });
                    this.changes[levelNum].added.push({
                        change_type: ChangeType.ADDED,
                        object_id: saveObj.object_id || 0,
                        level: levelNum,
                        base_data: null,
                        save_data: saveObj,
                        base_index: null,
                        save_index: id,
                        is_npc: isNpc,
                        changed_properties: [{
                            property: 'object_id',
                            displayName: 'Object Type',
                            from: baseObj.object_id,
                            to: saveObj.object_id,
                            description: `Replaced object in slot`
                        }]
                    });
                    continue;
                }
                
                // Same object type (or paired type like open/closed door)
                // Check for position and property changes
                const positionChange = this._getPositionChange(baseObj, saveObj);
                const propertyChanges = this._getChangedProperties(baseObj, saveObj);
                
                // If object_id changed (e.g., door opened/closed), add that as a state change
                if (baseObj.object_id !== saveObj.object_id) {
                    propertyChanges.push({
                        property: 'state',
                        displayName: 'State',
                        from: this._getObjectStateName(baseObj.object_id),
                        to: this._getObjectStateName(saveObj.object_id)
                    });
                }
                
                if (positionChange) {
                    // Object moved
                    this.changes[levelNum].moved.push({
                        change_type: ChangeType.MOVED,
                        object_id: baseObj.object_id || 0,
                        level: levelNum,
                        base_data: baseObj,
                        save_data: saveObj,
                        base_index: id,
                        save_index: id,
                        is_npc: isNpc,
                        position_change: positionChange,
                        changed_properties: propertyChanges  // May also have property changes
                    });
                } else if (propertyChanges.length > 0) {
                    // Object modified (properties changed but not position)
                    this.changes[levelNum].modified.push({
                        change_type: ChangeType.MODIFIED,
                        object_id: baseObj.object_id || 0,
                        level: levelNum,
                        base_data: baseObj,
                        save_data: saveObj,
                        base_index: id,
                        save_index: id,
                        is_npc: isNpc,
                        changed_properties: propertyChanges
                    });
                } else {
                    // Object unchanged
                    this.changes[levelNum].unchanged.push({
                        change_type: ChangeType.UNCHANGED,
                        object_id: baseObj.object_id || 0,
                        level: levelNum,
                        base_data: baseObj,
                        save_data: saveObj,
                        base_index: id,
                        save_index: id,
                        is_npc: isNpc,
                        changed_properties: []
                    });
                }
                } else {
                    // Object not found by id in save - try position-based matching as fallback
                    const posKey = this._getPositionKey(baseObj);
                    const saveObjectsAtPosition = saveByPosition.get(posKey) || [];
                    
                    // Find an unmatched save object at the exact same position with same object_id
                    let matchedSaveObj = null;
                    const baseObjId = baseObj.object_id !== undefined ? baseObj.object_id : 0;
                    const baseX = baseObj.tile_x !== undefined ? baseObj.tile_x : 0;
                    const baseY = baseObj.tile_y !== undefined ? baseObj.tile_y : 0;
                    const baseZ = baseObj.z !== undefined ? baseObj.z : (baseObj.z_pos !== undefined ? baseObj.z_pos : 0);
                    
                    // First try exact position key match (same object_id)
                    for (const saveObj of saveObjectsAtPosition) {
                        if (!matchedSaveIds.has(saveObj.id)) {
                            const saveObjId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
                            
                            if (this._areSameObjectType(baseObjId, saveObjId)) {
                                matchedSaveObj = saveObj;
                                matchedSaveIds.add(saveObj.id); // Mark as matched to prevent reuse
                                break; // Match found, stop searching
                            }
                        }
                    }
                    
                    // Special handling: If no match found and this is a door, try matching by position
                    // even if object_id differs (as long as both are door IDs)
                    // This handles cases where a door's object_id changes when locked/unlocked
                    if (!matchedSaveObj && !isNpc && this._isDoor(baseObjId)) {
                        // Search all save objects at the same position (x, y, z) for any door
                        for (const [savePosKey, saveObjs] of saveByPosition) {
                            for (const saveObj of saveObjs) {
                                if (matchedSaveIds.has(saveObj.id)) continue;
                                
                                const saveObjId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
                                const saveX = saveObj.tile_x !== undefined ? saveObj.tile_x : 0;
                                const saveY = saveObj.tile_y !== undefined ? saveObj.tile_y : 0;
                                const saveZ = saveObj.z !== undefined ? saveObj.z : (saveObj.z_pos !== undefined ? saveObj.z_pos : 0);
                                
                                // Match if same position and both are doors
                                if (baseX === saveX && baseY === saveY && baseZ === saveZ && this._isDoor(saveObjId)) {
                                    matchedSaveObj = saveObj;
                                    matchedSaveIds.add(saveObj.id);
                                    break;
                                }
                            }
                            if (matchedSaveObj) break;
                        }
                    }
                
                if (matchedSaveObj) {
                    // Found matching object at exact same position - same object, different index
                    // Process it as if it was matched by id
                    const saveObj = matchedSaveObj;
                    const baseObjId = baseObj.object_id !== undefined ? baseObj.object_id : 0;
                    const saveObjId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
                    
                    // Check for position and property changes
                    const positionChange = this._getPositionChange(baseObj, saveObj);
                    const propertyChanges = this._getChangedProperties(baseObj, saveObj);
                    
                    // If object_id changed (e.g., door opened/closed), add that as a state change
                    if (baseObj.object_id !== saveObj.object_id) {
                        propertyChanges.push({
                            property: 'state',
                            displayName: 'State',
                            from: this._getObjectStateName(baseObj.object_id),
                            to: this._getObjectStateName(saveObj.object_id)
                        });
                    }
                    
                    if (positionChange) {
                        // Object moved (though position matched, z might differ)
                        this.changes[levelNum].moved.push({
                            change_type: ChangeType.MOVED,
                            object_id: baseObj.object_id || 0,
                            level: levelNum,
                            base_data: baseObj,
                            save_data: saveObj,
                            base_index: id,
                            save_index: saveObj.id,
                            is_npc: isNpc,
                            position_change: positionChange,
                            changed_properties: propertyChanges
                        });
                    } else if (propertyChanges.length > 0) {
                        // Object modified (properties changed but position same)
                        this.changes[levelNum].modified.push({
                            change_type: ChangeType.MODIFIED,
                            object_id: baseObj.object_id || 0,
                            level: levelNum,
                            base_data: baseObj,
                            save_data: saveObj,
                            base_index: id,
                            save_index: saveObj.id,
                            is_npc: isNpc,
                            changed_properties: propertyChanges
                        });
                    } else {
                        // Object unchanged (different index but everything else same)
                        this.changes[levelNum].unchanged.push({
                            change_type: ChangeType.UNCHANGED,
                            object_id: baseObj.object_id || 0,
                            level: levelNum,
                            base_data: baseObj,
                            save_data: saveObj,
                            base_index: id,
                            save_index: saveObj.id,
                            is_npc: isNpc,
                            changed_properties: []
                        });
                    }
                } else {
                    // Object truly removed (not found at same position either)
                    this.changes[levelNum].removed.push({
                        change_type: ChangeType.REMOVED,
                        object_id: baseObj.object_id || 0,
                        level: levelNum,
                        base_data: baseObj,
                        save_data: null,
                        base_index: id,
                        save_index: null,
                        is_npc: isNpc,
                        changed_properties: []
                    });
                }
            }
        }
        
        // Special handling: Match doors by position even if object_id changed
        // This handles cases where a door's object_id changes when locked/unlocked
        // and the door wasn't matched by index
        const matchedDoorSaveIds = new Set(); // Track which save door IDs were matched
        if (!isNpc) {
            const removedDoors = this.changes[levelNum].removed.filter(change => {
                const objId = change.base_data?.object_id || 0;
                return this._isDoor(objId);
            });
            const addedDoors = [];
            
            // Collect added doors (we'll process them after)
            for (const [id, saveObj] of saveById) {
                if (!baseById.has(id) && !matchedSaveIds.has(id)) {
                    const objId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
                    if (this._isDoor(objId)) {
                        addedDoors.push({ id, saveObj });
                    }
                }
            }
            
            // Match removed and added doors by position
            const matchedPairs = [];
            const matchedRemoved = new Set();
            const matchedAdded = new Set();
            
            for (const remChange of removedDoors) {
                if (matchedRemoved.has(remChange)) continue;
                
                const remObj = remChange.base_data;
                if (!remObj) continue;
                
                const remX = remObj.tile_x !== undefined ? remObj.tile_x : 0;
                const remY = remObj.tile_y !== undefined ? remObj.tile_y : 0;
                const remZ = remObj.z !== undefined ? remObj.z : (remObj.z_pos !== undefined ? remObj.z_pos : 0);
                
                for (const addEntry of addedDoors) {
                    if (matchedAdded.has(addEntry.id)) continue;
                    
                    const addObj = addEntry.saveObj;
                    const addX = addObj.tile_x !== undefined ? addObj.tile_x : 0;
                    const addY = addObj.tile_y !== undefined ? addObj.tile_y : 0;
                    const addZ = addObj.z !== undefined ? addObj.z : (addObj.z_pos !== undefined ? addObj.z_pos : 0);
                    
                    // Match if same position
                    if (remX === addX && remY === addY && remZ === addZ) {
                        matchedPairs.push({ remChange, addEntry });
                        matchedRemoved.add(remChange);
                        matchedAdded.add(addEntry.id);
                        matchedDoorSaveIds.add(addEntry.id);
                        break;
                    }
                }
            }
            
            // Convert matched door pairs from removed/added to modified
            for (const { remChange, addEntry } of matchedPairs) {
                // Remove from removed/added lists
                const remIndex = this.changes[levelNum].removed.indexOf(remChange);
                if (remIndex >= 0) {
                    this.changes[levelNum].removed.splice(remIndex, 1);
                }
                
                // Get property changes between the two doors
                const propertyChanges = this._getChangedProperties(remChange.base_data, addEntry.saveObj);
                
                // Add as modified
                this.changes[levelNum].modified.push({
                    change_type: ChangeType.MODIFIED,
                    object_id: addEntry.saveObj.object_id || 0,
                    level: levelNum,
                    base_data: remChange.base_data,
                    save_data: addEntry.saveObj,
                    base_index: remChange.base_index,
                    save_index: addEntry.id,
                    is_npc: isNpc,
                    changed_properties: propertyChanges
                });
            }
        }
        
        // Find added objects (in save but not in base, and not already matched by position)
        for (const [id, saveObj] of saveById) {
            if (!baseById.has(id) && !matchedSaveIds.has(id)) {
                // Skip if this door was already matched in the special door matching above
                if (matchedDoorSaveIds.has(id)) {
                    continue;
                }
                
                // Check if this is a secret door that matches a secret in base game
                // If so, don't show it as "added" since secrets are handled separately
                const objId = saveObj.object_id !== undefined ? saveObj.object_id : 0;
                if (this._isSecretDoor(objId)) {
                    const matchingSecret = baseSecrets ? this._findMatchingSecret(saveObj, baseSecrets) : null;
                    if (matchingSecret) {
                        // This secret door exists in base.secrets, so skip it
                        continue;
                    }
                }
                
                // Object truly added (not matched by id, position, or base secrets)
                this.changes[levelNum].added.push({
                    change_type: ChangeType.ADDED,
                    object_id: saveObj.object_id || 0,
                    level: levelNum,
                    base_data: null,
                    save_data: saveObj,
                    base_index: null,
                    save_index: id,
                    is_npc: isNpc,
                    changed_properties: []
                });
            }
        }
    }
    
    /**
     * Compare base and save game data to identify changes
     * @returns {Object} - Dictionary mapping level numbers to change lists
     */
    compare() {
        // Get levels from both datasets
        const baseLevels = this.baseData.levels || [];
        const saveLevels = this.saveData.levels || [];
        
        // Save levels by LEV.ARK slot
        const saveLevelMap = {};
        for (let i = 0; i < saveLevels.length; i++) {
            const level = saveLevels[i];
            saveLevelMap[level.level !== undefined ? level.level : i] = level;
        }
        
        // Compare each level (levelNum is the index in the base levels array)
        for (let levelNum = 0; levelNum < baseLevels.length; levelNum++) {
            const baseLevel = baseLevels[levelNum] || {};
            const slot = baseLevel.level !== undefined ? baseLevel.level : levelNum;
            const saveLevel = saveLevelMap[slot] || {};
            
            const baseObjects = baseLevel.objects || [];
            const baseNpcs = baseLevel.npcs || [];
            const baseSecrets = baseLevel.secrets || [];
            const saveObjects = saveLevel.objects || [];
            const saveNpcs = saveLevel.npcs || [];
            
            // Compare objects (pass base secrets to filter out secret doors that match base secrets)
            this._compareObjectLists(levelNum, baseObjects, saveObjects, false, baseSecrets);
            
            // Compare NPCs
            this._compareObjectLists(levelNum, baseNpcs, saveNpcs, true, null);
        }
        
        return this.changes;
    }
    
    /**
     * Get a summary of changes across all levels
     * @returns {Object} - Dictionary with counts of each change type
     */
    getChangesSummary() {
        const summary = {
            removed: 0,
            added: 0,
            moved: 0,
            modified: 0,
            unchanged: 0
        };
        
        for (const levelChanges of Object.values(this.changes)) {
            for (const [changeType, changes] of Object.entries(levelChanges)) {
                summary[changeType] += changes.length;
            }
        }
        
        return summary;
    }
    
    /**
     * Apply change metadata to save data objects
     * @returns {Object} - Save data with change metadata added
     */
    applyChangesToSaveData() {
        const result = { ...this.saveData };
        result.levels = [];
        
        const baseLevels = this.baseData.levels || [];
        for (let levelNum = 0; levelNum < baseLevels.length; levelNum++) {
            const levelChanges = this.changes[levelNum];
            const slot = baseLevels[levelNum]?.level ?? levelNum;
            const saveLevel = this.saveData.levels?.find(l => l.level === slot) || {
                level: slot,
                objects: [],
                npcs: []
            };
            
            // Create change lookup maps by save_index
            const addedMap = new Map();
            const movedMap = new Map();
            const modifiedMap = new Map();
            
            for (const change of levelChanges.added) {
                if (change.save_index !== null) {
                    addedMap.set(change.save_index, change);
                }
            }
            for (const change of levelChanges.moved) {
                if (change.save_index !== null) {
                    movedMap.set(change.save_index, change);
                }
            }
            for (const change of levelChanges.modified) {
                if (change.save_index !== null) {
                    modifiedMap.set(change.save_index, change);
                }
            }
            
            // Add change metadata to objects
            const objectsWithChanges = [];
            for (const obj of (saveLevel.objects || [])) {
                const objCopy = { ...obj };
                const objId = obj.id;
                
                if (addedMap.has(objId)) {
                    const change = addedMap.get(objId);
                    objCopy.change_type = ChangeType.ADDED;
                    objCopy.changed_properties = change.changed_properties || [];
                } else if (movedMap.has(objId)) {
                    const change = movedMap.get(objId);
                    objCopy.change_type = ChangeType.MOVED;
                    objCopy.position_change = change.position_change;
                    objCopy.changed_properties = change.changed_properties || [];
                    objCopy.base_data = change.base_data;
                } else if (modifiedMap.has(objId)) {
                    const change = modifiedMap.get(objId);
                    objCopy.change_type = ChangeType.MODIFIED;
                    objCopy.changed_properties = change.changed_properties || [];
                    objCopy.base_data = change.base_data;
                } else {
                    objCopy.change_type = ChangeType.UNCHANGED;
                    objCopy.changed_properties = [];
                }
                
                objectsWithChanges.push(objCopy);
            }
            
            // Add change metadata to NPCs
            const npcsWithChanges = [];
            for (const npc of (saveLevel.npcs || [])) {
                const npcCopy = { ...npc };
                const npcId = npc.id;
                
                if (addedMap.has(npcId)) {
                    const change = addedMap.get(npcId);
                    npcCopy.change_type = ChangeType.ADDED;
                    npcCopy.changed_properties = change.changed_properties || [];
                } else if (movedMap.has(npcId)) {
                    const change = movedMap.get(npcId);
                    npcCopy.change_type = ChangeType.MOVED;
                    npcCopy.position_change = change.position_change;
                    npcCopy.changed_properties = change.changed_properties || [];
                    npcCopy.base_data = change.base_data;
                } else if (modifiedMap.has(npcId)) {
                    const change = modifiedMap.get(npcId);
                    npcCopy.change_type = ChangeType.MODIFIED;
                    npcCopy.changed_properties = change.changed_properties || [];
                    npcCopy.base_data = change.base_data;
                } else {
                    npcCopy.change_type = ChangeType.UNCHANGED;
                    npcCopy.changed_properties = [];
                }
                
                npcsWithChanges.push(npcCopy);
            }
            
            // `level` is the LEV.ARK slot, as in the base data: mergeSaveLevels() and the
            // viewer find a level's map, world and base objects by it. Only the changes
            // are keyed by the levels-array index.
            result.levels.push({
                level: slot,
                name: saveLevel.name || baseLevels[levelNum]?.name || `Level slot ${slot}`,
                objects: objectsWithChanges,
                npcs: npcsWithChanges
            });
        }
        
        return result;
    }
}

/**
 * Compare save game data with base game data
 * @param {Object} baseData - Base game data (web_map_data.json format)
 * @param {Object} saveData - Save game data (from save-parser.js)
 * @returns {Object} - Result with save_data, changes, and summary
 */
function compareSaveGame(baseData, saveData) {
    const comparator = new SaveGameComparator(baseData, saveData);
    const changes = comparator.compare();
    const saveDataWithChanges = comparator.applyChangesToSaveData();
    const summary = comparator.getChangesSummary();
    
    // Format changes for compatibility with existing code
    const formattedChanges = {};
    for (const [level, levelChanges] of Object.entries(changes)) {
        formattedChanges[level] = {};
        for (const [changeType, changeList] of Object.entries(levelChanges)) {
            formattedChanges[level][changeType] = changeList.map(c => ({
                change_type: c.change_type,
                object_id: c.object_id,
                level: c.level,
                base_data: c.base_data,
                save_data: c.save_data,
                is_npc: c.is_npc,
                changed_properties: c.changed_properties || [],
                position_change: c.position_change || null
            }));
        }
    }
    
    return {
        success: true,
        save_data: saveDataWithChanges,
        changes: formattedChanges,
        summary: summary
    };
}

/**
 * Format a change description for display
 * @param {Object} item - Item with change_type and changed_properties
 * @returns {string} - Human-readable change description
 */
function formatChangeDescription(item) {
    if (!item || !item.change_type) {
        return '';
    }
    
    switch (item.change_type) {
        case ChangeType.ADDED:
            return 'New object (not in base game)';
        case ChangeType.REMOVED:
            return 'Removed (was in base game)';
        case ChangeType.MOVED:
            if (item.position_change) {
                const from = item.position_change.from;
                const to = item.position_change.to;
                let desc = `Moved from (${from.x}, ${from.y}) to (${to.x}, ${to.y})`;
                if (from.z !== to.z) {
                    desc += ` Z: ${from.z} → ${to.z}`;
                }
                return desc;
            }
            return 'Position changed';
        case ChangeType.MODIFIED:
            if (item.changed_properties && item.changed_properties.length > 0) {
                return item.changed_properties.map(p => {
                    const fromVal = p.from ?? 'none';
                    const toVal = p.to ?? 'none';
                    return `${p.displayName || p.property}: ${fromVal} → ${toVal}`;
                }).join(', ');
            }
            return 'Properties changed';
        case ChangeType.UNCHANGED:
            return 'Unchanged from base game';
        default:
            return '';
    }
}

/**
 * Get a short label for change type
 * @param {string} changeType - The change type
 * @returns {string} - Short label
 */
function getChangeTypeLabel(changeType) {
    switch (changeType) {
        case ChangeType.ADDED: return 'Added';
        case ChangeType.REMOVED: return 'Removed';
        case ChangeType.MOVED: return 'Moved';
        case ChangeType.MODIFIED: return 'Modified';
        case ChangeType.UNCHANGED: return 'Unchanged';
        default: return '';
    }
}

/**
 * Get icon for change type
 * @param {string} changeType - The change type
 * @returns {string} - Emoji icon
 */
function getChangeTypeIcon(changeType) {
    switch (changeType) {
        case ChangeType.ADDED: return '➕';
        case ChangeType.REMOVED: return '➖';
        case ChangeType.MOVED: return '↔️';
        case ChangeType.MODIFIED: return '✏️';
        case ChangeType.UNCHANGED: return '•';
        default: return '';
    }
}

/**
 * Get color for change type
 * @param {string} changeType - The change type
 * @returns {string} - CSS color
 */
function getChangeTypeColor(changeType) {
    switch (changeType) {
        case ChangeType.ADDED: return '#69db7c';     // Green
        case ChangeType.REMOVED: return '#ff4444';   // Red
        case ChangeType.MOVED: return '#ffa94d';     // Orange
        case ChangeType.MODIFIED: return '#748ffc';  // Blue
        case ChangeType.UNCHANGED: return '#868e96'; // Gray
        default: return '#868e96';
    }
}

// ============================================================================
// Save View
// ============================================================================

// Fields the save parser works out from the save itself. It sets them to null when the
// save has no value, so the base game's value for the same slot isn't kept.
const SAVE_DERIVED_FIELDS = ['effect', 'description', 'charges', 'contents', 'inventory', 'owner', 'owner_name'];

/**
 * Default extracted sprite path for an object id (the base game data's convention:
 * three-digit ids, e.g. images/extracted/objects/object_007.png)
 * @param {number} objectId - Object ID
 * @returns {string|null} - Image path, or null for an invalid id
 */
function defaultImagePathForObjectId(objectId) {
    const idNum = Number(objectId);
    if (!Number.isFinite(idNum) || idNum < 0) return null;
    return `images/extracted/objects/object_${String(idNum).padStart(3, '0')}.png`;
}

/**
 * Combine a save object or NPC with the base game entry in the same slot.
 *
 * The base entry only fills in what the save doesn't supply (images, stats, book
 * text) when the slot still holds the same kind of object; a slot the game reused
 * for a different object must not lend it the old object's enchantment or contents.
 * @param {Object|undefined} baseEntity - Base game object/NPC with the same index
 * @param {Object} saveEntity - Save game object/NPC
 * @returns {Object} - Merged object
 */
function mergeSaveEntity(baseEntity, saveEntity, npcImageByType = null) {
    const sameObject = Boolean(baseEntity) &&
        SaveGameComparator.prototype._areSameObjectType(baseEntity.object_id ?? 0, saveEntity.object_id ?? 0);
    const merged = sameObject ? { ...baseEntity, ...saveEntity } : { ...saveEntity };

    for (const field of SAVE_DERIVED_FIELDS) {
        if (merged[field] === null) delete merged[field];
    }

    // Ensure images always work:
    // - save parser does not include image_path for top-level objects
    // - if object_id changes (e.g., door open/close), refresh image_path to match new id
    const baseObjId = baseEntity?.object_id;
    const saveObjId = saveEntity?.object_id;
    const objIdChanged = (saveObjId !== undefined && baseObjId !== undefined && saveObjId !== baseObjId);
    if (!merged.image_path || objIdChanged) {
        // NPCs use their creature sprite (UW2's OBJECTS.GR creature icons are developer
        // placeholders); objects their OBJECTS.GR sprite
        const objectId = merged.object_id ?? saveObjId ?? baseObjId;
        const computed = (npcImageByType && npcImageByType.get(Number(objectId))) ||
            defaultImagePathForObjectId(objectId);
        if (computed) merged.image_path = computed;
    }

    return merged;
}

/**
 * Build the levels shown for a save game: each save level's objects and NPCs merged
 * with their base game entries, keeping base-only level data such as secrets
 * @param {Object} baseData - Base game data (web_map_data.json format)
 * @param {Object} saveData - Save game data (compareSaveGame's save_data)
 * @returns {Array} - Levels in web map format
 */
function mergeSaveLevels(baseData, saveData) {
    const baseLevels = baseData.levels || [];
    // Creature sprite for each creature type, from the base game's NPCs
    const npcImageByType = new Map();
    for (const level of baseLevels) {
        for (const npc of level.npcs || []) {
            if (npc.image_path && !npcImageByType.has(npc.object_id)) {
                npcImageByType.set(npc.object_id, npc.image_path);
            }
        }
    }
    // Match levels by LEV.ARK slot only: UW2's slots have gaps (5-7, 18-23, ...), so a
    // levels-array index names a different level (index 13 is Killorn Keep 1, slot 13
    // the Prison Tower's sixth floor)
    const baseLevelBySlot = new Map(baseLevels.map(level => [level.level, level]));

    return (saveData.levels || []).map(saveLevel => {
        const baseLevel = baseLevelBySlot.get(saveLevel.level) || {};

        const baseObjById = new Map((baseLevel.objects || []).map(o => [o.id, o]));
        const baseNpcById = new Map((baseLevel.npcs || []).map(n => [n.id, n]));

        return {
            ...baseLevel,
            ...saveLevel,
            objects: (saveLevel.objects || []).map(obj => mergeSaveEntity(baseObjById.get(obj.id), obj)),
            npcs: (saveLevel.npcs || []).map(npc => mergeSaveEntity(baseNpcById.get(npc.id), npc, npcImageByType)),
            // Preserve secrets from base game if they exist
            secrets: baseLevel.secrets || []
        };
    });
}

// Export for use in app.js
window.SaveComparator = {
    SaveGameComparator,
    compareSaveGame,
    mergeSaveLevels,
    formatChangeDescription,
    getChangeTypeLabel,
    getChangeTypeIcon,
    getChangeTypeColor,
    ChangeType,
    PropertyDisplayNames
};
