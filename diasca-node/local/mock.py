"""Isolated WHISP subset. No upstream calls, state or real API keys."""
import asyncio
from fastapi import FastAPI, Header, HTTPException

app = FastAPI(title="WHISP synthetic simulator", version="mock-v1")


@app.get("/health")
def health():
    return {"mode": "mock"}


@app.post("/api/submit/geojson")
async def submit(body: dict, x_api_key: str = Header(""), x_scenario: str = Header("normal")):
    if x_api_key != "simulation-only":
        raise HTTPException(401, "Unknown mock key")
    try:
        features = body["features"]
        feature = features[0]
        shape = feature["geometry"]
        valid = (body["type"] == "FeatureCollection" and len(features) == 1
                 and body["analysisOptions"]["async"] is False
                 and feature["type"] == "Feature" and feature["properties"] == {}
                 and shape["type"] in ("Point", "Polygon", "MultiPolygon")
                 and isinstance(shape["coordinates"], list) and shape["coordinates"])
    except (KeyError, TypeError, IndexError):
        valid = False
    if not valid:
        raise HTTPException(422, "Expected one synchronous GeoJSON feature")
    if x_scenario in ("T07", "T09", "T15"):
        raise HTTPException({"T07": 503, "T09": 429, "T15": 500}[x_scenario], "Simulated failure")
    if x_scenario == "T08":
        await asyncio.sleep(2)
    if x_scenario == "T10":
        return {"code": "analysis_completed", "data": {}}
    if x_scenario == "T11":
        shape = {"type": "Point", "coordinates": [10, 20]}
    props = {"simulation": True, "plotId": 1, "Unit": "ha", "scenario": x_scenario,
             "risk_pcrop": "high" if shape["coordinates"] == [-1.22, 6.11] else "low",
             "whisp_processing_metadata": {"version": "mock-v1"}}
    return {"code": "analysis_completed", "message": "Synthetic example only",
            "data": {"type": "FeatureCollection", "features": [
                {"type": "Feature", "geometry": shape, "properties": props}]}}
