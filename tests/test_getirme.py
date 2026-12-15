from rag_asistan import retrieve

MECELLE = (
    "Mecelle, Ahmet Cevdet Paşa başkanlığındaki bir komisyon tarafından hazırlanan "
    "ve Osmanlı Devleti'nde medeni hukuk alanında uygulanan kanun kitabıdır."
)
TANZIMAT = (
    "Tanzimat Fermanı 1839 yılında Gülhane Parkı'nda okunmuş, can, mal ve namus "
    "güvencesi ile kanun önünde eşitlik ilkesini getirmiştir."
)
SQLITE = (
    "SQLite, sunucu gerektirmeyen ve tüm veriyi tek bir dosyada saklayan gömülü bir "
    "veritabanıdır; yerel uygulamalar için idealdir."
)


def test_normalize_turkce_karakterleri_sadelestirir():
    assert retrieve._normalize("Çığır Şölen Üzüm") == "cigir solen uzum"


def test_kok_yaygin_ekleri_atar():
    assert retrieve._kok("Osmanlıların") == retrieve._kok("Osmanlı")
    assert retrieve._kok("fermanından") == "ferman"


def test_soru_kaliplari_anahtar_sayilmaz():
    assert retrieve._anahtarlar("Mecelle nedir?") == ["mecelle"]


def test_dogru_dokuman_ilk_sirada(parca_yukle):
    parca_yukle([("mecelle.md", MECELLE), ("tanzimat.md", TANZIMAT), ("sqlite.md", SQLITE)])
    sonuc = retrieve.get_top_chunks("Mecelle nedir?", k=3)
    assert sonuc and sonuc[0]["kaynak"] == "mecelle.md"


def test_korpusta_olmayan_konu_bos_doner(parca_yukle):
    parca_yukle([("mecelle.md", MECELLE), ("tanzimat.md", TANZIMAT)])
    assert retrieve.get_top_chunks("Messi kimdir?") == []


def test_bos_veritabani_bos_doner(gecici_db):
    assert retrieve.get_top_chunks("Tanzimat nedir?") == []


def test_onbellek_yeniden_indekslemede_yenilenir(parca_yukle):
    parca_yukle([("mecelle.md", MECELLE)])
    assert retrieve.get_top_chunks("Tanzimat Fermanı nedir?") == []
    parca_yukle([("tanzimat.md", TANZIMAT)])  # yeni parça → anahtar değişir
    sonuc = retrieve.get_top_chunks("Tanzimat Fermanı nedir?")
    assert sonuc and sonuc[0]["kaynak"] == "tanzimat.md"


def test_k_sonuc_sayisini_sinirlar(parca_yukle):
    parca_yukle([(f"sqlite{i}.md", SQLITE + f" Örnek {i}.") for i in range(6)])
    assert len(retrieve.get_top_chunks("SQLite veritabanı", k=2)) == 2
