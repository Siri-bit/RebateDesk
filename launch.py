"""Start a loopback-only demo and open the browser once the server is ready."""
import os
import socket
import threading
import time
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = int(os.getenv("REBATE_PORT", "8000"))


def open_browser():
    for _ in range(80):
        try:
            with socket.create_connection((HOST, PORT), timeout=0.2):
                break
        except OSError:
            time.sleep(.15)
    else:
        return
    if not os.environ.get("REBATE_NO_BROWSER"):
        webbrowser.open(f"http://{HOST}:{PORT}/")


if __name__ == "__main__":
    with socket.socket() as sock:
        try:
            sock.bind((HOST, PORT))
        except OSError:
            raise SystemExit(f"Port {PORT} is busy. Stop the previous server or set REBATE_PORT to 8001.")
    print(f"RebateDesk will open at http://{HOST}:{PORT}/  |  Ctrl+C to stop", flush=True)
    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run("app.main:app", host=HOST, port=PORT)
