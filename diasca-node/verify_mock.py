"""Run from diasca-node on the host. Restarts this Compose project and retains its volumes."""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx

if not __debug__:
    raise SystemExit("Run without -O so assertions are enabled")

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=15, trust_env=False)
root = "/v2/sites/"
created = []
rows = []
statuses = []
reports = []
source = {"source_system": "controlled-sample", "authority_type": "simulation"}
samples = [{"type": "Point", "coordinates": [-1.21, 6.12]},
           {"type": "Point", "coordinates": [-1.22, 6.11]},
           {"type": "Polygon", "coordinates": [[[-1.21, 6.12], [-1.209, 6.12],
             [-1.209, 6.121], [-1.21, 6.121], [-1.21, 6.12]]]}]


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def request(method, path, status=200, **kwargs):
    response = client.request(method, path, **kwargs)
    statuses.append(response.status_code)
    assert response.status_code == status, (path, status, response.status_code, response.text[:200])
    if status == 204:
        return
    body = response.json()
    if status >= 400:
        assert all(body["errors"][0][k] for k in ("field", "problem", "correction"))
    return body


def record(name, expected, detail):
    actual = statuses[-1] if expected == 200 else statuses[0]
    statuses.clear()
    assert actual == expected
    rows.append({"id": f"T{len(rows)+1:02}", "case": name, "expected": expected,
                 "actual": actual, "detail": detail, "status": "PASS"})


def run(path, case, status=200):
    return request("POST", path + ":runWhisp", status, headers={"X-Whisp-Scenario": case})


def saved(path):
    return request("GET", path)["metadata_"]


def verify():
    spec = request("GET", "/openapi.json")
    assert spec == json.loads(Path("local/openapi.json").read_text())
    assert client.get("/docs").status_code == 200
    statuses.clear()
    for i, shape in enumerate(samples, 1):
        site = request("POST", root, 201, json={"name": f"Mock test {i}", "type": "plot"})
        path = root + site["site_id"]
        created.append(path)
        request("POST", path + ":updateGeometry", json={**source, "geometry": shape})
        geo = request("POST", path + ":attachGeoId")
        assert UUID(geo["identifier_value"]).version == 8
        report = run(path, f"T0{i}")
        assert saved(path)["whisp"] == report
        assert report["site_id"] == site["site_id"] and report["geoid"] == geo["identifier_value"]
        assert report["input_geometry"] == shape and report["scenario_id"] == f"T0{i}"
        assert report["is_simulated"] is True and report["execution_mode"] == "mock"
        assert report["provider_version"] == "mock-v1" and report["validation_status"] == "passed"
        assert datetime.fromisoformat(report["analysis_date"]).tzinfo
        props = report["result"]["data"]["features"][0]["properties"]
        assert props["simulation"] and props["risk_pcrop"] == ("high" if i == 2 else "low")
        reports.append(report)
        record(["North", "South", "Polygon"][i-1], 200, geo["identifier_value"])
    assert len({r["geoid"] for r in reports}) == 3
    a, b, c = created
    request("POST", a+":updateGeometry", 422, json={**source, "geometry":{"type":"Point","coordinates":[0,91]}})
    assert saved(a)["whisp"] == reports[0]
    record("Invalid latitude", 422, "Report unchanged")
    blank = request("POST", root, 201, json={"name":"No ID", "type":"plot"})
    created.append(root + blank["site_id"])
    request("POST", created[-1]+":updateGeometry", json={**source, "geometry": samples[0]})
    statuses.clear()
    error = run(created[-1], "T05", 409)
    record("Missing GeoID", 409, error["errors"][0]["problem"])
    for case, name, status, reason in [
        ("T06","Invalid key",503,"Provider HTTP 401"), ("T07","Unavailable",503,"Provider HTTP 503"),
        ("T08","Timeout",504,"Provider timeout"), ("T09","Quota",503,"Provider HTTP 429"),
        ("T10","Incomplete result",502,"Expected one completed WHISP feature"),
        ("T11","Wrong geometry",502,"Provider geometry does not match Site")]:
        error = run(a, case, status)
        assert error["errors"][0]["problem"] == reason
        assert saved(a)["whisp"] == reports[0]
        record(name, status, reason)
    first = run(a, "T12")
    second = run(a, "T12")
    assert first["result"] == second["result"] and saved(a)["whisp"] == second
    record("Repeat",200,"Equivalent result, latest persisted")
    request("POST", c+":updateGeometry", json={**source,"geometry": samples[1]})
    assert not {"geoid","whisp"}.intersection(saved(c))
    record("Changed geometry",200,"GeoID and report invalidated")
    before = command("docker","inspect","--format","{{.State.StartedAt}}","diasca-postgres")
    command("docker","compose","stop")
    command("docker","compose","up","-d","--no-build","--wait")
    after = command("docker","inspect","--format","{{.State.StartedAt}}","diasca-postgres")
    assert after != before and saved(a)["whisp"] == second and saved(b)["whisp"] == reports[1]
    record("Restart",200,"PostgreSQL restarted, reports identical")
    error = run(a, "T15", 502)
    assert error["errors"][0]["problem"] == "Provider HTTP 500" and saved(a)["whisp"] == second
    record("Failed refresh",502,"Provider HTTP 500, last valid report retained")


if __name__ == "__main__":
    revision = command("git","rev-parse","HEAD")
    assert command("docker","compose","exec","-T","app","printenv","WHISP_MODE") == "mock"
    try:
        verify()
    finally:
        for path in reversed(created):
            request("DELETE", path, 204)
        client.close()
    assert len(rows) == 15
    output = Path("example/evidence")
    output.mkdir(exist_ok=True)
    for name, data in [("api-test-results", rows), ("whisp-simulation-results", reports),
                       ("geoid-results", [{k:r[k] for k in ("site_id","input_geometry","geoid")} for r in reports])]:
        payload = {"commit": revision, "utc": datetime.now(timezone.utc).isoformat(),
                   "geoid":"local FAO", "whisp":"simulation only", "records":data}
        (output / (name+".json")).write_text(json.dumps(payload, indent=2)+"\n", encoding="utf-8")
    print("PASS T01-T15 including restart and cleanup")
