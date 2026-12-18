"""Fresh local PostGIS baseline from the Node models."""
from alembic import op
from sqlmodel import SQLModel
import app.models

revision = "local_001"
down_revision = None


def upgrade():
    connection = op.get_bind()
    if connection.exec_driver_sql("SELECT current_schema()").scalar() != "diasca":
        raise RuntimeError("Expected diasca schema")
    SQLModel.metadata.create_all(connection, checkfirst=False)


def downgrade():
    raise RuntimeError("Local baseline cannot be downgraded")
