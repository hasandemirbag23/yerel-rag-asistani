"""Defter — tutarlı, sohbet odaklı yerel RAG arayüzü."""

from __future__ import annotations

import re
from pathlib import Path

import streamlit as st

from rag_asistan import chat, db
from rag_asistan.ingest import DOCS_KLASORU, gerekirse_ingest

st.set_page_config(
    page_title="Defter",
    page_icon="📘",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,600;7..72,700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');

html, body, [class*="css"] {
  font-family: "IBM Plex Sans", system-ui, sans-serif;
  color: #0f172a !important;
}
.stApp { background: #eef1f4 !important; color: #0f172a !important; }
[data-testid="stHeader"], #MainMenu, footer { visibility: hidden; height: 0; }

.block-container {
  padding-top: 1.25rem !important;
  padding-bottom: 2rem !important;
  max-width: 760px !important;
}
html { scroll-behavior: auto !important; }

.defter-head { text-align: center; padding: 0.5rem 0 1rem; }
.defter-head h1 {
  font-family: Literata, Georgia, serif;
  font-size: 2.1rem; font-weight: 700; margin: 0; color: #0f172a !important;
}
.defter-head p { margin: 0.35rem 0 0; color: #475569 !important; font-size: 0.95rem; }

div[data-testid="stChatMessage"] {
  background: #ffffff !important;
  border: 1px solid #dde3ea !important;
  border-radius: 14px !important;
  padding: 0.85rem 1rem !important;
  margin: 0.45rem 0 !important;
}
div[data-testid="stChatMessage"] * { color: #0f172a !important; }
div[data-testid="stExpander"] * { color: #0f172a !important; }

div[data-testid="stChatInput"] {
  background: #ffffff !important;
  border: 1px solid #dde3ea !important;
  border-radius: 16px !important;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06) !important;
}
div[data-testid="stChatInput"] textarea {
  color: #0f172a !important;
  -webkit-text-fill-color: #0f172a !important;
}

button[kind="secondary"] {
  background: #fff !important;
  color: #0f172a !important;
  border: 1px solid #dde3ea !important;
  border-radius: 12px !important;
}
button[kind="primary"] {
  background: #0f172a !important;
  border-color: #0f172a !important;
}

div[data-testid="stFileUploader"] section {
  background: #fff !important;
  border: 1.5px dashed #94a3b8 !important;
  border-radius: 14px !important;
}
div[data-testid="stFileUploader"] * { color: #0f172a !important; }

.upload-box {
  background: #fff;
  border: 1px solid #dde3ea;
  border-radius: 16px;
  padding: 1.1rem 1.2rem 0.4rem;
  margin-bottom: 1rem;
}
.stat-line {
  color: #475569 !important;
  font-size: 0.9rem;
  margin: 0.5rem 0 1rem;
}
.file-item {
  font-size: 0.86rem;
  color: #0f172a !important;
  padding: 0.4rem 0;
  border-bottom: 1px solid #eef1f4;
}
.file-item span { color: #64748b !important; }
</style>
""",
    unsafe_allow_html=True,
)

def _guvenli_ad(ad: str) -> str:
    ad = Path(ad).name
    ad = re.sub(r"[^\w\s.\-çğıöşüÇĞİÖŞÜ]", "_", ad, flags=re.UNICODE)
    return ad.strip() or "dokuman"


def _kaydet(dosyalar) -> list[str]:
    DOCS_KLASORU.mkdir(parents=True, exist_ok=True)
    adlar = []
    for f in dosyalar:
        ad = _guvenli_ad(f.name)
        (DOCS_KLASORU / ad).write_bytes(f.getvalue())
        adlar.append(ad)
    return adlar


@st.cache_resource
def _model_hazirla() -> bool:
    chat.modeli_hazirla()
    return True


def _istatistik() -> dict:
    try:
        return db.istatistik()
    except Exception:
        return {"parca": 0, "dokuman": 0, "dosyalar": []}


with st.spinner("Hazırlanıyor…"):
    gerekirse_ingest()
    _model_hazirla()

if "gecmis" not in st.session_state:
    st.session_state.gecmis = []
if "bekleyen" not in st.session_state:
    st.session_state.bekleyen = None
if "baglam_k" not in st.session_state:
    st.session_state.baglam_k = 4
if "sayfa" not in st.session_state:
    st.session_state.sayfa = "sohbet"

info = _istatistik()

st.markdown(
    """
    <div class="defter-head">
      <h1>Defter</h1>
      <p>Doküman yükle → indeksle → sor</p>
    </div>
    """,
    unsafe_allow_html=True,
)

n1, n2 = st.columns(2)
with n1:
    if st.button(
        "Sohbet",
        use_container_width=True,
        type="primary" if st.session_state.sayfa == "sohbet" else "secondary",
    ):
        st.session_state.sayfa = "sohbet"
        st.rerun()
with n2:
    if st.button(
        "Dosya yükle / indeksle",
        use_container_width=True,
        type="primary" if st.session_state.sayfa == "kutuphane" else "secondary",
    ):
        st.session_state.sayfa = "kutuphane"
        st.rerun()

# ——— KÜTÜPHANE (chat_input yok → alta kaymaz) ———
if st.session_state.sayfa == "kutuphane":
    st.markdown(
        "<script>window.scrollTo(0,0);</script>",
        unsafe_allow_html=True,
    )
    st.markdown('<div class="upload-box">', unsafe_allow_html=True)
    st.subheader("Dosya yükle")
    st.caption("PDF, Word (.docx), Markdown veya metin")

    yuklenen = st.file_uploader(
        "Dosyaları buraya sürükle veya seç",
        type=["pdf", "md", "txt", "docx"],
        accept_multiple_files=True,
        key="uploader_main",
    )

    c1, c2 = st.columns(2)
    with c1:
        kaydet = st.button(
            "1. Dosyaları kaydet",
            use_container_width=True,
            disabled=not yuklenen,
        )
    with c2:
        indeksle = st.button(
            "2. Veritabanını indeksle",
            type="primary",
            use_container_width=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

    if kaydet and yuklenen:
        adlar = _kaydet(yuklenen)
        st.success("Kaydedildi: " + ", ".join(adlar))
        st.info("Şimdi **2. Veritabanını indeksle** butonuna bas.")

    if indeksle:
        with st.spinner("İndeksleniyor… PDF’lerde biraz sürebilir."):
            st.cache_resource.clear()
            n = gerekirse_ingest(zorla=True)
            _model_hazirla()
        st.success(f"Tamam · {n} parça indekslendi")
        st.rerun()

    st.markdown(
        f'<p class="stat-line"><b>{info["dokuman"]}</b> doküman · '
        f'<b>{info["parca"]}</b> parça</p>',
        unsafe_allow_html=True,
    )

    st.markdown("#### Kayıtlı dosyalar")
    if not info["dosyalar"]:
        st.caption("Henüz indekslenmiş dosya yok.")
    else:
        for d in info["dosyalar"]:
            st.markdown(
                f'<div class="file-item">{d["ad"]} '
                f'<span>· {d["parca"]} parça</span></div>',
                unsafe_allow_html=True,
            )

    st.slider(
        "Bağlam derinliği (k)",
        1,
        6,
        key="baglam_k",
    )

# ——— SOHBET ———
elif st.session_state.sayfa == "sohbet":
    if st.session_state.gecmis:
        _, temiz_col = st.columns([5, 1])
        with temiz_col:
            if st.button("Temizle", key="temizle", help="Sohbet geçmişini sil"):
                st.session_state.gecmis = []
                st.rerun()

    for m in st.session_state.gecmis:
        with st.chat_message(m["rol"]):
            st.markdown(m["icerik"])
            if m["rol"] == "assistant" and m.get("parcalar"):
                with st.expander("Kaynaklar"):
                    for p in m["parcalar"]:
                        st.markdown(f"**{p['kaynak']}** (`{p['puan']:.2f}`)")
                        st.write(p["icerik"][:380])

    if st.session_state.bekleyen:
        prompt = st.session_state.bekleyen
        st.session_state.bekleyen = None
    else:
        prompt = st.chat_input("Bir soru yaz…")

    if prompt:
        k = int(st.session_state.get("baglam_k", 5))
        st.session_state.gecmis.append({"rol": "user", "icerik": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Yanıtlanıyor…"):
                sonuc = chat.answer_query(
                    prompt,
                    k=k,
                    gecmis=st.session_state.gecmis[:-1],
                )
            st.markdown(sonuc["yanit"])
            if sonuc["parcalar"]:
                with st.expander("Kaynaklar"):
                    for p in sonuc["parcalar"]:
                        st.markdown(f"**{p['kaynak']}** (`{p['puan']:.2f}`)")
                        st.write(p["icerik"][:420])

        st.session_state.gecmis.append(
            {
                "rol": "assistant",
                "icerik": sonuc["yanit"],
                "parcalar": sonuc["parcalar"],
            }
        )
        st.rerun()
