"""Start the local FastAPI and Streamlit processes together."""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

from review_support import ROOT


def port_available(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def wait_ready(process, url, seconds=40):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Service exited before becoming ready: {url}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Service did not become ready: {url}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--ui-port", type=int, default=8501)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    ports = (args.api_port, args.ui_port)
    if len(set(ports)) != 2 or any(not 1024 <= p <= 65535 for p in ports):
        parser.error("Choose two distinct ports between 1024 and 65535.")
    for port in ports:
        if not port_available(port):
            parser.error(f"Port {port} is already in use. Choose another port.")

    env = {**os.environ, "KELVIN_API_PORT": str(args.api_port)}
    children = []
    ui_url = f"http://127.0.0.1:{args.ui_port}"
    try:
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1", "--port", str(args.api_port)],
            cwd=ROOT, env=env,
        )
        children.append(api)
        wait_ready(api, f"http://127.0.0.1:{args.api_port}/health")
        ui = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true",
             "--server.address", "127.0.0.1", "--server.port", str(args.ui_port),
             "--browser.gatherUsageStats", "false"],
            cwd=ROOT, env=env,
        )
        children.append(ui)
        wait_ready(ui, ui_url + "/_stcore/health")
        print(f"Dashboard: {ui_url}\nAPI docs: http://127.0.0.1:{args.api_port}/docs", flush=True)
        if not args.no_browser:
            webbrowser.open(ui_url)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise RuntimeError("A service stopped unexpectedly.")
    except KeyboardInterrupt:
        pass
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
