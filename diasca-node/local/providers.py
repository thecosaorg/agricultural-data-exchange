"""One geometry per call. Provider bodies and credentials never enter error messages."""
import os
from datetime import UTC, datetime
from uuid import UUID

import httpx
from fastapi import HTTPException


async def post(url, payload, headers=None):
    try:
        async with httpx.AsyncClient(timeout=0.5 if headers and headers.get("X-Scenario") == "T08" else 150, trust_env=False) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        raise HTTPException(504, "Provider timeout") from None
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise HTTPException(503 if status in (401, 403, 429, 503) else 502,
                            f"Provider HTTP {status}") from None
    except httpx.HTTPError:
        raise HTTPException(503, "Provider connection failed") from None
    except ValueError:
        raise HTTPException(502, "Provider returned invalid JSON") from None


async def mint(key, shape):
    response = await post("http://geoid:8000/items", {
        "type": "Feature", "id": str(key), "geometry": shape, "properties": {}})
    try:
        code = str(UUID(response["geoid"]))
    except (KeyError, TypeError, AttributeError, ValueError):
        raise HTTPException(502, "Invalid GeoID response") from None
    return {"identifier_value": code, "identifier_type": "fao_geoid",
            "source_system": "un-fao/fao-geoid", "version": "bcafeb55037eced0b3d6cace10f9658332bf976d"}


MOCK = "http://whisp-mock:8000/api/submit/geojson"
LIVE = "https://whisp.openforis.org/api/submit/geojson"


async def analyse(key, shape, code, scenario=None):
    mode = os.getenv("WHISP_MODE", "mock")
    if mode not in ("mock", "live"):
        raise HTTPException(503, "Configure WHISP_MODE as mock or live")
    simulated = mode == "mock"
    url = MOCK if simulated else LIVE
    if os.getenv("WHISP_API_URL") not in (None, "", url):
        raise HTTPException(503, "URL does not match WHISP mode")
    if simulated:
        headers = {"X-API-KEY": "wrong" if scenario == "T06" else "simulation-only",
                   "X-Scenario": scenario or "normal"}
    else:
        if scenario:
            raise HTTPException(409, "Test scenarios require mock mode")
        secret = os.getenv("WHISP_API_KEY")
        if not secret:
            raise HTTPException(503, "WHISP_API_KEY missing")
        headers = {"X-API-KEY": secret}
    payload = {"type": "FeatureCollection", "analysisOptions": {"async": False},
               "features": [{"type": "Feature", "geometry": shape, "properties": {}}]}
    result = await post(url, payload, headers)
    try:
        data = result["data"]
        features = data["features"]
        if (result["code"] != "analysis_completed" or data["type"] != "FeatureCollection"
                or len(features) != 1 or not isinstance(features[0]["properties"], dict)
                or not features[0]["properties"] or not features[0]["geometry"]):
            raise ValueError
    except (KeyError, TypeError, ValueError, IndexError):
        raise HTTPException(502, "Expected one completed WHISP feature") from None
    props = features[0]["properties"]
    if props.get("simulation", False) is not simulated:
        raise HTTPException(502, "Provider simulation flag mismatch")
    return {"provider": "WHISP", "execution_mode": mode, "is_simulated": simulated,
            "scenario_id": (scenario or "normal") if simulated else None,
            "provider_version": "mock-v1" if simulated else props.get("whisp_version"),
            "validation_status": "passed",
            "site_id": str(key), "geoid": code, "input_geometry": shape,
            "analysis_date": datetime.now(UTC).isoformat(), "source_system": url,
            "processing_metadata": features[0]["properties"].get("whisp_processing_metadata"),
            "result": result}
