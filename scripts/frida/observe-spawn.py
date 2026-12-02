#!/usr/bin/env python3
"""Keep the observe-only hooks of notify-observe.js on every process of one Android app.

A push usually wakes a new process, and a hook attached by pid dies with the old one. This
runner asks frida-server to hold each new app process at its start (spawn gating), loads the
hooks into the ones that belong to the package, and lets every process go at once. It starts
nothing, stops nothing and changes no behavior.

Run it with the Python of the frida-tools install, on the rooted emulator with frida-server up:

    "$(uv tool dir)/frida-tools/bin/python" scripts/frida/observe-spawn.py \
        com.duolingo workspace/<dir>/frida-events.jsonl

Frida 17 gives a script loaded through its API no Java bridge, so the hooks are bundled with
`frida-java-bridge` first. The build directory (default workspace/tools/frida-agent) needs
`npm install frida-java-bridge` once.

Output: one JSON object per line. Lines with "runner" are this script's own (attached,
spawn-passed, detached); the others are the hooks' messages. The file holds raw payloads, so it
stays under workspace/.
"""

from __future__ import annotations

import contextlib
import json
import queue
import sys
import time
from pathlib import Path

import frida

HOOKS = Path(__file__).with_name("notify-observe.js")
BRIDGE = 'import Java from "frida-java-bridge";\nglobalThis.Java = Java;\n'
ENTRY = 'import "./bridge.js";\nimport "./hooks.js";\n'


def build(build_dir: Path) -> str:
    if not (build_dir / "node_modules" / "frida-java-bridge").is_dir():
        sys.exit(f"run `npm install frida-java-bridge` in {build_dir} first")
    (build_dir / "hooks.js").write_text(HOOKS.read_text())
    (build_dir / "bridge.js").write_text(BRIDGE)
    (build_dir / "entry.js").write_text(ENTRY)
    return frida.Compiler().build("entry.js", project_root=str(build_dir.resolve()))


def main() -> int:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    package, out_path = sys.argv[1], Path(sys.argv[2])
    build_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("workspace/tools/frida-agent")
    source = build(build_dir)
    device = frida.get_usb_device(timeout=10)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out = out_path.open("a", buffering=1)
    todo: queue.Queue[tuple] = queue.Queue()  # Frida calls back on its own thread; work here
    sessions: dict[int, frida.core.Session] = {}

    def write(record: dict) -> None:
        out.write(json.dumps({"host_time": time.strftime("%Y-%m-%d %H:%M:%S %Z"), **record}) + "\n")

    def ours(identifier: str | None) -> bool:
        return identifier == package or (identifier or "").startswith(package + ":")

    def instrument(pid: int, at_spawn: bool) -> None:
        try:
            session = device.attach(pid)
            session.on("detached", lambda reason, *_: todo.put(("detached", pid, reason)))
            script = session.create_script(source)
            script.on("message", lambda message, _data: todo.put(("message", pid, message)))
            script.load()
            sessions[pid] = session
            write({"runner": "attached", "pid": pid, "at_spawn": at_spawn})
        except Exception as error:  # the process must go on whatever happens here
            write({"runner": "attach-failed", "pid": pid, "error": str(error)})
        finally:
            if at_spawn:
                device.resume(pid)

    device.on("spawn-added", lambda spawn: todo.put(("spawn", spawn.pid, spawn.identifier)))
    device.on("lost", lambda: todo.put(("lost", 0, None)))
    device.enable_spawn_gating()
    for spawn in device.enumerate_pending_spawn():
        todo.put(("spawn", spawn.pid, spawn.identifier))
    for app in device.enumerate_applications():
        if app.identifier == package and app.pid:
            instrument(app.pid, at_spawn=False)
    write({"runner": "started", "package": package, "frida": frida.__version__})

    try:
        while True:
            kind, pid, detail = todo.get()
            if kind == "spawn":
                if ours(detail):
                    instrument(pid, at_spawn=True)
                else:
                    device.resume(pid)
                    write({"runner": "spawn-passed", "pid": pid, "identifier": detail})
            elif kind == "message":
                payload = detail.get("payload") if detail.get("type") == "send" else detail
                write({"pid": pid, **(payload if isinstance(payload, dict) else {"raw": payload})})
            elif kind == "detached":
                sessions.pop(pid, None)
                write({"runner": "detached", "pid": pid, "reason": str(detail)})
            elif kind == "lost":
                write({"runner": "device-lost"})
                return 4
    except KeyboardInterrupt:
        return 0
    finally:
        with contextlib.suppress(Exception):  # the device may already be gone
            device.disable_spawn_gating()
        out.close()


if __name__ == "__main__":
    sys.exit(main())
