from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import CurrentUser, get_db
from app.schemas.solar import SolarReading, SolarSummary
from app.solar.service import SolarService

router = APIRouter()


@router.get("/summary", response_model=SolarSummary)
async def solar_summary(
    current_user: CurrentUser,
    site_id: str = Query(..., min_length=1, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> SolarSummary:
    _ = db
    return await SolarService().summary(site_id)


@router.post("/reading", response_model=SolarReading)
async def record_reading(
    body: SolarReading,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> SolarReading:
    _ = current_user, db
    return await SolarService().record_reading(body)
