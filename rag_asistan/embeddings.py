"""Yerel embedding üretimi (Foundry Local, qwen3-embedding-0.6b).

Metin hash'i ile SQLite önbellek kullanır; yeniden ingest hızlanır.
"""

from __future__ import annotations

import sqlite3

from . import db, foundry

MODEL_ALIAS = "qwen3-embedding-0.6b"
TOPLU_BOYUT = 32


def metinleri_vektorle(
    metinler: list[str],
    conn: sqlite3.Connection | None = None,
) -> list[list[float]]:
    if not metinler:
        return []

    kendi_conn = conn is None
    if kendi_conn:
        conn = db.baglanti_ac()
    assert conn is not None

    sonuclar: list[list[float] | None] = [None] * len(metinler)
    eksikler: list[tuple[int, str]] = []

    for i, m in enumerate(metinler):
        cached = db.cache_oku(conn, m)
        if cached is not None:
            sonuclar[i] = cached
        else:
            eksikler.append((i, m))

    istemci = foundry.istemci()
    model = foundry.model_id(MODEL_ALIAS)
    for bas in range(0, len(eksikler), TOPLU_BOYUT):
        dilim = eksikler[bas : bas + TOPLU_BOYUT]
        yanit = istemci.embeddings.create(
            model=model, input=[m for _, m in dilim]
        )
        for (i, m), d in zip(dilim, yanit.data):
            sonuclar[i] = d.embedding
            db.cache_yaz(conn, m, d.embedding)

    if kendi_conn:
        conn.commit()
        conn.close()
    if any(v is None for v in sonuclar):
        raise RuntimeError("Embedding üretimi eksik kaldı")
    return sonuclar  # type: ignore[return-value]


def sorguyu_vektorle(sorgu: str) -> list[float]:
    return metinleri_vektorle([sorgu])[0]
