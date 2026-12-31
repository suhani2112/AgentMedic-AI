"""Run a real public metadata read locally. No package code is downloaded or executed."""
import json
import re
import httpx
from monitor import Monitor

NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,79}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][a-zA-Z0-9.+-]+)?")


def lookup(name, monitor, client, on_forecast=None, on_result=None):
    if not NAME.fullmatch(name):
        raise ValueError("Use a lowercase unscoped package name")

    def read(url):
        try:
            with client.stream("GET", url, timeout=6, follow_redirects=False) as res:
                if res.status_code in (502, 503, 504):
                    raise ConnectionError("Upstream unavailable")
                res.raise_for_status()
                data = bytearray()
                for chunk in res.iter_bytes(16384):
                    data.extend(chunk)
                    if len(data) > 524288:
                        raise ValueError("Metadata too large")
                try:
                    doc = json.loads(data)
                except (ValueError, RecursionError):
                    return None
                if isinstance(doc, dict):
                    return dict(name=doc.get("name"), version=doc.get("version"), source=url)
        except httpx.TimeoutException as exc:
            raise TimeoutError("Read timed out") from exc

    def valid(row):
        return bool(row and row["name"] == name and isinstance(row["version"], str)
                    and VERSION.fullmatch(row["version"]))

    return monitor.read("npm.metadata", lambda: read(f"https://registry.npmjs.org/{name}/latest"),
                        valid, fallback=lambda: read(f"https://cdn.jsdelivr.net/npm/{name}@latest/package.json"),
                        on_forecast=on_forecast, on_result=on_result)


if __name__ == "__main__":
    import sys
    with httpx.Client() as client:
        print(lookup(sys.argv[1] if len(sys.argv)>1 else "express", Monitor(), client, print))
