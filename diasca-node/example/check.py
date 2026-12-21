import asyncio
import json
from pathlib import Path
from unittest import TestCase
from uuid import UUID

from httpx import ASGITransport, AsyncClient

from .api import app
from .living_income import HouseholdYear


async def check():
    test = TestCase()
    plots = json.loads(Path(__file__).with_name("plots.json").read_text())
    root = "/example/v2/sites/"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://local") as client:
        async def call(method, path, status=200, **kwargs):
            result = await client.request(method, path, **kwargs)
            test.assertEqual(result.status_code, status, f"{method} {path}: {result.text}")
            return result.json()

        test.assertEqual(await call("GET", "/ready"), {"status": "ready"})
        missing = root + str(UUID(int=0))
        await call("GET", missing, 404)
        await call("POST", missing + ":attachGeoId", 404)
        first = {}
        for run in (1, 2):
            for plot, expected in zip(plots, [("DEMO-N", 12), ("DEMO-S", 78)], strict=True):
                path = root + plot["site_id"]
                await call("PUT", path, 422, json={**plot, "latitude": 91})
                await call("PUT", path, json=plot)
                if run == 1:
                    await call("POST", path + ":runWhisp", 409)
                geo = await call("POST", path + ":attachGeoId")
                report = await call("POST", path + ":runWhisp")
                test.assertEqual(geo["identifier_value"], expected[0])
                test.assertEqual(report, {"site_id": plot["site_id"], "geoid": expected[0],
                                          "point": [plot["longitude"], plot["latitude"]],
                                          "source_system": "synthetic-whisp-v1",
                                          "demo_tree_cover_pct": expected[1]})
                await call("PUT", path, 409, json={**plot, "longitude": 0})
                site = await call("GET", path)
                test.assertEqual(site["type"], "plot")
                test.assertEqual(site["geoid"], geo)
                test.assertEqual(site["whisp"], report)
                test.assertEqual(site, first.setdefault(path, site))
                print(run, site["name"], report["geoid"], report["demo_tree_cover_pct"])
        unknown = {**plots[0], "site_id": str(UUID(int=0))}
        await call("PUT", missing, 409, json=unknown)
        await call("PUT", missing, json={**unknown, "longitude": 0})
        await call("POST", missing + ":attachGeoId", 422)
        test.assertIsNone((await call("GET", missing))["whisp"])
        with test.assertRaises(ValueError):
            HouseholdYear(household_token="demo", year=2025, region="sample", currency="USD",
                          annual_net_income=100, annual_benchmark=0, benchmark_reference="demo")
        print("PASS")


if __name__ == "__main__":
    asyncio.run(check())
