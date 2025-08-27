# Object Discovery Process

## Philosophy
We don't pre-define object types. We discover and classify objects dynamically based on what interactions succeed or fail.

## Discovery Pipeline

### 1. Initial Object Detection
```
MUD Text: "You see a rusty sword here."
→ Create Object node with:
  - name: "rusty_sword"
  - discovered_type: "unknown"
  - all interaction capabilities: null
  - type_confidence: 0.0
```

### 2. Semantic Action-Guided Testing
```python
def get_possible_actions_for_object(object_type, object_state):
    """Query semantic action graph for possible actions"""
    query = """
    MATCH (action:SemanticAction)
    WHERE action.target_type = $type 
      AND action.target_state = $state
    RETURN action.action_name, action.confidence
    ORDER BY action.confidence DESC
    """
    return neo4j_session.run(query, type=object_type, state=object_state)

def prioritized_interaction_testing(discovered_object):
    """Test interactions based on semantic action graph + exploration"""
    
    # Get high-confidence actions from semantic graph
    semantic_actions = get_possible_actions_for_object(
        discovered_object.type, 
        discovered_object.state
    )
    
    # Always test basic interactions first
    basic_tests = ["look {object}"]  # Always safe
    
    # Add semantic action suggestions
    for action in semantic_actions:
        if action.confidence > 0.8:
            basic_tests.append(f"{action.action_name} {{object}}")
    
    # Add exploratory actions for unknown objects
    if discovered_object.type == "unknown":
        exploratory_tests = [
            "get {object}",      # Test portability
            "use {object}",      # Test functionality  
            "open {object}",     # Test container nature
            "enter {object}",    # Test traversability
        ]
        basic_tests.extend(exploratory_tests)
    
    return basic_tests
```

### 3. Dynamic Type Classification with Semantic Integration
```python
def classify_object_with_semantics(interaction_results, object_name):
    """Classify object using both interaction results and semantic action patterns"""
    
    # Basic classification from interaction results
    base_classification = classify_from_interactions(interaction_results)
    
    # Validate against semantic action graph
    query = """
    MATCH (action:SemanticAction)
    WHERE action.target_type = $suggested_type
    RETURN action.action_name, action.target_state
    """
    
    expected_actions = neo4j_session.run(query, suggested_type=base_classification[0])
    
    # Check if our interaction results match semantic expectations
    confidence_boost = 0.0
    for action in expected_actions:
        action_name = action["action_name"]
        if action_name in interaction_results:
            if interaction_results[action_name] == True:
                confidence_boost += 0.1  # Successful action matches semantics
            else:
                confidence_boost -= 0.05  # Failed action contradicts semantics
    
    final_confidence = min(1.0, base_classification[1] + confidence_boost)
    
    # Update the object and create relationships to semantic actions
    update_object_with_semantics(object_name, base_classification[0], final_confidence)
    
    return base_classification[0], final_confidence

def update_object_with_semantics(object_name, object_type, confidence):
    """Update object node and link to applicable semantic actions"""
    
    # Update object classification
    query = """
    MATCH (obj:Object {name: $name})
    SET obj.discovered_type = $type,
        obj.type_confidence = $confidence,
        obj.last_classified = datetime()
    """
    neo4j_session.run(query, name=object_name, type=object_type, confidence=confidence)
    
    # Link object to applicable semantic actions
    link_query = """
    MATCH (obj:Object {name: $name}),
          (action:SemanticAction {target_type: $type})
    CREATE (obj)-[:CAN_PERFORM]->(action)
    """
    neo4j_session.run(link_query, name=object_name, type=object_type)
```

### 4. Learning from Context
```cypher
// Objects found in specific locations give classification hints
MATCH (obj:Object)-[:FOUND_AT]->(loc:Location {area: "armory"})
WHERE obj.discovered_type = "unknown"
SET obj.type_confidence = obj.type_confidence + 0.2;  // Likely weapons/armor

MATCH (obj:Object)-[:FOUND_AT]->(loc:Location {area: "kitchen"})  
WHERE obj.discovered_type = "unknown"
SET obj.type_confidence = obj.type_confidence + 0.2;  // Likely consumables/tools
```

### 5. Behavioral Pattern Recognition
```cypher
// Objects that entities interact with reveal their nature
MATCH (entity:Entity)-[:USED]->(obj:Object)
WHERE obj.discovered_type = "unknown"
SET obj.discovered_type = "tool",
    obj.type_confidence = 0.7;

MATCH (entity:Entity)-[:WIELDED]->(obj:Object)
WHERE obj.discovered_type = "unknown"  
SET obj.discovered_type = "weapon",
    obj.type_confidence = 0.8;
```

## Object Categories (Discovered, Not Pre-defined)

### Based on Interaction Patterns:
- **item** - `get` succeeds, portable
- **weapon** - `get` + `wield` succeed  
- **armor** - `get` + `wear` succeed
- **consumable** - `get` + `use` succeed, often disappears after use
- **container** - `get` might fail, `open/close` succeed
- **furniture** - `get` fails, `sit/rest` succeed
- **fixture** - `get` fails, `use` might succeed
- **decoration** - `get` fails, minimal interactions
- **location_feature** - `get` fails, `enter` succeeds
- **entity** - Moves, acts independently

### Properties We Learn:
- **Mobility** - Does it move on its own?
- **Portability** - Can we carry it?
- **Functionality** - What can we do with it?
- **Value** - Is it worth keeping/using?
- **Danger** - Does interacting with it hurt us?

## Implementation Strategy

### Neo4j Object Evolution
```cypher
// Start with minimal object
CREATE (obj:Object {name: $name, discovered_type: "unknown"});

// Update as we learn
MATCH (obj:Object {name: $name})
SET obj.can_get = $can_get_result,
    obj.discovered_type = $new_type,
    obj.type_confidence = $confidence,
    obj.successful_interactions = obj.successful_interactions + [$interaction],
    obj.last_tested = datetime();
```

### Learning Queries with Semantic Actions
```cypher
// Find objects we haven't fully explored (considering semantic actions)
MATCH (obj:Object)
WHERE obj.type_confidence < 0.8
  AND size(obj.successful_interactions) < 3
OPTIONAL MATCH (obj)-[:CAN_PERFORM]->(action:SemanticAction)
RETURN obj.name, obj.discovered_type, obj.type_confidence,
       collect(action.action_name) as available_actions;

// Find objects that confuse our classification vs semantic expectations
MATCH (obj:Object)-[:CAN_PERFORM]->(action:SemanticAction)
WHERE obj.needs_reclassification = true
   OR (obj.type_confidence < 0.5 AND obj.times_interacted > 5)
RETURN obj.name, obj.failed_interactions, obj.successful_interactions,
       collect(action.action_name) as expected_actions;

// Find action patterns that consistently fail (need semantic graph updates)
MATCH (action:SemanticAction)
WHERE action.times_attempted > 10 
  AND action.success_rate < 0.3
RETURN action.action_name, action.target_type, action.success_rate,
       action.failure_reasons;

// Get next best action to try on an object
MATCH (obj:Object {name: $object_name})-[:CAN_PERFORM]->(action:SemanticAction)
WHERE NOT action.action_name IN obj.successful_interactions
  AND NOT action.action_name IN obj.failed_interactions
RETURN action.action_name, action.confidence, action.result_description
ORDER BY action.confidence DESC
LIMIT 1;
```

This approach lets the MUD world teach us what objects are, rather than us guessing beforehand!
