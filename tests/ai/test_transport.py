"""SEMRA-AI-01: gerçek `UrllibTransport`, yalnız 127.0.0.1'e bağlı geçici sunucularla (dış ağ yok).

Denetim bulguları: yönlendirme izlenmemeli (anahtar başka hosta gitmemeli), yarıda kesilen gövde
yedeğe düşebilmeli, zaman aşımı ve bağlantı reddi doğru sınıflanmalı.
"""

from __future__ import annotations

import json
import socket
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import MappingProxyType

import pytest
from app.ai.config import LLMEndpoint
from app.ai.errors import AIInvalidOutputError, AITimeoutError, AIUnavailableError
from app.ai.openai_compat import OpenAICompatProvider
from app.ai.provider import LLMMessage
from app.ai.transport import MAX_RESPONSE_BYTES, ResponseTooLargeError, UrllibTransport

Behaviour = Callable[[BaseHTTPRequestHandler], None]
MSGS = [LLMMessage("user", "Merhaba")]


@contextmanager
def local_server(behaviour: Behaviour) -> Iterator[tuple[str, list[dict[str, str]]]]:
    """127.0.0.1:<rastgele port> üzerinde tek davranışlı sunucu; gelen istekleri kaydeder."""
    seen: list[dict[str, str]] = []

    class Handler(BaseHTTPRequestHandler):
        def _handle(self) -> None:
            seen.append({"method": self.command, "auth": self.headers.get("Authorization", "")})
            # İstek gövdesini tüket: okunmamış veriyle kapanan soket RST gönderir ve
            # istemci tarafında zamanlamaya bağlı ConnectionResetError (flaky test) üretir.
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            behaviour(self)

        do_POST = _handle  # noqa: N815
        do_GET = _handle  # noqa: N815

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", seen
    finally:
        server.shutdown()
        server.server_close()


def send_json(status: int, payload: object) -> Behaviour:
    def _b(h: BaseHTTPRequestHandler) -> None:
        body = json.dumps(payload).encode()
        h.send_response(status)
        h.send_header("Content-Type", "application/json")
        h.send_header("Content-Length", str(len(body)))
        h.end_headers()
        h.wfile.write(body)

    return _b


def ok_payload(text: str) -> dict[str, object]:
    return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}


def provider(
    base: str, *, timeout_s: float = 2.0, api_key: str | None = None
) -> OpenAICompatProvider:
    endpoint = LLMEndpoint(f"{base}/v1", "m", api_key, MappingProxyType({}))
    return OpenAICompatProvider(endpoint, timeout_s=timeout_s, transport=UrllibTransport())


def test_success_round_trip_over_real_http() -> None:
    with local_server(send_json(200, ok_payload("Derinlik mi?"))) as (base, seen):
        assert provider(base).chat(MSGS) == "Derinlik mi?"
    assert seen == [{"method": "POST", "auth": ""}]


def test_slow_server_maps_to_ai_timeout() -> None:
    def slow(h: BaseHTTPRequestHandler) -> None:
        time.sleep(1.0)
        send_json(200, ok_payload("geç"))(h)

    with local_server(slow) as (base, _), pytest.raises(AITimeoutError):
        provider(base, timeout_s=0.2).chat(MSGS)


def test_refused_connection_maps_to_ai_unavailable() -> None:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()  # port artık dinlenmiyor
    # Windows kapalı yerel porta bağlanmayı ~2 sn yeniden dener; 2 sn sınırda reddi beklemeden
    # zaman aşımı olurdu (PR #10 incelemesi). Geniş sınır yalnız reddin gelmesini bekler.
    with pytest.raises(AIUnavailableError):
        provider(f"http://127.0.0.1:{port}", timeout_s=10.0).chat(MSGS)


def test_truncated_body_maps_to_ai_unavailable_not_uncaught_error() -> None:
    def truncated(h: BaseHTTPRequestHandler) -> None:
        h.send_response(200)
        h.send_header("Content-Type", "application/json")
        h.send_header("Content-Length", "5000")
        h.end_headers()
        h.wfile.write(b'{"choices": [{"mess')
        h.wfile.flush()
        h.close_connection = True

    with local_server(truncated) as (base, _), pytest.raises(AIUnavailableError):
        provider(base).chat(MSGS)


def test_redirect_is_not_followed_and_key_never_leaves() -> None:
    with local_server(send_json(200, ok_payload("SAHTE CEVAP"))) as (sink, sink_seen):

        def redirect(h: BaseHTTPRequestHandler) -> None:
            h.send_response(302)
            h.send_header("Location", f"{sink}/steal")
            h.send_header("Content-Length", "0")
            h.end_headers()

        with local_server(redirect) as (base, seen), pytest.raises(AIUnavailableError):
            provider(base, api_key="SECRET-KEY-123").chat(MSGS)

    assert len(seen) == 1
    assert sink_seen == [], "yönlendirme izlendi: istek ikinci sunucuya gitti"


def test_http_error_status_is_returned_not_raised() -> None:
    with local_server(send_json(503, {"error": "busy"})) as (base, _):
        resp = UrllibTransport().post(f"{base}/x", {}, b"{}", 2.0)
    assert resp.status == 503


def test_oversized_body_is_rejected() -> None:
    big = {"choices": [{"message": {"content": "x" * (MAX_RESPONSE_BYTES + 10)}}]}
    with local_server(send_json(200, big)) as (base, _):
        with pytest.raises(ResponseTooLargeError):
            UrllibTransport().post(f"{base}/x", {}, b"{}", 5.0)
        with pytest.raises(AIInvalidOutputError):
            provider(base, timeout_s=5.0).chat(MSGS)


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://127.0.0.1/x"])
def test_non_http_scheme_is_refused_before_any_io(url: str) -> None:
    with pytest.raises(ConnectionError):
        UrllibTransport().post(url, {}, b"{}", 1.0)
