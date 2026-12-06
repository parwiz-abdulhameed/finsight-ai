from datetime import date

from app.schemas import ExtractedReceipt
from app.services import ai_service

SAMPLE = """MİGROS TİCARET A.Ş.
TARİH: 12.03.2025  SAAT: 14:32
SÜT 1L  32,50
EKMEK  12,00
ZEYTİNYAĞI 1L  1.489,00
ARA TOPLAM  1.533,50
TOPLAM  1.533,50
"""


def test_parse_amount_formats():
    assert ai_service.parse_amount("1.234,56") == 1234.56
    assert ai_service.parse_amount("1,234.56") == 1234.56
    assert ai_service.parse_amount("12,50") == 12.5
    assert ai_service.parse_amount("abc") is None


def test_heuristic_parse_receipt(monkeypatch):
    r = ai_service.heuristic_parse(SAMPLE)
    assert r.date == date(2025, 3, 12)
    assert r.total_amount == 1533.50
    assert r.category == "Market"
    assert {i.name for i in r.items} >= {"SÜT 1L", "EKMEK"}


def test_llm_schema_rejects_bad_category_gracefully():
    r = ExtractedReceipt.model_validate({"merchant_name": "X", "date": "2025-01-02", "total_amount": 10, "category": "Uzay"})
    assert r.category == "Diğer"


def test_embedding_is_deterministic_and_normalized(monkeypatch):
    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "")
    a = ai_service.embed_text("market alışverişi süt ekmek")
    b = ai_service.embed_text("market alışverişi süt ekmek")
    assert a == b and len(a) == ai_service.settings.EMBEDDING_DIM
    assert abs(sum(x * x for x in a) - 1.0) < 1e-6


def test_intent_last_month_and_category():
    intent = ai_service.heuristic_intent("Geçen ay markete ne kadar harcadım?", date(2025, 3, 15))
    assert intent["date_from"] == date(2025, 2, 1) and intent["date_to"] == date(2025, 2, 28)
    assert intent["category"] == "Market"


def test_intent_january_wraps_to_previous_year():
    intent = ai_service.heuristic_intent("geçen ay ne harcadım", date(2025, 1, 10))
    assert intent["date_from"] == date(2024, 12, 1) and intent["date_to"] == date(2024, 12, 31)
