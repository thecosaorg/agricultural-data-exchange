# DIASCA Node • Synthetic plot walkthrough

## Completion plan and acceptance evidence

The current Docker and in-memory examples use synthetic responses. A passing local check does not establish provider integration or external review. Track the following gates in this runbook. Record the tested commit, date, reviewer, command, expected and actual output, fixes and outstanding issues. Exclude credentials and personal data.

1. **Agree the example.** Roger verifies Node, provider access, supported geometries and blockers. With Pavel, agree synthetic or approved plots, required fields, schema version, mappings and expected results. Identify the July 2025 second edition of the DIASCA Farmer Actual and Living Income Guidance before validating the income draft.
2. **Stage 1 — integrate and retrieve.** Extend [the local API](../local/api.py) and [client](../local/check.py). Create and read a Site via HTTP, validate the stored geometry, generate or resolve its real GeoID, run WHISP on that input and persist the result with Site ID, input reference, analysis date and available source/version information. Read it back after restart, compare with the provider response and exercise a failed request. Check that changing geometry cannot leave an obsolete result attached. Document provider configuration, access failures and limitations.
3. **Stage 2 — validate the API.** Align [OpenAPI](../openapi.yaml), Swagger and the client. Document authentication, endpoints, valid JSON, update and retrieval responses. Test missing fields, invalid geometry and broken references. Specify expected statuses and assert a consistent JSON error with field or record, problem and correction. Show that rejected requests leave data unchanged. Separate offline and live checks.
4. **Stage 3 — finish the design.** Expand [the lot outline](#3-plan-lot-traceability-design-only) with dated plot, lot, event and evidence IDs, units, quantities and mappings back from both outputs. Agree conversions, losses, missing origins and reconciliation with Pavel. Record his review. Processing and automated lineage verification are future work.
5. **Stage 4 — complete the draft module.** Expand [the draft](living_income.py) into a folder with a README and paired synthetic input/output files. Include household and farm IDs, location, size, period, sales, production costs, other farm and off-farm income, currency and units. Mark each input observed, estimated or proxy. Keep missing values distinct from zero and unpaid family labor separate as an opportunity cost. Distinguish costs from household income. Document net income, benchmark and signed gap. Record open questions about country, crop, period, sources, Ethiopia Kobo gaps, benchmark adjustments, self-consumption, mixed crops, shared costs, Node mappings and sharing. No calculation engine is required.
6. **Final walkthrough.** Have a second person run the documented example from a clean environment. Capture Pavel's review of the sample, results and lot outline. Fix issues, repeat the checks and link the code and evidence here. Keep this gate open until these reviews and the live run are documented.

## Local Docker environment with persistent data

Start Docker Desktop with Linux containers. In PowerShell from the repository root, enter the Node directory. Generate credentials once on a fresh checkout. If Python is unavailable, substitute `docker run --rm -v "${PWD}:/work" -w /work python:3.12-slim python local/setup.py` for the Python command.

```powershell
cd diasca-node
if (!(Test-Path .env)) { python local/setup.py }
docker compose up -d --build --wait
docker compose ps
docker compose exec -T app python -m local.seed
docker compose exec -T app python -m local.check
docker compose exec -T db psql -U diasca_app -d diasca_node -c 'SELECT name, ST_AsText(geometry) FROM diasca.site'
```

Expect two healthy containers, PASS and two sample points North and South on a fresh install. Seed skips existing UUIDs. The check creates and removes its own temporary records. Repeat it after restarting with `docker compose stop` and `docker compose up -d --wait`. The named volume diasca-local_pgdata persists. Avoid removing it or replacing .env. Keep the file private and out of Git. PostgreSQL reads its initialization settings on first volume creation only.

Open [Swagger](http://127.0.0.1:8000/docs), [plots](http://127.0.0.1:8000/v2/sites/), [platforms](http://127.0.0.1:8000/admin/platforms) and [scopes](http://127.0.0.1:8000/admin/scopes). Use a trusted local machine only. The development API and admin have no access control. Connect a database client to 127.0.0.1 port 5436, database diasca_node, schema diasca, user diasca_app with APP_PASSWORD from .env. The app connects internally to db:5432.

Compose enables DIASCA_LOCAL_API. This profile exposes database-backed CRUD at /v2/ and uses the existing admin views. Supply timezone-aware transaction timestamps such as 2026-01-02T00:00:00Z. See local/check.py for complete requests. For North, POST /v2/sites/10000000-0000-4000-8000-000000000001:runWhisp and verify DEMO-N in the response. The GeoID and WHISP operations use synthetic point fixtures only. PostGIS checks geometry separately. The API does not enforce business rules for lot accounting or calculate living income.

The local Alembic revision local_001 creates the SQLModel tables on a fresh schema. It uses PostGIS geometry and a separate migration directory. Use `python -m local.migrate` inside the app container, as the startup command does. Do not mix the historical 001 SQL migration with this database. For errors inspect `docker compose logs --tail 50 app db`, verify free ports and credentials, and keep logs private.

## Optional in-memory walkthrough

The remaining steps run a separate example process with /example routes and no persistent data. Stop the Docker stack first if you need to avoid confusing the two servers.

Run from the repository root in PowerShell with Python 3.12 and pip. Use a clean checkout without a custom diasca-node/.env. Install requires package index access. The walkthrough itself runs offline.

## 1. Connect the sample plots

```powershell
Set-Location diasca-node
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install . httpx==0.29.0
.\.venv\Scripts\python.exe -m example.check
```

On Linux or macOS use python3.12 and .venv/bin/python. Run from diasca-node so the source example is importable. No Docker, keys or running database required.

Inspect example/plots.json. Each invented site has a stable UUID and a WGS84 point. The example uses Node's SiteBase and AttachGeoIdRequest. In example/api.py two independent fixture tables match exact (longitude, latitude) pairs. The report retains the point, UUID, synthetic GeoID and source version. North should give DEMO-N and 12, South DEMO-S and 78. These are invented percentages, with no land-use or compliance meaning. No actual provider requests, assigned identifiers or satellite analysis occur.

Before live integration confirm which GeoID registry to use, credentials, data approval, permissible precision, point versus polygon requirements and WHISP version and output schema. Replace both lookups with authenticated adapters, validate returned feature IDs, record timestamps and raw evidence references, handle timeouts and quota limits, then compare against approved reference results. Review access controls and storage before moving to persistent Node routes. The existing site creation and attachment handlers are stubs.

## 2. Repeat and inspect the API

Run the check command again. Each process starts empty and exercises two passes against the same in-memory state. Expect the two rows above twice followed by PASS and exit code 0. The check calls Node /ready (liveness only), registers plots, attaches IDs, records reports and reads them back. It checks complete report values and identical state on repetition. A failure shows the request or differing values. Check coordinate order and fixture keys first.

For manual inspection start one local worker from diasca-node.

```powershell
.\.venv\Scripts\python.exe -m uvicorn example.api:app --host 127.0.0.1 --port 8010
```

Open http://127.0.0.1:8010/docs or run in a second PowerShell from diasca-node. Only use the sample routes and readiness check. The underlying Node application is mounted at the root and other routes may require PostgreSQL.

```powershell
$base = 'http://127.0.0.1:8010'
Invoke-RestMethod "$base/ready"
foreach ($plot in (Get-Content -Raw example/plots.json | ConvertFrom-Json)) {
    $url = "$base/example/v2/sites/$($plot.site_id)"
    Invoke-RestMethod -Method Put -Uri $url -ContentType application/json -Body ($plot | ConvertTo-Json)
    Invoke-RestMethod -Method Post -Uri "${url}:attachGeoId"
    Invoke-RestMethod -Method Post -Uri "${url}:runWhisp"
    Invoke-RestMethod $url | ConvertTo-Json -Depth 5
}
```

Repeat the loop. Check the same UUID, geoid.identifier_value and whisp.geoid for each plot. Stop with Ctrl+C to clear memory. The automated client has separate state. The /example prefix isolates the demonstration from the standard /v2 API.

| Condition | Expected HTTP status |
|---|---|
| Successful registration, action or read | 200 |
| Missing plot | 404 |
| Duplicate point, changed plot or missing prerequisite | 409 |
| Invalid latitude or unmapped GeoID point | 422 |

## 3. Plan lot traceability (design only)

Sketch two harvest lots A (North, 60 kg) and B (South, 40 kg) of the same product using Lot.origin_site_id. Merge to C (100 kg) and split C into D (70 kg) and E (30 kg). Create one transaction per event and LotLineage edges A→C, B→C, C→D and C→E with allocated quantities 60, 40, 70 and 30 kg respectively. Keep the two original site references through ancestry.

Future check: trace D back through C to both plot reports and trace North forward to D and E. Require balanced quantities per event, consistent units, atomic writes and replay protection. Reject cycles and overspending. Decide loss accounting and mixing rules before attributing exact origin shares.

## 4. Review the living-income skeleton

Inspect example/living_income.py and discuss HouseholdYear and the LivingIncome protocol. Run example.check as above to verify rejection of a zero benchmark. No calculation, endpoint or household storage is enabled.

- Who may link household tokens to producers and sites, with what consent and retention?
- Which household size, region, year and benchmark publisher apply?
- Which off-farm income, own consumption, costs and losses count?
- How should missing values, currency conversion and inflation be handled?
- Which aggregation and disclosure limits apply?

The signed gap equals net household income minus the applicable living-income benchmark. A negative result indicates a shortfall. A positive result indicates a surplus.

After agreement add approved synthetic cases below, at and above the benchmark and reject incompatible periods or currencies before calculating.
