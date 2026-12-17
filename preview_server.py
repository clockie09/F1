"""Serve the generated dashboard and refresh it when its Python source changes."""

import json
import logging
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


LOGGER = logging.getLogger("beyond_the_grid.preview")
PROJECT_DIR = Path(__file__).resolve().parent
APP_DIR = PROJECT_DIR / "beyond_the_grid"
APP_FILE = APP_DIR / "index.html"
GENERATOR_FILE = PROJECT_DIR / "Beyond the Grid.py"
PORT = 8765
WATCH_INTERVAL_SECONDS = 1

RELOAD_SCRIPT = """<script>
(() => {
  let lastVersion;
  async function checkForUpdates() {
    try {
      const response = await fetch("/__version", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`Preview version check failed: HTTP ${response.status}`);
      }
      const { version } = await response.json();
      if (lastVersion && version !== lastVersion) {
        window.location.reload();
      }
      lastVersion = version;
    } catch (error) {
      console.error("[preview] Unable to check for app updates", error);
    }
  }
  checkForUpdates();
  window.setInterval(checkForUpdates, 1000);
})();
</script>"""


class PreviewHandler(SimpleHTTPRequestHandler):
    """Serve the app assets and add a local-only browser reload check."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def do_GET(self):
        request_path = urlsplit(self.path).path
        if request_path == "/__version":
            version = str(APP_FILE.stat().st_mtime_ns)
            body = json.dumps({"version": version}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if request_path in {"/", "/index.html"}:
            page = APP_FILE.read_text(encoding="utf-8")
            page = page.replace("</body>", f"{RELOAD_SCRIPT}\n</body>")
            body = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        super().do_GET()

    def log_message(self, format_string, *args):
        LOGGER.info("%s - %s", self.address_string(), format_string % args)


def refresh_when_generator_changes(stop_event):
    """Regenerate the page whenever the Python source file is saved."""
    last_modified = GENERATOR_FILE.stat().st_mtime_ns
    while not stop_event.wait(WATCH_INTERVAL_SECONDS):
        try:
            modified = GENERATOR_FILE.stat().st_mtime_ns
        except OSError:
            LOGGER.exception("Unable to check the app generator timestamp")
            continue

        if modified == last_modified:
            continue

        last_modified = modified
        LOGGER.info("Generator changed; refreshing the app")
        try:
            result = subprocess.run(
                [sys.executable, str(GENERATOR_FILE), "--refresh"],
                cwd=PROJECT_DIR,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError:
            LOGGER.exception("Unable to start the app refresh process")
            continue

        if result.stdout.strip():
            LOGGER.info("%s", result.stdout.strip())
        if result.returncode:
            LOGGER.error(
                "App refresh failed with exit code %d: %s",
                result.returncode,
                result.stderr.strip(),
            )
        else:
            LOGGER.info("App refresh completed; connected browsers will reload")


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    if not APP_FILE.is_file():
        raise FileNotFoundError(
            f"Generated app not found at {APP_FILE}. Run "
            '"python "Beyond the Grid.py"" before starting the preview.'
        )

    stop_event = threading.Event()
    watcher = threading.Thread(
        target=refresh_when_generator_changes,
        args=(stop_event,),
        name="app-refresh-watcher",
        daemon=True,
    )
    watcher.start()

    server = ThreadingHTTPServer(("127.0.0.1", PORT), PreviewHandler)
    LOGGER.info("Serving Beyond The Grid at http://127.0.0.1:%d/", PORT)
    LOGGER.info("Watching %s for changes", GENERATOR_FILE)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("Stopping the Beyond The Grid preview server")
    finally:
        stop_event.set()
        server.server_close()
        watcher.join(timeout=WATCH_INTERVAL_SECONDS + 1)


if __name__ == "__main__":
    main()
