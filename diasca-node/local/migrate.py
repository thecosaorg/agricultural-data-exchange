from alembic import command
from alembic.config import Config

config = Config("alembic.ini")
config.set_main_option("version_locations", "local/versions")
command.upgrade(config, "head")
