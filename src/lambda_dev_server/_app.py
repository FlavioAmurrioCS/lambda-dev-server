from __future__ import annotations

import os

from lambda_dev_server.simple_server import SimpleServer
from lambda_dev_server.wsgi import SimpleLambdaHandler

HANDLER_VARIABLE = "LAMBDA_DEV_SERVER_HANDLER"


def load_app(*, package: str, module: str) -> SimpleServer:
    mod = __import__(package, fromlist=["_trash"])
    handler = getattr(mod, module)
    return SimpleServer(SimpleLambdaHandler(handler).handle)


def create_app() -> SimpleServer:
    """Create the app in uvicorn's own process, which only inherits the environment."""
    package, module = os.environ[HANDLER_VARIABLE].rsplit(".", 1)
    return load_app(package=package, module=module)
