"""Start Cashflow Lab v5.1 from Spyder with F5. Keep the console running.
This helper reads the project files and streams errors to the Spyder console.
It does not change the project, install anything, or publish the app.
"""

import os
import queue
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.request import build_opener, ProxyHandler


def find_app():
    """Run the matching app next to this script, regardless of Spyder's working directory."""
    here = Path(__file__).resolve().parent
    required = (
        "app.py",
        "education.py",
        "identity.py",
        "theme.css",
        "assistant.py",
        "guide.py",
        "simulation.py",
        "analysis.py",
        "data_analysis.py",
        "economic_data.csv",
        "requirements.txt",
    )
    missing = [name for name in required if not (here / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing in {here}\n{', '.join(missing)}\n"
            "Extract the entire Cashflow_Lab_v5.zip into a new folder. "
            "Open START_CASHFLOW_51.py from that folder in Spyder."
        )
    app = here / "app.py"
    if 'BUILD = "v5.1"' not in app.read_text(encoding="utf-8"):
        raise RuntimeError(f"{app} is from a different release. Extract the ZIP into a fresh folder.")
    return app


def free_port():
    for port in [*range(8551, 8571), 0]:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return sock.getsockname()[1]
            except OSError:
                continue
    raise OSError("Windows could not open a local port for the dashboard.")


def start():
    print("Starting Cashflow Lab v5.1", flush=True)
    app = find_app()
    python = Path(sys.executable)
    # Spyder on Windows may use pythonw, which has no console.
    if python.name.lower() == "pythonw.exe" and python.with_name("python.exe").exists():
        python = python.with_name("python.exe")

    port = free_port()
    url = f"http://127.0.0.1:{port}"
    launch_url = url + "/?build=51"
    args = [
        str(python),
        "-u",
        "-m",
        "streamlit",
        "run",
        str(app),
        "--server.address=127.0.0.1",
        f"--server.port={port}",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
    ]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    # Include packages available to the Spyder kernel in the child process.
    extra = [p for p in sys.path if p and Path(p).name in ("site-packages", "dist-packages")]
    env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys([str(app.parent)] + extra))
    print("Python:", python)
    from importlib.util import find_spec

    missing = [
        m
        for m in ("streamlit", "numpy", "pandas", "matplotlib", "altair", "onnxruntime", "tokenizers")
        if find_spec(m) is None
    ]
    if missing:
        print("Packages not found:", ", ".join(missing))
        print("Install dependencies in the Spyder console with this command, then restart the kernel.")
        print(f'%pip install -r "{app.parent / "requirements.txt"}"')
        if any(m not in ("onnxruntime", "tokenizers") for m in missing):
            return
        print("Starting with the built-in keyword guide.")
    print("Dashboard:", app)
    print("Starting Streamlit. Leave this console open. Press Ctrl+C to stop.", flush=True)
    proc = subprocess.Popen(
        args,
        cwd=app.parent,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    messages = queue.Queue()

    def read_output():
        for line in proc.stdout:
            messages.put(line.rstrip())

    reader = threading.Thread(target=read_output, daemon=True)
    reader.start()
    opener = build_opener(ProxyHandler({}))
    ready = False
    started = time.monotonic()
    try:
        while True:
            code = proc.poll()
            if code is not None:
                reader.join(timeout=2)
            while not messages.empty():
                print(messages.get(), flush=True)
            if code is not None:
                print(f"Streamlit exited with code {code}. See the output above.")
                break
            if not ready:
                try:
                    with opener.open(url + "/_stcore/health", timeout=0.5) as response:
                        ready = response.status == 200
                except OSError:
                    pass
                if ready:
                    print("Open this link:", launch_url, flush=True)
                    print("Look for the v5.1 badge next to Cashflow Lab.", flush=True)
                    try:
                        webbrowser.open_new_tab(launch_url)
                    except (OSError, webbrowser.Error):
                        print("Open the link manually in your browser.")
                elif time.monotonic() - started > 60:
                    print("No response after 60 seconds. Check the startup messages above.")
                    break
            time.sleep(0.2)
    except KeyboardInterrupt:
        print("Stopping Cashflow Lab.")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        reader.join(timeout=2)
        proc.stdout.close()


if __name__ == "__main__":
    start()
