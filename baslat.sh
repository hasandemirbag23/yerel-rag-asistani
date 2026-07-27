#!/usr/bin/env bash
# Yerel RAG asistanını Streamlit ile başlatır.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="${HOME}/.venvs/rag-asistan/bin/python"
STREAMLIT="${HOME}/.venvs/rag-asistan/bin/streamlit"

cd "$ROOT"
# docs değiştiyse sessizce güncelle
"$PY" -c "from rag_asistan.ingest import gerekirse_ingest; n=gerekirse_ingest(); print(f'ingest: {n} parça' if n else 'ingest: güncel')"
exec "$STREAMLIT" run app.py --server.headless true
