from app.services.rag_service import fmt_tl, template_answer


def test_fmt_tl():
    assert fmt_tl(1234.5) == "1.234,50 TL"


def test_template_answer_empty_and_filled():
    empty = {"fis_sayisi": 0}
    assert "kayıtlı fişin yok" in template_answer("x", empty)
    facts = {
        "fis_sayisi": 2, "toplam_harcama": 300.0,
        "filtre": {"baslangic": "2025-02-01", "bitis": "2025-02-28", "kategori": "Market"},
        "kategori_dagilimi": [{"kategori": "Market", "tutar": 300.0}],
        "en_pahali_urunler": [{"urun": "Zeytinyağı", "fiyat": 200.0, "market": "Migros", "tarih": "2025-02-03"}],
    }
    out = template_answer("x", facts)
    assert "300,00 TL" in out and "Zeytinyağı" in out
