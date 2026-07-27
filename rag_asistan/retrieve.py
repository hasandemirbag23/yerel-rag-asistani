"""Getirme: sorguya en benzer parçaları bulur (genel vektör + anahtar boost)."""

import re
import unicodedata

import numpy as np

from . import db, embeddings

_STOP = {
    "nedir", "neler", "nelerdir", "hangi", "nasil", "nasıl", "icin", "için",
    "olan", "ile", "bir", "bu", "ve", "veya", "donemi", "dönemi", "doneminde",
    "döneminde", "hakkinda", "hakkında", "madde", "maddeleri", "kimdir",
    "acaba", "yapilan", "yapılan", "neden", "olarak", "ilgili", "uzerine",
    "üzerine", "sonra", "once", "önce", "gore", "göre",
}

MIN_PARCA_UZUNLUGU = 80

_EKLER = (
    "larindan", "lerinden", "lari", "leri", "lar", "ler",
    "ndan", "nden", "nin", "nun", "dan", "den", "dir", "dır",
    "inde", "ında", "nde", "nda",
)


def _normalize(metin: str) -> str:
    harita = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    metin = unicodedata.normalize("NFKD", metin.lower())
    metin = "".join(c for c in metin if not unicodedata.combining(c))
    return metin.translate(harita)


def _kok(kelime: str) -> str:
    k = _normalize(kelime)
    for ek in _EKLER:
        if k.endswith(ek) and len(k) - len(ek) >= 4:
            return k[: -len(ek)]
    return k


def _anahtarlar(sorgu: str) -> list[str]:
    return [
        _kok(w)
        for w in re.findall(r"[a-zA-ZçğıöşüÇĞİÖŞÜâîûÂÎÛ]{3,}", sorgu)
        if _normalize(w) not in _STOP and _kok(w) not in _STOP
    ]


def _zorunlu_anahtar(sorgu: str) -> str | None:
    aks = _anahtarlar(sorgu)
    return max(aks, key=len) if aks else None


def _icerir(metin_norm: str, kok: str) -> bool:
    if not kok or len(kok) < 3:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(kok)}", metin_norm))


def _cop_mu(icerik: str) -> bool:
    """OCR / ders notu çöpü: sembol yoğun, bozulmuş satırlar."""
    if icerik.count("✎") + icerik.count("♥") >= 3:
        return True
    if "sosyal hocam" in icerik.lower() or "rektör yayınları" in icerik.lower():
        return True
    # Çok az harf oranı
    harf = sum(c.isalpha() for c in icerik)
    if harf and harf / max(len(icerik), 1) < 0.45:
        return True
    return False


def get_top_chunks(sorgu: str, k: int = 4) -> list[dict]:
    """Tüm korpusta vektör ara; anahtar kelime varsa onu içermeyenleri ele."""
    sorgu_vektoru = np.array(embeddings.sorguyu_vektorle(sorgu))
    anahtarlar = _anahtarlar(sorgu)
    zorunlu = _zorunlu_anahtar(sorgu)

    conn = db.baglanti_ac()
    kayitlar = db.tum_parcalari_getir(conn)
    conn.close()

    kayitlar = [
        r for r in kayitlar
        if len(r[2].strip()) >= MIN_PARCA_UZUNLUGU and not _cop_mu(r[2])
    ]
    if not kayitlar:
        return []

    # Konu kelimesi korpusta hiç yoksa → boş (Messi vb.)
    if zorunlu:
        eslesen = [r for r in kayitlar if _icerir(_normalize(r[2]), zorunlu)]
        if not eslesen:
            return []
        kayitlar = eslesen

    matris = np.array([v for _, _, _, v in kayitlar])
    skor = matris @ sorgu_vektoru / (
        np.linalg.norm(matris, axis=1) * np.linalg.norm(sorgu_vektoru) + 1e-9
    )

    for i, (_, kaynak, icerik, _) in enumerate(kayitlar):
        norm = _normalize(icerik)
        if anahtarlar:
            skor[i] += 0.08 * sum(1 for a in anahtarlar if _icerir(norm, a))
        # Temiz markdown'ı hafif öne al (OCR gürültüsüne karşı)
        if kaynak.endswith(".md"):
            skor[i] += 0.04

    sirali = np.argsort(skor)[::-1]
    sonuc: list[dict] = []
    for i in sirali:
        sonuc.append(
            {
                "kaynak": kayitlar[i][1],
                "icerik": kayitlar[i][2],
                "puan": float(skor[i]),
            }
        )
        if len(sonuc) >= k:
            break
    return sonuc
