"""Insert missing sample sites in the isolated local database only."""
import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, text
from sqlalchemy.dialects.postgresql import insert

from app.database import engine
from app.models import Site



async def seed():
    async with engine.begin() as conn:
        target = (await conn.execute(text("select current_database(), current_schema(), current_user"))).one()
        if tuple(target) != ("diasca_node", "diasca", "diasca_app"):
            raise RuntimeError("Unexpected local database")
        for plot in json.loads(Path("example/plots.json").read_text()):
            point = (plot["longitude"], plot["latitude"])
            values = dict(plot, site_id=UUID(plot["site_id"]), type="plot",
                          geometry=func.ST_SetSRID(func.ST_MakePoint(*point), 4326))
            await conn.execute(insert(Site).values(**values).on_conflict_do_nothing(index_elements=["site_id"]))
    await engine.dispose()


asyncio.run(seed())
