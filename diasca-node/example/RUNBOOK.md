# DIASCA Node | Local acceptance runbook

Use synthetic or explicitly approved geometries only. The standard Docker profile uses the real [FAO GeoID implementation](https://github.com/un-fao/fao-geoid/tree/bcafeb55037eced0b3d6cace10f9658332bf976d) locally. This is a private instance, not registration in a central registry. [WHISP](https://github.com/forestdatapartnership/whisp-app) runs externally **only** on an explicit live request with a configured API key. The default check substitutes a controlled response for WHISP. Never treat that response as evidence of forest conditions.

## 1. Prepare and connect plots

Use Docker Desktop with Linux containers, Docker Compose v2 and PowerShell. From the repository root, run the following commands. Downloads require network access. The database initializes on first start only. Back up any existing .env and volumes before moving machines. The setup script adds missing secrets without rotating existing credentials.

```powershell
cd diasca-node
docker run --rm -v "${PWD}:/work" -w /work python:3.12-slim python local/setup.py
docker build -t diasca-geoid:bcafeb5 "https://github.com/un-fao/fao-geoid.git#bcafeb55037eced0b3d6cace10f9658332bf976d"
docker compose up -d --build --wait
docker compose ps
docker compose exec -T app python -m local.seed
```

Expect five healthy services. Node uses db:5432 internally. A host SQL client uses 127.0.0.1:5436, database diasca_node, schema diasca, user diasca_app and APP_PASSWORD in .env. GeoID uses a separate internal PostGIS service with no published port. Preserve both volumes and the ignored .env file. Use `docker compose stop` then `docker compose up -d --wait` to restart. Do not mix the historical 001 SQL migration with the local Alembic baseline local_001. For failures inspect `docker compose logs --tail 50 app geoid db geodb` privately. Check credentials, ports and service health.

The [optional seed](../local/seed.py) adds missing North and South points by stable UUID. Run the following to mint their identifiers and verify them after restarting. Earlier DEMO identifiers and reports are invalidated when replaced with real identifiers.

```powershell
$base = 'http://127.0.0.1:8000/v2/sites'
foreach ($plot in (Get-Content -Raw example/plots.json | ConvertFrom-Json)) {
    $url = "$base/$($plot.site_id)"
    Invoke-RestMethod -Method Post -Uri "${url}:attachGeoId"
    (Invoke-RestMethod $url).metadata_ | ConvertTo-Json -Depth 6
}
```

Expected local GeoIDs with this build are North 205f3802-93fc-8afd-90c4-89368b54f13f and South 76423046-0755-8d1a-81a2-d91f00644984. The Site UUID and GeoID have different meanings. The authoritative provider input is the stored WGS84 geometry. Changing it clears both provider fields. Reattaching an unchanged ID preserves the latest result.

### Controlled WHISP HTTP simulation

The fifth service, diasca-whisp-mock, has no published port. WHISP_MODE defaults to mock. Leave WHISP_API_URL unset. The client accepts only the internal http://whisp-mock:8000/api/submit/geojson in mock mode and https://whisp.openforis.org/api/submit/geojson in live mode. Mock requests use a dummy credential. Do not mount real credentials in the simulator. No satellite analysis occurs. GeoID remains local and real.

In Swagger, use GET /v2/sites/ to select a seeded Site with an attached GeoID. Expand POST /v2/sites/{key}:runWhisp and choose Try it out. Enter the Site UUID, set x-whisp-scenario to T01 and execute. Expect HTTP 200, execution_mode mock, is_simulated true and provider_version mock-v1. Read the same Site and inspect metadata_.whisp. Repeat with T11 for HTTP 502 and check the previous report is unchanged. The optional header only selects provider behavior. The test runner supplies the geometry, prerequisites and restart for other cases. Mock runs replace the latest saved report, so use disposable synthetic Sites only.

From diasca-node on a trusted host with Docker Compose, Git, Python 3.12 and httpx, run `python verify_mock.py`. The [runner](../verify_mock.py) checks mock mode before creating four temporary Sites. It stops and starts this Compose project for T14, briefly interrupting the API. It removes its temporary records and rewrites three JSON files in example/evidence on success. Use a clean checkout and rebuild first to match the recorded commit. See [validation results](evidence/validation-results.md) for expectations and scope. The in-process walkthrough below is a separate adapter test.

### Optional live WHISP run - pending authorization

Do not run this step without approval. Use an active WHISP key from [Open Foris](https://whisp.openforis.org/). Set WHISP_MODE=live and add WHISP_API_KEY to .env locally and recreate app with `docker compose up -d --force-recreate --no-deps --wait app`. Never include the key in screenshots, commits or client requests. The local API and admin have no authentication. Restrict access to a trusted machine and remove the key, restore WHISP_MODE=mock and recreate app after testing.

Run `docker compose exec -T app python -m local.walkthrough --live` once. The [client](../local/walkthrough.py) creates a synthetic polygon Site via HTTP, updates it, validates geometry, attaches GeoID twice and calls POST /v2/sites/{id}:runWhisp. Only the polygon is sent to WHISP, without household or Site identifiers. The [adapter](../local/providers.py) uses X-API-KEY and a synchronous one-feature request to /api/submit/geojson. A live run retains the Site. Record the printed path for retrieval even if the request fails.

GET the printed path after restart. Compare metadata_.whisp.result with the provider response and check site_id, geoid, input_geometry, analysis_date (UTC receipt time), source_system and processing_metadata when supplied. Expect one analysis_completed feature with equivalent geometry. Record the available provider version and indicators for Pavel. No fixed risk score is assumed. The latest result replaces the previous one. There is no job polling or historical archive. A queued response, changed geometry or invalid result cannot pass acceptance. HTTP 502 indicates an unexpected upstream response, 503 missing credentials, connectivity or quota, 504 timeout. Check submission status before retrying.

## 2. Submit and verify API records

Proposed local contract 2.0.0-local, pending Pavel review. See [Swagger](http://127.0.0.1:8000/docs), [exported contract](../local/openapi.json), [routes](../local/api.py), [admin](http://127.0.0.1:8000/admin/platforms) and [scopes](http://127.0.0.1:8000/admin/scopes). The historical openapi.yaml describes the broader reference design. The optional in-memory example uses /example and fixtures only.

```powershell
$base = 'http://127.0.0.1:8000/v2/sites'
$json = 'application/json'
$site = Invoke-RestMethod -Method Post -Uri "$base/" -ContentType $json -Body '{"name":"Sample","type":"plot"}'
$url = "$base/$($site.site_id)"
Invoke-RestMethod -Method Put -Uri $url -ContentType $json -Body '{"name":"Sample updated","type":"plot"}'
$body = '{"geometry":{"type":"Point","coordinates":[-1.21,6.12]},"source_system":"sample","authority_type":"simulation"}'
Invoke-RestMethod -Method Post -Uri "${url}:validateGeometry" -ContentType $json -Body $body
Invoke-RestMethod -Method Post -Uri "${url}:updateGeometry" -ContentType $json -Body $body
Invoke-RestMethod -Method Post -Uri "${url}:attachGeoId"
Invoke-RestMethod $url | ConvertTo-Json -Depth 8
```

POST returns 201 with site_id. PUT replaces editable fields. Remaining calls return 200. Validation returns `{"is_valid":true}`. GET includes the updated name, Point and metadata_.geoid.identifier_value matching North. To remove only this manual test Site use `Invoke-RestMethod -Method Delete -Uri $url` (204).

| Negative case | Request body or path | Expected |
|---|---|---|
| POST /v2/sites/ missing name | `{"type":"plot"}` | 422 body.name |
| POST :updateGeometry | `{"geometry":{"type":"Point","coordinates":[0,100]},"source_system":"sample","authority_type":"simulation"}` | 422 geometry outside WGS84 bounds |
| POST /v2/sites/ unknown parent | `{"name":"Bad","type":"plot","parent_id":"00000000-0000-4000-8000-000000000000"}` | 409 foreign key violation |
| GET absent Site | /v2/sites/00000000-0000-4000-8000-000000000000 | 404 record not found |
| POST :runWhisp before GeoID | empty | 409 prerequisite |

Example error: `{"errors":[{"field":"body.name","problem":"Field required","correction":"Supply the required value using the OpenAPI type and constraints."}]}`.

```powershell
docker compose exec -T app python -m local.check
docker compose exec -T app python -m local.walkthrough
docker compose exec -T app python -m example.check
```

Expect PASS from [HTTP smoke checks](../local/check.py), the in-process polygon walkthrough backed by PostgreSQL and real GeoID with mocked WHISP, and the separate [offline example](check.py). The first two delete their own temporary Sites. Repeat checks after restart. Confirm failed updates leave records unchanged. Tests do not establish external provider acceptance.

## 3. Lot traceability outline

Synthetic example, one green coffee product, kg throughout. A and B merge into C. C splits into D and E. Use the two [plot IDs](plots.json). EV-N and EV-S are proposed evidence IDs for the respective saved analysis snapshots, not existing WHISP evidence.

| Date | Event | Input | Output | Origin and evidence |
|---|---|---|---|---|
| 2026-11-02 | H1 | North | A 60 kg | North -> EV-N |
| 2026-11-03 | H2 | South | B 40 kg | South -> EV-S |
| 2026-11-04 | M1 | A 60 + B 40 | C 100 kg | both origins |
| 2026-11-05 | S1 | C 100 | D 70 + E 30 kg | both origins for each output |

Map harvest Lots to origin_site_id. Store events in transaction and four lot_lineage edges with event_id, input_lot_id, output_lot_id, input_qty, output_qty and transformation_type. M1 edges carry 60 and 40 kg respectively. S1 edges carry 70 and 30 kg. Trace D or E -> C -> A and B -> Sites -> proposed Site claims and evidence with immutable report references. The current mandatory single origin_site_id cannot represent blended origins alone. Agree a nullable derived origin or a many-to-many allocation before implementing. Never invent a single origin for C.

Reconcile 60 + 40 = 100 = 70 + 30. Under a provisional uniform mixing assumption D carries 42/28 kg and E 18/12 kg from North/South. Pavel to decide conversion factors, rounding tolerance, recorded losses, unknown origins and whether proportional attribution is allowed. Future implementation should post events atomically, prevent cycles and double spending and flag missing evidence. No processing engine or automated lineage tests in scope.

## 4. Living income skeleton

Read the [module notes and open decisions](living_income/README.md), [draft interface](living_income/__init__.py), [input](living_income/input.json) and [output](living_income/output.json). Manually reconcile the synthetic annual net household income of USD 3,500 with a USD 4,200 benchmark. Gap = net income minus benchmark = -700 USD, a shortfall. No calculation engine is included.

## Acceptance record

Local checks cover the Docker API, PostGIS, real local GeoID, synthetic WHISP responses and offline fixtures. External WHISP execution is deferred. Roger should record the tested commit, dates, status, expected versus actual outputs, defects and rerun evidence here without secrets. Pavel must agree the sample, schema version, required fields, mappings and results and review the lot outline. A second person must repeat setup, valid submission, error correction and saved-result retrieval using this runbook. Record reviewer and remaining decisions before closing.

### Local verification - 2026-12-19

Four services healthy after stop, rebuild and start with retained volumes. Repeated local.check, local.walkthrough (WHISP double) and example.check passed. Both sample GeoIDs persisted. Repeated polygon mint returned 9c8821bb-e4a3-89a2-86bf-8a42cb240ba0. Checks covered missing fields, invalid geometry, broken parent reference, missing key, mismatched result and geometry change. Exported OpenAPI matched the running service. Income example arithmetic and local documentation links checked. No WHISP submission. Clean-machine repeat by a second person and Pavel sign-off remain open.
