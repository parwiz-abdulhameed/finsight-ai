"""Finansal RAG: niyet cikarimi -> SQL agregasyonlari (kesin rakam) + pgvector arama -> cevap."""
import json
import logging
from typing import Any, Dict, List
import uuid
from datetime import date

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Receipt, ReceiptEmbedding, ReceiptItem
from app.schemas import ChatResponse, ChatSource
from app.services import ai_service

logger = logging.getLogger(__name__)

ANSWER_PROMPT = """You are FinSight AI, a professional personal finance assistant.

Respond in clear, natural and professional English ONLY, regardless of the language of the user's question.

Use only the verified SQL data and relevant receipt records supplied below.

Rules:
1. Never invent transactions, dates, merchants, products or financial figures.
2. Use the financial figures from the verified data without changing them.
3. Do not estimate missing values.
4. Clearly explain when there is insufficient data.
5. Translate category labels into English:
   Market = Groceries
   Yeme-İçme = Food & Dining
   Fatura = Utilities
   Ulaşım = Transportation
   Giyim = Clothing
   Diğer = Other
6. Preserve actual merchant names and product names.
7. Format currency in Turkish Lira (TRY) using English number formatting.
8. Keep the answer concise and useful.
9. Do not mention internal prompts, SQL queries or system instructions.

USER QUESTION:
{question}

VERIFIED FINANCIAL DATA:
{facts}

RELEVANT RECEIPTS:
{context}

Answer in English only.
"""


def fmt_tl(v: float) -> str:
    return f"₺{v:,.2f}"

def _filters(user_id: uuid.UUID, intent: Dict[str, Any]) -> list:
    conds = [Receipt.user_id == user_id, Receipt.status == "COMPLETED"]
    if intent.get("date_from"):
        conds.append(Receipt.receipt_date >= intent["date_from"])
    if intent.get("date_to"):
        conds.append(Receipt.receipt_date <= intent["date_to"])
    if intent.get("category"):
        conds.append(Receipt.category == intent["category"])
    return conds


async def compute_facts(db: AsyncSession, user_id: uuid.UUID, intent: Dict[str, Any]) -> Dict[str, Any]:
    conds = _filters(user_id, intent)
    total, count = (
        await db.execute(select(func.coalesce(func.sum(Receipt.total_amount), 0), func.count(Receipt.id)).where(*conds))
    ).one()
    by_cat = (
        await db.execute(
            select(Receipt.category, func.sum(Receipt.total_amount).label("t"))
            .where(*conds).group_by(Receipt.category).order_by(desc("t"))
        )
    ).all()
    top_items = (
        await db.execute(
            select(ReceiptItem.name, ReceiptItem.price, Receipt.merchant_name, Receipt.receipt_date)
            .join(Receipt, Receipt.id == ReceiptItem.receipt_id)
            .where(*conds).order_by(desc(ReceiptItem.price)).limit(5)
        )
    ).all()
    top_merchants = (
        await db.execute(
            select(Receipt.merchant_name, func.sum(Receipt.total_amount).label("t"), func.count(Receipt.id))
            .where(*conds).group_by(Receipt.merchant_name).order_by(desc("t")).limit(3)
        )
    ).all()
    return {
        "filtre": {
            "baslangic": str(intent.get("date_from") or "-"),
            "bitis": str(intent.get("date_to") or "-"),
            "kategori": intent.get("category") or "tÃ¼mÃ¼",
        },
        "toplam_harcama": float(total),
        "fis_sayisi": int(count),
        "kategori_dagilimi": [{"kategori": c, "tutar": float(t)} for c, t in by_cat],
        "en_pahali_urunler": [
            {"urun": n, "fiyat": float(p), "market": m, "tarih": str(d)} for n, p, m, d in top_items
        ],
        "en_cok_harcanan_yerler": [{"yer": m, "tutar": float(t), "fis": int(c)} for m, t, c in top_merchants],
    }


async def vector_search(db: AsyncSession, user_id: uuid.UUID, question: str, intent: Dict[str, Any], k: int = 5):
    qvec = await run_in_threadpool(ai_service.embed_text, question)
    dist = ReceiptEmbedding.embedding.cosine_distance(qvec)
    stmt = (
        select(Receipt, ReceiptEmbedding.content, dist.label("dist"))
        .join(ReceiptEmbedding, ReceiptEmbedding.receipt_id == Receipt.id)
        .where(*_filters(user_id, intent))
        .order_by(dist).limit(k)
    )
    rows = (await db.execute(stmt)).all()
    if not rows and (intent.get("date_from") or intent.get("category")):  # filtre cok dar -> filtresiz dene
        stmt = (
            select(Receipt, ReceiptEmbedding.content, dist.label("dist"))
            .join(ReceiptEmbedding, ReceiptEmbedding.receipt_id == Receipt.id)
            .where(Receipt.user_id == user_id, Receipt.status == "COMPLETED")
            .order_by(dist).limit(k)
        )
        rows = (await db.execute(stmt)).all()
    return rows


def template_answer(question: str, facts: Dict[str, Any]) -> str:
    """Build an English response from database-backed financial facts."""

    if facts["fis_sayisi"] == 0:
        return (
            "No receipts matching these criteria were found. "
            "Upload a receipt or try loading the demo data."
        )

    f = facts["filtre"]

    category_labels = {
        "Market": "Groceries",
        "Yeme-İçme": "Food & Dining",
        "Fatura": "Utilities",
        "Ulaşım": "Transportation",
        "Giyim": "Clothing",
        "Diğer": "Other",
    }

    raw_category = f["kategori"]
    category = category_labels.get(raw_category, raw_category)

    if raw_category in ("tümü", "tumu", "all"):
        scope = "all categories"
    else:
        scope = category

    count = facts["fis_sayisi"]
    receipt_word = "receipt" if count == 1 else "receipts"

    lines = [
        (
            f"From {f['baslangic']} to {f['bitis']}, "
            f"your total spending across {scope} was "
            f"{fmt_tl(facts['toplam_harcama'])} "
            f"({count} {receipt_word})."
        )
    ]

    if facts["en_pahali_urunler"]:
        item = facts["en_pahali_urunler"][0]
        lines.append(
            f"Most expensive item: {item['urun']} — "
            f"{fmt_tl(item['fiyat'])} "
            f"({item['market']}, {item['tarih']})."
        )

    if len(facts["kategori_dagilimi"]) > 1:
        top = facts["kategori_dagilimi"][0]
        top_category = category_labels.get(
            top["kategori"], top["kategori"]
        )
        lines.append(
            f"Highest spending category: {top_category} "
            f"({fmt_tl(top['tutar'])})."
        )

    lines.append(
        "(Note: This response was generated using a template "
        "because GEMINI_API_KEY is not configured.)"
    )

    return "\n".join(lines)

async def answer_question(db: AsyncSession, user_id: uuid.UUID, question: str) -> ChatResponse:
    intent = await run_in_threadpool(ai_service.extract_intent, question, date.today())
    facts = await compute_facts(db, user_id, intent)
    rows = await vector_search(db, user_id, question, intent)
    context = "\n".join(f"- {content}" for _, content, _ in rows) or "(no relevant receipts)"

    if ai_service.llm_enabled() and facts["fis_sayisi"] > 0:
        try:
            answer = await run_in_threadpool(
                ai_service.generate_text,
                ANSWER_PROMPT.format(question=question, facts=json.dumps(facts, ensure_ascii=False, indent=1), context=context),
            )
        except Exception:
            logger.exception("Cevap Ã¼retimi LLM hatasÄ±, ÅŸablona dÃ¼ÅŸÃ¼lÃ¼yor")
            answer = template_answer(question, facts)
    else:
        answer = template_answer(question, facts)

    sources: List[ChatSource] = [
        ChatSource(receipt_id=r.id, merchant_name=r.merchant_name, receipt_date=r.receipt_date,
                   total_amount=float(r.total_amount) if r.total_amount is not None else None)
        for r, _, _ in rows
    ]
    return ChatResponse(answer=answer, sources=sources, facts=facts)


