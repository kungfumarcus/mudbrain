# Semantic Predicates

## Structure
`predicate(entity:type, target:type)` with second parameter defaulting to `me`

## Core Predicates
- `has(x, y)` - possession/containment
- `location(x, y)` - spatial relationships  
- `state(x, y)` - current condition/status
- `here(x)` - present in current location

## Variable Types
- `:entity` - agents, NPCs (me, you, goblin, merchant)
- `:item` - objects (sword, healing_potion, gold)
- `:location` - places (north, temple, cave, forest)

## Examples
```
has(me, weapon)           # I have a weapon
has(shop, weapon) 100%    # Shop sells weapons  
location(me, temple)      # I'm at the temple
state(door, open)         # Door is open
here(goblin:hostile)      # Hostile goblin present
```
