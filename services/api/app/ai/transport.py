"""HTTP taşıma katmanı.

Runtime'a yeni bağımlılık eklememek için standart kütüphane `urllib` kullanılır (K-008).
Provider testleri bu Protocol'ün sahte bir implementasyonunu verir. `UrllibTransport` ise
yalnız 127.0.0.1'e bağlı geçici sunucularla test edilir (dış ağ yok).

Güvenlik:
- Yönlendirmeler izlenmez: aksi hâlde `Authorization` başlığı başka bir hosta gidebilir ve
  başka bir sunucunun cevabı model çıktısı sayılabilir. 3xx olduğu gibi döndürülür.
- Yanıt gövdesi `MAX_RESPONSE_BYTES` ile sınırlıdır.

Zaman aşımı: `timeout_s` toplam süre değil, her soket işlemine (bağlanma, okuma) ayrı ayrı
uygulanır; DNS çözümü kapsanmaz. Yerel Ollama'da fark etmez, bulutta en kötü durumda
yaklaşık 2×timeout sürebilir.
"""

from __future__ import annotations

import http.client
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import IO, Protocol
from urllib.parse import urlparse

MAX_RESPONSE_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: bytes


class ResponseTooLargeError(Exception):
    """Yanıt gövdesi `MAX_RESPONSE_BYTES` sınırını aştı."""


class HttpTransport(Protocol):
    def post(
        self, url: str, headers: Mapping[str, str], body: bytes, timeout_s: float
    ) -> HttpResponse:
        """HTTP POST.

        Zaman aşımında `TimeoutError`, bağlantı/protokol hatasında `ConnectionError`,
        aşırı büyük yanıtta `ResponseTooLargeError` fırlatır. 3xx/4xx/5xx yanıtlar
        istisna değildir; `HttpResponse.status` ile döner.
        """
        ...


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
        newurl: str,
    ) -> None:
        return None


def _read_limited(stream: IO[bytes]) -> bytes:
    data = stream.read(MAX_RESPONSE_BYTES + 1)
    if len(data) > MAX_RESPONSE_BYTES:
        raise ResponseTooLargeError("yanıt gövdesi çok büyük")
    # Sınırlı read(n), bağlantı erken kapanırsa IncompleteRead fırlatmaz; kısa veri döner.
    # http.client.HTTPResponse.length kalan bayt sayısını tutar: > 0 ise gövde yarıda kesildi.
    remaining = getattr(stream, "length", None)
    if isinstance(remaining, int) and remaining > 0:
        raise ConnectionError("yanıt gövdesi yarıda kesildi")
    return data


class UrllibTransport:
    """`urllib.request` tabanlı taşıma. Yalnız http/https, yönlendirme izlemez."""

    def __init__(self) -> None:
        self._opener = urllib.request.build_opener(_NoRedirect())

    def post(
        self, url: str, headers: Mapping[str, str], body: bytes, timeout_s: float
    ) -> HttpResponse:
        if urlparse(url).scheme not in {"http", "https"}:
            raise ConnectionError("yalnız http/https desteklenir")
        req = urllib.request.Request(url, data=body, headers=dict(headers), method="POST")  # noqa: S310 — şema yukarıda doğrulandı
        try:
            with self._opener.open(req, timeout=timeout_s) as resp:
                return HttpResponse(status=resp.status, body=_read_limited(resp))
        except urllib.error.HTTPError as exc:
            # 3xx (izlenmeyen yönlendirme), 4xx, 5xx: durum kodu çağırana döner.
            try:
                err_body = _read_limited(exc) if exc.fp is not None else b""
            except (OSError, http.client.HTTPException):
                err_body = b""
            return HttpResponse(status=exc.code, body=err_body)
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise TimeoutError("istek zaman aşımına uğradı") from exc
            raise ConnectionError("sağlayıcıya ulaşılamadı") from exc
        except TimeoutError as exc:
            raise TimeoutError("yanıt okunurken zaman aşımı") from exc
        except http.client.HTTPException as exc:
            # IncompleteRead, BadStatusLine, RemoteDisconnected (OSError değil)
            raise ConnectionError("sağlayıcı bağlantısı yarıda kesildi") from exc
