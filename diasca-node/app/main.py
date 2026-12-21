import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="COSA Agricultural Data Exchange Reference API",
    description="Reference API for agricultural supply-chain data exchange.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[] if os.getenv("DIASCA_LOCAL_API") == "1" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if os.getenv("DIASCA_LOCAL_API") == "1":
    from local.errors import install
    install(app)
    from local.api import router as api_router
else:
    from app.routers import router as api_router
from app.admin import router as admin_router

app.include_router(api_router)
app.include_router(admin_router)
