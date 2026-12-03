"""Serve only dist/ and expose an ephemeral Cloudflare Quick Tunnel."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import threading


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloudflared", default=shutil.which("cloudflared"), help="Path to official cloudflared executable")
    parser.add_argument("--port", type=int, default=4173)
    args = parser.parse_args()
    if not args.cloudflared:
        raise SystemExit("Install the official cloudflared binary, or pass --cloudflared PATH. See docs/HOSTING.md.")
    site = Path(__file__).resolve().parents[1] / "dist"
    if not (site / "index.html").is_file():
        raise SystemExit("Build the site first: npm ci; npm run build")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(SimpleHTTPRequestHandler, directory=str(site)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    process = None
    try:
        process = subprocess.Popen([args.cloudflared, "tunnel", "--url", f"http://127.0.0.1:{args.port}", "--protocol", "http2", "--no-autoupdate"])
        print("The public URL is printed below. It works only while this command and computer remain running.", flush=True)
        process.wait()
    except KeyboardInterrupt:
        pass
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=15)
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
