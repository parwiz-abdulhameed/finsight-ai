import uuid
import re
from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, extract, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Notification, Receipt, User
from app.schemas import CategoryStat, MonthStat, NotificationOut, SummaryOut

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _done(user: User):
    return [Receipt.user_id == user.id, Receipt.status == "COMPLETED"]


def _month_start(d: date) -> date:
    return d.replace(day=1)


@router.get("/summary", response_model=SummaryOut)
async def summary(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    today = date.today()
    this_start = _month_start(today)
    prev_start = _month_start(this_start - timedelta(days=1))
    base = _done(user)
    this_total = (await db.execute(select(func.coalesce(func.sum(Receipt.total_amount), 0)).where(*base, Receipt.receipt_date >= this_start))).scalar_one()
    prev_total = (await db.execute(select(func.coalesce(func.sum(Receipt.total_amount), 0)).where(*base, Receipt.receipt_date >= prev_start, Receipt.receipt_date < this_start))).scalar_one()
    count = (await db.execute(select(func.count(Receipt.id)).where(*base))).scalar_one()
    processing = (await db.execute(select(func.count(Receipt.id)).where(Receipt.user_id == user.id, Receipt.status == "PROCESSING"))).scalar_one()
    top = (await db.execute(
        select(Receipt.category).where(*base, Receipt.receipt_date >= this_start)
        .group_by(Receipt.category).order_by(desc(func.sum(Receipt.total_amount))).limit(1)
    )).scalar_one_or_none()
    return SummaryOut(month_total=float(this_total), prev_month_total=float(prev_total), receipt_count=count, processing_count=processing, top_category=top)


@router.get("/categories", response_model=List[CategoryStat])
async def categories(date_from: Optional[date] = None, date_to: Optional[date] = None,
                     user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    conds = _done(user)
    if date_from:
        conds.append(Receipt.receipt_date >= date_from)
    if date_to:
        conds.append(Receipt.receipt_date <= date_to)
    rows = await db.execute(
        select(Receipt.category, func.sum(Receipt.total_amount).label("t"), func.count(Receipt.id))
        .where(*conds).group_by(Receipt.category).order_by(desc("t"))
    )
    return [CategoryStat(category=c or "DiÄŸer", total=float(t), count=n) for c, t, n in rows.all()]


@router.get("/monthly", response_model=List[MonthStat])
async def monthly(months: int = 6, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    months = max(1, min(months, 24))
    today = date.today()
    y, m = today.year, today.month - (months - 1)
    while m <= 0:
        m += 12
        y -= 1
    start = date(y, m, 1)
    yy = extract("year", Receipt.receipt_date).label("yy")
    mm = extract("month", Receipt.receipt_date).label("mm")
    rows = await db.execute(
        select(yy, mm, func.sum(Receipt.total_amount), func.count(Receipt.id))
        .where(*_done(user), Receipt.receipt_date >= start)
        .group_by(yy, mm)
    )
    data = {(int(yy), int(mm)): (float(t), n) for yy, mm, t, n in rows.all()}
    out: List[MonthStat] = []
    cy, cm = start.year, start.month
    for _ in range(months):  # bos aylari 0 ile doldur
        t, n = data.get((cy, cm), (0.0, 0))
        out.append(MonthStat(month=f"{cy}-{cm:02d}", total=t, count=n))
        cm += 1
        if cm > 12:
            cm, cy = 1, cy + 1
    return out


def _english_amount(value: str) -> str:
    """Convert a legacy Turkish or English formatted amount to English format."""
    try:
        value = value.strip()

        if "," in value and "." in value:
            if value.rfind(",") > value.rfind("."):
                value = value.replace(".", "").replace(",", ".")
            else:
                value = value.replace(",", "")
        elif "," in value:
            value = value.replace(",", ".") if len(value.split(",")[-1]) == 2 else value.replace(",", "")

        return f"{float(value):,.2f}"
    except (ValueError, TypeError):
        return value


def _english_notification(note: Notification) -> dict:
    """Translate legacy spending alerts without modifying database records."""
    title = note.title or ""
    message = note.message or ""

    title_lower = title.lower()

    if "harcama" in title_lower and "uyar" in title_lower:
        new_title = "High Spending Alert"

        match = re.search(
            r"^(?P<merchant>.+?)\s+harcaman\s+"
            r"\((?P<total>[\d.,]+)\s+TL\),\s+"
            r"'(?P<category>[^']+)'\s+kategorisindeki.*?"
            r"\((?P<average>[\d.,]+)\s+TL\)\s+"
            r"%(?P<percent>[\d.,]+)\s+.*$",
            message,
            re.IGNORECASE,
        )

        if match:
            category_labels = {
                "Market": "Groceries",
                "Yeme-İçme": "Food & Dining",
                "Yeme-Ä°Ã§me": "Food & Dining",
                "Fatura": "Utilities",
                "Ulaşım": "Transportation",
                "UlaÅŸÄ±m": "Transportation",
                "Giyim": "Clothing",
                "Diğer": "Other",
            }

            data = match.groupdict()
            category = category_labels.get(
                data["category"],
                data["category"]
            )

            new_message = (
                f"Your spending at {data['merchant']} "
                f"({ _english_amount(data['total']) } TRY) is "
                f"{data['percent']}% above the 3-month average "
                f"for {category} "
                f"({ _english_amount(data['average']) } TRY)."
            )
        else:
            new_message = (
                "Your spending was significantly above the "
                "recent average for this category."
            )

        title = new_title
        message = new_message

    return {
        "id": note.id,
        "title": title,
        "message": message,
        "is_read": note.is_read,
        "created_at": note.created_at,
        "receipt_id": note.receipt_id,
    }


@router.get("/notifications", response_model=List[NotificationOut])
async def notifications(
    unread_only: bool = False,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Notification).where(Notification.user_id == user.id)

    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))

    rows = (
        await db.execute(
            stmt.order_by(Notification.created_at.desc()).limit(50)
        )
    ).scalars().all()

    return [_english_notification(note) for note in rows]

@router.post("/notifications/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def read_all(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(update(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False)).values(is_read=True))
    await db.commit()

