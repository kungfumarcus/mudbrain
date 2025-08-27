# Semantic Graph Specification

## Summary
Hierarchical categorization of ROM MUD entities to enable semantic goal matching and observation preprocessing.

**Purpose:** Map specific item/entity names to semantic categories for PPO goal resolution

## Item Categories

### Items (all holdable)
- **Weapons**
  - **Melee**: sword, dagger, club, mace, axe, staff, spear
  - **Ranged**: bow, crossbow, sling, dart, javelin
  - **Magic**: wand, rod, magical_staff
- **Armor**
  - **Body**: chainmail, leather_armor, plate_mail, robe, tunic
  - **Head**: helmet, cap, crown, hat
  - **Shield**: shield, buckler, tower_shield
  - **Accessories**: ring, bracelet, amulet, cloak, belt
- **Consumables**
  - **Healing**: healing_potion, bandage, herb, elixir
  - **Mana**: mana_potion, crystal, scroll
  - **Food**: bread, meat, fruit, rations, water
- **Valuables**
  - **Currency**: gold, silver, copper, coins
  - **Gems**: diamond, ruby, emerald, sapphire
  - **Treasure**: chest, artifact, relic, jewelry
- **Containers**: bag, sack, chest, pouch, backpack
- **Light**: torch, lantern, candle, magical_light
- **Useable**: rope, shovel, pick, hammer, lockpick, key

## Entity Categories

### NPCs
- **Friendly**: merchant, guard, citizen, ally, healer
- **Neutral**: animal, creature, wanderer
- **Hostile**: orc, goblin, bandit, monster, undead, dragon, demon

### Locations
- **Safe**: town, temple, inn, shop, sanctuary
- **Dangerous**: dungeon, cave, forest, swamp, ruins
- **Rooms**: altar, fountain, portal, secret_room, bridge

### Exits
- **Directions**: north, south, east, west, up, down
- **Passages**: door, gate, stairs, ladder, portal

## Usage Examples
```
Goal: get_item("items") → matches all holdable objects
Goal: get_item("weapon") → matches sword, bow, wand
Goal: get_item("consumables") → matches potions, food, scrolls
Goal: avoid_entity("hostile") → matches orc, bandit, monster, dragon
Goal: visit_location("safe") → matches town, temple, inn
Goal: go_to_location("north") → matches north exit
```
