# COSA Agricultural Data Exchange Reference Node

This reference implementation uses FastAPI and PostGIS to demonstrate agricultural supply-chain data exchange. It uses the semantic core developed by COSA with funding from GIZ and technical contributions from Hornbill Ag, as part of COSA’s work with the Digital Integration of Agricultural Supply Chains Alliance (DIASCA).

## Local Docker environment

Follow the [single runbook](example/RUNBOOK.md) for credential generation, Docker Compose, database setup, sample data and verification. The local API listens on 127.0.0.1:8000. Compose uses its own Alembic baseline.
