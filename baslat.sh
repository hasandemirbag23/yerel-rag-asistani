#!/usr/bin/env bash
# Yerel RAG asistanını (Defter) Streamlit ile başlatır.
# Python yorumlayıcısı sırasıyla: $RAG_PYTHON → ~/.venvs/rag-asistan → ./.venv → python3
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [ -n "${RAG_PYTHON:-}" ]; then
  PY="$RAG_PYTHON"
elif [ -x "${HOME}/.venvs/rag-asistan/bin/python" ]; then
  PY="${HOME}/.venvs/rag-asistan/bin/python"
elif [ -x "$ROOT/.venv/bin/python" ]; then
  PY="$ROOT/.venv/bin/python"
else
  PY="$(command -v python3)"
fi

if ! command -v foundry >/dev/null 2>&1; then
  echo "Foundry Local bulunamadı. Kurulum: https://github.com/microsoft/Foundry-Local/releases" >&2
  exit 1
fi

# docs/ değiştiyse sessizce güncelle
"$PY" -c "from rag_asistan.ingest import gerekirse_ingest; n=gerekirse_ingest(); print(f'ingest: {n} parça' if n else 'ingest: güncel')"
exec "$PY" -m streamlit run app.py --server.headless true "$@"
