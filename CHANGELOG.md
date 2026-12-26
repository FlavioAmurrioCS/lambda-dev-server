# lambda-dev-server Change Log

## v0.1.0 - 2026-12-26

### Added

- `lambda-dev-server --version` prints the installed version.

### Removed

- Support for Python 3.9 and 3.10. `lambda-dev-server` now requires Python 3.11 or newer. Users on Python 3.9 and 3.10 can stay on v0.0.8.

### Fixed

- `lambda-dev-server` works on Windows with `uvicorn` installed. It never started there, because `uvicorn` could not read a file that was still open.
- `--workdir` works with `uvicorn` installed, and hot reloading watches that folder. The server did not start before.
- Several servers can run from the same folder. They deleted each other's helper files before. The server no longer writes files to that folder.

## v0.0.8 - 2025-10-06

Releases up to v0.0.8 came before this changelog. Their notes are on the
[GitHub releases page](https://github.com/FlavioAmurrioCS/lambda-dev-server/releases).
