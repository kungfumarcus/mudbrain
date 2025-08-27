# TODO - AI Evolution Colosseum

## **High Priority - Core System Gaps:**

1. **Action Space Definition** - We discussed multi-discrete [action_type, target_index] but never documented the complete action vocabulary
2. **Observation Structure** - How exactly do we convert MUD text into PPO input? What's the observation schema?
3. **State Management** - How do goals persist, get updated, conflict with each other?
4. **Reward Function** - Beyond XP/hour fitness, what immediate rewards guide PPO training?

## **Medium Priority - Implementation Details:**

5. **MUD Text Parsing** - ROM output format, how to extract entities/stats/room info
6. **PPO Training Pipeline** - Batch size, training frequency, model architecture
7. **Agent Replication Process** - How exactly do we copy successful agents?
8. **Error Handling** - What happens when agents crash, disconnect, or get stuck?

## **Lower Priority - Future Features:**

9. **Communication Protocol** - If we add agent-to-agent communication
10. **Code Self-Modification** - The "code actions" we mentioned
11. **Tournament Management** - How competitions are structured and run
