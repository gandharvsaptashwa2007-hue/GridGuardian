"""
GridGuardian FastAPI Main Application.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.config import settings
from apps.api.routes import health, forecasts, counties, replays, evaluation

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Explainable and Calibrated Short-Term Power-Outage Risk Forecasting API",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable CORS (configured via CORS_ALLOW_ORIGINS environment variable)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include route modules
app.include_router(health.router)
app.include_router(forecasts.router)
app.include_router(counties.router)
app.include_router(replays.router)
app.include_router(evaluation.router)



@app.get("/")
def root():
    return {
        "message": "Welcome to GridGuardian API",
        "docs": "/docs",
        "health": "/health",
        "ready": "/ready",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("apps.api.main:app", host=settings.host, port=settings.port, reload=settings.debug)
