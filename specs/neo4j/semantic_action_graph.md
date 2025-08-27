# Semantic Action Graph

## Overview
Preload basic human common sense about actions and objects. Simple patterns that any human would reasonably know.

## Simple Action Pattern Schema

### Basic Action Knowledge
```cypher
CREATE (action:ActionPattern {
    action: $action,                    // "open", "get", "attack"
    target_state: $target_state,       // "closed", "available", "alive"
    result_state: $result_state,       // "open", "carried", "damaged"
    success_probability: $probability, // 0.0 to 1.0 - rough human expectation
    
    created_at: datetime()
});
```

## Preloaded Common Sense Patterns

### Universal Human Knowledge
```cypher
// Closed things can usually be opened
CREATE (open_closed:ActionPattern {
    action: "open",
    target_state: "closed", 
    result_state: "open",
    success_probability: 0.7,
    created_at: datetime()
});

// Available items can usually be picked up
CREATE (get_available:ActionPattern {
    action: "get",
    target_state: "available",
    result_state: "carried", 
    success_probability: 0.8,
    created_at: datetime()
});

// Living things can be attacked
CREATE (attack_alive:ActionPattern {
    action: "attack",
    target_state: "alive",
    result_state: "damaged",
    success_probability: 0.9,
    created_at: datetime()
});

// Carried weapons can be wielded
CREATE (wield_carried:ActionPattern {
    action: "wield", 
    target_state: "carried",
    result_state: "wielded",
    success_probability: 0.9,
    created_at: datetime()
});

// Carried armor can be worn
CREATE (wear_carried:ActionPattern {
    action: "wear",
    target_state: "carried", 
    result_state: "worn",
    success_probability: 0.8,
    created_at: datetime()
});

// Open exits can be entered
CREATE (enter_open:ActionPattern {
    action: "enter",
    target_state: "open",
    result_state: "traversed", 
    success_probability: 0.9,
    created_at: datetime()
});

// Most things can be examined
CREATE (look_anything:ActionPattern {
    action: "look",
    target_state: "visible",
    result_state: "examined",
    success_probability: 0.95,
    created_at: datetime()
});
```

## Simple Usage

### Query for Action Possibility
```cypher
// What's the chance this action will work?
MATCH (pattern:ActionPattern {action: $action, target_state: $current_state})
RETURN pattern.result_state, pattern.success_probability;
```

### Update Based on Experience
```cypher
// Adjust probability based on what actually happened
MATCH (pattern:ActionPattern {action: $action, target_state: $state})
SET pattern.success_probability = 
    (pattern.success_probability + $actual_result) / 2.0;
```

That's it. Simple human common sense, not complex MUD mechanics.
