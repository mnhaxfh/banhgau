"""Run the local API and Vite together and stop both when the launcher exits."""

import argparse
import os
import socket
import subprocess
import sys
import time
from contextlib import ExitStack, closing
from pathlib import Path
from urllib.request import ProxyHandler, build_opener


PROJECT = Path(__file__).resolve().parent.parent
HOST = "127.0.0.1"


def check_port(port: int) -> None:
    with closing(socket.socket()) as candidate:
        try:
            candidate.bind((HOST, port))
        except OSError as exc:
            raise SystemExit(f"Port {port} is unavailable. Choose a different port.") from exc


def wait_for_api(process: subprocess.Popen, port: int) -> None:
    opener = build_opener(ProxyHandler({}))
    deadline = time.monotonic() + 20
    while process.poll() is None and time.monotonic() < deadline:
        try:
            with opener.open(f"http://{HOST}:{port}/api/health", timeout=0.5) as response:
                if response.status == 200 and process.poll() is None:
                    return
        except OSError:
            time.sleep(0.15)
    raise SystemExit("Web API did not start. Check its error above.")


def stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5173)
    parser.add_argument("--api-port", type=int, default=8766)
    args = parser.parse_args()
    if args.port == args.api_port or not all(1 <= port <= 65535 for port in (args.port, args.api_port)):
        parser.error("Provide two distinct ports between 1 and 65535.")
    check_port(args.port)
    check_port(args.api_port)
    frontend = PROJECT / "web"
    vite = frontend / "node_modules" / "vite" / "bin" / "vite.js"
    environment = dict(os.environ)
    if not environment.get("BANHGAU_DICTIONARY_PATH") and not (PROJECT / "data/dictionary.db").exists():
        from scripts.build_open_dictionary import OUTPUT, build
        if not OUTPUT.is_file():
            build(OUTPUT)
        environment["BANHGAU_DICTIONARY_PATH"] = str(OUTPUT)
    try:
        with ExitStack() as processes:
            backend = subprocess.Popen([
                sys.executable, "-B", "-m", "uvicorn", "app.web_api:app", "--host", HOST,
                "--port", str(args.api_port), "--no-access-log",
            ], cwd=PROJECT, env=environment)
            processes.callback(stop, backend)
            wait_for_api(backend, args.api_port)
            client = subprocess.Popen([
                "node", str(vite), "--host", HOST, "--port", str(args.port), "--strictPort",
            ], cwd=frontend, env={**os.environ, "BANHGAU_API_PORT": str(args.api_port)})
            processes.callback(stop, client)
            while backend.poll() is None and client.poll() is None:
                time.sleep(0.25)
            return backend.returncode or client.returncode or 0
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
