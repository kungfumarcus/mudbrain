// Location Node Schema
// Represents rooms, areas, and spatial relationships in the MUD world

// Room/Location nodes
CREATE (location:Location {
    name: $location_name,
    
    // Spatial properties
    room_id: $room_id,               // MUD's internal room ID if available
    area: $area_name,                // "Temple of Doom", "Dark Forest"
    zone: $zone_name,                // Broader geographic region
    
    // Environmental characteristics
    terrain_type: $terrain,          // indoor/outdoor/underground/water
    lighting: $lighting,             // bright/dim/dark/magical
    climate: $climate,               // temperate/cold/hot/magical
    
    // Safety assessment (learned from experience)
    danger_level: $danger,           // 0.0 (safe) to 1.0 (deadly)
    enemy_frequency: $enemy_freq,    // 0.0 to 1.0
    ambush_potential: $ambush,       // 0.0 to 1.0
    escape_difficulty: $escape,      // 0.0 (easy) to 1.0 (trapped)
    
    // Resource availability
    healing_available: $healing,     // fountain/shrine/etc
    items_available: $items,         // shops/treasure/loot
    services_available: $services,   // training/banking/repair
    
    // Discovery and visitation
    times_visited: 1,
    first_visited: datetime(),
    last_visited: datetime(),
    deaths_here: 0,
    successful_escapes: 0,
    
    // Description memory
    description: $description,       // Last seen room description
    
    created_at: datetime()
});

// Area nodes (higher level groupings)
CREATE (area:Area {
    name: $area_name,
    
    // Area properties
    area_type: $area_type,           // dungeon/city/wilderness/temple
    size_estimate: $size,            // small/medium/large/vast
    
    // Overall assessment
    overall_danger: $danger,         // 0.0 to 1.0
    exploration_completeness: $complete, // 0.0 to 1.0
    
    // Resource summary
    has_shops: $shops,
    has_training: $training,
    has_healing: $healing,
    has_banking: $banking,
    
    // Access information
    entry_requirements: $entry_req,  // level/key/quest
    exit_accessibility: $exit_acc,   // easy/moderate/difficult
    
    // Discovery data
    rooms_discovered: 1,
    total_visits: 1,
    first_discovered: datetime(),
    last_visited: datetime(),
    
    created_at: datetime()
});

// Indexes for location queries
CREATE INDEX location_name_index FOR (l:Location) ON (l.name);
CREATE INDEX location_area_index FOR (l:Location) ON (l.area);
CREATE INDEX location_danger_index FOR (l:Location) ON (l.danger_level);
CREATE INDEX area_name_index FOR (a:Area) ON (a.name);
CREATE INDEX area_type_index FOR (a:Area) ON (a.area_type);

// Example location creation
CREATE (temple_entrance:Location {
    name: "temple_entrance",
    room_id: "temple_01",
    area: "Temple of Doom",
    zone: "Northern Wastes",
    terrain_type: "indoor",
    lighting: "dim",
    climate: "cold",
    danger_level: 0.3,
    enemy_frequency: 0.2,
    ambush_potential: 0.1,
    escape_difficulty: 0.2,
    healing_available: false,
    items_available: false,
    services_available: false,
    times_visited: 5,
    first_visited: datetime(),
    last_visited: datetime(),
    deaths_here: 0,
    successful_escapes: 2,
    description: "A stone archway leads into darkness",
    created_at: datetime()
});

CREATE (temple_area:Area {
    name: "Temple of Doom",
    area_type: "dungeon",
    size_estimate: "large",
    overall_danger: 0.7,
    exploration_completeness: 0.3,
    has_shops: false,
    has_training: false,
    has_healing: true,
    has_banking: false,
    entry_requirements: "level_5",
    exit_accessibility: "moderate",
    rooms_discovered: 8,
    total_visits: 12,
    first_discovered: datetime(),
    last_visited: datetime(),
    created_at: datetime()
});
