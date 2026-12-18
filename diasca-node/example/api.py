"""Opt-in example routes. No external calls or database writes."""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.main import app as node
from app.models.site import SiteBase
from app.schemas.operations import AttachGeoIdRequest

# Synthetic replay records keyed by GeoJSON point (longitude, latitude).
GEOIDS = {(-1.21, 6.12): "DEMO-N", (-1.22, 6.11): "DEMO-S"}
WHISP = {(-1.21, 6.12): 12, (-1.22, 6.11): 78}


class Plot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    site_id: UUID
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    longitude: float = Field(ge=-180, le=180, strict=True)
    latitude: float = Field(ge=-90, le=90, strict=True)


def example_routes():
    router = APIRouter(prefix="/example/v2/sites", tags=["Synthetic plots"])
    plots: dict[UUID, Plot] = {}
    identifiers: dict[UUID, AttachGeoIdRequest] = {}
    reports = {}

    def lookup(site_id: UUID):
        if site_id not in plots:
            raise HTTPException(404, "Unknown plot")
        return plots[site_id]

    @router.get("/{site_id}")
    async def read(site_id: UUID):
        plot = lookup(site_id)
        site = SiteBase(type="plot", **plot.model_dump(exclude={"site_id"}))
        return {"site_id": site_id, **site.model_dump(exclude_none=True),
                "geoid": identifiers.get(site_id), "whisp": reports.get(site_id)}

    @router.put("/{site_id}")
    async def register(site_id: UUID, plot: Plot):
        if site_id != plot.site_id:
            raise HTTPException(422, "Site IDs differ")
        if site_id in plots and plots[site_id] != plot:
            raise HTTPException(409, "Changing an existing plot would invalidate evidence")
        if any(p.site_id != site_id and (p.longitude, p.latitude) == (plot.longitude, plot.latitude)
               for p in plots.values()):
            raise HTTPException(409, "Point already registered")
        plots[site_id] = plot
        return await read(site_id)

    @router.post("/{site_id}:attachGeoId")
    async def attach(site_id: UUID):
        plot = lookup(site_id)
        value = GEOIDS.get((plot.longitude, plot.latitude))
        if not value:
            raise HTTPException(422, "No synthetic GeoID for this point")
        identifiers[site_id] = AttachGeoIdRequest(
            identifier_type="demo_geoid", identifier_value=value,
            source_system="synthetic-geoid-v1", authority_type="simulation")
        return identifiers[site_id]

    @router.post("/{site_id}:runWhisp")
    async def analyse(site_id: UUID):
        plot = lookup(site_id)
        if site_id not in identifiers:
            raise HTTPException(409, "Attach GeoID first")
        point = (plot.longitude, plot.latitude)
        if point not in WHISP:
            raise HTTPException(422, "No synthetic WHISP record")
        reports[site_id] = {"source_system": "synthetic-whisp-v1", "site_id": site_id,
                            "geoid": identifiers[site_id].identifier_value,
                            "point": point, "demo_tree_cover_pct": WHISP[point]}
        return reports[site_id]

    return router


app = FastAPI(title="DIASCA Node | Synthetic plots")
app.include_router(example_routes())
app.mount("/", node)
