from __future__ import annotations

import logging
from typing import cast

logger = logging.getLogger(__name__)


def run_uvicorn(*, package: str, module: str, host: str, port: int, workdir: str) -> None:
    import os

    import uvicorn

    from lambda_dev_server import _app

    os.environ[_app.HANDLER_VARIABLE] = f"{package}.{module}"
    uvicorn.run(
        f"{_app.__name__}:{_app.create_app.__name__}",
        factory=True,
        reload=True,
        reload_dirs=[workdir],
        interface="wsgi",
        host=host,
        port=port,
    )


def run_wsgi(*, package: str, module: str, host: str, port: int) -> None:
    from lambda_dev_server._app import load_app

    load_app(package=package, module=module).serve_forever(host=host, port=port)


prog = None


def main(argv: list[str] | tuple[str, ...] | None = None) -> int:
    import argparse
    import os
    import sys
    from importlib.metadata import version

    parser = argparse.ArgumentParser(
        prog=prog, description="Run a local server to test AWS Lambda functions."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('lambda-dev-server')}"
    )
    parser.add_argument("handler")
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host address to bind the server to (default: %(default)s)",
    )
    parser.add_argument(
        "--port", type=int, default=3000, help="Port to bind the server to (default: %(default)s)"
    )
    parser.add_argument(
        "--workdir",
        help="Working directory to run the server in (default: %(default)s)",
        default="./",
    )
    args = parser.parse_args(argv)
    package, module = cast("str", args.handler).rsplit(".", 1)
    port = cast("int", args.port)
    host = cast("str", args.host)
    workdir = os.path.realpath(cast("str", args.workdir))
    sys.path.append(workdir)

    try:
        run_uvicorn(package=package, module=module, host=host, port=port, workdir=workdir)
    except ModuleNotFoundError:
        logger.info("uvicorn not found, falling back to wsgiref")
        logger.info("Install uvicorn for hot-reloading support")
    else:
        return 0
    try:
        run_wsgi(package=package, module=module, host=host, port=port)
    except KeyboardInterrupt:
        logger.info("Shutting down...")

    return 0


if __name__ == "__main__":
    prog = "python3 -m lambda_dev_server"
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    raise SystemExit(main())
