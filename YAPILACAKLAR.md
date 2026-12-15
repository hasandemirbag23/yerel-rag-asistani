# Yerel RAG Soru-Cevap Asistanı — Yapılacaklar Listesi

Proje: Microsoft Foundry Local ile tamamen çevrimdışı çalışan, SQLite tabanlı
doküman Soru-Cevap (RAG) asistanı.

> **Not (güncellendi):** Brew'daki eski sürüm (0.8.119) embedding modellerini
> göremiyordu; geçici olarak fastembed kullanıldı. Sonra Foundry Local,
> GitHub'daki **cli-preview-0.10.1** sürümüne yükseltildi ve embedding plandaki
> gibi **Foundry Local `qwen3-embedding-0.6b`** modeline geçirildi. Sohbet
> modeli `phi-4-mini`. Her iki model de indirilip önbelleğe alındı.

## Aşama 1b — Foundry Local 0.10.1'e Yükseltme (plan değişikliği)
- [x] Eski sürümü kaldır (`brew uninstall foundrylocal`)
- [x] GitHub'dan `cli-preview-0.10.1` macOS arm64 paketini kur, PATH'e bağla
- [x] Yeni servisi başlat, katalogda `qwen3-embedding-0.6b`'yi doğrula (515 MB)
- [x] `qwen3-embedding-0.6b`'yi indir; phi-4-mini önbelleğinin korunduğunu doğrula
- [x] `embeddings.py`'yi fastembed'den Foundry Local'a geçir (`requirements.txt`'ten fastembed çıkarıldı)
- [x] Yeni embedding'lerle ingestion + retrieval testini tekrarla (12 parça, puanlar fastembed'den daha isabetli)

## Aşama 1c — iCloud Kaynaklı Askıda Kalma Sorunu (teşhis + çözüm)
- [x] Belirti: `import openai`/`import numpy` sonsuza dek takılıyor; her RAG denemesi askıda
- [x] Teşhis: Masaüstü iCloud senkronlu; disk daralınca macOS `.venv` içindeki 5.472 dosyayı
      buluta boşaltmış (`dataless` bayrağı) — her okuma iCloud indirmesini bekliyordu
- [x] Çözüm: sanal ortam iCloud dışına taşındı → `~/.venvs/rag-asistan`; eski `.venv` silindi
- [x] Ek düzeltmeler yolda bulundu: PyPI SDK'sı yerine doğrudan `/v1` API'si (`rag_asistan/foundry.py`),
      modellerin `foundry model load` ile açıkça yüklenmesi, CLI çağrılarında boru yerine geçici dosya

## Aşama 1 — Ortam Kurulumu
- [x] Donanım/yazılım kontrolü (Apple Silicon ✓, Python 3.14 ✓, Homebrew ✓)
- [x] Foundry Local çalışma zamanını kur (0.8.119, `brew install foundrylocal`)
- [x] Python sanal ortamı oluştur (`.venv`)
- [x] Python bağımlılıklarını kur (`foundry-local-sdk`, `openai`, `numpy`, `fastembed`)
- [x] "Hello Model" testi — phi-4-mini ile yerel çıkarımın çalıştığını doğrula

## Aşama 2 — Proje İskeleti ve Bilgi Tabanı
- [x] Proje klasör yapısını oluştur (`rag_asistan/` modülleri, `docs/`, `main.py`, `requirements.txt`)
- [x] Örnek doküman setini hazırla (6 Türkçe markdown doküman: RAG, Foundry Local, embedding, SQLite, prompt, mimari)
- [x] SQLite şemasını tasarla (`chunks` tablosu: id, kaynak, icerik, embedding — `rag_asistan/db.py`)

## Aşama 3 — Veri Alma (Ingestion) Hattı
- [x] Dokümanları parçalara bölen kodu yaz (`rag_asistan/ingest.py`, paragraf bazlı, ~700 karakter)
- [x] Embedding üretim kodunu yaz (`rag_asistan/embeddings.py`, fastembed)
- [x] Parçaları ve vektörleri SQLite'a kaydeden kodu yaz
- [x] Ingestion'ı çalıştır ve veritabanındaki kayıt sayısını doğrula (6 doküman → 12 parça, `bilgi_tabani.db`)

## Aşama 4 — Getirme (Retrieval)
- [x] `get_top_chunks()` fonksiyonunu yaz (`rag_asistan/retrieve.py`, kosinüs benzerliği, top-k)
- [x] Örnek sorgularla getirme kalitesini test et (3 sorgu, hepsi doğru dokümana isabet etti)

## Aşama 5 — LLM Entegrasyonu
- [x] Sistem promptunu yaz (yalnızca bağlam, "ulaşamadım" kuralı, kaynak belirtme — `rag_asistan/chat.py`)
- [x] `answer_query()` fonksiyonunu yaz: getirme → bağlam ekleme → yanıt üretme
- [x] Sohbet modelini (phi-4-mini) yükle ve uçtan uca çalıştır (4–8 sn/yanıt)
- [x] Benzerlik eşiği ekle (0.45): alakasız/kapsam dışı sorularda model çağrılmadan
      "ulaşamadım" yanıtı — küçük modelin talimat delmesi böyle önlendi

## Aşama 6 — Arayüz (CLI)
- [x] Döngülü komut satırı arayüzü (`main.py`: soru al, yanıtla, kaynakları göster, `çık` ile kapan)

## Aşama 7 — Test ve Doğrulama
- [x] Dokümanlarda CEVABI OLAN sorularla uçtan uca test (4/4 doğru, kaynaklı yanıt)
- [x] Dokümanlarda CEVABI OLMAYAN sorularla test (2/2 "ulaşamadım", uydurma yok)
- [x] Kenar durumları: selamlaşma ve boş girdi (boş girdi CLI'de yoksayılıyor)
- [x] Test sonuçlarını kaydet (`TEST_SONUCLARI.md`, `testler.py` ile tekrarlanabilir)

## Aşama 8 — Dokümantasyon
- [x] README.md yaz: amaç, mimari, kurulum ve kullanım talimatları
- [x] Kod temizliği: gereksiz çıktılar yok, kritik kararlar yorumlarla açıklandı
      (boru tuzağı, benzerlik eşiği, SDK yerine /v1 tercihi)

## Aşama 9 — Yayın Hazırlığı
- [x] Telif hakkı başkasına ait KPSS PDF'leri repodan çıkarıldı; örnek bilgi tabanı yalnızca kendi markdown notlarından oluşuyor
- [x] Getirme hızlandırıldı: vektörler her soruda JSON'dan çözülmek yerine belleğe bir kez alınıyor, yeniden indekslemede yenileniyor
- [x] Kök bulucu iki eke kadar indiriyor (`Osmanlıların → osmanli`); önceden tek ek atıldığı için çoğul-iyelik sorgular eşleşmiyordu
- [x] Foundry sunucusu açılmazsa sonsuz özyineleme yerine sınırlı deneme + anlaşılır hata
- [x] `baslat.sh` sabit venv yolu yerine `$RAG_PYTHON` → `~/.venvs` → `.venv` → `python3` sırasıyla yorumlayıcı buluyor
- [x] Model gerektirmeyen birim testleri (`tests/`, pytest) ve GitHub Actions CI
- [x] Uçtan uca testler yeniden çalıştırıldı, `TEST_SONUCLARI.md` güncellendi

