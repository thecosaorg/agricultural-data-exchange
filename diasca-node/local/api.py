"""Database-backed routes for the isolated Docker environment."""
import json
from uuid import UUID

from fastapi import APIRouter, Header, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pydantic import ConfigDict
from app.models.site import SiteBase
from app import models
from app.database import get_session
from app.schemas.operations import UpdateGeometryRequest, ValidateGeometryRequest
from local import providers
from local.errors import Failure

router = APIRouter(responses={code: {"model": Failure} for code in (404, 409, 422, 502, 503, 504)})


@router.get("/ready")
async def ready(db: AsyncSession = Depends(get_session)):
    await db.execute(select(models.Site.site_id).limit(1))
    return {"status": "ready"}


async def fetch(db, model, key):
    row = await db.get(model, key)
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


async def save(db):
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        constraint = getattr(exc.orig.__cause__, "constraint_name", None)
        raise HTTPException(409, f"Invalid reference or duplicate: {constraint or 'record'}") from None


async def display(db, row):
    data = row.model_dump(exclude={"geometry"})
    if isinstance(row, models.Site):
        geo = await db.scalar(select(func.ST_AsGeoJSON(row.geometry, 15))) if row.geometry is not None else None
        data["geometry"] = json.loads(geo) if geo else None
    return data


class SiteInput(SiteBase):
    model_config = ConfigDict(extra="forbid", json_schema_extra={
        "examples": [{"name": "Synthetic polygon", "type": "plot"}]
    })


def register(path, model):
    routes = APIRouter(prefix="/v2/" + path, tags=[path])
    payload = SiteInput if model is models.Site else model.__bases__[0]

    @routes.get("/")
    async def listing(offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                      db: AsyncSession = Depends(get_session)):
        total = await db.scalar(select(func.count()).select_from(model))
        rows = await db.scalars(select(model).order_by(*model.__table__.primary_key).offset(offset).limit(limit))
        return {"items": [await display(db, r) for r in rows], "total": total, "offset": offset, "limit": limit}

    @routes.get("/{key}")
    async def read(key: UUID, db: AsyncSession = Depends(get_session)):
        return await display(db, await fetch(db, model, key))

    @routes.post("/", status_code=201)
    async def create(body: payload, db: AsyncSession = Depends(get_session)):
        if model is models.Site:
            validate_site(body)
        row = model.model_validate(body)
        db.add(row)
        await save(db)
        return await display(db, row)

    @routes.put("/{key}")
    async def replace(key: UUID, body: payload, db: AsyncSession = Depends(get_session)):
        row = await locked_site(db, key) if model is models.Site else await fetch(db, model, key)
        if model is models.Site and (row.latitude, row.longitude) != (body.latitude, body.longitude):
            raise HTTPException(409, "Register a new site for changed coordinates")
        values = body.model_dump()
        if model is models.Site:
            validate_site(body)
            values["metadata_"] = {**(row.metadata_ or {}), **(body.metadata_ or {})}
        row.sqlmodel_update(values)
        await save(db)
        return await display(db, row)

    @routes.delete("/{key}", status_code=204)
    async def remove(key: UUID, db: AsyncSession = Depends(get_session)):
        await db.delete(await fetch(db, model, key))
        await save(db)

    router.include_router(routes)


for path, model in {
    "people": models.Person, "enterprises": models.Enterprise, "lots": models.Lot,
    "transactions": models.Transaction, "claims": models.Claim, "evidence": models.Evidence,
    "relationships": models.Relationship, "lot-lineage": models.LotLineage, "sites": models.Site,
}.items():
    register(path, model)


def validate_site(body):
    if not body.name.strip() or (body.latitude is not None and not -90 <= body.latitude <= 90) or (
            body.longitude is not None and not -180 <= body.longitude <= 180):
        raise HTTPException(422, "Check name, latitude and longitude")
    if {"geoid", "whisp"}.intersection(body.metadata_ or {}):
        raise HTTPException(422, "Provider metadata is read-only")


async def locked_site(db, key):
    site = await db.get(models.Site, key, with_for_update=True)
    if site is None:
        raise HTTPException(404, "Unknown Site")
    return site


async def shape_for(db, site):
    if site.geometry is None:
        raise HTTPException(409, "Set Site geometry with updateGeometry first")
    return (await display(db, site))["geometry"]


@router.post("/v2/sites/{key}:attachGeoId")
async def attach(key: UUID, db: AsyncSession = Depends(get_session)):
    """Mint a local FAO GeoID from the stored geometry. Repeat calls return the same ID."""
    site = await locked_site(db, key)
    geo = await providers.mint(key, await shape_for(db, site))
    metadata = dict(site.metadata_ or {})
    if metadata.get("geoid") != geo:
        metadata.pop("whisp", None)
    site.metadata_ = {**metadata, "geoid": geo}
    await save(db)
    return geo


@router.post("/v2/sites/{key}:runWhisp")
async def whisp(key: UUID, db: AsyncSession = Depends(get_session),
                x_whisp_scenario: str | None = Header(None, pattern=r"^T(0[1-9]|1[0-5])$")):
    """Run configured WHISP provider. Docker defaults to mock. Scenario headers require mock mode."""
    site = await locked_site(db, key)
    geo = (site.metadata_ or {}).get("geoid") or {}
    if geo.get("identifier_type") != "fao_geoid":
        raise HTTPException(409, "Call attachGeoId first")
    report = await providers.analyse(key, await shape_for(db, site), geo["identifier_value"], x_whisp_scenario)
    result_shape = report["result"]["data"]["features"][0]["geometry"]
    if not await db.scalar(select(func.ST_Equals(site.geometry, await geometry(db, result_shape)))):
        raise HTTPException(502, "Provider geometry does not match Site")
    site.metadata_ = {**site.metadata_, "whisp": report}
    await save(db)
    return report


async def geometry(db, data):
    if not isinstance(data, dict) or data.get("type") not in ("Point", "Polygon", "MultiPolygon"):
        raise HTTPException(422, "Expected Point, Polygon or MultiPolygon")
    geom = func.ST_GeomFromGeoJSON(json.dumps(data))
    try:
        valid = await db.scalar(select(func.ST_IsValid(geom) & ~func.ST_IsEmpty(geom)
                                       & (func.ST_SRID(geom) == 4326)
                                       & (func.ST_NDims(geom) == 2)
                                       & func.ST_CoveredBy(geom, func.ST_MakeEnvelope(-180, -90, 180, 90, 4326))))
    except DBAPIError:
        await db.rollback()
        valid = False
    if not valid:
        raise HTTPException(422, "Expected valid 2D WGS84 GeoJSON")
    return geom


@router.post("/v2/sites/{key}:validateGeometry")
async def validate(key: UUID, body: ValidateGeometryRequest, db: AsyncSession = Depends(get_session)):
    await fetch(db, models.Site, key)
    await geometry(db, body.geometry)
    return {"is_valid": True}


@router.post("/v2/sites/{key}:updateGeometry")
async def update(key: UUID, body: UpdateGeometryRequest, db: AsyncSession = Depends(get_session)):
    site = await locked_site(db, key)
    site.geometry = await geometry(db, body.geometry)
    site.metadata_ = {k: v for k, v in (site.metadata_ or {}).items() if k not in ("geoid", "whisp")}
    await save(db)
    await db.refresh(site)
    return await display(db, site)
