"""Default uses the real local GeoID and an explicit WHISP test double."""
import argparse
import asyncio
import os
from datetime import datetime
from unittest.mock import patch
from uuid import UUID, uuid4

import httpx

from app.main import app
from local import providers

shape = {"type": "Polygon", "coordinates": [[[-1.21, 6.12], [-1.209, 6.12],
         [-1.209, 6.121], [-1.21, 6.121], [-1.21, 6.12]]]}
source = {"source_system": "sample", "authority_type": "simulation"}
base = "/v2/sites/"


async def run(live):
    if live and (os.getenv("WHISP_MODE") != "live" or not os.getenv("WHISP_API_KEY")):
        raise SystemExit("Require WHISP_MODE=live and WHISP_API_KEY in app container")
    transport = None if live else httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", transport=transport,
                                 trust_env=False, timeout=180) as client:
        async def call(method, route, status=200, **args):
            response = await client.request(method, route, **args)
            assert response.status_code == status, (route, response.status_code, response.text[:250])
            if status == 204:
                return
            body = response.json()
            if status >= 400:
                assert all(body["errors"][0][k] for k in ("field", "problem", "correction"))
            return body

        await call("POST", base, 422, json={"type": "plot"})
        await call("POST", base, 409, json={"type": "plot", "name": "Bad", "parent_id": str(uuid4())})
        site = await call("POST", base, 201, json={"type": "plot", "name": "Synthetic polygon"})
        path = base + site["site_id"]
        try:
            await call("PUT", path, json={"type": "plot", "name": "Synthetic polygon updated"})
            await call("POST", path+":updateGeometry", 422, json={**source, "geometry":
                       {"type":"Point", "coordinates":[0, 100]}})
            assert (await call("GET", path))["geometry"] is None
            await call("POST", path+":updateGeometry", json={**source, "geometry": shape})
            geo = await call("POST", path+":attachGeoId")
            assert UUID(geo["identifier_value"]).version == 8
            assert geo == await call("POST", path+":attachGeoId")
            print("Site", path, "GeoID", geo["identifier_value"])
            if live:
                report = await call("POST", path+":runWhisp")
            else:
                with patch.dict(os.environ, {"WHISP_API_KEY":"", "WHISP_MODE":"live","WHISP_API_URL":""}):
                    await call("POST", path+":runWhisp", 503)
                reply = {"code": "analysis_completed", "data": {"type": "FeatureCollection",
                         "features": [{"type": "Feature", "properties": {"test_only": True, "simulation": True},
                                       "geometry": {"type":"Point","coordinates":[0,0]}}]}}
                with patch.dict(os.environ, {"WHISP_API_KEY":"test","WHISP_MODE":"mock","WHISP_API_URL":""}), patch.object(
                        providers, "post", return_value=reply) as mock:
                    await call("POST", path+":runWhisp", 502)
                    assert "whisp" not in (await call("GET", path))["metadata_"]
                    reply["data"]["features"][0]["geometry"] = shape
                    report = await call("POST", path+":runWhisp")
                    assert mock.call_args.args[1]["features"][0]["geometry"] == shape
            saved = (await call("GET", path))["metadata_"]["whisp"]
            assert saved == report and saved["site_id"] == site["site_id"]
            assert saved["input_geometry"] == shape and saved["geoid"] == geo["identifier_value"]
            assert datetime.fromisoformat(saved["analysis_date"]).tzinfo
            if not live:
                await call("POST", path+":updateGeometry", json={**source, "geometry":
                           {"type":"Point","coordinates":[0,0]}})
                assert not (await call("GET", path))["metadata_"]
            print("PASS", "live WHISP" if live else "WHISP test double only")
        finally:
            if not live:
                await call("DELETE", path, 204)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Send synthetic geometry to WHISP and retain Site")
    asyncio.run(run(parser.parse_args().live))
