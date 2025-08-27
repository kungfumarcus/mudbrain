# Semantic Command Translation

## Overview
Translation layer between PPO semantic commands and ROM MUD syntax.

## Command Mapping Rules

### Movement Commands
```python
movement_translations = {
    "move(me, north)": "north",
    "move(me, south)": "south", 
    "move(me, east)": "east",
    "move(me, west)": "west",
    "move(me, up)": "up",
    "move(me, down)": "down",
    "move(me, northeast)": "northeast",
    "move(me, northwest)": "northwest", 
    "move(me, southeast)": "southeast",
    "move(me, southwest)": "southwest"
}
```

### Combat Commands
```python
combat_translations = {
    "attack(me, {target})": "kill {target}",
    "cast(me, heal, me)": "cast heal",
    "cast(me, heal, {target})": "cast heal {target}",
    "cast(me, {spell}, {target})": "cast {spell} {target}",
    "defend(me)": "wimpy 80",  # Set wimpy mode for defense
    "flee(me)": "flee",
    "consider(me, {target})": "consider {target}"
}
```

### Item Management
```python
item_translations = {
    "get(me, {item})": "get {item}",
    "drop(me, {item})": "drop {item}",
    "use(me, {item})": "use {item}",
    "wear(me, {item})": "wear {item}",
    "remove(me, {item})": "remove {item}",
    "wield(me, {weapon})": "wield {weapon}",
    "give(me, {item}, {target})": "give {item} {target}",
    "examine(me, {item})": "examine {item}"
}
```

### Social Commands
```python
social_translations = {
    "say(me, {message})": "say {message}",
    "tell(me, {player}, {message})": "tell {player} {message}",
    "emote(me, {action})": "emote {action}",
    "who(me)": "who",
    "look(me)": "look",
    "look(me, {target})": "look {target}"
}
```

### Information Commands
```python
info_translations = {
    "check_inventory(me)": "inventory",
    "check_stats(me)": "score",
    "check_skills(me)": "skills",
    "check_spells(me)": "spells",
    "check_time(me)": "time",
    "check_weather(me)": "weather"
}
```

## Translation Engine

### Core Translator
```python
class SemanticCommandTranslator:
    def __init__(self):
        self.translations = {}
        self.load_translation_rules()
    
    def load_translation_rules(self):
        """Load all command translation mappings"""
        self.translations.update(movement_translations)
        self.translations.update(combat_translations)
        self.translations.update(item_translations)
        self.translations.update(social_translations)
        self.translations.update(info_translations)
    
    def translate(self, semantic_command):
        """Convert semantic command to MUD syntax"""
        
        # Handle meta-commands that don't map to MUD
        if semantic_command.startswith("train(me,"):
            return None  # Handled internally, no MUD command
        
        if semantic_command.startswith("wait(me)"):
            return "look"  # Safe default action
        
        # Parse command and parameters
        command_pattern, params = self.parse_semantic_command(semantic_command)
        
        # Find matching translation rule
        if command_pattern in self.translations:
            mud_template = self.translations[command_pattern]
            return self.substitute_parameters(mud_template, params)
        
        # Fallback for unknown commands
        log_warning(f"Unknown semantic command: {semantic_command}")
        return "look"  # Safe default
    
    def parse_semantic_command(self, command):
        """Extract command pattern and parameters"""
        # "attack(me, orc)" -> ("attack(me, {target})", {"target": "orc"})
        
        match = re.match(r'(\w+)\(([^)]+)\)', command)
        if not match:
            return command, {}
        
        cmd_name = match.group(1)
        params_str = match.group(2)
        params = [p.strip() for p in params_str.split(',')]
        
        # Build pattern and parameter mapping
        pattern_params = []
        param_dict = {}
        
        for i, param in enumerate(params):
            if i == 0 and param == "me":
                pattern_params.append("me")
            else:
                param_key = f"param{i}" if len(params) <= 3 else f"target"
                pattern_params.append(f"{{{param_key}}}")
                param_dict[param_key] = param
        
        pattern = f"{cmd_name}({', '.join(pattern_params)})"
        return pattern, param_dict
    
    def substitute_parameters(self, template, params):
        """Replace parameter placeholders with actual values"""
        result = template
        for key, value in params.items():
            result = result.replace(f"{{{key}}}", value)
        return result
```

### Smart Parameter Handling
```python
def resolve_target_references(self, target_name, current_room_state):
    """Resolve target names to actual entities in room"""
    
    # Direct name match
    if target_name in current_room_state.entities:
        return target_name
    
    # Partial matching
    matches = [entity for entity in current_room_state.entities 
               if target_name.lower() in entity.lower()]
    
    if matches:
        return matches[0]  # Take first match
    
    # Number-based targeting (first orc, second orc, etc.)
    numbered_match = re.match(r'(\w+)(\d+)', target_name)
    if numbered_match:
        entity_type = numbered_match.group(1)
        entity_num = int(numbered_match.group(2))
        
        type_matches = [e for e in current_room_state.entities 
                       if entity_type.lower() in e.lower()]
        
        if len(type_matches) >= entity_num:
            return type_matches[entity_num - 1]
    
    return target_name  # Return as-is if no resolution
```

## Error Handling

### Translation Failures
```python
def handle_translation_error(self, semantic_command, error):
    """Handle failed command translations gracefully"""
    
    error_log = {
        'timestamp': time.now(),
        'semantic_command': semantic_command,
        'error': str(error),
        'fallback_action': 'look'
    }
    
    log_translation_error(error_log)
    
    # Always return safe fallback
    return "look"

def validate_mud_command(self, mud_command):
    """Basic validation of generated MUD commands"""
    
    # Check for dangerous commands that agents shouldn't use
    forbidden_commands = ['quit', 'delete', 'shutdown', 'reboot']
    
    if any(forbidden in mud_command.lower() for forbidden in forbidden_commands):
        log_security_warning(f"Blocked dangerous command: {mud_command}")
        return "look"
    
    # Check for reasonable length
    if len(mud_command) > 200:
        log_warning(f"Command too long: {mud_command[:50]}...")
        return "look"
    
    return mud_command
```

## Performance Optimization

### Command Caching
```python
class TranslationCache:
    def __init__(self, max_size=1000):
        self.cache = {}
        self.max_size = max_size
        
    def get_translation(self, semantic_command):
        if semantic_command in self.cache:
            return self.cache[semantic_command]
        
        translation = self.translator.translate(semantic_command)
        
        if len(self.cache) >= self.max_size:
            # Remove oldest entry (simple LRU)
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        
        self.cache[semantic_command] = translation
        return translation
```

### Batch Translation
```python
def translate_batch(self, semantic_commands):
    """Efficiently translate multiple commands"""
    results = []
    
    for command in semantic_commands:
        try:
            mud_command = self.translate(command)
            if mud_command:  # Skip None results (meta-commands)
                results.append((command, mud_command))
        except Exception as e:
            results.append((command, self.handle_translation_error(command, e)))
    
    return results
```
