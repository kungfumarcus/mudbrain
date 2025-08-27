# Functional Architecture Specification

## System Overview
Graph-PPO agents learning to survive in a fantasy MUD world through semantic understanding and relational reasoning.

## Core Flow
1. **Agent Creation**: MUD Manager creates new agents with database accounts
2. **Assignment**: Agents distributed to Agent Host instances  
3. **Learning**: Graph-PPO agents build semantic understanding of MUD world
4. **Memory**: Persistent graph knowledge stored in individual Neo4j databases
5. **Competition**: Agents compete for survival and resources

## Agent Lifecycle
- **Birth**: New Graph-PPO agent with fresh neural networks
- **Life**: Parse MUD → Build graphs → Graph-PPO decision → Act
- **Learning**: Graph-PPO trains on graph-structured experiences
- **Memory**: Build persistent semantic knowledge in Neo4j
- **Training-as-Action**: Agents choose when to train vs act

## Core Mechanics
- **Graph-PPO Intelligence**: DGL-based policy and value networks for relational reasoning
- **Semantic Memory**: Individual Neo4j graphs store world knowledge
- **Sentence Transformers**: Convert MUD events to semantic embeddings
- **DSL Generation**: Human-readable output of agent decision processes
- **MUD News Network**: LLM analysis creates narratives of interesting behaviors
- Emergent behaviors through learning and replication

## Service Interactions
- **MUD Manager** ↔ **Agent Hosts**: Workload assignment
- **MUD Manager** ↔ **Agent Database**: Agent data and rankings
- **Agent Hosts** ↔ **MUD Server**: Game interaction via telnet
- **Agent Hosts** ↔ **Agent Database**: Agent data and training metrics
- **MUD Server** ↔ **MUD Database**: Game state and player data
