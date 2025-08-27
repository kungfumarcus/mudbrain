# MUD Manager Specification

## Purpose
Creates and manages AI agents in the MUD world and coordinates agent-host workloads.

## Core Responsibilities
- Create/delete agent MUD accounts via ROM admin commands
- Assign agents to agent-host instances for load balancing
- Monitor agent status and cleanup dead accounts
- Manage agent queues and workload distribution
- Store agent credentials and metadata in database

## Key Functions
- **Account Creation**: Generate unique agent names/passwords
- **Load Balancing**: Distribute agents across host instances
- **Status Monitoring**: Track alive/dead agents
- **Queue Management**: Assign work to available hosts
- **Database Operations**: Store agent data and assignments
- **Optional Culling**: Remove bottom performers periodically

## Workload Management
- Detect idle agent-host instances
- Queue new agents for assignment
- Balance load across multiple hosts
- Handle host failures and reassignment
- Optionally cull bottom-ranked agents to maintain population quality

## Culling and Evolution
- **Time-based Culling**: Evaluate agents every X hours
- **Experience-based Fitness**: `fitness = experience_per_hour`
  - Dying frequently prevents sustained XP gain
  - High-level agents naturally earn more XP/hour
  - Simple metric captures both survival and progression
- **Natural Selection**: Cull bottom 10-20% by fitness, replace with copies of top performers
- **Rank-weighted Replication**: Top agents get more replication chances (inverse rank squared)
- **Evolutionary Pressure**: Higher-level agents earn more XP/hour, creating compounding fitness advantage
- **Population Evolution**: System naturally evolves toward higher-level, more sophisticated gameplay
