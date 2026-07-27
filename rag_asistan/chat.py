"""Yerel dil modeliyle RAG yanıtı üretir (phi-4-mini)."""

import os
import re

from . import foundry
from .retrieve import get_top_chunks, _zorunlu_anahtar, _normalize, _icerir, _kok

MODEL_ALIAS = os.environ.get("RAG_MODEL", "phi-4-mini")

SISTEM_PROMPTU = (
    "Doküman asistanısın. Sadece BAĞLAM'daki bilgileri kullan. "
    "Net, düzenli Türkçe yaz; madde madde olabilir. "
    "Aynı cümleyi veya kelimeyi tekrarlama. "
    "Bağlam soruyu karşılamıyorsa yalnızca yaz: "
    "'Bu bilgiye elimdeki dokümanlarda ulaşamadım.' "
    "Son satır: Kaynak: dosyaadı"
)

BENZERLIK_ESIGI = 0.45
ESIK_ALTI_YANIT = (
    "Bu bilgiye elimdeki dokümanlarda ulaşamadım."
)


def _tekrari_kes(metin: str) -> str:
    """phi-4-mini tekrar döngüsünü keser."""
    metin = (metin or "").strip()
    if not metin:
        return metin

    kaynak_m = re.search(r"Kaynak\s*:.*", metin, flags=re.IGNORECASE | re.DOTALL)
    kaynak = kaynak_m.group(0).strip() if kaynak_m else ""
    govde = re.sub(r"\n?Kaynak\s*:.*", "", metin, flags=re.IGNORECASE | re.DOTALL).strip()

    # Aynı kelime 3+ peş peşe
    govde = re.sub(r"\b(\S{3,})(?:\s+\1){2,}\b", r"\1", govde, flags=re.IGNORECASE)

    # 15+ karakterlik öbek tekrarı → ilk öbekte kes
    m = re.search(r"(.{15,}?)\1+", govde, flags=re.IGNORECASE | re.DOTALL)
    if m and len(m.group(0)) >= len(m.group(1)) * 2:
        govde = govde[: m.start() + len(m.group(1))].rstrip(" ,;:")

    # Benzer cümleleri tekilleştir
    parcalar = re.split(r"(?<=[.!?])\s+|\n+", govde)
    temiz: list[str] = []
    for p in parcalar:
        p = p.strip()
        if not p:
            continue
        anahtar = re.sub(r"\s+", " ", p.lower())
        if any(
            anahtar == re.sub(r"\s+", " ", x.lower())
            or (
                len(x) > 25
                and (
                    anahtar.startswith(re.sub(r"\s+", " ", x.lower())[:50])
                    or re.sub(r"\s+", " ", x.lower()).startswith(anahtar[:50])
                )
            )
            for x in temiz
        ):
            continue
        temiz.append(p)
    govde = "\n".join(temiz).strip()

    # Kelime n-gram tekrarı
    kelimeler = govde.split()
    for n in range(5, 20):
        for bas in range(len(kelimeler) - 2 * n + 1):
            if kelimeler[bas : bas + n] == kelimeler[bas + n : bas + 2 * n]:
                govde = " ".join(kelimeler[: bas + n]).rstrip(" ,;:")
                break
        else:
            continue
        break

    if kaynak:
        return f"{govde}\n{kaynak}"
    return govde


def _baglam_alakali_mi(soru: str, parcalar: list[dict]) -> bool:
    if parcalar[0]["puan"] >= 0.65:
        return True
    zorunlu = _zorunlu_anahtar(soru)
    if not zorunlu:
        return parcalar[0]["puan"] >= 0.52
    birlesik = _normalize("\n".join(p["icerik"] for p in parcalar))
    return _icerir(birlesik, _kok(zorunlu))


def modeli_hazirla() -> None:
    foundry.model_id(MODEL_ALIAS)


def answer_query(
    soru: str,
    k: int = 4,
    gecmis: list[dict] | None = None,
) -> dict:
    """RAG: getir → eşik → model. Ham parça spam'i yok."""
    del gecmis  # küçük modelde geçmiş spam/kafa karışıklığı yapıyor
    parcalar = get_top_chunks(soru, k=k)
    if (
        not parcalar
        or parcalar[0]["puan"] < BENZERLIK_ESIGI
        or not _baglam_alakali_mi(soru, parcalar)
    ):
        return {"yanit": ESIK_ALTI_YANIT, "parcalar": []}

    # En fazla 3 parça, mümkünse markdown öncelikli
    md = [p for p in parcalar if p["kaynak"].endswith(".md")]
    kullan = (md[:3] if len(md) >= 2 else parcalar[:3])

    baglam = "\n\n---\n\n".join(
        f"[{p['kaynak']}]\n{p['icerik']}" for p in kullan
    )

    mesajlar = [
        {"role": "system", "content": SISTEM_PROMPTU},
        {
            "role": "user",
            "content": (
                f"BAĞLAM:\n{baglam}\n\n"
                f"SORU: {soru}\n\n"
                "Bağlama göre cevapla. Tekrar etme."
            ),
        },
    ]

    yanit = foundry.istemci().chat.completions.create(
        model=foundry.model_id(MODEL_ALIAS),
        messages=mesajlar,
        temperature=0.15,
        max_tokens=550,
        frequency_penalty=0.45,
        presence_penalty=0.1,
    )

    yanit_metni = _tekrari_kes(yanit.choices[0].message.content or "")

    # Boş / soruyu yankılayan / bilmiyorum → en iyi parçadan düzgün özet
    if _zayif_yanit_mi(yanit_metni, soru):
        yanit_metni = _parcadan_yanit(kullan)
    elif "kaynak:" not in yanit_metni.lower():
        kaynaklar = ", ".join(sorted({p["kaynak"] for p in kullan}))
        yanit_metni = f"{yanit_metni}\nKaynak: {kaynaklar}"

    return {"yanit": yanit_metni, "parcalar": kullan}


def _zayif_yanit_mi(yanit: str, soru: str) -> bool:
    y = re.sub(r"\s+", " ", (yanit or "").strip().lower())
    s = re.sub(r"\s+", " ", soru.strip().lower())
    if not y or "ulaşamadım" in y:
        return True
    govde = re.sub(r"kaynak\s*:.*", "", y).strip()
    if len(govde) < 50:
        return True
    if s and s in govde and len(govde) < len(s) + 40:
        return True
    return False


def _parcadan_yanit(parcalar: list[dict]) -> str:
    """Model bozulunca en iyi 1–2 temiz parçayı birleştir (spam yok)."""
    sec = parcalar[:2]
    govde = "\n\n".join(p["icerik"].strip() for p in sec)
    # Çok uzunsa ilk ~900 karakterde kes
    if len(govde) > 900:
        govde = govde[:900].rsplit(" ", 1)[0] + "…"
    kaynaklar = ", ".join(sorted({p["kaynak"] for p in sec}))
    return f"{govde}\nKaynak: {kaynaklar}"
