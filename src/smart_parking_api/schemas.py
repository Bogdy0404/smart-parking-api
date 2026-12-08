import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalize_plate(value: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9]", "", value.upper())
    if len(cleaned) < 4:
        raise ValueError("Numărul de înmatriculare trebuie să aibă cel puțin 4 caractere.")
    return cleaned


class PlateRequest(BaseModel):
    plate_number: str = Field(..., examples=["B 123 ABC"])

    @field_validator("plate_number")
    @classmethod
    def validate_plate(cls, value: str) -> str:
        return normalize_plate(value)


class WhitelistCreate(PlateRequest):
    owner_name: str = Field(..., min_length=2, max_length=100, examples=["Andrei Popescu"])


class WhitelistResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plate_number: str
    owner_name: str
    created_at: datetime


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plate_number: str
    entry_time: datetime
    exit_time: datetime | None
    is_whitelisted: bool
    fee_ron: float | None


class ExitResponse(SessionResponse):
    duration_minutes: int


class ParkingStatusResponse(BaseModel):
    total_spots: int
    occupied_spots: int
    available_spots: int
    active_plates: list[str]
