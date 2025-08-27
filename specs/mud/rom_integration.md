# ROM MUD Integration Specification

## ROM 2.4b6 Server Setup

### Installation
```bash
# Download ROM 2.4b6 source
wget http://www.mudconnect.com/codebase/rom24b6.tar.gz
tar -xzf rom24b6.tar.gz
cd rom24b6/src

# Compile
make clean
make

# Setup area files
cd ../area
# Copy standard ROM area files
```

### Configuration
```c
// merc.h - Key configuration changes
#define MAX_PLAYERS     200    // Allow 100+ agents + human players
#define PULSE_PER_SECOND 4     // 250ms ticks match agent decision cycle
#define MAX_STRING_LENGTH 8192 // Handle longer command strings

// comm.c - Network settings  
#define DEFAULT_PORT    4000   // Standard telnet port
#define MAX_CONNECTIONS 150    // Buffer for agent connections
```

### Agent-Friendly Modifications
```c
// Disable some player safety features that interfere with agents
#define NO_IDLE_TIMEOUT        // Agents don't need idle protection
#define NO_PASSWORD_PROMPT     // Simplified login for agents
#define FAST_COMBAT_RESOLUTION // Quicker combat for faster learning

// Enhanced output formatting for parsing
void send_to_char_formatted(const char *txt, CHAR_DATA *ch) {
    // Add semantic markers for easier parsing
    char buffer[MAX_STRING_LENGTH];
    sprintf(buffer, "[EVENT]%s[/EVENT]\n", txt);
    send_to_char(buffer, ch);
}
```

## Connection Management

### Agent Authentication
```python
class AgentMUDConnection:
    def __init__(self, agent_id, mud_host="localhost", mud_port=4000):
        self.agent_id = agent_id
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.connected = False
        
    def connect_and_login(self):
        """Automated login for agent"""
        self.socket.connect((mud_host, mud_port))
        
        # Wait for login prompt
        self.wait_for_prompt("Name:")
        
        # Send agent name
        agent_name = f"Agent{self.agent_id:03d}"
        self.send_command(agent_name)
        
        # Handle new character creation
        self.wait_for_prompt("Password:")
        self.send_command("agent_password")  # Standard password for all agents
        
        # Skip character creation menus (use defaults)
        self.skip_chargen()
        
        self.connected = True
        
    def skip_chargen(self):
        """Automatically complete character creation with standard choices"""
        # Race: Human (default)
        # Class: Warrior (simple for learning)
        # Stats: Default allocation
        prompts_and_responses = [
            ("race", "human"),
            ("class", "warrior"), 
            ("stats", "accept"),
            ("done", "yes")
        ]
        
        for prompt, response in prompts_and_responses:
            self.wait_for_prompt(prompt)
            self.send_command(response)
```

### Command Interface
```python
def send_mud_command(self, command):
    """Send semantic command translated to MUD syntax"""
    if not self.connected:
        return False
        
    try:
        self.socket.send(f"{command}\n".encode())
        return True
    except Exception as e:
        log_error(f"Failed to send command {command}: {e}")
        return False

def receive_mud_output(self, timeout=1.0):
    """Get MUD output for parsing"""
    try:
        self.socket.settimeout(timeout)
        data = self.socket.recv(4096).decode('utf-8', errors='ignore')
        return self.clean_mud_output(data)
    except socket.timeout:
        return ""
    except Exception as e:
        log_error(f"Failed to receive MUD output: {e}")
        return ""

def clean_mud_output(self, raw_data):
    """Remove ANSI codes and format for parsing"""
    # Strip ANSI escape sequences
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    clean_data = ansi_escape.sub('', raw_data)
    
    # Remove extra whitespace and prompts
    lines = [line.strip() for line in clean_data.split('\n') if line.strip()]
    
    return '\n'.join(lines)
```

## Performance Optimization

### Batch Processing
```python
# Handle multiple agents efficiently
class MUDConnectionPool:
    def __init__(self, max_connections=100):
        self.connections = {}
        self.max_connections = max_connections
        
    def get_connection(self, agent_id):
        if agent_id not in self.connections:
            if len(self.connections) >= self.max_connections:
                self.close_oldest_connection()
            self.connections[agent_id] = AgentMUDConnection(agent_id)
            self.connections[agent_id].connect_and_login()
        
        return self.connections[agent_id]
    
    def send_commands_batch(self, command_list):
        """Send multiple commands efficiently"""
        for agent_id, command in command_list:
            conn = self.get_connection(agent_id)
            conn.send_mud_command(command)
```

### Resource Management
```c
// ROM server modifications for agent load
// Reduce unnecessary processing for agent characters

void update_char_for_agent(CHAR_DATA *ch) {
    // Skip complex AI for agent-controlled characters
    if (IS_AGENT(ch)) {
        // Fast path: minimal NPC processing
        simple_char_update(ch);
        return;
    }
    
    // Normal processing for human players and NPCs
    update_char(ch);
}
```

## Testing and Validation

### Connection Testing
```python
def test_mud_integration():
    """Validate MUD server can handle agent load"""
    
    # Test single connection
    agent = AgentMUDConnection(1)
    assert agent.connect_and_login()
    assert agent.send_mud_command("look")
    output = agent.receive_mud_output()
    assert len(output) > 0
    
    # Test batch connections
    agents = []
    for i in range(10):
        agent = AgentMUDConnection(i)
        agent.connect_and_login()
        agents.append(agent)
    
    # Verify all connected
    assert len(agents) == 10
    assert all(agent.connected for agent in agents)
```

### Performance Benchmarks
- **Connection time**: < 5 seconds per agent
- **Command latency**: < 100ms average
- **Concurrent capacity**: 100+ agents simultaneously
- **Memory usage**: < 1MB per agent connection
