import argparse
import os
import socket
import threading
import time
import webbrowser

import uvicorn


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    port = int(os.getenv("GEOAGENT_PORT", "8765"))
    if not 1024 <= port <= 65535:
        raise SystemExit("Use a GEOAGENT_PORT between 1024 and 65535.")
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            raise SystemExit("Port unavailable. Close GeoAgent or set GEOAGENT_PORT.") from exc
        server = uvicorn.Server(uvicorn.Config("geoagent.api:app", port=port))
        url = f"http://127.0.0.1:{port}/"
        print(f"GeoAgent {url}  Press Ctrl+C to stop.", flush=True)

        def launch():
            while not server.started and not server.should_exit:
                time.sleep(0.1)
            if server.started:
                webbrowser.open(url)

        if not args.no_browser:
            threading.Thread(target=launch, daemon=True).start()
        try:
            server.run(sockets=[sock])
        except KeyboardInterrupt:
            return
        if not server.started:
            raise SystemExit("Startup failed. Run setup.ps1 -Refresh to rebuild the data.")


if __name__ == "__main__":
    main()
