// Object Discovery Schema
// Dynamic classification system - we learn object types as we discover them

// Base Object - Everything we can interact with or observe
CREATE (object:Object {
    name: $object_name,              // The MUD object name
    discovered_type: $discovered_type, // What we learned this object is
    
    // Universal properties (discovered through interaction)
    examinable: $examinable,         // Can we "look" at it?
    interactive: $interactive,       // Can we interact with it somehow?
    description: $description,       // Last description from examining it
    
    // Interaction capabilities (discovered dynamically)
    can_get: null,                   // Unknown until we try "get <object>"
    can_use: null,                   // Unknown until we try "use <object>"
    can_wear: null,                  // Unknown until we try "wear <object>"
    can_wield: null,                 // Unknown until we try "wield <object>"
    can_enter: null,                 // Unknown until we try "enter <object>"
    can_climb: null,                 // Unknown until we try "climb <object>"
    
    // Discovery metadata
    first_discovered: datetime(),
    last_observed: datetime(),
    times_interacted: 0,
    successful_interactions: [],     // List of successful interaction types
    failed_interactions: [],        // List of failed interaction types
    
    // Classification confidence
    type_confidence: 0.5,           // How sure we are about the type (0.0-1.0)
    needs_reclassification: false,  // Flag for objects that confuse us
    
    created_at: datetime()
});

// Example: Object discovered through gameplay
CREATE (mystery_object:Object {
    name: "glowing_orb",
    discovered_type: "unknown",      // We don't know what this is yet
    examinable: true,
    interactive: true,
    description: "A mysterious glowing orb sits on a pedestal",
    can_get: null,                   // Haven't tried yet
    can_use: null,                   // Haven't tried yet
    can_wear: null,                  // Haven't tried yet
    first_discovered: datetime(),
    last_observed: datetime(),
    times_interacted: 0,
    successful_interactions: [],
    failed_interactions: [],
    type_confidence: 0.0,            // No idea what this is
    needs_reclassification: false,
    created_at: datetime()
});

// After trying "get glowing_orb" and it works:
MATCH (obj:Object {name: "glowing_orb"})
SET obj.can_get = true,
    obj.discovered_type = "item",
    obj.successful_interactions = obj.successful_interactions + ["get"],
    obj.type_confidence = 0.8,
    obj.times_interacted = obj.times_interacted + 1;

// After trying "use glowing_orb" and it fails:
MATCH (obj:Object {name: "glowing_orb"})
SET obj.can_use = false,
    obj.failed_interactions = obj.failed_interactions + ["use"];

// Dynamic type classification based on discovered capabilities
// If can_get = true → likely "item"
// If can_get = false AND can_enter = true → likely "location_feature" 
// If can_get = false AND interactive = true → likely "fixture"
// If can_get = false AND interactive = false → likely "decoration"
    race: $race,
    class: $class,
    
    // Behavioral properties
    aggression_level: $aggression,    // 0.0 to 1.0
    intelligence: $intelligence,      // 0.0 to 1.0
    trustworthiness: $trust,         // 0.0 to 1.0
    
    // Combat properties
    estimated_level: $level,
    damage_potential: $damage,        // low/medium/high
    defensive_rating: $defense,       // weak/normal/strong
    
    // Interaction history
    times_encountered: 1,
    times_hostile: 0,
    times_helpful: 0,
    last_seen: datetime(),
    
    // Learning data
    weakness_elements: [],            // ["fire", "silver"]
    resistance_elements: [],          // ["cold", "poison"]
    preferred_tactics: [],            // ["ambush", "magic"]
    
    created_at: datetime()
});

// Item entities
CREATE (item:Entity:Item {
    name: $item_name,
    type: "item",
    
    // Item properties
    item_type: $item_type,           // weapon/armor/consumable/misc
    rarity: $rarity,                 // common/uncommon/rare/epic
    estimated_value: $value,
    
    // Functional properties
    usable: true,
    equipable: $equipable,
    consumable: $consumable,
    
    // Effects (learned from observation)
    healing_power: $healing,         // 0 if not healing item
    damage_bonus: $damage_bonus,     // 0 if not weapon
    armor_rating: $armor_rating,     // 0 if not armor
    
    // Discovery data
    times_seen: 1,
    locations_found: [$location],
    first_discovered: datetime(),
    last_seen: datetime(),
    
    created_at: datetime()
});

// Environmental entities (doors, chests, etc.)
CREATE (env:Entity:Environment {
    name: $env_name,
    type: "environment",
    
    // Environmental properties
    env_type: $env_type,             // door/chest/fountain/altar
    interactive: true,
    
    // State properties
    current_state: $state,           // open/closed/locked/broken
    accessibility: $access,          // public/restricted/secret
    
    // Interaction results
    requires_item: $required_item,   // key/tool needed
    provides_benefit: $benefit,      // healing/treasure/passage
    has_danger: $danger_level,       // 0.0 to 1.0
    
    // Location binding
    fixed_location: $location,       // Some entities don't move
    
    // Discovery data
    times_interacted: 0,
    successful_interactions: 0,
    failed_interactions: 0,
    last_interaction: null,
    
    created_at: datetime()
});

// Indexes for efficient entity queries
CREATE INDEX entity_name_index FOR (e:Entity) ON (e.name);
CREATE INDEX entity_type_index FOR (e:Entity) ON (e.type);
CREATE INDEX npc_aggression_index FOR (n:NPC) ON (n.aggression_level);
CREATE INDEX item_type_index FOR (i:Item) ON (i.item_type);
CREATE INDEX env_type_index FOR (env:Environment) ON (env.env_type);

// Example entity creation queries
CREATE (orc:Entity:NPC {
    name: "fierce_orc_warrior",
    type: "npc",
    description: "A large orc with battle scars",
    race: "orc",
    class: "warrior",
    aggression_level: 0.9,
    intelligence: 0.3,
    trustworthiness: 0.1,
    estimated_level: 5,
    damage_potential: "high",
    defensive_rating: "normal",
    times_encountered: 3,
    times_hostile: 3,
    times_helpful: 0,
    last_seen: datetime(),
    weakness_elements: ["silver"],
    resistance_elements: ["poison"],
    preferred_tactics: ["charge", "berserk"],
    created_at: datetime()
});

CREATE (sword:Entity:Item {
    name: "iron_sword",
    type: "item",
    item_type: "weapon",
    rarity: "common",
    estimated_value: 50,
    usable: false,
    equipable: true,
    consumable: false,
    healing_power: 0,
    damage_bonus: 15,
    armor_rating: 0,
    times_seen: 2,
    locations_found: ["armory", "shop"],
    first_discovered: datetime(),
    last_seen: datetime(),
    created_at: datetime()
});
