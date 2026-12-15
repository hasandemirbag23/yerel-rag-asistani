from rag_asistan.ingest import (
    MAKS_PARCA_UZUNLUGU,
    MIN_PARCA_UZUNLUGU,
    dokumani_parcala,
)

PARAGRAF = (
    "Tanzimat Fermanı 1839 yılında ilan edilmiştir ve can, mal, namus güvencesi "
    "getirmiştir. Vergilerin adil toplanması ve askerlik süresinin belirlenmesi de "
    "fermanın temel maddeleri arasındadır."
)


def test_parcalar_uzunluk_sinirinda():
    metin = "\n\n".join([PARAGRAF] * 20)
    parcalar = dokumani_parcala(metin)
    assert len(parcalar) > 1
    assert all(MIN_PARCA_UZUNLUGU <= len(p) <= MAKS_PARCA_UZUNLUGU for p in parcalar)


def test_baslik_her_parcaya_eklenir():
    metin = "# Tanzimat Dönemi\n\n" + "\n\n".join([PARAGRAF] * 10)
    parcalar = dokumani_parcala(metin)
    assert len(parcalar) > 1
    assert all(p.startswith("Tanzimat Dönemi") for p in parcalar)


def test_kisa_cop_parcalar_atilir():
    assert dokumani_parcala("Kısa.\n\nÇok kısa.") == []


def test_tek_satirlik_cok_uzun_metin_bolunur():
    uzun = " ".join(["kelime"] * 600)  # ~4200 karakter, hiç satır sonu yok
    parcalar = dokumani_parcala(uzun)
    assert len(parcalar) >= 5
    assert all(len(p) <= MAKS_PARCA_UZUNLUGU for p in parcalar)
    assert "".join(parcalar).replace(" ", "") == uzun.replace(" ", "")
