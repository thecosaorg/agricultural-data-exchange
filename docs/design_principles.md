# Design Principles

> Guiding principles for the COSA Agricultural Data Exchange Reference.

## Status

🚧 **In Development** – This document is a placeholder.

---

## Core Principles

### 1. Small Core, Many Profiles

> Define the minimum shared vocabulary, then extend via exchange profiles.

- The current Semantic Core has nine concepts
- Exchange profiles add use-case-specific structure
- No profile can break the core

### 2. Tool-Agnostic

> Data exchange standards, not software.

- The exchange reference defines data structures
- Tools can adopt the Semantic Core and the exchange profiles relevant to them
- No vendor lock-in

### 3. Implementation-Friendly

> Easy to understand, easy to implement.

- Clear documentation with examples
- SQL, DBML, JSON schemas provided
- Incremental adoption path

### 4. Informed by Field Experience

> Shaped by real implementation experience.

- Lessons from EUDR implementations
- Designed for practical use by implementers, including NGOs and governments
- Practical over theoretical

### 5. Easy to Explain Visually

> If you can't diagram it simply, it's too complex.

- The nine concepts fit in a single diagram
- Relationships are intuitive
- Non-technical stakeholders can understand

---

## Anti-Patterns to Avoid

- ❌ Trying to model everything upfront
- ❌ Coupling data collection tools with data exchange
- ❌ Requiring all fields for all use cases
- ❌ Creating new apps when standards would suffice

---

## Next Steps

- [ ] Add examples for each principle
- [ ] Document decision rationale
- [ ] Create visual principle cards
