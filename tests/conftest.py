"""Ortak test düzeneği: model gerektirmeyen sahte embedding ve geçici veritabanı."""

import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag_asistan import db, embeddings, retrieve  # noqa: E402

BOYUT = 256


def sahte_vektor(metin: str) -> list[float]:
    """Kelime torbası → sabit boyutlu vektör. Ortak kelime = yüksek benzerlik."""
    v = np.zeros(BOYUT, dtype=np.float32)
    for kelime in re.findall(r"\w{3,}", retrieve._normalize(metin)):
        kok = retrieve._kok(kelime)
        v[int(hashlib.md5(kok.encode()).hexdigest(), 16) % BOYUT] += 1.0
    return v.tolist()


@pytest.fixture
def gecici_db(tmp_path, monkeypatch):
    """Her test kendi SQLite dosyasıyla, Foundry'ye hiç bağlanmadan çalışır."""
    monkeypatch.setattr(db, "DB_YOLU", tmp_path / "test.db")
    monkeypatch.setattr(embeddings, "sorguyu_vektorle", sahte_vektor)
    monkeypatch.setattr(retrieve, "_korpus", None)
    return tmp_path


@pytest.fixture
def parca_yukle(gecici_db):
    def _yukle(parcalar: list[tuple[str, str]]) -> None:
        conn = db.baglanti_ac()
        for kaynak, icerik in parcalar:
            db.parca_ekle(conn, kaynak, icerik, sahte_vektor(icerik))
        conn.commit()
        db.meta_yaz(conn, "docs_parmak_izi", f"test-{len(parcalar)}")
        conn.close()

    return _yukle
