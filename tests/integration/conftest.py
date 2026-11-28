"""Backend API tests use in-memory repositories: never write to a developer database."""

import os

os.environ.pop("DATABASE_URL", None)
