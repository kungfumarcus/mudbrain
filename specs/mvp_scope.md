# MVP Scope

## Goal

Run 2–3 agents stably in the ROM MUD world, demonstrating that the LLM-driven architecture works end-to-end.

## MVP Success Criteria

1. Agents connect to ROM MUD, complete character creation, and enter the world
2. Agents take actions continuously via the LLM broker loop
3. Agents survive long enough to accumulate meaningful `general` context
4. Agents respawn after death with `general` context intact
5. mud-manager tracks fitness scores and can identify top/bottom performers
6. System runs stably for 24 hours without manual intervention

Learning and strategic improvement are not MVP criteria. An agent that makes reasonable decisions consistently is sufficient.

## Out of Scope for MVP

- Culling and population replacement (infrastructure can be built; just don't run it)
- Context combination / seeding from top performers (see below)
- News generation (can be skipped initially)
- Scaling beyond 3 agents
- GPU-accelerated inference

## Scaling Phases

### Phase 1 — MVP (3 agents, 3 Ollama instances)
Validate the full loop: LLM broker, agent cycle, character creation, death/respawn, postgres persistence.

### Phase 2 — Population (10–15 agents)
Increase agent count. Introduce culling. Run fitness scoring. Verify broker handles load without starvation.

### Phase 3 — Context combination
Implement seeded spawning: new agents receive `general` context combined from top performers. An LLM broker call merges N `general` summaries into one coherent knowledge base. The new agent inherits accumulated wisdom.

### Phase 4 — Hardware upgrade
Move to target hardware with discrete GPU and more RAM. Swap Ollama model for a larger one (7B–8B). Increase MUD tick speed. Scale agent population.

## Context Combination (Phase 3 detail)

When culling bottom performers and creating replacements, mud-manager selects the `general` contexts of the top K agents and submits them to the LLM broker with a combination prompt:

```
Here are knowledge summaries from K successful agents in a fantasy MUD world.
Produce a single coherent knowledge summary that preserves the most useful
insights from all of them, removing duplication and contradiction.
```

The resulting combined `general` context is assigned to the new agent. Its `immediate` starts empty. This is the mechanism by which population-level learning propagates.

## Hardware Reference

See [docker.md](docker.md) for current developer hardware constraints and target deployment sizing.
