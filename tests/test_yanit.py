from rag_asistan import chat


def test_kapsam_disi_soruda_model_cagrilmaz(monkeypatch):
    monkeypatch.setattr(chat, "get_top_chunks", lambda soru, k=4: [])

    def cagrilmamali():
        raise AssertionError("Model çağrılmamalıydı")

    monkeypatch.setattr(chat.foundry, "istemci", cagrilmamali)
    sonuc = chat.answer_query("Fransa'nın başkenti neresidir?")
    assert sonuc == {"yanit": chat.ESIK_ALTI_YANIT, "parcalar": []}


def test_dusuk_benzerlikte_model_cagrilmaz(monkeypatch):
    parca = {"kaynak": "a.md", "icerik": "alakasız bir metin " * 10, "puan": 0.2}
    monkeypatch.setattr(chat, "get_top_chunks", lambda soru, k=4: [parca])
    monkeypatch.setattr(chat.foundry, "istemci", lambda: (_ for _ in ()).throw(AssertionError))
    assert chat.answer_query("Mecelle nedir?")["yanit"] == chat.ESIK_ALTI_YANIT


def test_kelime_tekrari_kesilir():
    temiz = chat._tekrari_kes("Mecelle Mecelle Mecelle Mecelle bir kanundur.\nKaynak: a.md")
    assert temiz.count("Mecelle") == 1
    assert temiz.endswith("Kaynak: a.md")


def test_tekrarlanan_cumle_tekillesir():
    cumle = "Tanzimat Fermanı 1839 yılında ilan edilmiştir."
    temiz = chat._tekrari_kes(f"{cumle} {cumle} {cumle}")
    assert temiz.count("1839") == 1


def test_zayif_yanit_tespiti():
    assert chat._zayif_yanit_mi("", "Mecelle nedir?")
    assert chat._zayif_yanit_mi("Bu bilgiye elimdeki dokümanlarda ulaşamadım.", "x")
    assert chat._zayif_yanit_mi("Mecelle nedir?", "Mecelle nedir?")
    assert not chat._zayif_yanit_mi(
        "Mecelle, Ahmet Cevdet Paşa önderliğinde hazırlanan medeni hukuk kanunudur. Kaynak: 08_mecelle.md",
        "Mecelle nedir?",
    )
