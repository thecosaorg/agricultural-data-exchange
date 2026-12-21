# Local acceptance results

**15 of 15 controlled scenarios passed.** Recorded 2026-12-21T15:38:59.493274+00:00. Implementation commit `232b299df6d8e8fb04a3683bf51e7ebe5378f313`. The following documentation commit adds this report and its evidence. Original target 18 December 2026. These results were obtained after that target.

[Runner](../../verify_mock.py) | [Runbook](../RUNBOOK.md) | [API checks](api-test-results.json) | [GeoID records](geoid-results.json) | [Simulated WHISP responses](whisp-simulation-results.json)

| ID | Scenario | Expected Node HTTP | Observed | Check or upstream response | Result |
|---|---|---:|---:|---|---|
| T01 | North | 200 | 200 | 205f3802-93fc-8afd-90c4-89368b54f13f | PASS |
| T02 | South | 200 | 200 | 76423046-0755-8d1a-81a2-d91f00644984 | PASS |
| T03 | Polygon | 200 | 200 | 9c8821bb-e4a3-89a2-86bf-8a42cb240ba0 | PASS |
| T04 | Invalid latitude | 422 | 422 | Report unchanged | PASS |
| T05 | Missing GeoID | 409 | 409 | Call attachGeoId first | PASS |
| T06 | Invalid key | 503 | 503 | Provider HTTP 401 | PASS |
| T07 | Unavailable | 503 | 503 | Provider HTTP 503 | PASS |
| T08 | Timeout | 504 | 504 | Provider timeout | PASS |
| T09 | Quota | 503 | 503 | Provider HTTP 429 | PASS |
| T10 | Incomplete result | 502 | 502 | Expected one completed WHISP feature | PASS |
| T11 | Wrong geometry | 502 | 502 | Provider geometry does not match Site | PASS |
| T12 | Repeat | 200 | 200 | Equivalent result, latest persisted | PASS |
| T13 | Changed geometry | 200 | 200 | GeoID and report invalidated | PASS |
| T14 | Restart | 200 | 200 | PostgreSQL restarted, reports identical | PASS |
| T15 | Failed refresh | 502 | 502 | Provider HTTP 500, last valid report retained | PASS |

The runner used the published loopback Node port, local FAO GeoID, PostGIS and the internal simulator over HTTP. T05 tests absence of a linked ID. T06 uses an invalid dummy key. T07 is a simulated HTTP outage. T08 delays a response beyond the test timeout. T09 verifies the Node mapping of an upstream quota response. T14 stops and starts Compose with retained volumes and compares two saved reports after the database process changes. Temporary Sites are deleted at the end. IDs in this report refer to that run. Sample indicators are fictional.

The admin pages, nine-resource smoke test, in-process walkthrough and offline example passed. GET /docs returned 200. The served schema matched the exported local OpenAPI contract. The browser automation host was unavailable for a visual Swagger run. Reproduce the manual check in the runbook. No WHISP key or live result was used.

## Review and limitations

Local review covered branch whitespace, changed paths, tracked credential patterns, current secret values against the Node branch diffs and recorded JSON, provider URL restrictions and Compose exposure. The Node and database host ports bind to loopback. The simulator has no published port, uses an internal network and receives no live credential. Local profile cross-origin access is restricted. No external penetration test or dependency audit is claimed. Local endpoints remain unauthenticated. Protect .env and run only on a trusted machine. The provider call holds a Site row lock until completion. The example stores only the latest result.

External interoperability, a clean independent reproduction and Pavel's review are outstanding. Live WHISP requires explicit authorization. A simulated response cannot assess deforestation or establish regulatory compliance.
