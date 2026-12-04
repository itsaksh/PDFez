"""PDFez desktop app: opens the editor in its own native window (no browser, no terminal).

Dev:   python pdfez_desktop.py
Build: see build_exe.ps1 (PyInstaller -> dist/PDFez/PDFez.exe)

How it works: the same process is started twice. With `--serve PORT` it runs the Streamlit
engine (bound to 127.0.0.1 only, so nothing on the network can reach it). Without arguments
it starts that engine, waits until it is healthy, and shows it in a native window.
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request

FROZEN = getattr(sys, "frozen", False)
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def serve(port: int) -> None:
    # Env vars are read at import time and beat every other setting, so the local-only
    # binding cannot be lost (a frozen build otherwise thinks it is in dev mode, port 3000).
    os.environ.update({
        "STREAMLIT_GLOBAL_DEVELOPMENT_MODE": "false",
        "STREAMLIT_SERVER_PORT": str(port),
        "STREAMLIT_SERVER_ADDRESS": "127.0.0.1",
        "STREAMLIT_SERVER_HEADLESS": "true",
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
    })
    from streamlit.web import cli
    os.chdir(BASE)
    sys.argv = ["streamlit", "run", os.path.join(BASE, "app.py"),
                "--server.port", str(port), "--server.address", "127.0.0.1",
                "--server.headless", "true", "--browser.gatherUsageStats", "false",
                "--global.developmentMode", "false", "--server.enableXsrfProtection", "true",
                "--server.maxUploadSize", "50", "--client.toolbarMode", "viewer",
                "--client.showErrorDetails", "false"]
    cli.main()


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_healthy(port: int, proc: subprocess.Popen, timeout: float = 60) -> bool:
    url = f"http://127.0.0.1:{port}/_stcore/health"
    end = time.time() + timeout
    while time.time() < end and proc.poll() is None:
        try:
            if urllib.request.urlopen(url, timeout=1).status == 200:
                return True
        except Exception:
            time.sleep(0.3)
    return False


def find_app_browser() -> str | None:
    import shutil
    names = ["msedge", "chrome"]
    for n in names:
        found = shutil.which(n)
        if found:
            return found
    roots = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    for r in roots:
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            path = os.path.join(r, rel)
            if r and os.path.exists(path):
                return path
    return None


def log_error(text: str) -> str:
    folder = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PDFez")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "error.log")
    with open(path, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    return path


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--serve":
        serve(int(sys.argv[2]))
        return
    port = free_port()
    cmd = [sys.executable, "--serve", str(port)] if FROZEN else [
        sys.executable, os.path.abspath(__file__), "--serve", str(port)]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proc = subprocess.Popen(cmd, creationflags=flags)
    url = f"http://127.0.0.1:{port}"
    try:
        if not wait_healthy(port, proc):
            raise RuntimeError("PDFez engine failed to start.")
        browser = find_app_browser()
        if browser:
            # Edge/Chrome "app mode": its own window, no tabs or address bar. A private
            # profile folder makes the process live exactly as long as the window.
            profile = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
                                   "PDFez", "profile")
            win = subprocess.Popen([browser, f"--app={url}", f"--user-data-dir={profile}",
                                    "--no-first-run", "--no-default-browser-check",
                                    "--window-size=1400,900"])
            win.wait()
        else:
            import webbrowser
            webbrowser.open(url)
            while proc.poll() is None:
                time.sleep(1)
    except Exception:
        import traceback
        where = log_error(traceback.format_exc())
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"PDFez could not start.\nDetails: {where}",
                                             "PDFez", 0x10)
        except Exception:
            pass
    finally:
        proc.terminate()


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
