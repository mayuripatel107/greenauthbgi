from pydantic import BaseModel, Field


class SolarReading(BaseModel):
    site_id: str
    kw_produced: float = Field(..., ge=0)
    timestamp_iso: str


class SolarSummary(BaseModel):
    site_id: str
    total_kwh_today: float = Field(..., ge=0)
    peak_kw: float = Field(..., ge=0)
