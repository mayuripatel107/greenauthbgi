from datetime import UTC, datetime

from app.schemas.solar import SolarReading, SolarSummary


class SolarService:
    async def summary(self, site_id: str) -> SolarSummary:
        return SolarSummary(site_id=site_id, total_kwh_today=0.0, peak_kw=0.0)

    async def record_reading(self, body: SolarReading) -> SolarReading:
        _ = datetime.now(UTC).isoformat()
        return body
