"""Database-backed routes for the isolated Docker environment."""
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.database import get_session
from app.schemas.operations import AttachGeoIdRequest, UpdateGeometryRequest, ValidateGeometryRequest
from example.fixtures import GEOIDS, WHISP

router = APIRouter()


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
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Check references and unique fields") from None


async def display(db, row):
    data = row.model_dump(exclude={"geometry"})
    if isinstance(row, models.Site):
        geo = await db.scalar(select(func.ST_AsGeoJSON(row.geometry))) if row.geometry is not None else None
        data["geometry"] = json.loads(geo) if geo else None
    return data


def register(path, model):
    routes = APIRouter(prefix="/v2/" + path, tags=[path])
    payload = model.__bases__[0]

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
        row = model.model_validate(body)
        db.add(row)
        await save(db)
        return await display(db, row)

    @routes.put("/{key}")
    async def replace(key: UUID, body: payload, db: AsyncSession = Depends(get_session)):
        row = await fetch(db, model, key)
        if model is models.Site and (row.latitude, row.longitude) != (body.latitude, body.longitude):
            raise HTTPException(409, "Register a new site for changed coordinates")
        row.sqlmodel_update(body.model_dump())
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


@router.post("/v2/sites/{key}:attachGeoId")
async def attach(key: UUID, body: AttachGeoIdRequest, db: AsyncSession = Depends(get_session)):
    site = await fetch(db, models.Site, key)
    expected = GEOIDS.get((site.longitude, site.latitude))
    if not expected or body.identifier_value != expected or body.identifier_type != "demo_geoid":
        raise HTTPException(422, "Use a matching demo_geoid from the sample plots")
    site.metadata_ = {**(site.metadata_ or {}), "geoid": body.model_dump()}
    await save(db)
    return site.metadata_


@router.post("/v2/sites/{key}:runWhisp")
async def whisp(key: UUID, db: AsyncSession = Depends(get_session)):
    site = await fetch(db, models.Site, key)
    point = (site.longitude, site.latitude)
    geo = (site.metadata_ or {}).get("geoid")
    if point not in WHISP or not isinstance(geo, dict) or geo.get("identifier_value") != GEOIDS[point]:
        raise HTTPException(409, "Attach matching demo GeoID first")
    report = {"source_system": "synthetic-whisp-v1", "demo_tree_cover_pct": WHISP[point],
              "geoid": GEOIDS[point], "point": point}
    site.metadata_ = {**site.metadata_, "whisp": report}
    await save(db)
    return report


async def geometry(db, data):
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
    site = await fetch(db, models.Site, key)
    site.geometry = await geometry(db, body.geometry)
    site.metadata_ = {k: v for k, v in (site.metadata_ or {}).items() if k not in ("geoid", "whisp")}
    await save(db)
    await db.refresh(site)
    return await display(db, site)
