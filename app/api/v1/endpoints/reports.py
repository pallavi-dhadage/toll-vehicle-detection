"""Daily Excel traffic report download endpoint."""

import io
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.report_service import generate_daily_excel_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/daily")
def download_daily_report(
    target_date: Optional[date] = Query(default=None),
    camera_key: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Download a daily traffic report as an Excel (.xlsx) workbook."""
    resolved_date = target_date or datetime.now(timezone.utc).date()
    xlsx_bytes = generate_daily_excel_report(
        db=db, target_date=resolved_date, camera_key=camera_key
    )
    filename = f"traffic_report_{resolved_date.isoformat()}.xlsx"
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
