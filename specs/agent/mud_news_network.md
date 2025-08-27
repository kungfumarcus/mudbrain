# MUD News Network Specification

## Overview
LLM-powered analysis system that creates narratives about agent behaviors, both individual novel behaviors and population-wide trends.

## News Categories

### Individual Agent Stories
**Novel Behaviors**: Unusual or creative strategies discovered by individual agents
```
Examples:
- "Agent_047 discovered that dropping items creates distractions for enemies"
- "Agent_156 learned to use social commands to confuse other players"
- "Agent_203 developed a unique hit-and-run combat style using terrain"
```

**Character Development**: Interesting personality or strategy evolution
```
Examples:
- "Agent_089 transformed from aggressive fighter to diplomatic explorer"
- "Agent_134 shows increasing preference for group cooperation over solo play"
- "Agent_267 has become the first 'merchant' agent, focusing purely on trading"
```

### Population Trends
**Emergent Strategies**: Behaviors spreading across multiple agents
```
Examples:
- "15% of agents now use 'kiting' tactics against stronger enemies"
- "Cooperative hunting parties are forming in the northern territories"
- "Resource hoarding behavior has increased 40% this week"
```

**Meta-Learning Patterns**: How agents are learning to learn
```
Examples:
- "Agents are training more frequently before entering dangerous areas"
- "Learning sessions are becoming shorter but more targeted"
- "Agents show improved risk assessment before engaging unknown entities"
```

### Interesting Interactions
**Agent-to-Agent**: Social dynamics and conflicts
```
Examples:
- "Agent_045 and Agent_091 formed the first documented alliance"
- "The Great Sword War: 12 agents compete for a legendary weapon"
- "Agent_178 has become a 'teacher' helping new agents survive"
```

**Agent-Environment**: Novel environmental discoveries
```
Examples:
- "Agents discovered that certain rooms provide hidden healing benefits"
- "A new trade route emerged through collaborative exploration"
- "Weather patterns are being exploited for tactical advantages"
```

## Data Sources

### Agent Behavior Logs
```python
behavior_data = {
    "agent_id": "agent_123",
    "timestamp": "2025-08-26T14:30:00Z",
    "action_sequence": ["move(north)", "attack(orc)", "flee(south)"],
    "context": "low health, discovered stronger enemy",
    "outcome": "survived, learned enemy strength",
    "novelty_score": 0.8  # High novelty
}
```

### Population Statistics
```python
population_stats = {
    "total_agents": 45,
    "survival_rates": {"1hr": 0.7, "6hr": 0.4, "24hr": 0.1},
    "strategy_distribution": {
        "aggressive": 0.3,
        "defensive": 0.4, 
        "exploratory": 0.2,
        "social": 0.1
    },
    "learning_frequency": 2.3  # Average training sessions per hour
}
```

### Neo4j Graph Queries
```python
# Find novel relationship patterns
novel_patterns = session.run("""
    MATCH (a:Agent)-[r1:DISCOVERED]->(e1:Entity)-[r2:AFFECTS]->(e2:Entity)
    WHERE r1.timestamp > $recent_time
    AND NOT EXISTS {
        MATCH (other:Agent)-[:DISCOVERED]->(e1)-[:AFFECTS]->(e2)
        WHERE other <> a AND other.created < a.created
    }
    RETURN a.id, e1.name, e2.name, r1.context
""")
```

## LLM Integration

### Claude API Configuration
```python
# MUD News Network with Claude
import anthropic

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def generate_mud_news(behavior_data, population_stats, timeframe="5min"):
    # 1. Analyze behavior patterns  
    novel_behaviors = detect_novel_behaviors(behavior_data)
    trending_strategies = analyze_strategy_trends(population_stats)
    
    # 2. Create context for Claude
    context = {
        "timeframe": timeframe,
        "novel_behaviors": novel_behaviors,
        "trends": trending_strategies,
        "agent_count": population_stats["total_agents"]
    }
    
    # 3. Generate narrative with Claude
    prompt = f"""
    Create an engaging news report about AI agents in a fantasy MUD world.
    
    Context: {context}
    
    Focus on:
    - Novel strategies or discoveries
    - Interesting social dynamics  
    - Population-wide trends
    - Unexpected emergent behaviors
    
    Write as if reporting on a living digital ecosystem.
    Keep it under 200 words per story.
    """
    
    response = client.messages.create(
        model="claude-3-haiku-20240307",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return response.content[0].text
```

### Analysis Frequency
```yaml
# Configurable analysis schedule
mud_news_network:
  analysis_interval: "5m"     # Every 5 minutes
  min_events_threshold: 10    # Minimum events to trigger analysis
  story_retention_days: 30    # How long to keep stories
  max_stories_per_analysis: 3 # Limit stories per run
```

### Story Storage
```sql
-- Stories stored in PostgreSQL
CREATE TABLE mud_news_stories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    story_type VARCHAR(50) NOT NULL,  -- 'individual', 'trend', 'interaction'
    agent_ids UUID[],                 -- Related agents (if any)
    analysis_window_start TIMESTAMP NOT NULL,
    analysis_window_end TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    
    -- Metadata
    word_count INTEGER,
    sentiment VARCHAR(20),            -- 'positive', 'negative', 'neutral'
    tags TEXT[]                       -- Keywords for categorization
);

CREATE INDEX idx_stories_type ON mud_news_stories(story_type);
CREATE INDEX idx_stories_time ON mud_news_stories(created_at);
```

## Questions for Clarification:

1. **Frequency**: Every 5 minutes configurable, triggered by minimum event threshold

2. **Storage**: Stories stored in PostgreSQL with metadata for analysis

3. **Distribution**: Stories accessible via API endpoint, can be displayed in web interface or logged
