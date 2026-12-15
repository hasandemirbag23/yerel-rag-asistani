# Defter — Yerel RAG Soru-Cevap Asistanı

[![Testler](https://github.com/hasandemirbag23/yerel-rag-asistani/actions/workflows/testler.yml/badge.svg)](https://github.com/hasandemirbag23/yerel-rag-asistani/actions/workflows/testler.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Foundry Local](https://img.shields.io/badge/Foundry_Local-0.10-0078D4)
![SQLite](https://img.shields.io/badge/SQLite-vekt%C3%B6r_deposu-003B57?logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-aray%C3%BCz-FF4B4B?logo=streamlit&logoColor=white)

<p align="center">
  <img src="assets/defter.png" width="720" alt="Defter arayüzü"/>
</p>

Tamamen **çevrimdışı** çalışan bir doküman asistanı. `docs/` klasöründeki notlarınızdan ilgili bölümleri bulur (retrieval), yerel dil modeline bağlam olarak verir (augmented generation) ve kaynak dosyalarıyla birlikte Türkçe yanıt üretir.

Web arayüzü **Defter**; komut satırı arayüzü `main.py` üzerinden kullanılabilir.

## Özellikler

- **Yerel çalışma:** Foundry Local + SQLite; soru-cevap sırasında internet gerekmez
- **Çoklu format:** Markdown, TXT, PDF, DOCX yükleme ve indeksleme
- **Taranmış PDF desteği:** Tesseract OCR ile metin çıkarma (önbellekli)
- **Otomatik güncelleme:** `docs/` değişince uygulama açılışında yeniden indeksleme
- **Kaynak gösterimi:** Yanıtların hangi dosyadan geldiği ve benzerlik skorları
- **Kapsam dışı filtre:** Bilgi tabanında olmayan sorularda “ulaşamadım” yanıtı
- **Embedding önbelleği:** Aynı metinler tekrar vektörlenmez

## Mimari

```
Kullanıcı (Streamlit / CLI)
        │
        ▼
rag_asistan/
  ├─ ingest.py      → docs/ parçalama, OCR, vektörleme
  ├─ embeddings.py  → qwen3-embedding-0.6b (Foundry Local)
  ├─ db.py          → SQLite (bilgi_tabani.db)
  ├─ retrieve.py    → kosinüs benzerliği + anahtar boost
  ├─ chat.py        → phi-4-mini ile yanıt üretimi
  └─ foundry.py     → Foundry Local OpenAI uyumlu API
```

| Bileşen | Teknoloji |
|---|---|
| Sohbet modeli | `phi-4-mini` (varsayılan, `RAG_MODEL` ile değiştirilebilir) |
| Embedding | `qwen3-embedding-0.6b` |
| Vektör deposu | SQLite |
| Arayüz | Streamlit + CLI |

## Gereksinimler

- macOS (Apple Silicon önerilir) veya Windows
- Python 3.10+
- [Microsoft Foundry Local](https://github.com/microsoft/Foundry-Local) **0.10.x** (embedding desteği için)
- Tesseract OCR (taranmış PDF için): `brew install tesseract tesseract-lang`

> Homebrew’daki eski Foundry sürümleri embedding modellerini göstermez. Bu proje `cli-preview-0.10.1` ile test edilmiştir.

## Kurulum

```bash
# 1. Repoyu klonla
git clone https://github.com/hasandemirbag23/yerel-rag-asistani.git
cd yerel-rag-asistani

# 2. Foundry Local kur (0.10.x preview)
# https://github.com/microsoft/Foundry-Local/releases

# 3. Python sanal ortamı (iCloud senkronlu klasörlerden kaçının)
python3 -m venv ~/.venvs/rag-asistan
~/.venvs/rag-asistan/bin/pip install -r requirements.txt

# 4. Modelleri indir (ilk çalıştırmada otomatik de olabilir)
foundry model download phi-4-mini
foundry model download qwen3-embedding-0.6b
```

## Kullanım

### Web arayüzü (önerilen)

```bash
./baslat.sh
```

Tarayıcıda `http://localhost:8501` açılır.

- **Sohbet:** Soru yaz, kaynakları expander’dan incele
- **Dosya yükle / indeksle:** PDF/MD/TXT/DOCX ekle → kaydet → indeksle

### Komut satırı

```bash
~/.venvs/rag-asistan/bin/python main.py
```

Komutlar: `çık` (kapat), `temizle` (geçmişi sil)

### Manuel indeksleme

```bash
~/.venvs/rag-asistan/bin/python -m rag_asistan.ingest
```

### Testler

```bash
# Birim testleri: parçalama, kök bulma, getirme sıralaması, eşik ve tekrar temizleme.
# Sahte embedding kullanır; Foundry Local gerekmez, CI'da her push'ta çalışır.
pip install -r requirements-dev.txt
pytest -q

# Uçtan uca testler: gerçek modelle kapsam içi / kapsam dışı sorular → TEST_SONUCLARI.md
~/.venvs/rag-asistan/bin/python testler.py
```

## Kendi dokümanlarınız

1. Dosyaları `docs/` klasörüne koyun (`.md`, `.txt`, `.pdf`, `.docx`)
2. Uygulamayı yeniden başlatın veya web arayüzünden **Veritabanını indeksle** deyin
3. Sorularınızı sohbet ekranından sorun

Dokümanlar ~700 karakterlik parçalara bölünür; başlıklar parçalara eklenir.

## Yapılandırma

| Ortam değişkeni | Açıklama | Varsayılan |
|---|---|---|
| `RAG_MODEL` | Sohbet modeli alias | `phi-4-mini` |

Daha güçlü model (isteğe bağlı):

```bash
foundry model download qwen2.5-7b
RAG_MODEL=qwen2.5-7b ./baslat.sh
```

Web arayüzünde **Bağlam derinliği (k)** kaydırıcısı modele kaç parça verileceğini ayarlar (1–6).

## Proje yapısı

```
.
├── app.py              # Streamlit arayüzü (Defter)
├── main.py             # CLI
├── baslat.sh           # Başlatma scripti
├── requirements.txt
├── rag_asistan/
│   ├── ingest.py       # Doküman alma ve parçalama
│   ├── embeddings.py   # Vektörleme
│   ├── db.py           # SQLite işlemleri
│   ├── retrieve.py     # Benzer parça arama
│   ├── chat.py         # RAG yanıt üretimi
│   └── foundry.py      # Foundry Local istemcisi
├── docs/               # Örnek bilgi tabanı (25 Türkçe markdown not)
├── .streamlit/         # Tema ayarları
├── tests/              # Birim testleri (pytest, model gerektirmez)
└── testler.py          # Uçtan uca testler (gerçek modelle)
```

`bilgi_tabani.db` ilk çalıştırmada oluşur; repoya dahil değildir.

## Nasıl çalışır?

1. **Ingest:** `docs/` taranır, metin çıkarılır (PDF/DOCX/OCR), parçalara bölünür, her parça vektörlenir ve SQLite’a yazılır.
2. **Retrieve:** Soru vektörlenir; tüm parçalarla kosinüs benzerliği hesaplanır; anahtar kelime eşleşmesi skoru artırır.
3. **Generate:** En iyi k parça modele bağlam olarak verilir; yanıt yalnızca bu bağlama dayanır.
4. **Eşik:** En iyi skor düşükse veya konu kelimesi korpusta yoksa model çağrılmaz.

## Sınırlar

- Küçük modeller (`phi-4-mini`) bazen kısa veya tekrarlı yanıt verebilir; `qwen2.5-7b` daha iyi sonuç verir
- Vektör araması kaba kuvvet kosinüs benzerliğidir; binlerce parçada yavaşlayabilir
- Taranmış PDF kalitesi OCR’a bağlıdır
- Sohbet geçmişi web arayüzünde oturum boyunca tutulur; kalıcı değildir

## Sorun giderme

| Sorun | Çözüm |
|---|---|
| `python: command not found` | `~/.venvs/rag-asistan/bin/python` kullanın |
| Model bulunamadı | `foundry model download phi-4-mini` |
| Embedding hatası | Foundry 0.10.x kurulu olduğundan emin olun |
| iCloud timeout | venv’i `~/.venvs/` altına taşıyın |
| OCR çalışmıyor | `brew install tesseract tesseract-lang` |

## Lisans

Bu proje eğitim ve kişisel kullanım amaçlıdır. `docs/` içindeki örnek notlar projeyi denemek içindir; kendi dokümanlarınızı ekleyerek kullanabilirsiniz.
