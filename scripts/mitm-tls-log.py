"""A mitmproxy addon that logs which hosts a client asked for and how each TLS handshake ended.

It writes host names, ports and mitmproxy's own error text. It writes no path, no header and no
body, so its file is safe to read where a raw capture is not. One JSON line per event:

- ``connect``: the client asked the proxy for a tunnel to ``host:port``. ``read`` says whether the
  proxy's allow list makes it open that tunnel's TLS (true) or pass the bytes through (false).
- ``client-ok``: the client finished a TLS handshake with the proxy's certificate for ``sni``.
- ``client-failed``: it did not. From the proxy this is what a pinned certificate, or a CA the
  client does not trust, looks like. ``error`` is mitmproxy's reason.
- ``server-failed``: the proxy's own handshake with the real server failed.

Use: ``mitmdump -s scripts/mitm-tls-log.py --set tlslog=workspace/traffic/<name>.tls.jsonl``
(``scripts/mitm.sh`` does). Summarize a file with ``python3 scripts/mitm-tls-log.py <file>``.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any


def read_by_proxy(host: str, port: int, allow: list[str], ignore: list[str]) -> bool:
    """Whether mitmproxy opens the TLS of ``host:port``; it matches its lists against host:port."""
    name = f"{host}:{port}"
    if ignore:
        return not any(re.search(rex, name, re.IGNORECASE) for rex in ignore)
    if allow:
        return any(re.search(rex, name, re.IGNORECASE) for rex in allow)
    return True


def summarize(lines: list[dict[str, Any]]) -> list[str]:
    """One row per host: tunnels asked for, whether the proxy read them, handshakes by outcome."""
    asked: Counter[str] = Counter()
    read: dict[str, bool] = {}
    outcome: dict[str, Counter[str]] = {}
    for line in lines:
        host = line.get("host") or line.get("sni") or "(no name)"
        if line["event"] == "connect":
            asked[host] += 1
            read[host] = bool(line.get("read"))
        else:
            outcome.setdefault(host, Counter())[line["event"]] += 1
    rows = []
    for host in sorted(set(asked) | set(outcome)):
        got = outcome.get(host, Counter())
        rows.append(
            f"{host}\ttunnels={asked[host]}\tread={'yes' if read.get(host) else 'no'}"
            f"\tclient-ok={got['client-ok']}\tclient-failed={got['client-failed']}"
            f"\tserver-failed={got['server-failed']}"
        )
    return rows


class TlsLog:
    """The addon itself. mitmproxy is imported in its methods, so the summary runs without it."""

    def load(self, loader: Any) -> None:
        loader.add_option("tlslog", str, "", "file for the connection events, one JSON line each")

    def _write(self, event: str, **fields: Any) -> None:
        from mitmproxy import ctx

        if not ctx.options.tlslog:
            return
        line = {"t": round(time.time(), 3), "event": event, **fields}
        with Path(ctx.options.tlslog).open("a", encoding="utf-8") as out:
            out.write(json.dumps(line) + "\n")

    def http_connect(self, flow: Any) -> None:
        from mitmproxy import ctx

        host, port = flow.request.host, flow.request.port
        read = read_by_proxy(
            host, port, list(ctx.options.allow_hosts), list(ctx.options.ignore_hosts)
        )
        self._write("connect", host=host, port=port, read=read)

    def tls_established_client(self, data: Any) -> None:
        self._write("client-ok", sni=data.conn.sni)

    def tls_failed_client(self, data: Any) -> None:
        self._write("client-failed", sni=data.conn.sni, error=str(data.conn.error))

    def tls_failed_server(self, data: Any) -> None:
        address = data.context.server.address
        self._write(
            "server-failed", host=address[0] if address else None, error=str(data.conn.error)
        )


addons = [TlsLog()]

if __name__ == "__main__":
    with Path(sys.argv[1]).open(encoding="utf-8") as source:
        print("\n".join(summarize([json.loads(row) for row in source if row.strip()])))
