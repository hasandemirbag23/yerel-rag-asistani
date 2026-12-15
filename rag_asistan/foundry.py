"""Foundry Local bağlantı katmanı.

Not: PyPI'daki foundry-local-sdk (1.2.3), 0.10.x preview daemon'ının kaldırdığı
eski uç noktaları (/foundry/*) aradığı için kullanılamıyor. Bunun yerine daemon
ile doğrudan OpenAI uyumlu /v1 uç noktası üzerinden konuşuyoruz; adres,
`foundry server status -o json` çıktısından keşfedilir.
"""

import json
import subprocess
import tempfile
import time

import openai

_client: openai.OpenAI | None = None
_model_idler: dict[str, str] = {}  # alias -> model id


def _cli(*args: str, timeout: int = 120) -> str:
    """foundry CLI'yi boru (pipe) vermeden çalıştırır, çıktıyı dosyadan okur.

    CLI'nin arka planda bıraktığı süreçler borunun yazma ucunu miras alıp
    Python'ı sonsuz read() beklemesine sokabiliyor; geçici dosya bundan
    etkilenmez.
    """
    with tempfile.TemporaryFile(mode="w+") as cikti:
        subprocess.run(
            ["foundry", *args],
            stdout=cikti, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL, timeout=timeout,
        )
        cikti.seek(0)
        return cikti.read()


def _sunucu_durumu() -> dict:
    cikti = _cli("server", "status", "-o", "json", timeout=30).strip()
    try:
        return json.loads(cikti or "{}")
    except json.JSONDecodeError:
        return {}


def _sunucu_adresi(deneme: int = 3) -> str:
    """Çalışan Foundry sunucusunun adresini döndürür; kapalıysa başlatır."""
    for i in range(deneme):
        bilgi = _sunucu_durumu()
        if bilgi.get("running") and bilgi.get("webUrls"):
            return bilgi["webUrls"][0]
        _cli("server", "start")
        time.sleep(2 * (i + 1))
    raise RuntimeError(
        "Foundry Local sunucusu başlatılamadı. 'foundry server start' komutunu "
        "elle çalıştırıp çıktısını kontrol edin."
    )


def istemci() -> openai.OpenAI:
    global _client
    if _client is None:
        _client = openai.OpenAI(base_url=_sunucu_adresi() + "/v1", api_key="local")
        for m in _client.models.list().data:
            alias = getattr(m, "parent", None) or m.id
            _model_idler[alias] = m.id
    return _client


_yuklenenler: set[str] = set()


def model_id(alias: str) -> str:
    """Takma adı gerçek model kimliğine çevirir ve modeli belleğe yükler.

    0.10.x daemon'ı modelleri istek üzerine otomatik yüklemediği için ilk
    kullanımda 'foundry model load' çağrılır (zaten yüklüyse hızlı geçer).
    """
    istemci()
    if alias not in _model_idler:
        raise RuntimeError(
            f"'{alias}' modeli önbellekte yok. Şununla indirin: foundry model download {alias}"
        )
    if alias not in _yuklenenler:
        _cli("model", "load", alias, timeout=600)
        _yuklenenler.add(alias)
    return _model_idler[alias]
