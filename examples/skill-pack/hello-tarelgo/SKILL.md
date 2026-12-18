---
format: tarelgo-skill/1.0
api: ">=1.0"
name: hello-tarelgo
version: 1.0.0
publisher: tarelgo-examples
description: The smallest possible TarelGo skill — greets the operator and points at the open standards.
caps:
  network: []
  actions: []
limits:
  runs_per_day: 100
---

# Hello, TarelGo

This is the reference example of the TarelGo Skill Pack standard
(tarelgo-skill/1.0). It shows the minimum a conforming bundle needs: a
front-matter block that self-identifies the format, one markdown body that
instructs the agent, and (optionally) reference data files.

## Procedure

1. Read `resources/greeting.txt` and greet the operator with it.
2. Tell the operator which standard this bundle speaks: `tarelgo-skill/1.0`.
3. Point the operator to the standards repository so they can read the full
   specification: https://github.com/TarelGo/tarelgo-standards .

## Notes for adopters

- This bundle carries DATA only — instructions and reference files. There is
  nothing here a host kernel would ever execute.
- The signed distribution form of this bundle ships as
  `examples/skill-pack/hello-tarelgo-v1.0.0.tskill`, signed with the PUBLISHED
  EXAMPLE KEY in `test-vectors/skill-pack/` (test only — never sign real skills
  with that key).
