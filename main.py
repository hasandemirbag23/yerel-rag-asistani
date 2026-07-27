"""Yerel RAG Soru-Cevap Asistanı — komut satırı arayüzü.

Kullanım:
    ~/.venvs/rag-asistan/bin/python main.py
    ./baslat.sh          # web arayüzü
"""

from rag_asistan import chat
from rag_asistan.ingest import gerekirse_ingest


def main() -> None:
    print("=" * 60)
    print("Yerel RAG Soru-Cevap Asistanı (Foundry Local + SQLite)")
    print("=" * 60)

    n = gerekirse_ingest()
    if n:
        print(f"Bilgi tabanı güncellendi: {n} parça")

    print("\nModel yükleniyor (ilk seferde biraz sürebilir)...")
    chat.modeli_hazirla()
    print(f"Hazır! Model: {chat.MODEL_ALIAS}")
    print("Sorunuzu yazın ('çık' ile kapatın, 'temizle' ile geçmişi silin).\n")

    gecmis: list[dict] = []

    while True:
        try:
            soru = input("Soru> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not soru:
            continue
        if soru.lower() in {"çık", "cik", "exit", "quit"}:
            break
        if soru.lower() in {"temizle", "clear"}:
            gecmis.clear()
            print("(sohbet geçmişi temizlendi)\n")
            continue

        sonuc = chat.answer_query(soru, gecmis=gecmis)
        print(f"\n{sonuc['yanit']}\n")
        if sonuc["parcalar"]:
            detay = ", ".join(
                f"{p['kaynak']}({p['puan']:.2f})" for p in sonuc["parcalar"]
            )
            print(f"(Kaynaklar: {detay})\n")

        gecmis.append({"rol": "user", "icerik": soru})
        gecmis.append({"rol": "assistant", "icerik": sonuc["yanit"]})

    print("Görüşmek üzere!")


if __name__ == "__main__":
    main()
