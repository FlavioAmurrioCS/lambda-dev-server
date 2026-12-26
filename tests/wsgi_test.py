from __future__ import annotations

import base64
import gzip
import http.client
import json
import threading
from typing import TYPE_CHECKING

import pytest

from lambda_dev_server.simple_server import SimpleServer
from lambda_dev_server.wsgi import SimpleLambdaHandler

if TYPE_CHECKING:
    from collections.abc import Callable

    from lambda_dev_server._types import LambdaContextLike
    from lambda_dev_server._types import LambdaHttpEvent
    from lambda_dev_server._types import LambdaHttpResponse


def _request(
    handler: Callable[[LambdaHttpEvent, LambdaContextLike], LambdaHttpResponse],
    method: str = "GET",
    path: str = "/",
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    """Send one request to a real server that runs the handler."""
    server = SimpleServer(SimpleLambdaHandler(handler).handle).make_server(port=0)
    with server:
        thread = threading.Thread(target=server.handle_request)
        thread.start()
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        connection.request(method, path, body, {"X-Idioma": "es"})
        response = connection.getresponse()
        result = response.status, dict(response.getheaders()), response.read()
        connection.close()
        thread.join()
    return result


def _respond(
    response: LambdaHttpResponse,
) -> Callable[[LambdaHttpEvent, LambdaContextLike], LambdaHttpResponse]:
    def handler(_event: LambdaHttpEvent, _context: LambdaContextLike) -> LambdaHttpResponse:
        return response

    return handler


def test_request_becomes_a_lambda_event() -> None:
    def echo(event: LambdaHttpEvent, context: LambdaContextLike) -> LambdaHttpResponse:
        assert context.function_name == "function_name"
        return {"statusCode": 201, "body": json.dumps(event)}

    status, _, body = _request(echo, "POST", "/hola?a=1&a=2", "señal 信号".encode())
    event = json.loads(body)
    assert status == 201
    assert event["httpMethod"] == "POST"
    assert event["path"] == "/hola"
    assert event["body"] == "señal 信号"
    assert event["headers"]["X-IDIOMA"] == "es"
    assert event["queryStringParameters"] == {"a": "2"}
    assert event["multiValueQueryStringParameters"] == {"a": ["1", "2"]}
    assert event["requestContext"] == {"path": "/hola"}


@pytest.mark.parametrize("body", [None, ""])
def test_empty_body(body: str | None) -> None:
    status, _, content = _request(_respond({"statusCode": 200, "body": body}))
    assert (status, content) == (200, b"")


def test_base64_body_and_multi_value_headers() -> None:
    _, headers, content = _request(
        _respond(
            {
                "statusCode": 200,
                "body": base64.b64encode(b"\x00\xff").decode(),
                "isBase64Encoded": True,
                "headers": {"X-A": "0", "X-B": "3", "upgrade": "x"},
                "multiValueHeaders": {"X-A": ["1", "2"]},
            }
        )
    )
    assert content == b"\x00\xff"
    assert headers["X-A"] == "1,2"
    assert headers["X-B"] == "3"


def test_gzip_body_is_decompressed() -> None:
    _, headers, content = _request(
        _respond(
            {
                "statusCode": 200,
                "body": base64.b64encode(gzip.compress(b"hola")).decode(),
                "isBase64Encoded": True,
                "headers": {"Content-Encoding": "gzip"},
            }
        )
    )
    assert content == b"hola"
    assert "Content-Encoding" not in headers
