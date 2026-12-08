from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from smart_parking_api.config import settings
from smart_parking_api.database import Base, engine, get_db
from smart_parking_api.models import ParkingSession, WhitelistEntry
from smart_parking_api.schemas import (
    ExitResponse,
    ParkingStatusResponse,
    PlateRequest,
    SessionResponse,
    WhitelistCreate,
    WhitelistResponse,
    normalize_plate,
)
from smart_parking_api.service import register_entry, register_exit

DbSession = Annotated[Session, Depends(get_db)]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Smart Parking API",
    version="0.2.0",
    description="API pentru gestionarea accesului, locurilor și tarifelor într-o parcare.",
    lifespan=lifespan,
)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/parking/status", response_model=ParkingStatusResponse, tags=["Parking"])
def parking_status(db: DbSession) -> ParkingStatusResponse:
    active_plates = list(
        db.scalars(
            select(ParkingSession.plate_number)
            .where(ParkingSession.exit_time.is_(None))
            .order_by(ParkingSession.entry_time)
        )
    )
    occupied = len(active_plates)
    return ParkingStatusResponse(
        total_spots=settings.total_spots,
        occupied_spots=occupied,
        available_spots=max(0, settings.total_spots - occupied),
        active_plates=active_plates,
    )


@app.post(
    "/parking/entry",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Parking"],
)
def vehicle_entry(payload: PlateRequest, db: DbSession) -> ParkingSession:
    return register_entry(db, payload.plate_number, settings)


@app.post("/parking/exit", response_model=ExitResponse, tags=["Parking"])
def vehicle_exit(payload: PlateRequest, db: DbSession) -> ExitResponse:
    session, duration_minutes = register_exit(db, payload.plate_number, settings)
    return ExitResponse(
        id=session.id,
        plate_number=session.plate_number,
        entry_time=session.entry_time,
        exit_time=session.exit_time,
        is_whitelisted=session.is_whitelisted,
        fee_ron=session.fee_ron,
        duration_minutes=duration_minutes,
    )


@app.get("/parking/sessions", response_model=list[SessionResponse], tags=["Parking"])
def list_sessions(
    db: DbSession, active_only: bool = False, limit: int = 50
) -> list[ParkingSession]:
    stmt = select(ParkingSession).order_by(ParkingSession.entry_time.desc()).limit(limit)
    if active_only:
        stmt = stmt.where(ParkingSession.exit_time.is_(None))
    return list(db.scalars(stmt))


@app.post(
    "/whitelist",
    response_model=WhitelistResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Whitelist"],
)
def add_whitelist(payload: WhitelistCreate, db: DbSession) -> WhitelistEntry:
    existing = db.scalar(
        select(WhitelistEntry).where(
            WhitelistEntry.plate_number == payload.plate_number
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Numărul {payload.plate_number} este deja în whitelist.",
        )

    entry = WhitelistEntry(
        plate_number=payload.plate_number, owner_name=payload.owner_name
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@app.get("/whitelist", response_model=list[WhitelistResponse], tags=["Whitelist"])
def list_whitelist(db: DbSession) -> list[WhitelistEntry]:
    return list(db.scalars(select(WhitelistEntry).order_by(WhitelistEntry.plate_number)))


@app.delete(
    "/whitelist/{plate_number}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Whitelist"],
)
def remove_whitelist(plate_number: str, db: DbSession) -> Response:
    try:
        normalized = normalize_plate(plate_number)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    entry = db.scalar(
        select(WhitelistEntry).where(WhitelistEntry.plate_number == normalized)
    )
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Numărul {normalized} nu există în whitelist.",
        )

    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
