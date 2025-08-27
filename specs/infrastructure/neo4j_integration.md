# Neo4j Graph Memory Specification

## Overview
Each agent maintains its own persistent graph database for long-term semantic memory and relationship storage.

## Database Architecture

### Agent Isolation
```python
# Each agent has separate graph database
agent_id = "agent_123"
database_name = f"agent_{agent_id}"

# Connection per agent
session = driver.session(database=database_name)
```

### Core Node Types
```cypher
// Agent node - represents the agent itself
CREATE (a:Agent {
    id: "agent_123",
    created: datetime(),
    strategy: "exploration"
})

// Entity nodes - game world objects
CREATE (e:Entity {
    name: "fierce_orc",
    type: "enemy",
    attributes: ["hostile", "strong"],
    last_seen: datetime(),
    encounter_count: 5
})

// Location nodes - spatial memory
CREATE (l:Location {
    name: "dark_forest",
    type: "outdoor",
    safety_level: 0.3,
    visit_count: 12
})

// Event nodes - significant experiences
CREATE (ev:Event {
    id: "event_456",
    type: "combat",
    timestamp: datetime(),
    outcome: "victory",
    reward: 1.5
})
```

### Relationship Types
```cypher
// Spatial relationships
(entity)-[:LOCATED_IN]->(location)
(location)-[:CONNECTS_TO]->(location)

// Possession relationships  
(entity)-[:HAS]->(item)
(agent)-[:EQUIPPED]->(weapon)

// Experience relationships
(agent)-[:EXPERIENCED]->(event)
(event)-[:INVOLVED]->(entity)
(event)-[:OCCURRED_IN]->(location)

// Semantic relationships
(entity)-[:SIMILAR_TO]->(entity)
(action)-[:EFFECTIVE_AGAINST]->(entity_type)
```

## Memory Operations

### Storing Experiences
```python
def store_experience(session, agent_id, semantic_events, action, reward):
    # Create event node
    event_id = f"event_{datetime.now().isoformat()}"
    session.run("""
        CREATE (ev:Event {
            id: $event_id,
            timestamp: datetime(),
            action: $action,
            reward: $reward
        })
    """, event_id=event_id, action=action, reward=reward)
    
    # Store entities involved
    for event in semantic_events:
        if event["type"] == "entity":
            session.run("""
                MERGE (e:Entity {name: $name, type: $entity_type})
                ON CREATE SET e.first_seen = datetime(), e.encounter_count = 1
                ON MATCH SET e.last_seen = datetime(), e.encounter_count = e.encounter_count + 1
                SET e.attributes = $attributes
                
                MATCH (ev:Event {id: $event_id})
                MERGE (ev)-[:INVOLVED]->(e)
            """, name=event["name"], entity_type=event["properties"].get("type", "unknown"),
                 attributes=list(event["properties"].values()), event_id=event_id)
    
    # Store relationships
    for event in semantic_events:
        if event["type"] == "relationship":
            session.run("""
                MATCH (e1:Entity {name: $source}), (e2:Entity {name: $target})
                MERGE (e1)-[r:RELATIONSHIP]->(e2)
                SET r.type = $relation, r.last_observed = datetime()
            """, source=event["source"], target=event["target"], relation=event["relation"])
```

### Retrieving Relevant Memory
```python
def get_relevant_context(session, agent_id, current_entities):
    # Find similar past situations
    similar_contexts = session.run("""
        MATCH (e:Entity)
        WHERE e.name IN $current_entities
        
        MATCH (e)<-[:INVOLVED]-(ev:Event)
        MATCH (agent:Agent {id: $agent_id})-[:EXPERIENCED]->(ev)
        
        RETURN e.name, e.type, e.attributes, 
               ev.action, ev.reward, ev.timestamp
        ORDER BY ev.timestamp DESC
        LIMIT 10
    """, current_entities=current_entities, agent_id=agent_id)
    
    return [record for record in similar_contexts]

def get_entity_relationships(session, entity_name):
    # Get known relationships for an entity
    relationships = session.run("""
        MATCH (e:Entity {name: $entity_name})-[r]-(other:Entity)
        RETURN other.name, other.type, type(r), r.type
    """, entity_name=entity_name)
    
    return [record for record in relationships]
```

### Learning Patterns
```python
def update_strategy_effectiveness(session, agent_id, strategy, outcome):
    # Track which strategies work
    session.run("""
        MERGE (s:Strategy {name: $strategy})
        ON CREATE SET s.success_count = 0, s.failure_count = 0, s.total_reward = 0
        
        SET s.total_reward = s.total_reward + $reward
        SET s.success_count = CASE WHEN $outcome = 'success' 
                                 THEN s.success_count + 1 
                                 ELSE s.success_count END
        SET s.failure_count = CASE WHEN $outcome = 'failure' 
                                THEN s.failure_count + 1 
                                ELSE s.failure_count END
                                
        MATCH (a:Agent {id: $agent_id})
        MERGE (a)-[:USES]->(s)
    """, strategy=strategy, reward=outcome.get("reward", 0), 
         outcome=outcome["type"], agent_id=agent_id)

def get_best_strategies(session, agent_id, situation_type):
    # Find most effective strategies for situation
    strategies = session.run("""
        MATCH (a:Agent {id: $agent_id})-[:USES]->(s:Strategy)
        WHERE s.success_count > 0
        RETURN s.name, 
               s.success_count, 
               s.failure_count,
               s.total_reward,
               (s.success_count * 1.0) / (s.success_count + s.failure_count) as success_rate
        ORDER BY success_rate DESC, s.total_reward DESC
        LIMIT 5
    """, agent_id=agent_id)
    
    return [record for record in strategies]
```

## Integration with Graph-PPO

### Augmenting Graph Construction
```python
def build_enhanced_graph(semantic_events, neo4j_session, agent_id):
    # Build immediate graph from current events
    current_graph, entities = build_graph_from_events(semantic_events)
    
    # Augment with memory context
    entity_names = [e["name"] for e in entities]
    memory_context = get_relevant_context(neo4j_session, agent_id, entity_names)
    
    # Add memory nodes to graph
    memory_nodes = []
    for context in memory_context:
        memory_nodes.append({
            "name": f"memory_{context['ev.timestamp']}",
            "properties": {
                "type": "memory",
                "action": context["ev.action"],
                "reward": context["ev.reward"]
            }
        })
    
    # Combine current + memory graphs
    enhanced_graph = combine_graphs(current_graph, memory_nodes)
    return enhanced_graph, entities + memory_nodes

def update_memory_post_action(neo4j_session, agent_id, graph_data, action, reward):
    # Store the experience in Neo4j
    semantic_events = extract_events_from_graph(graph_data)
    store_experience(neo4j_session, agent_id, semantic_events, action, reward)
    
    # Update strategy effectiveness
    strategy = infer_strategy_from_action(action, graph_data)
    outcome = {"type": "success" if reward > 0 else "failure", "reward": reward}
    update_strategy_effectiveness(neo4j_session, agent_id, strategy, outcome)
```

This specification enables each agent to build and maintain its own persistent semantic memory, enhancing Graph-PPO decision-making with long-term relationship understanding.
