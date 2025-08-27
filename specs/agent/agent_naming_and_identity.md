# Agent Naming and Identity Generation

## Overview
AI-generated names for both agents (system identity) and MUD characters (in-game identity) using Claude API.

## Agent Identity Structure

### Agent System Name
- **Purpose**: Internal system identification
- **Format**: Descriptive, memorable names
- **Examples**: "ShadowSeeker", "IronWill", "QuickLearner", "BoldExplorer"

### MUD Character Name  
- **Purpose**: In-game character identity
- **Format**: Fantasy-appropriate names based on character class
- **Examples**: "Thorgan" (warrior), "Mystralynn" (mage), "Pip" (thief), "Serenitas" (cleric)

## Claude Integration for Name Generation

### Agent System Names
```python
import anthropic

def generate_agent_name():
    """Generate unique agent system name"""
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    prompt = """
    Generate a unique, memorable name for an AI agent learning to survive in a fantasy MUD world.
    
    Requirements:
    - 8-15 characters
    - No numbers or special characters
    - Suggests personality or behavior traits
    - Suitable for system logs and identification
    
    Examples: ShadowSeeker, IronWill, QuickLearner, BoldExplorer
    
    Return only the name, no explanation.
    """
    
    response = client.messages.create(
        model="claude-3-haiku-20240307",
        max_tokens=50,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return response.content[0].text.strip()

def generate_character_name(character_class):
    """Generate MUD character name based on class"""
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    class_descriptions = {
        "warrior": "strong, brave fighter focused on combat and physical prowess",
        "mage": "intelligent spellcaster who studies magic and arcane arts", 
        "cleric": "holy priest/priestess who serves deities and heals others",
        "thief": "nimble, clever rogue skilled in stealth and cunning"
    }
    
    prompt = f"""
    Generate a fantasy character name for a {character_class}.
    
    Character type: {class_descriptions.get(character_class, "adventurer")}
    
    Requirements:
    - 3-12 characters
    - Fantasy/medieval appropriate
    - Fits the {character_class} archetype
    - Pronounceable and memorable
    - No numbers or modern references
    
    Examples for {character_class}:
    {get_class_examples(character_class)}
    
    Return only the name, no explanation.
    """
    
    response = client.messages.create(
        model="claude-3-haiku-20240307", 
        max_tokens=50,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return response.content[0].text.strip()

def get_class_examples(character_class):
    """Provide examples for each class"""
    examples = {
        "warrior": "Thorgan, Brenna, Gareth, Valdris",
        "mage": "Mystralynn, Zephyr, Aethon, Celestria", 
        "cleric": "Serenitas, Pious, Lightbringer, Benedic",
        "thief": "Pip, Shadowfoot, Slyph, Whisper"
    }
    return examples.get(character_class, "Adventurer, Seeker, Wanderer")
```

## Name Uniqueness and Validation

### Database Constraints
```sql
-- Ensure unique names across the system
ALTER TABLE agents ADD CONSTRAINT unique_agent_name UNIQUE (name);
ALTER TABLE agents ADD CONSTRAINT unique_character_name UNIQUE (character_name);

-- Name validation function
CREATE OR REPLACE FUNCTION validate_agent_name(name_input VARCHAR(50))
RETURNS BOOLEAN AS $$
BEGIN
    -- Check length
    IF LENGTH(name_input) < 3 OR LENGTH(name_input) > 15 THEN
        RETURN FALSE;
    END IF;
    
    -- Check format (alphanumeric only)
    IF name_input !~ '^[A-Za-z]+$' THEN
        RETURN FALSE;
    END IF;
    
    -- Check uniqueness
    IF EXISTS (SELECT 1 FROM agents WHERE name = name_input) THEN
        RETURN FALSE;
    END IF;
    
    RETURN TRUE;
END;
$$ LANGUAGE plpgsql;
```

### Name Generation with Retry Logic
```python
def create_agent_with_names(character_class):
    """Create agent with unique generated names"""
    max_retries = 5
    
    # Generate agent system name
    for attempt in range(max_retries):
        agent_name = generate_agent_name()
        if validate_agent_name(agent_name):
            break
    else:
        # Fallback to UUID-based name
        agent_name = f"Agent_{uuid.uuid4().hex[:8]}"
    
    # Generate character name  
    for attempt in range(max_retries):
        character_name = generate_character_name(character_class)
        if validate_character_name(character_name):
            break
    else:
        # Fallback to class-based name
        character_name = f"{character_class.title()}{random.randint(100, 999)}"
    
    # Create agent record
    agent_data = {
        "name": agent_name,
        "character_name": character_name,
        "mud_character_class": character_class,
        "status": "queued"
    }
    
    return create_agent_in_database(agent_data)
```

## Character Class Selection

### Random Class Distribution
```python
def select_character_class():
    """Select character class with balanced distribution"""
    classes = ["warrior", "mage", "cleric", "thief"]
    
    # Check current class distribution
    current_distribution = get_class_distribution()
    
    # Prefer underrepresented classes
    weights = []
    total_agents = sum(current_distribution.values())
    
    if total_agents == 0:
        # Equal weights for first agents
        weights = [1, 1, 1, 1]
    else:
        # Favor classes with fewer agents
        for class_name in classes:
            current_count = current_distribution.get(class_name, 0)
            # Inverse weight - fewer agents = higher weight
            weight = max(1, total_agents // 4 - current_count + 1)
            weights.append(weight)
    
    return random.choices(classes, weights=weights)[0]

def get_class_distribution():
    """Get current distribution of character classes"""
    query = """
    SELECT mud_character_class, COUNT(*) as count
    FROM agents 
    WHERE status IN ('queued', 'active')
    GROUP BY mud_character_class
    """
    
    results = execute_query(query)
    return {row['mud_character_class']: row['count'] for row in results}
```

## MUD Account Creation Process

### Automated Character Creation
```python
def create_mud_account(agent):
    """Automate MUD account creation via telnet"""
    
    try:
        # Connect to MUD server
        tn = telnetlib.Telnet(MUD_HOST, MUD_PORT, timeout=30)
        
        # Navigate character creation
        steps = [
            (b"What is your name?", agent.character_name.encode()),
            (b"Password:", generate_random_password().encode()),
            (b"Please confirm your password:", agent.password.encode()),
            (b"What is your sex", b"male"),  # or random choice
            (b"Select a class", get_class_code(agent.mud_character_class)),
            (b"Do you wish to customize", b"n"),  # Use defaults
            (b"Are you sure", b"y")
        ]
        
        for prompt, response in steps:
            tn.read_until(prompt, timeout=10)
            tn.write(response + b"\r\n")
            time.sleep(1)
        
        # Verify creation success
        final_output = tn.read_until(b"Welcome to", timeout=10)
        
        if b"Welcome" in final_output:
            # Update agent record
            update_agent_mud_status(agent.id, mud_account_created=True)
            return True
        else:
            log_error(f"Account creation failed for {agent.name}")
            return False
            
    except Exception as e:
        log_error(f"MUD account creation error for {agent.name}: {e}")
        return False
    finally:
        tn.close()

def get_class_code(class_name):
    """Get MUD class selection code"""
    class_codes = {
        "warrior": b"1",
        "mage": b"2", 
        "cleric": b"3",
        "thief": b"4"
    }
    return class_codes.get(class_name, b"1")
```

This provides a complete system for generating meaningful, unique identities for agents while automating the MUD integration process.
