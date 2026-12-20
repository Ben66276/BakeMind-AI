from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.api.v1.analytics import router as analytics_router
from app.core.database import get_db
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.decisions import router as decisions_router
from app.api.v1.assistant import router as assistant_router

app = FastAPI(
    title="BakeMind AI",
    description="烘焙连锁企业智能经营决策助手",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    analytics_router,
    prefix="/api/v1"
)

app.include_router(
    decisions_router,
    prefix="/api/v1"
)

app.include_router(
    assistant_router,
    prefix="/api/v1"
)

@app.get("/")
def root():
    return {
        "message": "Welcome to BakeMind AI",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "BakeMind AI Backend"
    }


@app.get("/health/db")
def database_health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "connected",
            "message": "MySQL connection successful"
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="MySQL connection failed"
        )