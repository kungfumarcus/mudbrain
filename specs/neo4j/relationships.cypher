// Relationship Schema
// Defines how nodes connect and interact in the agent's semantic memory

// Agent relationships to characters (including dead ones)
CREATE (agent)-[:CONTROLS]->(current_character);        // Current living character
CREATE (agent)-[:CREATED]->(dead_character);            // Previous characters (may be dead)
CREATE (agent)-[:REMEMBERS]->(dead_character);          // Persistent memory of dead characters

// Agent relationships to locations (persistent across character deaths)
CREATE (agent)-[:KNOWS_ABOUT]->(location);             // Agent learned about this location
CREATE (agent)-[:CONSIDERS_SAFE]->(location);          // Agent thinks location is safe
CREATE (agent)-[:CONSIDERS_DANGEROUS]->(location);     // Agent thinks location is dangerous

// Character relationships (temporary, reset on death)
CREATE (character)-[:CURRENT_LOCATION]->(location);
CREATE (character)-[:OWNS]->(item);
CREATE (character)-[:EQUIPPED]->(item);
CREATE (character)-[:DIED_AT]->(location);

// Agent relationships to events
CREATE (agent)-[:PERFORMED]->(action_event);
CREATE (agent)-[:EXPERIENCED]->(experience_event);
CREATE (agent)-[:LEARNED]->(pattern_event);
CREATE (agent)-[:RECALLS]->(event);

// Location relationships
CREATE (location)-[:CONNECTS_TO {direction: $direction, distance: $distance}]->(location);
CREATE (location)-[:PART_OF]->(area);
CREATE (location)-[:CONTAINS]->(entity);
CREATE (location)-[:SPAWNS]->(npc);
CREATE (location)-[:PROVIDES]->(item);

// Entity relationships
CREATE (entity)-[:LOCATED_AT]->(location);
CREATE (entity)-[:HOSTILE_TO]->(entity);
CREATE (entity)-[:ALLIED_WITH]->(entity);
CREATE (entity)-[:WEAK_AGAINST]->(item);
CREATE (entity)-[:RESISTANT_TO]->(element);
CREATE (entity)-[:DROPS]->(item);
CREATE (entity)-[:USES]->(item);

// Event relationships
CREATE (event)-[:OCCURRED_AT]->(location);
CREATE (event)-[:INVOLVED]->(entity);
CREATE (event)-[:RESULTED_IN]->(outcome);
CREATE (event)-[:PRECEDED]->(event);
CREATE (event)-[:TRIGGERED_BY]->(event);
CREATE (action_event)-[:CAUSED]->(experience_event);
CREATE (experience_event)-[:SUPPORTS]->(pattern_event);
CREATE (pattern_event)-[:PREDICTS]->(action_event);

// Temporal relationships
CREATE (event)-[:BEFORE]->(event);
CREATE (event)-[:DURING]->(event);
CREATE (event)-[:AFTER]->(event);

// Causal relationships
CREATE (action)-[:CAUSES]->(outcome);
CREATE (condition)-[:ENABLES]->(action);
CREATE (item)-[:REQUIRED_FOR]->(action);
CREATE (location)-[:ALLOWS]->(action);

// Learning relationships
CREATE (pattern)-[:GENERALIZES]->(experience);
CREATE (experience)-[:CONTRADICTS]->(pattern);
CREATE (experience)-[:REINFORCES]->(pattern);
CREATE (pattern)-[:SUGGESTS]->(action);

// Example relationship creation queries

// Agent visits a location
MATCH (agent:Agent {id: $agent_id}), (location:Location {name: $location_name})
CREATE (agent)-[:VISITED {timestamp: datetime(), visit_count: 1}]->(location);

// Agent encounters an entity
MATCH (agent:Agent {id: $agent_id}), (entity:Entity {name: $entity_name})
CREATE (agent)-[:ENCOUNTERED {
    timestamp: datetime(),
    encounter_count: 1,
    last_outcome: $outcome,
    location: $location
}]->(entity);

// Location connects to another location
MATCH (loc1:Location {name: $from_location}), (loc2:Location {name: $to_location})
CREATE (loc1)-[:CONNECTS_TO {
    direction: $direction,
    distance: 1,
    travel_time: $time,
    difficulty: $difficulty,
    discovered_at: datetime()
}]->(loc2);

// Entity is located at a location
MATCH (entity:Entity {name: $entity_name}), (location:Location {name: $location_name})
CREATE (entity)-[:LOCATED_AT {
    timestamp: datetime(),
    frequency: $frequency,
    last_seen: datetime()
}]->(location);

// Action event occurred at location with entities
MATCH (action:Event:Action {id: $action_id}), (location:Location {name: $location_name})
CREATE (action)-[:OCCURRED_AT]->(location);

MATCH (action:Event:Action {id: $action_id}), (entity:Entity {name: $entity_name})
CREATE (action)-[:INVOLVED {role: $role}]->(entity);

// Experience supports a pattern
MATCH (exp:Event:Experience {id: $exp_id}), (pattern:Event:Pattern {id: $pattern_id})
CREATE (exp)-[:SUPPORTS {strength: $strength, confidence: $confidence}]->(pattern);

// Pattern suggests an action
MATCH (pattern:Event:Pattern {id: $pattern_id}), (action:Event:Action {id: $action_id})
CREATE (pattern)-[:SUGGESTS {
    confidence: $confidence,
    success_rate: $success_rate,
    last_applied: datetime()
}]->(action);

// Complex query examples

// Find all dangerous entities at a location
MATCH (location:Location {name: $location_name})<-[:LOCATED_AT]-(entity:Entity)
WHERE entity.aggression_level > 0.7
RETURN entity.name, entity.aggression_level, entity.damage_potential;

// Find safe paths between locations
MATCH path = (from:Location {name: $from})-[:CONNECTS_TO*1..3]->(to:Location {name: $to})
WHERE ALL(rel IN relationships(path) WHERE rel.difficulty < 0.5)
RETURN path, length(path);

// Find patterns that suggest actions for current situation
MATCH (agent:Agent {id: $agent_id})-[:CURRENT_LOCATION]->(location:Location),
      (location)<-[:LOCATED_AT]-(entity:Entity),
      (pattern:Event:Pattern)-[:SUGGESTS]->(action:Event:Action)
WHERE pattern.condition CONTAINS entity.type
  AND pattern.confidence_level > 0.7
RETURN pattern, action, pattern.confidence_level
ORDER BY pattern.confidence_level DESC;

// Update relationship weights based on new experiences
MATCH (agent:Agent {id: $agent_id})-[rel:ENCOUNTERED]->(entity:Entity {name: $entity_name})
SET rel.encounter_count = rel.encounter_count + 1,
    rel.last_outcome = $new_outcome,
    rel.timestamp = datetime();
