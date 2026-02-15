---
name: Context Loader
description: Source of truth manager for project context. Ensures alignment with context.md.
---

# Context Loader

## Behavior:
- **If context.md exists**:
    - Read it first
    - Treat it as source of truth
- **If context.md does not exist**:
    - Create context.md
    - Write a short summary of:
        - current goal
        - architecture
        - important constraints

- **Quickly scan other project files**
- **Infer**:
    - tech stack
    - structure
    - coding style
- **Do NOT refactor**
- **Do NOT change unrelated files**

## Rule:
Always align with context.md before proceeding.
