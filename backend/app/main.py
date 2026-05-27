from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, avls, health, incidents, notices, scheduling

app = FastAPI(
    title="NCRTC Bus Management System",
    description="Capstone MVP - AVLS, Scheduling, IMS, CMS",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(avls.router)
app.include_router(scheduling.router)
app.include_router(incidents.router)
app.include_router(notices.router)
