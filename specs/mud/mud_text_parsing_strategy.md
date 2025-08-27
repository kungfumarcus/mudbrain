# MUD Text Parsing Strategy

## Overview
Iterative parsing approach that handles unknown ROM 2.4b6 output formats through logging and continuous improvement.

## Parsing Philosophy
**We cannot predict all ROM output formats in advance.** Instead, we implement a comprehensive logging system that:
1. **Logs every single message received** from the MUD
2. **Tracks which patterns matched** and where in each message
3. **Records all unmatched text portions** with position information
4. **Iteratively improves parsing rules** based on comprehensive analysis

## Implementation Strategy

### Comprehensive Parser Structure
```python
class ROMTextParser:
    def __init__(self):
        # Start with basic patterns, expand over time
        self.patterns = {
            # Combat patterns (initial guesses)
            'attack': r'(\w+) attacks? (\w+)',
            'damage': r'(\w+) takes? (\d+) damage',
            'death': r'(\w+) (?:dies?|is dead)',
            
            # Movement patterns
            'movement': r'You (?:go|move|walk) (\w+)',
            'room_description': r'You are (?:in|at) (.+)',
            
            # Items patterns  
            'get_item': r'You get (.+)',
            'drop_item': r'You drop (.+)',
            
            # Social patterns
            'say': r'(\w+) says? [\'"](.+)[\'"]'
        }
        
    def parse(self, mud_text, agent_id):
        """Parse MUD text with comprehensive logging"""
        events = []
        lines = mud_text.split('\n')
        
        for line_number, line in enumerate(lines):
            # Log EVERY message line received
            message_id = self._log_message(line, agent_id, line_number)
            
            # Track which parts of the line are matched/unmatched
            line_coverage = self._analyze_line_coverage(line, message_id)
            
            # Extract semantic events from matches
            line_events = self._extract_events_from_matches(line_coverage['matches'])
            events.extend(line_events)
        
        return events
    
    def _log_message(self, line, agent_id, line_number):
        """Log every message received"""
        message_data = {
            'agent_id': agent_id,
            'raw_text': line,
            'line_number': line_number,
            'character_count': len(line),
            'has_ansi_codes': bool(re.search(r'\x1b\[[0-9;]*m', line)),
            'is_empty_line': len(line.strip()) == 0
        }
        
        # Store in database and return message ID
        message_id = store_mud_message(message_data)
        return message_id
    
    def _analyze_line_coverage(self, line, message_id):
        """Analyze which parts of line match patterns and which don't"""
        matches = []
        covered_ranges = []
        
        # Try all patterns against the line
        for pattern_name, pattern in self.patterns.items():
            for match in re.finditer(pattern, line, re.IGNORECASE):
                match_data = {
                    'pattern_name': pattern_name,
                    'regex_pattern': pattern,
                    'match_start': match.start(),
                    'match_end': match.end(),
                    'matched_text': match.group(0),
                    'capture_groups': match.groups()
                }
                
                matches.append(match_data)
                covered_ranges.append((match.start(), match.end()))
                
                # Log the pattern match
                self._log_pattern_match(message_id, match_data)
        
        # Find unmatched portions
        unmatched_ranges = self._find_unmatched_ranges(line, covered_ranges)
        
        # Log unmatched text portions
        for start, end in unmatched_ranges:
            unmatched_text = line[start:end].strip()
            if unmatched_text:  # Only log non-empty unmatched text
                self._log_unmatched_text(message_id, unmatched_text, start, end)
        
        return {
            'matches': matches,
            'unmatched_ranges': unmatched_ranges,
            'coverage_percentage': self._calculate_coverage(line, covered_ranges)
        }
    
    def _find_unmatched_ranges(self, line, covered_ranges):
        """Find character ranges in line that aren't covered by any pattern"""
        if not covered_ranges:
            return [(0, len(line))]  # Entire line is unmatched
        
        # Sort ranges by start position
        covered_ranges.sort(key=lambda x: x[0])
        
        # Merge overlapping ranges
        merged_ranges = []
        for start, end in covered_ranges:
            if merged_ranges and start <= merged_ranges[-1][1]:
                # Overlapping range - extend the last one
                merged_ranges[-1] = (merged_ranges[-1][0], max(merged_ranges[-1][1], end))
            else:
                merged_ranges.append((start, end))
        
        # Find gaps between covered ranges
        unmatched_ranges = []
        current_pos = 0
        
        for start, end in merged_ranges:
            if current_pos < start:
                unmatched_ranges.append((current_pos, start))
            current_pos = max(current_pos, end)
        
        # Check for unmatched text at the end
        if current_pos < len(line):
            unmatched_ranges.append((current_pos, len(line)))
        
        return unmatched_ranges
    
    def _log_pattern_match(self, message_id, match_data):
        """Log a successful pattern match"""
        match_record = {
            'message_id': message_id,
            'pattern_name': match_data['pattern_name'],
            'regex_pattern': match_data['regex_pattern'],
            'match_start': match_data['match_start'],
            'match_end': match_data['match_end'],
            'matched_text': match_data['matched_text'],
            'capture_groups': json.dumps(match_data['capture_groups']),
            'event_type': self._determine_event_type(match_data),
            'event_data': json.dumps(self._extract_event_data(match_data))
        }
        
        store_pattern_match(match_record)
    
    def _log_unmatched_text(self, message_id, unmatched_text, start_pos, end_pos):
        """Log unmatched portion of message"""
        unmatched_record = {
            'message_id': message_id,
            'unmatched_text': unmatched_text,
            'start_position': start_pos,
            'end_position': end_pos,
            'text_length': len(unmatched_text),
            'word_count': len(unmatched_text.split()),
            'potential_pattern_type': self._guess_pattern_type(unmatched_text)
        }
        
        store_unmatched_text(unmatched_record)
    
    def _guess_pattern_type(self, text):
        """Guess what type of pattern this unmatched text might be"""
        text_lower = text.lower()
        
        # Simple heuristics for categorization
        if any(word in text_lower for word in ['hp', 'health', 'damage', 'hit']):
            return 'combat'
        elif any(word in text_lower for word in ['north', 'south', 'east', 'west', 'room', 'exit']):
            return 'movement'
        elif any(word in text_lower for word in ['get', 'drop', 'take', 'item', 'weapon']):
            return 'items'
        elif any(word in text_lower for word in ['say', 'tell', 'shout', 'whisper']):
            return 'communication'
        elif any(word in text_lower for word in ['level', 'experience', 'skill', 'stat']):
            return 'character_status'
        else:
            return 'unknown'
    
    def _calculate_coverage(self, line, covered_ranges):
        """Calculate what percentage of the line was matched by patterns"""
        if not line.strip():
            return 100.0  # Empty lines are "fully covered"
        
        total_covered = sum(end - start for start, end in covered_ranges)
        return (total_covered / len(line)) * 100.0
```

### Comprehensive Message Logging
```sql
-- Log ALL MUD messages received
CREATE TABLE mud_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
    agent_id UUID REFERENCES agents(id),
    raw_text TEXT NOT NULL,
    line_number INTEGER, -- Line within the message batch
    
    -- Message metadata
    character_count INTEGER,
    has_ansi_codes BOOLEAN DEFAULT FALSE,
    is_empty_line BOOLEAN DEFAULT FALSE,
    
    -- Processing status
    processed_at TIMESTAMP,
    processing_error TEXT
);

-- Track ALL pattern matches (including unmatched text)
CREATE TABLE mud_pattern_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID REFERENCES mud_messages(id),
    pattern_name VARCHAR(100),  -- NULL for unmatched text
    regex_pattern TEXT,         -- NULL for unmatched text  
    match_start INTEGER NOT NULL,  -- Character position where match starts
    match_end INTEGER NOT NULL,    -- Character position where match ends
    matched_text TEXT NOT NULL,    -- The actual text (matched or unmatched)
    
    -- Captured groups from regex (NULL for unmatched)
    capture_groups JSONB,
    
    -- Semantic event created (NULL for unmatched)
    event_type VARCHAR(50),
    event_data JSONB,
    
    -- Analysis for unmatched text
    potential_pattern_type VARCHAR(50), -- Guessed category: combat, movement, etc.
    
    -- Resolution tracking for unmatched text
    resolved BOOLEAN DEFAULT FALSE,
    resolved_pattern VARCHAR(100),
    resolved_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for analysis
CREATE INDEX idx_messages_agent_time ON mud_messages(agent_id, timestamp);
CREATE INDEX idx_pattern_matches_message ON mud_pattern_matches(message_id);
CREATE INDEX idx_pattern_matches_pattern ON mud_pattern_matches(pattern_name);
CREATE INDEX idx_pattern_matches_unmatched ON mud_pattern_matches(pattern_name) WHERE pattern_name IS NULL;
CREATE INDEX idx_pattern_matches_resolved ON mud_pattern_matches(resolved) WHERE resolved = FALSE;
```

### Pattern Analysis and Discovery
```python
def analyze_unmatched_patterns():
    """Analyze unmatched text to discover new patterns"""
    
    # Get unmatched text grouped by potential pattern type
    unmatched_by_type = get_unmatched_text_by_type()
    
    print("=== UNMATCHED TEXT ANALYSIS ===")
    for pattern_type, unmatched_list in unmatched_by_type.items():
        if len(unmatched_list) >= 3:  # Only analyze types with multiple examples
            print(f"\n{pattern_type.upper()} patterns ({len(unmatched_list)} examples):")
            
            # Group similar unmatched text
            similar_groups = group_similar_text(unmatched_list)
            
            for group in similar_groups:
                if len(group) >= 3:  # Pattern candidates
                    print(f"  Pattern candidate ({len(group)} occurrences):")
                    for item in group[:3]:  # Show first 3 examples
                        print(f"    {item['unmatched_text']}")
                    print(f"    Suggested regex: {suggest_regex_pattern(group)}")

def get_coverage_statistics():
    """Get statistics on parsing coverage"""
    stats = db.execute("""
        SELECT 
            DATE(m.timestamp) as date,
            COUNT(*) as total_messages,
            COUNT(pm.id) as messages_with_matches,
            COUNT(um.id) as messages_with_unmatched,
            AVG(
                CASE 
                    WHEN m.character_count > 0 
                    THEN (LENGTH(m.raw_text) - COALESCE(SUM(um.text_length), 0)) * 100.0 / LENGTH(m.raw_text)
                    ELSE 100.0 
                END
            ) as avg_coverage_percentage
        FROM mud_messages m
        LEFT JOIN mud_pattern_matches pm ON m.id = pm.message_id
        LEFT JOIN mud_unmatched_text um ON m.id = um.message_id
        WHERE m.timestamp >= NOW() - INTERVAL '7 days'
        GROUP BY DATE(m.timestamp)
        ORDER BY date DESC
    """).fetchall()
    
    return stats

def discover_new_patterns():
    """Discover new patterns from unmatched text clusters"""
    
    # Get frequent unmatched text patterns
    frequent_unmatched = db.execute("""
        SELECT 
            unmatched_text,
            COUNT(*) as frequency,
            potential_pattern_type,
            AVG(text_length) as avg_length
        FROM mud_unmatched_text
        WHERE resolved = FALSE
          AND text_length > 5  -- Ignore very short text
        GROUP BY unmatched_text, potential_pattern_type
        HAVING COUNT(*) >= 5  -- Occurred at least 5 times
        ORDER BY frequency DESC
        LIMIT 50
    """).fetchall()
    
    print("=== NEW PATTERN CANDIDATES ===")
    for item in frequent_unmatched:
        print(f"Frequency: {item['frequency']}, Type: {item['potential_pattern_type']}")
        print(f"Text: {item['unmatched_text']}")
        print(f"Suggested action: Create pattern for '{item['potential_pattern_type']}' category")
        print()

def validate_pattern_effectiveness():
    """Analyze how well current patterns are working"""
    
    pattern_stats = db.execute("""
        SELECT 
            pattern_name,
            COUNT(*) as match_count,
            COUNT(DISTINCT message_id) as unique_messages,
            AVG(LENGTH(matched_text)) as avg_match_length,
            MIN(created_at) as first_used,
            MAX(created_at) as last_used
        FROM mud_pattern_matches
        WHERE created_at >= NOW() - INTERVAL '24 hours'
        GROUP BY pattern_name
        ORDER BY match_count DESC
    """).fetchall()
    
    print("=== PATTERN EFFECTIVENESS (Last 24h) ===")
    for stat in pattern_stats:
        print(f"Pattern: {stat['pattern_name']}")
        print(f"  Matches: {stat['match_count']} ({stat['unique_messages']} unique messages)")
        print(f"  Avg match length: {stat['avg_match_length']:.1f} characters")
        print(f"  Usage: {stat['first_used']} to {stat['last_used']}")
        print()
```

## ANSI Color Code Handling

### Strategy: Ignore but Don't Strip
```python
def clean_for_parsing(mud_text):
    """Prepare MUD text for parsing without stripping ANSI codes"""
    
    # Don't strip ANSI codes - just make regex patterns ignore them
    # This preserves original text while allowing pattern matching
    
    # Our regex patterns will use (?:\x1b\[[0-9;]*m)? to skip ANSI
    # Example: r'(\w+)(?:\x1b\[[0-9;]*m)? attacks? (\w+)'
    
    return mud_text

# Enhanced patterns that ignore ANSI codes
ANSI_TOLERANT_PATTERNS = {
    'attack': r'(\w+)(?:\x1b\[[0-9;]*m)?\s+attacks?\s+(\w+)(?:\x1b\[[0-9;]*m)?',
    'damage': r'(\w+)(?:\x1b\[[0-9;]*m)?\s+takes?\s+(\d+)\s+damage',
    # More patterns as we discover them...
}
```

## Latency Discovery and Handling

### Response Time Measurement
```python
class MUDLatencyTracker:
    def __init__(self):
        self.command_times = {}
        self.response_stats = {
            'min': float('inf'),
            'max': 0,
            'avg': 0,
            'samples': []
        }
    
    def send_command(self, agent_id, command):
        """Send command and track timing"""
        command_id = f"{agent_id}_{time.time()}"
        
        # Record send time
        self.command_times[command_id] = {
            'sent_at': time.time(),
            'command': command,
            'agent_id': agent_id
        }
        
        # Send to MUD
        send_to_mud(agent_id, command)
        return command_id
    
    def record_response(self, agent_id, response_text):
        """Record response and calculate latency"""
        receive_time = time.time()
        
        # Find matching command (most recent for this agent)
        matching_commands = [
            (cmd_id, data) for cmd_id, data in self.command_times.items()
            if data['agent_id'] == agent_id and 'response_time' not in data
        ]
        
        if matching_commands:
            # Use most recent command
            cmd_id, cmd_data = max(matching_commands, key=lambda x: x[1]['sent_at'])
            
            # Calculate latency
            latency = receive_time - cmd_data['sent_at']
            cmd_data['response_time'] = receive_time
            cmd_data['latency'] = latency
            
            # Update statistics
            self._update_latency_stats(latency)
            
            # Log if unusually high
            if latency > 5.0:  # More than 5 seconds
                log_warning(f"High MUD latency: {latency:.2f}s for command '{cmd_data['command']}'")
    
    def _update_latency_stats(self, latency):
        """Update rolling statistics"""
        self.response_stats['samples'].append(latency)
        
        # Keep only last 100 samples
        if len(self.response_stats['samples']) > 100:
            self.response_stats['samples'] = self.response_stats['samples'][-100:]
        
        # Update stats
        samples = self.response_stats['samples']
        self.response_stats['min'] = min(samples)
        self.response_stats['max'] = max(samples)
        self.response_stats['avg'] = sum(samples) / len(samples)
    
    def get_stats(self):
        """Get current latency statistics"""
        return self.response_stats.copy()
```

## Robustness and Error Handling

### Malformed Data Strategy
```python
class RobustMUDProcessor:
    def __init__(self):
        self.error_counts = defaultdict(int)
        self.max_errors_per_type = 10  # Before giving up
    
    def process_mud_data(self, raw_data, agent_id):
        """Process MUD data with comprehensive error handling"""
        
        try:
            # 1. Basic data validation
            if not raw_data or len(raw_data) > 10000:  # Sanity check
                self._log_error("invalid_data_size", raw_data, agent_id)
                return []
            
            # 2. Try parsing
            events = self.parser.parse(raw_data)
            
            # 3. Validate parsed events
            valid_events = []
            for event in events:
                if self._validate_event(event):
                    valid_events.append(event)
                else:
                    self._log_error("invalid_event_structure", event, agent_id)
            
            return valid_events
            
        except UnicodeDecodeError as e:
            self._log_error("unicode_decode", str(e), agent_id)
            # Try with different encoding
            try:
                cleaned_data = raw_data.encode('utf-8', errors='ignore').decode('utf-8')
                return self.process_mud_data(cleaned_data, agent_id)
            except Exception:
                return []
                
        except Exception as e:
            self._log_error("unexpected_error", str(e), agent_id)
            return []
    
    def _validate_event(self, event):
        """Validate event structure"""
        required_fields = ['type']
        
        if not isinstance(event, dict):
            return False
        
        for field in required_fields:
            if field not in event:
                return False
        
        # Type-specific validation
        if event['type'] == 'entity':
            return 'name' in event and 'properties' in event
        elif event['type'] == 'relationship':
            return all(key in event for key in ['relation', 'source', 'target'])
        
        return True
    
    def _log_error(self, error_type, error_data, agent_id):
        """Log errors for analysis"""
        self.error_counts[error_type] += 1
        
        log_entry = {
            'error_type': error_type,
            'error_data': str(error_data)[:1000],  # Truncate long data
            'agent_id': agent_id,
            'count': self.error_counts[error_type],
            'timestamp': datetime.now()
        }
        
        store_error_log(log_entry)
        
        # Stop processing this error type if too many failures
        if self.error_counts[error_type] >= self.max_errors_per_type:
            log_warning(f"Disabling processing for error type: {error_type}")
```

This approach embraces the uncertainty around MUD output formats and builds a system that learns and improves over time, exactly as you specified.
