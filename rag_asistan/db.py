"""SQLite veri katmanı: doküman parçaları ve embedding vektörleri burada saklanır."""

import hashlib
import json
import sqlite3
from pathlib import Path

DB_YOLU = Path(__file__).resolve().parent.parent / "bilgi_tabani.db"


def baglanti_ac() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_YOLU, timeout=60)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chunks (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            kaynak    TEXT NOT NULL,
            icerik    TEXT NOT NULL,
            embedding TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS embedding_cache (
            hash      TEXT PRIMARY KEY,
            embedding TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS meta (
            anahtar TEXT PRIMARY KEY,
            deger   TEXT NOT NULL
        )
        """
    )
    return conn


def temizle(conn: sqlite3.Connection) -> None:
    """Yeniden ingestion öncesi eski chunk kayıtlarını siler (cache kalır)."""
    conn.execute("DELETE FROM chunks")
    conn.commit()


def parca_ekle(conn: sqlite3.Connection, kaynak: str, icerik: str, vektor: list[float]) -> None:
    conn.execute(
        "INSERT INTO chunks (kaynak, icerik, embedding) VALUES (?, ?, ?)",
        (kaynak, icerik, json.dumps(vektor)),
    )


def tum_parcalari_getir(conn: sqlite3.Connection) -> list[tuple[int, str, str, list[float]]]:
    satirlar = conn.execute("SELECT id, kaynak, icerik, embedding FROM chunks").fetchall()
    return [(i, k, c, json.loads(e)) for i, k, c, e in satirlar]


def cache_oku(conn: sqlite3.Connection, metin: str) -> list[float] | None:
    h = hashlib.sha256(metin.encode("utf-8")).hexdigest()
    row = conn.execute(
        "SELECT embedding FROM embedding_cache WHERE hash = ?", (h,)
    ).fetchone()
    return json.loads(row[0]) if row else None


def cache_yaz(conn: sqlite3.Connection, metin: str, vektor: list[float]) -> None:
    h = hashlib.sha256(metin.encode("utf-8")).hexdigest()
    conn.execute(
        "INSERT OR REPLACE INTO embedding_cache (hash, embedding) VALUES (?, ?)",
        (h, json.dumps(vektor)),
    )


def meta_oku(conn: sqlite3.Connection, anahtar: str) -> str | None:
    row = conn.execute("SELECT deger FROM meta WHERE anahtar = ?", (anahtar,)).fetchone()
    return row[0] if row else None


def meta_yaz(conn: sqlite3.Connection, anahtar: str, deger: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO meta (anahtar, deger) VALUES (?, ?)",
        (anahtar, deger),
    )
    conn.commit()


def istatistik() -> dict:
    """Arayüz için doküman / parça özeti."""
    conn = baglanti_ac()
    toplam = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    satirlar = conn.execute(
        "SELECT kaynak, COUNT(*) FROM chunks GROUP BY kaynak ORDER BY kaynak"
    ).fetchall()
    conn.close()
    return {
        "parca": toplam,
        "dokuman": len(satirlar),
        "dosyalar": [{"ad": k, "parca": n} for k, n in satirlar],
    }
