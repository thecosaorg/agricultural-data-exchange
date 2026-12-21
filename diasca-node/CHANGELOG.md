# DIASCA Node working example · Unreleased

## Changelog

### Stage 1 · Plot integration

- 69283ae introduced two synthetic plots, an offline walkthrough and repeat checks. Its DEMO identifiers belong only to the in-memory example.
- e791f4b added Docker, persistent Node storage, a local SQLModel migration baseline and timezone-aware timestamps. 8053b89 moved the loopback database port to 5436. The API listens on 8000.
- 0a4185b added a pinned FAO GeoID service with its own database. The Node stores the geometry-derived UUID and invalidates provider data when geometry changes. A WHISP adapter checks the returned geometry and saves the latest report with input, UTC receipt time and source metadata.
- 232b299 made the internal HTTP simulator the default. Mock results carry explicit simulation markers. Live submission requires separate configuration and authorization.

### Stage 2 · Validation and repeatability

- The Docker API profile supports nine resources, consistent JSON errors and a separate OpenAPI export. The historical API design remains available.
- 232b299 added a host runner for positive requests, invalid geometry, missing GeoID, authentication, upstream outages, timeout, quota, malformed and mismatched responses, repeated analysis, invalidation, restart and failed refresh.
- 4ab48fd recorded 15 passing controlled checks, GeoID outputs and synthetic WHISP responses. The runner temporarily stops the Compose stack and removes its test Sites. The recorded execution used retained volumes on 21 December 2026.

### Stages 3 and 4 · Design deliverables

- The shared runbook follows two origin lots through a 100 kg merge and a 70/30 kg split, with proposed evidence links and open rules for losses and blended origins.
- The living-income module includes an interface, input provenance, paired JSON examples and a signed gap of USD −700. Lot processing and income calculation engines remain future work.

### Upgrade and review notes

- Follow the [runbook](example/RUNBOOK.md) before starting Compose. Preserve existing volumes and secrets. Keep the local migration baseline separate from the historical SQL migration.
- Use only trusted local machines and approved or synthetic inputs. Local routes lack access control. The simulator makes no environmental assessment.
- Outstanding checks include live WHISP interoperability or explicit acceptance of simulation, manual Swagger execution, independent clean setup and Pavel's review.
