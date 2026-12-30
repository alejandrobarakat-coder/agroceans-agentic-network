import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from stamp_api import StampHandler

SITE = Path(__file__).resolve().parent / "agent-site"


class PreviewHandler(SimpleHTTPRequestHandler, StampHandler):

    def do_GET(self):
        path = urlsplit(self.path).path
        prefix = "/agroceans-agents/"

        if path in (
            prefix + "api/stamp",
            prefix + "api/reports",
        ):
            self.path = self.path.replace(
                prefix + "api/", "/", 1
            )
            return StampHandler.do_GET(self)

        if path.startswith(prefix):
            self.path = self.path[len(prefix) - 1:]

        return SimpleHTTPRequestHandler.do_GET(self)


def make_server(port=18412):
    handler = partial(PreviewHandler, directory=str(SITE))
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18412)
    args = parser.parse_args()

    with make_server(args.port) as server:
        server.serve_forever()
