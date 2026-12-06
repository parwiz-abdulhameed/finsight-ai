"""English demo receipt data and OCR sample documents for FinSight AI."""

import io
import logging
import random
import uuid
from datetime import date, timedelta
from typing import List

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import delete

from app.core.database import sync_session
from app.models import Receipt
from app.schemas import ExtractedItem, ExtractedReceipt
from app.services import receipt_service

logger = logging.getLogger(__name__)


# Keep canonical database category values unchanged.
# Merchant brands are preserved; product names are presented in English.
CATALOG = {
    "Market": (
        ["Migros", "BİM", "A101", "ŞOK", "CarrefourSA"],
        [
            ("Milk 1L", 32.5, 55),
            ("Bread", 12.0, 15),
            ("Eggs 30 pcs", 135.0, 160),
            ("Olive Oil 1L", 420.0, 620),
            ("Beef 1kg", 520.0, 780),
            ("Tomatoes 1kg", 45.0, 70),
            ("Cheese 500g", 150.0, 240),
            ("Tea 1kg", 210.0, 260),
            ("Laundry Detergent", 180.0, 330),
            ("Pasta", 24.0, 38),
            ("Coffee 500g", 350.0, 480),
        ],
    ),
    "Yeme-İçme": (
        ["Köfteci Yusuf", "Starbucks", "Burger House", "Local Restaurant"],
        [
            ("Meatball Menu", 250.0, 340),
            ("Latte", 130.0, 160),
            ("Burger Combo", 280.0, 360),
            ("Soup", 70.0, 95),
            ("Dessert", 90.0, 130),
            ("Ayran", 30.0, 40),
        ],
    ),
    "Fatura": (
        ["Enerjisa", "İGDAŞ", "Turkcell"],
        [
            ("Electricity Usage", 600.0, 1100),
            ("Natural Gas Usage", 450.0, 1500),
            ("Mobile Phone Plan", 400.0, 450),
        ],
    ),
    "Ulaşım": (
        ["Opet", "Shell", "İstanbulkart"],
        [
            ("Gasoline 95 (35L)", 1400.0, 1800),
            ("Diesel (30L)", 1300.0, 1700),
            ("Transit Card Top-up", 200.0, 500),
        ],
    ),
    "Giyim": (
        ["LC Waikiki", "Zara", "DeFacto"],
        [
            ("T-Shirt", 250.0, 450),
            ("Trousers", 600.0, 1100),
            ("Winter Coat", 1500.0, 2800),
            ("Shoes", 1200.0, 2400),
        ],
    ),
}

# Number of demo receipts generated per month for each category.
PLAN = {
    "Market": 5,
    "Yeme-İçme": 3,
    "Fatura": 1,
    "Ulaşım": 2,
    "Giyim": 1,
}


def _make(
    rng: random.Random,
    cat: str,
    d: date,
    big: bool = False,
) -> ExtractedReceipt:
    merchants, catalog = CATALOG[cat]

    count = rng.randint(3, 7) if cat == "Market" else rng.randint(1, 3)
    picks = rng.sample(catalog, min(count, len(catalog)))

    items: List[ExtractedItem] = []

    for name, low, high in picks:
        price = round(
            rng.uniform(low, high) * (2.6 if big else 1.0),
            2,
        )
        items.append(
            ExtractedItem(
                name=name,
                quantity=1.0,
                price=price,
            )
        )

    return ExtractedReceipt(
        merchant_name=rng.choice(merchants),
        date=d,
        total_amount=round(sum(item.price for item in items), 2),
        currency="TRY",
        category=cat,
        items=items,
    )


def create_demo_data(user_id: uuid.UUID) -> int:
    """Create four months of demo receipts and one spending anomaly."""

    rng = random.Random(42)
    today = date.today()
    specs = []

    for month_back in range(3, -1, -1):
        for category, receipts_per_month in PLAN.items():
            for _ in range(receipts_per_month):
                receipt_date = today - timedelta(
                    days=month_back * 30 + rng.randint(0, 27)
                )

                if receipt_date <= today:
                    specs.append((receipt_date, category))

    specs.sort()

    with sync_session() as session:
        # Replace only demo receipts belonging to this user.
        # Real uploaded receipts are preserved.
        session.execute(
            delete(Receipt).where(
                Receipt.user_id == user_id,
                Receipt.is_demo.is_(True),
            )
        )
        session.flush()

        for receipt_date, category in specs:
            receipt = Receipt(
                user_id=user_id,
                status="COMPLETED",
                original_filename="demo",
                content_type="demo",
                is_demo=True,
            )

            session.add(receipt)
            session.flush()

            receipt_service.apply_extraction(
                session,
                receipt,
                _make(rng, category, receipt_date),
                None,
            )

            receipt_service.upsert_embedding(session, receipt)
            receipt_service.check_anomaly(session, receipt)

        # Generate one unusually large grocery purchase for the demo alert.
        receipt = Receipt(
            user_id=user_id,
            status="COMPLETED",
            original_filename="demo",
            content_type="demo",
            is_demo=True,
        )

        session.add(receipt)
        session.flush()

        receipt_service.apply_extraction(
            session,
            receipt,
            _make(rng, "Market", today - timedelta(days=1), big=True),
            None,
        )

        receipt_service.upsert_embedding(session, receipt)
        receipt_service.check_anomaly(session, receipt)

        return len(specs) + 1


# English OCR sample receipts.
# Each record contains: merchant name, internal category, and receipt items.
SAMPLES = [
    (
        "MIGROS",
        "Market",
        [
            ("MILK 1L", "32.50"),
            ("BREAD", "12.00"),
            ("EGGS 15 PCS", "78.90"),
            ("OLIVE OIL 1L", "489.00"),
            ("TOMATOES KG", "54.75"),
        ],
    ),
    (
        "KOFTECI YUSUF RESTAURANT",
        "Yeme-İçme",
        [
            ("MEATBALL MENU", "285.00"),
            ("AYRAN", "35.00"),
            ("DESSERT", "140.00"),
        ],
    ),
    (
        "OPET FUEL STATION",
        "Ulaşım",
        [
            ("GASOLINE 95 35L", "1,575.00"),
        ],
    ),
]


def _parse_tl(value: str) -> float:
    """Parse amounts using English number formatting."""
    return float(value.replace(",", ""))


def render_sample_receipt(idx: int = 0) -> bytes:
    """Render an English receipt image for the OCR pipeline."""

    name, _category, items = SAMPLES[idx % len(SAMPLES)]
    total = sum(_parse_tl(price) for _, price in items)

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            26,
        )
        bold_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            30,
        )
    except OSError:
        font = bold_font = ImageFont.load_default()

    height = 260 + 44 * len(items) + 120

    image = Image.new("RGB", (720, height), "white")
    draw = ImageDraw.Draw(image)

    y = 30

    draw.text((40, y), name, fill="black", font=bold_font)
    y += 50

    draw.text(
        (40, y),
        f"DATE: {date.today():%d/%m/%Y}    TIME: 14:32",
        fill="black",
        font=font,
    )
    y += 40

    draw.text((40, y), "-" * 40, fill="black", font=font)
    y += 40

    for item_name, price in items:
        draw.text((40, y), item_name, fill="black", font=font)
        draw.text(
            (520, y),
            f"{_parse_tl(price):,.2f}",
            fill="black",
            font=font,
        )
        y += 44

    draw.text((40, y), "-" * 40, fill="black", font=font)
    y += 40

    draw.text((40, y), "TOTAL (TRY)", fill="black", font=bold_font)
    draw.text(
        (500, y),
        f"{total:,.2f}",
        fill="black",
        font=bold_font,
    )

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    return buffer.getvalue()
