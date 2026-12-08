import math
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from smart_parking_api.config import Settings
from smart_parking_api.models import ParkingSession, WhitelistEntry


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def calculate_fee(
    entry_time: datetime,
    exit_time: datetime,
    *,
    is_whitelisted: bool,
    hourly_rate_ron: float,
    grace_period_minutes: int,
) -> tuple[int, float]:
    """Returnează (durata_in_minute, tarif_ron)."""
    delta = _ensure_utc(exit_time) - _ensure_utc(entry_time)
    duration_minutes = max(0, math.ceil(delta.total_seconds() / 60))

    if is_whitelisted or duration_minutes <= grace_period_minutes:
        return duration_minutes, 0.0

    billable_hours = math.ceil(duration_minutes / 60)
    return duration_minutes, round(billable_hours * hourly_rate_ron, 2)


def get_active_session(db: Session, plate_number: str) -> ParkingSession | None:
    stmt = select(ParkingSession).where(
        ParkingSession.plate_number == plate_number,
        ParkingSession.exit_time.is_(None),
    )
    return db.scalar(stmt)


def is_plate_whitelisted(db: Session, plate_number: str) -> bool:
    stmt = select(WhitelistEntry.id).where(WhitelistEntry.plate_number == plate_number)
    return db.scalar(stmt) is not None


def register_entry(
    db: Session, plate_number: str, cfg: Settings
) -> ParkingSession:
    if get_active_session(db, plate_number) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vehiculul {plate_number} se află deja în parcare.",
        )

    occupied = (
        db.scalar(
            select(func.count(ParkingSession.id)).where(
                ParkingSession.exit_time.is_(None)
            )
        )
        or 0
    )
    if occupied >= cfg.total_spots:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Parcarea este plină.",
        )

    session = ParkingSession(
        plate_number=plate_number,
        entry_time=datetime.now(UTC),
        is_whitelisted=is_plate_whitelisted(db, plate_number),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def register_exit(
    db: Session, plate_number: str, cfg: Settings
) -> tuple[ParkingSession, int]:
    session = get_active_session(db, plate_number)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Nu există o sesiune activă pentru vehiculul {plate_number}.",
        )

    now = datetime.now(UTC)
    duration_minutes, fee = calculate_fee(
        session.entry_time,
        now,
        is_whitelisted=session.is_whitelisted,
        hourly_rate_ron=cfg.hourly_rate_ron,
        grace_period_minutes=cfg.grace_period_minutes,
    )

    session.exit_time = now
    session.fee_ron = fee
    db.commit()
    db.refresh(session)
    return session, duration_minutes
