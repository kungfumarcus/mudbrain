# MVP Scope Specification

## Minimum Viable Product Goals
Prove the core concept: Graph-PPO agents learning to survive in a MUD world through relational reasoning.

## MVP Features
- **Graph-PPO Intelligence**: DGL-based policy and value networks for relational reasoning
- **Semantic Graph Memory**: Neo4j database storing persistent world knowledge and relationships
- **ROM MUD Integration**: Full ROM 2.4b6 with semantic event processing
- **Training-as-Action**: Graph-PPO can choose to train itself as a meta-action
- **Agent Process Management**: Containerized with resource limits and auto-scaling
- **DSL Generation**: Human-readable output of agent decision processes
- **MUD News Network**: LLM analysis creates narratives of interesting agent behaviors
- **Simple Rewards**: Binary +1/-1 system with damage value scaling

## Explicitly OUT OF SCOPE for MVP
- ❌ Genetic evolution or behavioral module crossover
- ❌ Self-modifying code trees or agent programming capabilities
- ❌ Complex multi-step planning systems
- ❌ Multiple AI algorithms competing
- ❌ Web dashboard / monitoring UI (basic logging only)
- ❌ Production deployment and security

## Success Criteria
1. **Technical**: 2-3 agents run stably demonstrating Graph-PPO learning
2. **Learning**: Agents show measurable improvement in survival time through graph reasoning
3. **Memory**: Agents build and utilize persistent knowledge graphs in Neo4j
4. **Emergent Behavior**: Agents discover strategies using relational understanding
5. **Observability**: MUD News Network generates meaningful narratives of behaviors
