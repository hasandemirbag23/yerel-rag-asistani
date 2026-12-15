"""Getirme: sorguya en benzer parçaları bulur (genel vektör + anahtar boost)."""

import re
import unicodedata

import numpy as np

from . import db, embeddings
from .ingest import MIN_PARCA_UZUNLUGU

_STOP = {
    "nedir", "neler", "nelerdir", "hangi", "nasil", "nasıl", "icin", "için",
    "olan", "ile", "bir", "bu", "ve", "veya", "donemi", "dönemi", "doneminde",
    "döneminde", "hakkinda", "hakkında", "madde", "maddeleri", "kimdir",
    "acaba", "yapilan", "yapılan", "neden", "olarak", "ilgili", "uzerine",
    "üzerine", "sonra", "once", "önce", "gore", "göre",
}

# Normalize edilmiş (ı→i, ş→s ...) çekim ekleri; uzundan kısaya denenir.
_EKLER = tuple(sorted({
    "larindan", "lerinden", "larinin", "lerinin", "larin", "lerin",
    "lari", "leri", "lar", "ler",
    "indan", "inden", "undan", "unden", "ndan", "nden", "dan", "den", "tan", "ten",
    "inin", "unun", "nin", "nun",
    "inde", "unda", "nde", "nda", "dir", "dur",
}, key=len, reverse=True))


def _normalize(metin: str) -> str:
    harita = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    metin = unicodedata.normalize("NFKD", metin.lower())
    metin = "".join(c for c in metin if not unicodedata.combining(c))
    return metin.translate(harita)


def _kok(kelime: str) -> str:
    """Basit Türkçe kök bulucu: en fazla iki çekim ekini atar (Osmanlıların → osmanli)."""
    k = _normalize(kelime)
    for _ in range(2):
        for ek in _EKLER:
            if k.endswith(ek) and len(k) - len(ek) >= 4:
                k = k[: -len(ek)]
                break
        else:
            break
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
    # Çok az harf oranı
    harf = sum(c.isalpha() for c in icerik)
    if harf and harf / max(len(icerik), 1) < 0.45:
        return True
    return False


# Korpus belleğe bir kez alınır; her soruda tüm vektörleri JSON'dan yeniden
# çözmek binlerce parçada saniyeler sürüyordu. Bilgi tabanı yeniden
# indekslenince (parça sayısı veya docs parmak izi değişince) önbellek yenilenir.
_korpus: dict | None = None


def _korpusu_yukle() -> dict | None:
    global _korpus
    conn = db.baglanti_ac()
    anahtar = (
        str(db.DB_YOLU),
        conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0],
        db.meta_oku(conn, "docs_parmak_izi"),
    )
    if _korpus is not None and _korpus["anahtar"] == anahtar:
        conn.close()
        return _korpus

    kayitlar = [
        r for r in db.tum_parcalari_getir(conn)
        if len(r[2].strip()) >= MIN_PARCA_UZUNLUGU and not _cop_mu(r[2])
    ]
    conn.close()
    if not kayitlar:
        _korpus = None
        return None

    matris = np.array([v for _, _, _, v in kayitlar], dtype=np.float32)
    normlar = np.linalg.norm(matris, axis=1)
    _korpus = {
        "anahtar": anahtar,
        "kaynaklar": [r[1] for r in kayitlar],
        "icerikler": [r[2] for r in kayitlar],
        "normal": [_normalize(r[2]) for r in kayitlar],
        "matris": matris / (normlar[:, None] + 1e-9),
    }
    return _korpus


def get_top_chunks(sorgu: str, k: int = 4) -> list[dict]:
    """Tüm korpusta vektör ara; anahtar kelime varsa onu içermeyenleri ele."""
    korpus = _korpusu_yukle()
    if korpus is None:
        return []

    anahtarlar = _anahtarlar(sorgu)
    zorunlu = _zorunlu_anahtar(sorgu)

    adaylar = range(len(korpus["icerikler"]))
    # Konu kelimesi korpusta hiç yoksa → boş (Messi vb.); model hiç çağrılmaz.
    if zorunlu:
        adaylar = [i for i in adaylar if _icerir(korpus["normal"][i], zorunlu)]
        if not adaylar:
            return []
    adaylar = np.fromiter(adaylar, dtype=int)

    sorgu_vektoru = np.asarray(embeddings.sorguyu_vektorle(sorgu), dtype=np.float32)
    sorgu_vektoru /= np.linalg.norm(sorgu_vektoru) + 1e-9
    skor = korpus["matris"][adaylar] @ sorgu_vektoru

    for j, i in enumerate(adaylar):
        if anahtarlar:
            skor[j] += 0.08 * sum(1 for a in anahtarlar if _icerir(korpus["normal"][i], a))
        # Temiz markdown'ı hafif öne al (OCR gürültüsüne karşı)
        if korpus["kaynaklar"][i].endswith(".md"):
            skor[j] += 0.04

    sirali = np.argsort(skor)[::-1][:k]
    return [
        {
            "kaynak": korpus["kaynaklar"][adaylar[j]],
            "icerik": korpus["icerikler"][adaylar[j]],
            "puan": float(skor[j]),
        }
        for j in sirali
    ]
