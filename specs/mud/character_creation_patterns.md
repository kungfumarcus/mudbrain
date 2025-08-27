# Character Creation Pattern Matching

## Overview
Pattern matching for intercepting and responding to character creation prompts in ROM MUD.

## Character Creation Flow Patterns

## Character Creation Flow Patterns

### 1. Username/Name Selection (SYSTEM INTERCEPTED)
```regex
# Patterns that indicate username prompt - NEVER SHOWN TO AGENT
patterns:
  - "By what name do you wish to be known?"
  - "What is your name?"
  - "Enter your character name:"
  - "Please enter a name for your character:"
  - "Name:"

# System handling (invisible to agent)
response_method: "system_claude_api_generation"
agent_visibility: false
translation: "me"  # Agent always sees itself as "me"
```

### 2. Password/Security (SYSTEM INTERCEPTED)
```regex
# Password prompts - NEVER SHOWN TO AGENT
patterns:
  - "Give me a password for .*:"
  - "Please give a password:"
  - "Enter password:"
  - "Password:"

# System handling (invisible to agent)
response_method: "system_generated_secure_password"
agent_visibility: false
auto_handle: true
```

### 3. Confirmation/Completion (SYSTEM INTERCEPTED)
```regex
# Character creation completion - NEVER SHOWN TO AGENT
patterns:
  - "Is this correct\\? \\[Y/N\\]"
  - "Accept this character\\? \\[Y/N\\]"
  - "Finalize character creation\\? \\[Y/N\\]"
  - "Welcome to the game, .*!"

# System handling (invisible to agent)
response_method: "system_confirm_if_valid"
agent_visibility: false
validation_criteria: ["name_accepted", "agent_choices_complete"]
```

### 4. Race Selection (AGENT VISIBLE)
```regex
# Race selection prompts - SHOWN TO AGENT
patterns:
  - "What is your race\\? \\[.*\\]"
  - "Select a race:"
  - "Choose your race from the following:"
  - "Available races:"
  - "\\[R\\]ace:"

# Agent decision
response_method: "agent_choice"
agent_visibility: true
available_options: ["human", "elf", "dwarf", "halfling", "gnome", "orc", "troll"]
default_choice: "human"
choice_criteria: "agent_strategic_preference"
```

### 5. Class Selection (AGENT VISIBLE)
```regex
# Class selection prompts - SHOWN TO AGENT
patterns:
  - "What is your class\\? \\[.*\\]"
  - "Select a class:"
  - "Choose your profession:"
  - "Available classes:"
  - "\\[C\\]lass:"

# Agent decision
response_method: "agent_choice"
agent_visibility: true
available_options: ["warrior", "mage", "cleric", "thief", "ranger", "paladin"]
default_choice: "warrior"
choice_criteria: "agent_strategic_preference"
```

### 6. Starting Location Selection (AGENT VISIBLE, if available)
```regex
# Starting location prompts - SHOWN TO AGENT
patterns:
  - "Choose your starting location:"
  - "Where would you like to begin:"
  - "Select starting city:"
  - "Available starting areas:"

# Agent decision
response_method: "agent_choice"
agent_visibility: true
response_format: "location_name"
choice_criteria: "safest_known_location_or_strategic"
```

### 7. Stat Assignment/Rolling (AGENT VISIBLE)
```regex
# Stat rolling prompts - SHOWN TO AGENT
patterns:
  - "Your stats are:.*Do you accept\\? \\[Y/N\\]"
  - "Roll again\\? \\[Y/N\\]"
  - "Assign your stat points:"
  - "Distribute \\d+ points among:"

# Agent decision
response_method: "agent_choice"
agent_visibility: true
acceptance_criteria: "agent_evaluates_minimum_thresholds"
stat_priorities: ["strength", "constitution", "dexterity", "intelligence", "wisdom", "charisma"]
```

### 8. Gender Selection (AGENT VISIBLE)
```regex
# Gender selection prompts - SHOWN TO AGENT
patterns:
  - "What is your sex\\? \\[M/F\\]"
  - "Gender: \\[M\\]ale or \\[F\\]emale"
  - "Are you male or female\\?"

# Agent decision (though may be random)
response_method: "agent_choice_or_random"
agent_visibility: true
options: ["M", "F"]
strategic_importance: "low"
```

## Pattern Matching Implementation

### Pattern Priority Order
1. **System-Intercepted** (invisible to agent)
   - Username/Name generation 
   - Password generation
   - Final confirmations
2. **Agent Strategic Choices** (visible to agent)
   - Race/Class selection
   - Stat allocation/rolling
   - Starting location (if available)
3. **Agent Low-Priority Choices** (visible but less important)
   - Gender selection

### Agent's Character Creation Experience
From the agent's perspective, character creation looks like:
```
System: "Choose your race: [human, elf, dwarf, halfling]"
Agent: Chooses "elf"

System: "Choose your class: [warrior, mage, cleric, thief]"  
Agent: Chooses "mage"

System: "Your stats are: STR:12 INT:18 WIS:14 DEX:15 CON:13 CHA:16. Accept? [Y/N]"
Agent: Evaluates and chooses "Y" or "N"

System: "Character creation complete. You are now in the Temple of Midgaard."
```

The agent never sees:
- Username prompts or the name that was generated
- Password requests
- "Is this correct?" confirmations
- Any mention of the character's actual name (always translated to "me")

### Response Generation Logic
```python
class CharacterCreationHandler:
    def match_pattern(self, mud_text):
        """Match incoming text against character creation patterns"""
        for pattern_group in CREATION_PATTERNS:
            for pattern in pattern_group['patterns']:
                if re.search(pattern, mud_text, re.IGNORECASE):
                    return pattern_group
        return None
    
    def generate_response(self, pattern_group, agent_context):
        """Generate appropriate response based on pattern type"""
        if pattern_group['response_method'] == 'claude_api_generation':
            return self.call_claude_for_name(agent_context)
        elif pattern_group['response_method'] == 'agent_choice':
            return self.agent_make_choice(pattern_group, agent_context)
        elif pattern_group['response_method'] == 'random_choice':
            return random.choice(pattern_group['options'])
        # ... etc
```

### Database Integration
```sql
-- Store each pattern match and response
INSERT INTO character_creation (
    agent_id, 
    creation_prompts, 
    creation_responses,
    creation_started_at
) VALUES (
    $agent_id,
    jsonb_build_object('prompt_type', $pattern_type, 'mud_text', $mud_text),
    jsonb_build_object('response_method', $method, 'response_sent', $response),
    NOW()
);
```

## Error Handling

### Invalid Name Response
```regex
patterns:
  - "That name is not allowed"
  - "Name already taken"
  - "Invalid name"
  - "Choose a different name"

# Response: Generate new name and retry
```

### Invalid Choice Response  
```regex
patterns:
  - "Invalid selection"
  - "Please choose from the available options"
  - "That is not a valid choice"

# Response: Parse available options and make valid choice
```

### Creation Timeout
```
# If no progress for 30 seconds during creation
action: restart_character_creation
log_failure: true
```

This comprehensive pattern matching ensures the agent can handle the complex character creation process automatically while making strategic choices!
