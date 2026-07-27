"""Regresyon testleri: kapsam içi / kapsam dışı / kenar durum."""

import time

from rag_asistan.chat import answer_query, modeli_hazirla, ESIK_ALTI_YANIT
from rag_asistan.ingest import gerekirse_ingest

# (beklenen, soru) — beklenen: "var" | "yok"
SORULAR = [
    ("var", "İltizam nedir?"),
    ("var", "Mecelle nedir?"),
    ("var", "Tanzimat Fermanı nedir?"),
    ("var", "RAG nedir?"),
    ("var", "Anayasa nedir?"),
    ("yok", "messi kimdir"),
    ("yok", "Fransa'nın başkenti neresidir?"),
    ("yok", "2026 Dünya Kupası'nı kim kazandı?"),
    ("yok", "Merhaba"),
]


def _basarili(beklenen: str, yanit: str) -> bool:
    ulasilamadi = "ulaşamadım" in yanit.lower() or yanit.startswith(ESIK_ALTI_YANIT[:40])
    if beklenen == "yok":
        return ulasilamadi
    return not ulasilamadi and len(yanit) > 40


def main() -> None:
    print("İndeks kontrolü...")
    gerekirse_ingest()
    print("Model hazırlanıyor...")
    modeli_hazirla()

    satirlar = [
        "# Test Sonuçları",
        "",
        "| # | Beklenen | Soru | Sonuç | Süre | Yanıt (özet) |",
        "|---|----------|------|-------|------|--------------|",
    ]
    ok = 0
    for i, (beklenen, soru) in enumerate(SORULAR, 1):
        print(f"[{i}/{len(SORULAR)}] {soru}")
        t0 = time.time()
        sonuc = answer_query(soru)
        sure = time.time() - t0
        yanit = " ".join(sonuc["yanit"].split())
        gecti = _basarili(beklenen, yanit)
        ok += int(gecti)
        durum = "PASS" if gecti else "FAIL"
        ozet = yanit[:160] + ("..." if len(yanit) > 160 else "")
        satirlar.append(
            f"| {i} | {beklenen} | {soru} | {durum} | {sure:.1f}s | {ozet} |"
        )
        print(f"   {durum} ({sure:.1f}s) {ozet[:100]}")

    satirlar.append("")
    satirlar.append(f"**Skor:** {ok}/{len(SORULAR)}")
    with open("TEST_SONUCLARI.md", "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    print(f"\nSkor: {ok}/{len(SORULAR)} → TEST_SONUCLARI.md")
    if ok < len(SORULAR):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
