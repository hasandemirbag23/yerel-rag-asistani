"""Veri alma hattı: docs/ klasöründeki dokümanları (md, txt, pdf) parçalara
böler, her parçayı vektörler ve SQLite'a kaydeder.

Taranmış PDF'lerde pypdf metin bulamazsa Tesseract OCR'a düşülür.
OCR sonucu docs/.ocr_cache/ altında saklanır; tekrar ingest hızlıdır.
"""

import hashlib
import re
from pathlib import Path

from . import db, embeddings

DOCS_KLASORU = Path(__file__).resolve().parent.parent / "docs"
OCR_ONBELLEK = DOCS_KLASORU / ".ocr_cache"
MAKS_PARCA_UZUNLUGU = 700  # karakter; paragraflar bu sınıra kadar birleştirilir
MIN_PARCA_UZUNLUGU = 80  # daha kısa parçalar çöp sayılır, atılır
DESTEKLENEN_UZANTILAR = {".md", ".txt", ".pdf", ".docx"}
# Sayfa başına ortalama bu karakterin altındaysa PDF taranmış kabul edilir.
OCR_ESIGI_KARAKTER_SAYFA = 50


def _pypdf_metni(dosya: Path) -> str:
    from pypdf import PdfReader

    sayfalar = [sayfa.extract_text() or "" for sayfa in PdfReader(dosya).pages]
    return "\n\n".join(sayfalar)


def _ocr_onbellek_yolu(dosya: Path) -> Path:
    ozet = hashlib.sha256(dosya.read_bytes()).hexdigest()[:16]
    return OCR_ONBELLEK / f"{dosya.stem}.{ozet}.txt"


def _pdf_ocr(dosya: Path) -> str:
    """Sayfaları görüntüye çevirip Tesseract (tur+eng) ile metin çıkarır."""
    import shutil
    import tempfile

    import fitz
    import pytesseract
    from PIL import Image

    onbellek = _ocr_onbellek_yolu(dosya)
    if onbellek.exists():
        print(f"    OCR önbelleği: {onbellek.name}")
        return onbellek.read_text(encoding="utf-8")

    print(f"    OCR başlıyor (taranmış PDF)...")
    # pymupdf bazı Unicode dosya adlarında (NFD) açılmaz; ASCII temp kopya kullan.
    with tempfile.TemporaryDirectory() as tmp:
        pdf_yolu = Path(tmp) / "dokuman.pdf"
        shutil.copy2(dosya, pdf_yolu)
        belgeler: list[str] = []
        with fitz.open(pdf_yolu) as pdf:
            toplam = len(pdf)
            for i, sayfa in enumerate(pdf, start=1):
                # 2x ölçek: küçük yazılarda OCR isabetini artırır
                pixmap = sayfa.get_pixmap(matrix=fitz.Matrix(2, 2))
                img = Image.frombytes(
                    "RGB", (pixmap.width, pixmap.height), pixmap.samples
                )
                metin = pytesseract.image_to_string(img, lang="tur+eng")
                belgeler.append(metin.strip())
                if i % 10 == 0 or i == toplam:
                    print(f"    OCR: {i}/{toplam} sayfa")

    birlesik = "\n\n".join(p for p in belgeler if p)
    OCR_ONBELLEK.mkdir(parents=True, exist_ok=True)
    onbellek.write_text(birlesik, encoding="utf-8")
    return birlesik


def metni_cikar(dosya: Path) -> str:
    uzanti = dosya.suffix.lower()
    if uzanti == ".docx":
        from docx import Document

        return "\n\n".join(p.text for p in Document(str(dosya)).paragraphs if p.text.strip())
    if uzanti == ".pdf":
        # Hazır OCR önbelleği varsa doğrudan kullan (iCloud/timeout riskini aşar)
        for onb in OCR_ONBELLEK.glob(f"{dosya.stem}.*.txt"):
            if onb.stat().st_size > 100:
                print(f"    OCR önbelleği: {onb.name}")
                return onb.read_text(encoding="utf-8")
        try:
            from pypdf import PdfReader

            sayfa_sayisi = len(PdfReader(str(dosya)).pages)
            metin = _pypdf_metni(dosya)
            ortalama = len(metin) / max(sayfa_sayisi, 1)
            if ortalama < OCR_ESIGI_KARAKTER_SAYFA:
                return _pdf_ocr(dosya)
            return metin
        except OSError as e:
            raise RuntimeError(f"PDF okunamadı ({dosya.name}): {e}") from e
    son_hata: Exception | None = None
    for _ in range(3):
        try:
            return dosya.read_text(encoding="utf-8")
        except OSError as e:
            son_hata = e
            import time
            time.sleep(1)
    raise RuntimeError(f"{dosya.name} okunamadı: {son_hata}")


# Bölüm başlığı sayılan satırlar: markdown başlıkları (#...) veya "1. Konu Adı"
# biçimindeki kısa numaralı satırlar.
_BASLIK_DESENI = re.compile(r"^(#{1,6}\s+.+|\s*\d*\.\s*[^\n]{1,80})$")


def _bolumlere_ayir(metin: str) -> list[tuple[str, list[str]]]:
    """Metni (bölüm başlığı, o bölümün paragrafları) listesine ayırır."""
    bolumler: list[tuple[str, list[str]]] = [("", [])]
    for p in (p.strip() for p in metin.split("\n\n")):
        if not p:
            continue
        ilk_satir = p.splitlines()[0].strip()
        if _BASLIK_DESENI.match(ilk_satir) and len(ilk_satir.split()) <= 8:
            baslik = ilk_satir.lstrip("#. ").strip()
            govde = "\n".join(p.splitlines()[1:]).strip()
            bolumler.append((baslik, [govde] if govde else []))
        else:
            bolumler[-1][1].append(p)
    return [b for b in bolumler if b[1]]


def _satirlara_bol(metin: str, maks: int = MAKS_PARCA_UZUNLUGU) -> list[str]:
    """Tek uzun bloğu satır/cümle sınırında maks karaktere böler."""
    if len(metin) <= maks:
        return [metin]
    satirlar = metin.splitlines() or [metin]
    parcalar: list[str] = []
    mevcut = ""
    for satir in satirlar:
        satir = satir.rstrip()
        if not satir:
            continue
        if mevcut and len(mevcut) + len(satir) + 1 > maks:
            parcalar.append(mevcut)
            mevcut = satir
        else:
            mevcut = f"{mevcut}\n{satir}" if mevcut else satir
        # Tek satır bile maks'ı aşıyorsa zorla kes
        while len(mevcut) > maks:
            parcalar.append(mevcut[:maks].rsplit(" ", 1)[0] or mevcut[:maks])
            mevcut = mevcut[len(parcalar[-1]) :].lstrip()
    if mevcut:
        parcalar.append(mevcut)
    return parcalar


def dokumani_parcala(metin: str) -> list[str]:
    """Metni bölümlere ayırır, her bölümü ~700 karakterlik parçalara böler.

    Her parçanın başına bölüm başlığı eklenir; böylece "Nasıl işler?" gibi
    kendi başına anlamı belirsiz paragraflar, hangi konuya ait olduklarını
    embedding'e de taşır (getirme isabetini belirgin artırır).
    """
    parcalar: list[str] = []
    for baslik, paragraflar in _bolumlere_ayir(metin):
        mevcut = ""
        for p in paragraflar:
            # PDF'lerde tek 'paragraf' binlerce karakter olabiliyor; önceden böl.
            for alt in _satirlara_bol(p):
                if mevcut and len(mevcut) + len(alt) + 2 > MAKS_PARCA_UZUNLUGU:
                    parcalar.append(f"{baslik}\n\n{mevcut}" if baslik else mevcut)
                    mevcut = alt
                else:
                    mevcut = f"{mevcut}\n\n{alt}" if mevcut else alt
        if mevcut:
            parcalar.append(f"{baslik}\n\n{mevcut}" if baslik else mevcut)
    # Başlık eklenince sınırı aşanları yeniden böl; kısa çöpleri ele
    son: list[str] = []
    for p in parcalar:
        for alt in _satirlara_bol(p):
            if len(alt.strip()) >= MIN_PARCA_UZUNLUGU:
                son.append(alt)
    return son


def docs_parmak_izi() -> str:
    """docs/ içeriğinin değişip değişmediğini anlamak için hash."""
    h = hashlib.sha256()
    for dosya in sorted(DOCS_KLASORU.iterdir()):
        if dosya.suffix.lower() not in DESTEKLENEN_UZANTILAR:
            continue
        st = dosya.stat()
        h.update(dosya.name.encode())
        h.update(str(int(st.st_mtime)).encode())
        h.update(str(st.st_size).encode())
    return h.hexdigest()


def gerekirse_ingest(*, zorla: bool = False) -> int | None:
    """docs/ değiştiyse veya DB boşsa yeniden indeksle. Değişmediyse None."""
    conn = db.baglanti_ac()
    sayi = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    eski = db.meta_oku(conn, "docs_parmak_izi")
    yeni = docs_parmak_izi()
    conn.close()

    if not zorla and sayi > 0 and eski == yeni:
        return None

    print("Bilgi tabanı güncelleniyor (docs/ değişti veya boş)...")
    n = ingest()
    conn = db.baglanti_ac()
    db.meta_yaz(conn, "docs_parmak_izi", yeni)
    conn.close()
    return n


def ingest() -> int:
    conn = db.baglanti_ac()
    db.temizle(conn)

    toplam = 0
    atlanan = 0
    dosyalar = sorted(
        d for d in DOCS_KLASORU.iterdir()
        if d.suffix.lower() in DESTEKLENEN_UZANTILAR
    )
    for dosya in dosyalar:
        print(f"  {dosya.name}...")
        metin = metni_cikar(dosya)
        if not metin.strip():
            print(f"  {dosya.name}: metin çıkarılamadı, atlandı")
            continue
        parcalar = dokumani_parcala(metin)
        if not parcalar:
            print(f"  {dosya.name}: parça yok, atlandı")
            continue
        vektorler = embeddings.metinleri_vektorle(parcalar, conn=conn)
        for parca, vektor in zip(parcalar, vektorler):
            db.parca_ekle(conn, dosya.name, parca, vektor)
            toplam += 1
        conn.commit()
        print(f"  {dosya.name}: {len(parcalar)} parça")

    conn.commit()
    db.meta_yaz(conn, "docs_parmak_izi", docs_parmak_izi())
    conn.close()
    if atlanan:
        print(f"  (kısa çöp parça atlandı: {atlanan})")
    return toplam


if __name__ == "__main__":
    print("Bilgi tabanı oluşturuluyor...")
    n = ingest()
    print(f"Toplam {n} parça kaydedildi -> {db.DB_YOLU.name}")
