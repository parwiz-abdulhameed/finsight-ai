"""LLM + embedding katmani.

GEMINI_API_KEY varsa Gemini kullanilir; yoksa (veya cagri basarisiz olursa)
kural-tabanli yedek calisir, boylece sistem anahtarsiz da demo edilebilir.
"""
import hashlib
import json
import logging
import math
import re
import unicodedata
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.schemas import CATEGORIES, ExtractedItem, ExtractedReceipt

logger = logging.getLogger(__name__)

_client = None


def llm_enabled() -> bool:
    return bool(settings.GEMINI_API_KEY.strip())


def _get_client():
    global _client
    if _client is None:
        from google import genai

        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


# ------------------------------------------------------------------ yardimcilar

def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def parse_amount(s: str) -> Optional[float]:
    """Parse Turkish and English receipt amounts."""
    s = s.strip().replace("?", "").replace("TL", "").replace("*", "")
    s = s.replace(" ", "")

    if not re.search(r"\d", s):
        return None

    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if len(s.split(",")[-1]) <= 2 else s.replace(",", "")
    elif "." in s and len(s.split(".")[-1]) == 3:
        s = s.replace(".", "")

    try:
        return float(s)
    except ValueError:
        return None


AMOUNT_RE = re.compile(
    r"(?<!\d)[*]?\d{1,3}(?:[.,]\d{3})*[.,]\d{2}\b|(?<!\d)[*]?\d+[.,]\d{2}\b"
)

DATE_RE = re.compile(
    r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b"
)

# Keep the original database category values.
CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Market": [
        "grocery", "supermarket", "market", "migros", "bim",
        "a101", "sok", "carrefour", "milk", "bread", "meat",
        "manav", "kasap", "sut", "ekmek", "bakkal"
    ],
    "Yeme-??me": [
        "restaurant", "cafe", "coffee", "starbucks", "burger",
        "pizza", "food", "dining", "lokanta", "doner",
        "yemek", "pastane", "kahve"
    ],
    "Fatura": [
        "bill", "electricity", "natural gas", "water",
        "internet", "phone", "fatura", "elektrik",
        "dogalgaz", "turkcell", "vodafone", "enerjisa"
    ],
    "Ula??m": [
        "transport", "taxi", "uber", "fuel", "gas station",
        "petrol", "bus", "metro", "ulasim", "taksi",
        "benzin", "akaryakit", "opet", "shell"
    ],
    "Giyim": [
        "clothing", "apparel", "shoes", "fashion",
        "giyim", "kiyafet", "zara", "defacto",
        "lcw", "waikiki", "ayakkabi"
    ],
}


def guess_category(text: str) -> str:
    normalized = _normalize(text)

    # Give well-known grocery stores and supermarkets priority.
    grocery_merchants = (
        "migros", "bim", "a101", "sok", "carrefour",
        "macrocenter", "hakmar"
    )
    if any(name in normalized for name in grocery_merchants):
        return "Market"

    best = "Di?er"
    best_score = 0

    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(
            1 for keyword in keywords
            if _normalize(keyword) in normalized
        )
        if score > best_score:
            best = category
            best_score = score

    return best

def heuristic_parse(raw_text: str) -> ExtractedReceipt:
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    merchant = next(
        (
            line for line in lines
            if re.search(r"[A-Za-z?-?]{3,}", line)
        ),
        "Unknown Merchant"
    )[:80]

    receipt_date: Optional[date] = None
    match = DATE_RE.search(raw_text)

    if match:
        day, month, year = map(int, match.groups())
        year = year + 2000 if year < 100 else year

        try:
            receipt_date = date(year, month, day)
        except ValueError:
            receipt_date = None

    receipt_date = receipt_date or date.today()

    total: Optional[float] = None
    items: List[ExtractedItem] = []

    total_keywords = (
        "total", "grand total", "amount due",
        "amount payable", "toplam", "genel tutar"
    )

    skip_keywords = (
        "tax", "vat", "subtotal", "discount",
        "change", "cash", "card", "payment",
        "kdv", "nakit", "kredi", "kart",
        "indirim", "para ustu", "ara toplam"
    )

    for line in lines:
        normalized = _normalize(line)

        if DATE_RE.search(line) or any(
            word in normalized for word in ("date", "time", "tarih", "saat")
        ):
            continue

        amounts = [
            parse_amount(value)
            for value in AMOUNT_RE.findall(line)
        ]
        amounts = [value for value in amounts if value is not None]

        if not amounts:
            continue

        is_subtotal = "subtotal" in normalized or "ara toplam" in normalized

        if any(keyword in normalized for keyword in total_keywords):
            if not is_subtotal:
                total = max(total or 0, amounts[-1])
            continue

        if any(keyword in normalized for keyword in skip_keywords):
            continue

        name = AMOUNT_RE.sub("", line)
        name = re.sub(r"[%*xX\d]+\s*$", "", name).strip(" .:-*")

        if len(name) >= 2:
            items.append(
                ExtractedItem(
                    name=name[:255],
                    quantity=1.0,
                    price=amounts[-1]
                )
            )

    if total is None:
        all_amounts = [
            parse_amount(value)
            for value in AMOUNT_RE.findall(raw_text)
        ]
        all_amounts = [value for value in all_amounts if value is not None]
        total = max(all_amounts) if all_amounts else 0.0

    return ExtractedReceipt(
        merchant_name=merchant,
        date=receipt_date,
        total_amount=total,
        currency="TRY",
        category=guess_category(raw_text),
        items=items[:60],
    )


EXTRACT_PROMPT = """You are an expert receipt and invoice data extraction system.

Analyze the OCR text below and return ONLY valid JSON.
Do not include explanations, markdown, or additional text.

Use exactly this JSON structure:
{{
  "merchant_name": "string",
  "date": "YYYY-MM-DD",
  "total_amount": 0.0,
  "currency": "TRY",
  "category": "Market|Yeme-??me|Fatura|Ula??m|Giyim|Di?er",
  "items": [
    {{"name": "string", "quantity": 1.0, "price": 0.0}}
  ]
}}

Rules:
- Extract the merchant name.
- Identify the receipt date. If unavailable, use {today}.
- Find the final amount using labels such as TOTAL, GRAND TOTAL,
  AMOUNT DUE, AMOUNT PAYABLE, or TOPLAM.
- Do not mistake subtotal, VAT, TAX, KDV, or change for the final total.
- Convert all monetary values to decimal numbers using a dot.
- Recognize both English and Turkish receipt text.
- Preserve product names as they appear in the receipt.
- The item price represents the total price for that item.
- Do not invent products or amounts.
- Choose exactly one category from the provided category values.

OCR TEXT:
\"\"\"
{text}
\"\"\"
"""


def _strip_json(text: str) -> str:
    text = text.strip()
    text = re.sub(
        r"^```(?:json)?|```$",
        "",
        text,
        flags=re.MULTILINE
    ).strip()

    start = text.find("{")
    end = text.rfind("}")

    return text[start:end + 1] if start != -1 and end != -1 else text


def generate_json(prompt: str) -> Dict[str, Any]:
    from google.genai import types

    response = _get_client().models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0
        ),
    )

    return json.loads(_strip_json(response.text or "{}"))


def generate_text(prompt: str) -> str:
    from google.genai import types

    response = _get_client().models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2)
    )

    return (response.text or "").strip()


def parse_receipt_text(raw_text: str) -> ExtractedReceipt:
    if not raw_text.strip():
        raise ValueError("No text could be extracted from the document.")

    if llm_enabled():
        try:
            data = generate_json(
                EXTRACT_PROMPT.format(
                    text=raw_text[:12000],
                    today=date.today().isoformat()
                )
            )
            return ExtractedReceipt.model_validate(data)

        except Exception:
            logger.exception(
                "AI receipt extraction failed. Using rule-based fallback."
            )

    return heuristic_parse(raw_text)


# ---------------------------------------------------------------- embedding
def _normalize_vec(v: List[float]) -> List[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def hash_embedding(text: str, dim: int) -> List[float]:
    """API anahtari yokken kullanilan deterministik bag-of-words embedding."""
    vec = [0.0] * dim
    tokens = re.findall(r"\w+", _normalize(text))
    grams = tokens + [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
    for g in grams:
        h = int(hashlib.md5(g.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0 if (h >> 64) & 1 else -1.0
    return _normalize_vec(vec)


def embed_text(text: str) -> List[float]:
    dim = settings.EMBEDDING_DIM
    if llm_enabled():
        try:
            from google.genai import types

            res = _get_client().models.embed_content(
                model=settings.GEMINI_EMBED_MODEL,
                contents=text[:8000],
                config=types.EmbedContentConfig(output_dimensionality=dim),
            )
            return _normalize_vec(list(res.embeddings[0].values))
        except Exception:
            logger.exception("Gemini embedding baÅŸarÄ±sÄ±z, hash embedding kullanÄ±lÄ±yor")
    return hash_embedding(text, dim)


# ------------------------------------------------------------ soru niyeti
MONTHS = {
    "january": 1, "jan": 1, "ocak": 1,
    "february": 2, "feb": 2, "subat": 2,
    "march": 3, "mar": 3, "mart": 3,
    "april": 4, "apr": 4, "nisan": 4,
    "may": 5, "mayis": 5,
    "june": 6, "jun": 6, "haziran": 6,
    "july": 7, "jul": 7, "temmuz": 7,
    "august": 8, "aug": 8, "agustos": 8,
    "september": 9, "sep": 9, "sept": 9, "eylul": 9,
    "october": 10, "oct": 10, "ekim": 10,
    "november": 11, "nov": 11, "kasim": 11,
    "december": 12, "dec": 12, "aralik": 12,
}


def _month_range(y: int, m: int):
    start = date(y, m, 1)
    end = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
    return start, end


def heuristic_intent(question: str, today: date) -> Dict[str, Any]:
    """Extract date and category filters from English or Turkish questions."""
    q = _normalize(question)
    d_from = d_to = None

    if any(phrase in q for phrase in (
        "last month", "previous month", "gecen ay"
    )):
        y, m = (
            (today.year - 1, 12)
            if today.month == 1
            else (today.year, today.month - 1)
        )
        d_from, d_to = _month_range(y, m)

    elif any(phrase in q for phrase in (
        "this month", "current month", "bu ay"
    )):
        d_from, d_to = _month_range(today.year, today.month)

    elif any(phrase in q for phrase in (
        "last week", "previous week", "gecen hafta"
    )):
        d_to = today - timedelta(days=today.weekday() + 1)
        d_from = d_to - timedelta(days=6)

    elif any(phrase in q for phrase in (
        "this week", "current week", "bu hafta"
    )):
        d_from = today - timedelta(days=today.weekday())
        d_to = today

    elif match := re.search(
        r"(?:last|past|previous|son)\s+(\d+)\s+months?",
        q,
    ):
        d_from = today - timedelta(days=30 * int(match.group(1)))
        d_to = today

    elif any(phrase in q for phrase in (
        "this year", "current year", "bu yil"
    )):
        d_from, d_to = date(today.year, 1, 1), today

    elif any(phrase in q for phrase in (
        "last year", "previous year"
    )):
        d_from = date(today.year - 1, 1, 1)
        d_to = date(today.year - 1, 12, 31)

    else:
        for name, number in MONTHS.items():
            if re.search(rf"\b{re.escape(name)}\b", q):
                year = today.year if number <= today.month else today.year - 1
                d_from, d_to = _month_range(year, number)
                break

    # Map English and Turkish terms to the existing database categories.
    category_terms = {
        "Market": [
            "groceries", "grocery", "supermarket", "supermarkets",
            "grocery store", "market",
            "migros", "bim", "a101",
        ],
        "Yeme-İçme": [
            "food", "dining", "restaurant", "restaurants",
            "cafe", "cafes", "coffee shop", "takeaway",
            "yeme icme", "restoran",
        ],
        "Fatura": [
            "utilities", "utility bills", "electricity bill",
            "water bill", "internet bill", "phone bill",
            "fatura", "elektrik",
        ],
        "Ulaşım": [
            "transportation", "transport", "travel",
            "fuel", "petrol", "gas station", "taxi",
            "uber", "bus", "train", "public transit",
            "ulasim",
        ],
        "Giyim": [
            "clothing", "clothes", "apparel", "fashion",
            "giyim", "kiyafet",
        ],
        "Diğer": [
            "other expenses", "miscellaneous",
        ],
    }

    category = None

    for db_category, terms in category_terms.items():
        if any(
            re.search(rf"\b{re.escape(_normalize(term))}\b", q)
            for term in terms
        ):
            category = db_category
            break

    return {
        "date_from": d_from,
        "date_to": d_to,
        "category": category,
    }


INTENT_PROMPT = """Today's date is {today}.
Analyze the user's financial question and extract date and category filters.

Return ONLY valid JSON:
{{"date_from": "YYYY-MM-DD"|null, "date_to": "YYYY-MM-DD"|null,
"category": "Market|Yeme-İçme|Fatura|Ulaşım|Giyim|Diğer"|null}}

IMPORTANT:
- Understand questions written in English or Turkish.
- Return category values using exactly the canonical category names above.
- "Groceries" or "Supermarket" means "Market".
- "Food", "Dining" or "Restaurants" means "Yeme-İçme".
- "Utilities" or "Bills" means "Fatura".
- "Transportation" or "Transport" means "Ulaşım".
- "Clothing" or "Apparel" means "Giyim".
- "Other" means "Diğer".
- "Last month" means the previous calendar month.
- "This month" means the current calendar month.
- "Last 3 months" means the most recent three-month period.
- If no date range is specified, return null for both dates.
- If no category is specified, return null for category.

User question: {question}"""

def extract_intent(question: str, today: Optional[date] = None) -> Dict[str, Any]:
    today = today or date.today()
    base = heuristic_intent(question, today)
    if not llm_enabled():
        return base
    try:
        data = generate_json(INTENT_PROMPT.format(today=today.isoformat(), question=question))
        out = {"date_from": base["date_from"], "date_to": base["date_to"], "category": base["category"]}
        for k in ("date_from", "date_to"):
            if data.get(k):
                out[k] = datetime.strptime(data[k], "%Y-%m-%d").date()
        if data.get("category") in CATEGORIES:
            out["category"] = data["category"]
        return out
    except Exception:
        logger.exception("Niyet Ã§Ä±karÄ±mÄ± LLM hatasÄ±, heuristic kullanÄ±lÄ±yor")
        return base

