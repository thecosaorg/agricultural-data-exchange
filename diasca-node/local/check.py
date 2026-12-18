"""Exercise the running local API. Remove only records created by this check."""
import json
from pathlib import Path
from uuid import uuid4

import httpx

client = httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=15)
created = []


def call(method, path, status=200, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code != status:
        raise RuntimeError(f"{method} {path}: {response.status_code} {response.text[:180]}")
    if status != 204 and "application/json" in response.headers.get("content-type", ""):
        return response.json()


def create(resource, field, **values):
    path = "/v2/" + resource + "/"
    row = call("POST", path, 201, json=values)
    key = row[field]
    created.append(path + key)
    assert call("GET", path + key)[field] == key
    assert call("GET", path)["total"] > 0
    return key


def check():
    for path in ("/ready", "/docs", "/openapi.json", "/admin/platforms", "/admin/scopes"):
        call("GET", path)
    org = create("enterprises", "enterprise_id", legal_name="Demo", enterprise_type="cooperative")
    human = create("people", "person_id", name="Test", role="farmer", linked_enterprise_id=org)
    assert call("PUT", "/v2/people/" + human, json={"name":"Updated","role":"farmer"})["name"] == "Updated"
    create("relationships", "relationship_id", type="employs", source_enterprise_id=org, target_person_id=human)
    event = create("transactions", "transaction_id", type="harvest", timestamp="2026-01-02T00:00:00Z")
    lots = []
    for plot, geo, cover in zip(json.loads(Path("example/plots.json").read_text()), ["DEMO-N","DEMO-S"], [12,78], strict=True):
        plot.pop("site_id")
        key = create("sites", "site_id", **plot, type="plot")
        path = "/v2/sites/" + key
        point = {"type":"Point","coordinates":[plot["longitude"],plot["latitude"]]}
        source = {"source_system":"synthetic-geoid-v1","authority_type":"simulation"}
        call("POST", path+":validateGeometry", 422, json={"geometry":{"type":"Point","coordinates":[300,0]}})
        call("POST", path+":validateGeometry", json={"geometry":point})
        call("POST", path+":updateGeometry", json={"geometry":point, **source})
        call("POST", path+":runWhisp", 409)
        call("POST", path+":attachGeoId", json={"identifier_type":"demo_geoid","identifier_value":geo, **source})
        call("POST", path+":runWhisp")
        result = call("GET", path)
        assert result["geometry"] == point
        assert result["metadata_"]["whisp"]["demo_tree_cover_pct"] == cover
        claim = create("claims", "claim_id", type="quality", subject_type="site", subject_id=key, key="demo")
        create("evidence", "evidence_id", claim_id=claim, type="document", source_name="sample")
        lots.append(create("lots", "lot_id", product_type="raw_cherry", origin_site_id=key,
                           quantity=10, unit="kg", owner_enterprise_id=org))
    create("lot-lineage", "lineage_id", event_id=event, input_lot_id=lots[0], output_lot_id=lots[1],
           input_qty=10, output_qty=10, transformation_type="process")
    call("GET", "/v2/sites/" + str(uuid4()), 404)


try:
    check()
finally:
    for path in reversed(created):
        call("DELETE", path, 204)
    client.close()
print("PASS: admin, OpenAPI, nine resources, PostGIS, synthetic reports and cleanup")
