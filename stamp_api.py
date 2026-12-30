import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

from stamp_engine import stamp_context


class StampHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        request = urlsplit(self.path)
        if request.path != "/stamp":
            self.send_json(404, {"error": "Route not found"})
            return

        folios = parse_qs(request.query).get("folio", [])
        if len(folios) != 1 or len(folios[0]) > 240:
            self.send_json(400, {"error": "A single valid folio is required"})
            return

        try:
            context = stamp_context(folios[0])
        except (FileNotFoundError, ValueError):
            self.send_json(404, {"error": "Published report unavailable"})
            return
        except OSError:
            self.send_json(503, {"error": "Stamp source unavailable"})
            return

        self.send_json(200, {
            field: context[field]
            for field in (
                "folio", "report_sha256", "title", "reported_at", "place",
                "volunteers", "waste_total_kg", "stamp",
            )
        })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18412)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    port = 0 if args.self_test else args.port
    with ThreadingHTTPServer(("127.0.0.1", port), StampHandler) as server:
        if not args.self_test:
            server.serve_forever()
            return

        folio = "impact:mastodon-117543450677947796:63bd7579826e971f93543ae768be9de1"
        expected = "bd89b3a872c3a80caf2bbe9c2ce70e0d752bc1b1d0153c1c557b67cde04b4d1d"
        runner = Thread(target=server.serve_forever)
        runner.start()
        try:
            query = urlencode({"folio": folio})
            url = f"http://127.0.0.1:{server.server_port}/stamp?{query}"
            with urlopen(url, timeout=10) as response:
                result = json.load(response)
            if result["folio"] != folio or (result["stamp"] or {}).get("txid") != expected:
                raise SystemExit("La respuesta no coincide con el Stamp de Canek.")
            print("HTTP verificado para Canek:", result["stamp"]["url"])
        finally:
            server.shutdown()
            runner.join()


if __name__ == "__main__":
    main()
