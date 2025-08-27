// Agent Node Schema
// Represents the persistent AI entity (the PPO brain)

// Create agent node with core identity
CREATE (agent:Agent {
    id: $agent_id,
    created_at: datetime(),
    
    // Agent identity (emerges from behavior, not predefined)
    generated_name: $agent_name,     // "Thorin the Bold" (from Claude API when needed)
    
    // Experience tracking (persists across character deaths)
    total_deaths: 0,
    total_characters_created: 0,
    world_knowledge_score: 0.0,     // How much the agent has learned about the world
    
    // Memory management (agent-controlled)
    memory_pruning_threshold: 1000,
    last_pruned: datetime()
});

// Character Node Schema  
// Represents the current MUD avatar (dies and gets recreated)

CREATE (character:Character {
    id: $character_id,
    created_at: datetime(),
    
    // MUD character state (changes/resets on death)
    mud_username: $mud_username,     // Generated name from Claude API
    race: $race,                     // Agent chooses: human/elf/dwarf/etc
    class: $class,                   // Agent chooses: warrior/mage/thief/etc
    level: 1,
    health: 100,
    max_health: 100,
    gold: 0,
    experience_points: 0,
    
    // Character status
    is_alive: true,
    death_count: 0,                  // For this specific character incarnation
    
    // Character creation metadata
    creation_method: "ppo_generated", // How this character was created
    birth_location: $start_location,  // Where character appeared (usually fixed)
    
    // Symbol references for action DSL
    me_symbol: "me",                 // Current character symbol
    agent_symbol: "agent_me"         // Persistent agent symbol
});

// Example agent and character creation
CREATE (agent:Agent {
    id: "agent_123abc",
    created_at: datetime(),
    name: "Thorin the Bold",
    personality: "cautious but curious explorer",
    total_deaths: 2,
    total_characters_created: 3,
    world_knowledge_score: 0.7,
    memory_pruning_threshold: 1000,
    last_pruned: datetime()
});

CREATE (character:Character {
    id: "char_456def", 
    created_at: datetime(),
    mud_username: "thorin_789",
    level: 3,
    health: 85,
    max_health: 100,
    gold: 150,
    experience_points: 2450,
    is_alive: true,
    death_count: 0,
    creation_method: "ppo_generated",
    birth_location: "temple_entrance"
});

// Agent controls character relationship
MATCH (agent:Agent {id: "agent_123abc"}), (character:Character {id: "char_456def"})
CREATE (agent)-[:CONTROLS]->(character);

// Character is located at a location
MATCH (character:Character {id: "char_456def"}), (location:Location {name: "temple_entrance"})
CREATE (character)-[:CURRENT_LOCATION]->(location);

// Indexes for agent and character queries
CREATE INDEX agent_id_index FOR (a:Agent) ON (a.id);
CREATE INDEX agent_name_index FOR (a:Agent) ON (a.name);
CREATE INDEX character_id_index FOR (c:Character) ON (c.id);
CREATE INDEX character_username_index FOR (c:Character) ON (c.mud_username);
CREATE INDEX character_alive_index FOR (c:Character) ON (c.is_alive);

// Character state update queries (game state changes)
MATCH (character:Character {id: $character_id})
SET character.level = $new_level,
    character.health = $new_health,
    character.max_health = $new_max_health,
    character.gold = $new_gold,
    character.experience_points = $new_exp;

// Character location update (character moves)
MATCH (character:Character {id: $character_id})-[old:CURRENT_LOCATION]->()
DELETE old;

MATCH (character:Character {id: $character_id}), (new_location:Location {name: $new_location})
CREATE (character)-[:CURRENT_LOCATION]->(new_location);

// Character death (create new character for same agent)
MATCH (character:Character {id: $character_id})
SET character.is_alive = false,
    character.death_count = character.death_count + 1;

MATCH (agent:Agent)-[:CONTROLS]->(dead_character:Character {id: $character_id})
SET agent.total_deaths = agent.total_deaths + 1;

// Agent creates new character (PPO's first challenge!)
CREATE (new_character:Character {
    id: $new_character_id,
    created_at: datetime(),
    mud_username: $new_username,     // Agent must choose this!
    level: 1,
    health: 100,
    max_health: 100,
    gold: 0,
    experience_points: 0,
    is_alive: true,
    death_count: 0,
    creation_method: "ppo_generated",
    birth_location: $chosen_start_location  // Agent must choose!
});

MATCH (agent:Agent {id: $agent_id}), (new_character:Character {id: $new_character_id})
CREATE (agent)-[:CONTROLS]->(new_character);

MATCH (agent:Agent {id: $agent_id})
SET agent.total_characters_created = agent.total_characters_created + 1;
