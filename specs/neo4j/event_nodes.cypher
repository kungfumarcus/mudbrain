// Event Node Schema
// Represents experiences, actions, and outcomes in agent memory

// Action events (what the agent did)
CREATE (action:Event:Action {
    id: $event_id,
    type: "action",
    
    // Action details
    action_type: $action_type,       // move/attack/use_item/communicate
    action_params: $params,          // JSON: {"direction": "north", "target": "orc"}
    
    // Context
    timestamp: datetime(),
    location: $location_name,
    agent_state: $agent_state,       // JSON: {"health": 85, "level": 3}
    
    // Outcome
    success: $success,               // true/false
    reward_received: $reward,        // numeric reward value
    outcome_description: $outcome,   // "moved north successfully"
    
    // Learning data
    confidence: $confidence,         // 0.0 to 1.0 - how certain about this pattern
    pattern_strength: $strength,     // 0.0 to 1.0 - how well this generalizes
    
    created_at: datetime()
});

// Experience events (what happened to the agent)
CREATE (experience:Event:Experience {
    id: $event_id,
    type: "experience",
    
    // Experience details
    experience_type: $exp_type,      // combat/discovery/social/environmental
    
    // Context
    timestamp: datetime(),
    location: $location_name,
    
    // Participants/entities involved
    entities_involved: $entities,    // ["fierce_orc", "healing_potion"]
    
    // Outcome
    positive_outcome: $positive,     // true/false
    impact_level: $impact,           // low/medium/high
    
    // Specific data based on experience type
    damage_taken: $damage_taken,     // if combat
    damage_dealt: $damage_dealt,     // if combat
    items_gained: $items_gained,     // if discovery
    items_lost: $items_lost,         // if negative outcome
    knowledge_gained: $knowledge,    // new information learned
    
    // Learning metadata
    importance: $importance,         // 0.0 to 1.0
    recall_frequency: 0,             // how often this memory is accessed
    last_recalled: null,
    
    created_at: datetime()
});

// Pattern events (learned generalizations)
CREATE (pattern:Event:Pattern {
    id: $pattern_id,
    type: "pattern",
    
    // Pattern identification
    pattern_name: $pattern_name,     // "orcs_weak_to_fire"
    pattern_type: $pattern_type,     // combat/movement/social/environmental
    
    // Pattern definition
    condition: $condition,           // JSON: {"entity_type": "orc", "weapon_type": "fire"}
    prediction: $prediction,         // JSON: {"expected_outcome": "high_damage"}
    confidence_level: $confidence,   // 0.0 to 1.0
    
    // Supporting evidence
    supporting_events: $events,      // List of event IDs that support this pattern
    contradicting_events: $contra,   // List of event IDs that contradict
    
    // Usage tracking
    times_applied: 0,
    successful_applications: 0,
    failed_applications: 0,
    
    // Pattern evolution
    first_discovered: datetime(),
    last_updated: datetime(),
    stability: $stability,           // 0.0 to 1.0 - how stable this pattern is
    
    created_at: datetime()
});

// Indexes for event queries
CREATE INDEX event_type_index FOR (e:Event) ON (e.type);
CREATE INDEX event_timestamp_index FOR (e:Event) ON (e.timestamp);
CREATE INDEX action_type_index FOR (a:Action) ON (a.action_type);
CREATE INDEX experience_type_index FOR (exp:Experience) ON (exp.experience_type);
CREATE INDEX pattern_name_index FOR (p:Pattern) ON (p.pattern_name);
CREATE INDEX pattern_confidence_index FOR (p:Pattern) ON (p.confidence_level);

// Example event creation
CREATE (attack_action:Event:Action {
    id: "action_789",
    type: "action",
    action_type: "attack",
    action_params: '{"target": "fierce_orc", "weapon": "iron_sword"}',
    timestamp: datetime(),
    location: "dark_forest_clearing",
    agent_state: '{"health": 85, "level": 3, "weapon": "iron_sword"}',
    success: true,
    reward_received: 1.0,
    outcome_description: "Successfully attacked orc for 25 damage",
    confidence: 0.8,
    pattern_strength: 0.7,
    created_at: datetime()
});

CREATE (combat_exp:Event:Experience {
    id: "exp_456",
    type: "experience",
    experience_type: "combat",
    timestamp: datetime(),
    location: "dark_forest_clearing",
    entities_involved: ["fierce_orc", "iron_sword"],
    positive_outcome: true,
    impact_level: "medium",
    damage_taken: 15,
    damage_dealt: 25,
    items_gained: [],
    items_lost: [],
    knowledge_gained: "orc vulnerable when isolated",
    importance: 0.7,
    recall_frequency: 0,
    last_recalled: null,
    created_at: datetime()
});

CREATE (orc_pattern:Event:Pattern {
    id: "pattern_123",
    type: "pattern",
    pattern_name: "isolated_orc_vulnerability",
    pattern_type: "combat",
    condition: '{"entity_type": "orc", "context": "isolated", "weapon_type": "melee"}',
    prediction: '{"expected_outcome": "high_success_rate", "damage_multiplier": 1.5}',
    confidence_level: 0.8,
    supporting_events: ["exp_456", "exp_789", "exp_234"],
    contradicting_events: [],
    times_applied: 3,
    successful_applications: 3,
    failed_applications: 0,
    first_discovered: datetime(),
    last_updated: datetime(),
    stability: 0.9,
    created_at: datetime()
});
