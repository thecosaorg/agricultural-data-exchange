# DIASCA Node • Synthetic plot walkthrough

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
- Should a surplus yield a negative gap or zero? Which aggregation and disclosure limits apply?

After agreement add approved synthetic cases below, at and above the benchmark and reject incompatible periods or currencies before calculating.
