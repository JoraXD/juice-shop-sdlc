#!/usr/bin/env python3
"""Isolated staging deploy and rollback drill.

One command promotes pinned Juice Shop images through a localhost gateway,
refuses a release that fails the health contract, then restores the previous
digest after the live container dies. Binds 127.0.0.1 only.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path.home() / "juiceshop-cd"
STATE = ROOT / "state.json"
PIDFILE = ROOT / "gateway.pid"
GATEWAY_PORT = 3080
PREV_IMAGE = os.environ.get("CD_PREV_IMAGE", "bkimminich/juice-shop:v17.3.0")
CANDIDATE_IMAGE = os.environ.get("CD_CANDIDATE_IMAGE", "bkimminich/juice-shop:v20.2.0")
BAD_IMAGE = os.environ.get("CD_BAD_IMAGE", "nginx:1.27-alpine")
NET = "js-cd-net"
HOP = {
    "connection",
    "keep-alive",
    "proxy-connection",
    "transfer-encoding",
    "upgrade",
    "te",
    "trailer",
}

EVIDENCE: Path
LOGF: Path | None = None


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg: str) -> None:
    line = f"{now()} {msg}"
    print(line, flush=True)
    if LOGF is not None:
        with LOGF.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")


def run(cmd: list[str], check: bool = True, timeout: int = 900) -> subprocess.CompletedProcess[str]:
    log("+ " + " ".join(cmd))
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
    if proc.stdout.strip():
        log(proc.stdout.rstrip())
    if proc.stderr.strip():
        log(proc.stderr.rstrip())
    if check and proc.returncode != 0:
        raise SystemExit(f"command failed ({proc.returncode}): {' '.join(cmd)}")
    return proc


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8"))


def save_state(state: dict) -> None:
    tmp = STATE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(STATE)


def image_info(ref: str) -> dict:
    raw = subprocess.check_output(["docker", "image", "inspect", ref], text=True)
    data = json.loads(raw)[0]
    return {
        "ref": ref,
        "id": data["Id"],
        "repoDigests": data.get("RepoDigests") or [],
        "created": data.get("Created"),
        "user": (data.get("Config") or {}).get("User") or "",
    }


def parse_version(body: bytes) -> str | None:
    try:
        data = json.loads(body.decode("utf-8", "replace"))
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and isinstance(data.get("version"), str) and data["version"]:
        return data["version"]
    return None


def login_probe(base: str, email: str, password: str, timeout: float = 8) -> dict:
    url = urlsplit(base)
    payload = json.dumps({"email": email, "password": password}).encode()
    conn = HTTPConnection(url.hostname or "127.0.0.1", url.port or 80, timeout=timeout)
    try:
        conn.request(
            "POST",
            "/rest/user/login",
            body=payload,
            headers={
                "Host": f"{url.hostname}:{url.port}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Content-Length": str(len(payload)),
                "Connection": "close",
            },
        )
        resp = conn.getresponse()
        body = resp.read(200_000)
        token = False
        try:
            data = json.loads(body.decode("utf-8", "replace"))
            auth = data.get("authentication") if isinstance(data, dict) else None
            token = isinstance(auth, dict) and isinstance(auth.get("token"), str) and bool(auth["token"])
        except json.JSONDecodeError:
            token = False
        return {"status": resp.status, "token": token, "body": body[:240].decode("utf-8", "replace")}
    except Exception as exc:
        return {"status": 0, "token": False, "body": str(exc)}
    finally:
        conn.close()


def sqli_probe(base: str) -> dict:
    return login_probe(base, "' or '1'='1' --", "anything")


def expect_sqli(name: str, base: str, mode: str) -> dict:
    result = sqli_probe(base)
    write_json(EVIDENCE / f"{name}.json", result)
    log(f"sqli {name} status={result['status']} token={result['token']} body={result['body'][:120]!r}")
    if mode == "token" and not (result["status"] == 200 and result["token"]):
        raise SystemExit(f"{name} expected a login token, got {result}")
    if mode == "reject" and not (result["status"] == 401 and not result["token"]):
        raise SystemExit(f"{name} expected 401 without a token, got {result}")
    return result


def probe(base: str, path: str = "/rest/admin/application-version", timeout: float = 4) -> tuple[int, bytes, str | None]:
    url = urlsplit(base)
    conn = HTTPConnection(url.hostname or "127.0.0.1", url.port or 80, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Host": f"{url.hostname}:{url.port}", "Accept": "application/json", "Connection": "close"})
        resp = conn.getresponse()
        body = resp.read(200_000)
        return resp.status, body, parse_version(body)
    except Exception as exc:
        return 0, str(exc).encode(), None
    finally:
        conn.close()


def wait_version(base: str, timeout_s: float) -> tuple[str, float]:
    start = time.time()
    deadline = start + timeout_s
    last = "no response"
    while time.time() < deadline:
        status, body, version = probe(base)
        if version:
            return version, time.time() - start
        last = f"status={status} body={body[:120]!r}"
        time.sleep(2)
    raise TimeoutError(f"{base} not healthy in {timeout_s}s ({last})")


def container_running(name: str) -> bool:
    proc = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", name],
        text=True,
        capture_output=True,
    )
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def start_slot(name: str, host_port: int, container_port: int, image: str, volume: str | None, cap_drop: bool) -> str:
    cmd = [
        "docker", "run", "-d",
        "--name", name,
        "--network", NET,
        "-p", f"127.0.0.1:{host_port}:{container_port}",
        "--memory", "1536m",
        "--pids-limit", "512",
        "--security-opt", "no-new-privileges:true",
    ]
    if cap_drop:
        cmd.extend(["--cap-drop", "ALL"])
    if volume:
        cmd.extend(["-v", f"{volume}:/juice-shop/data"])
    cmd.append(image)
    proc = run(cmd)
    cid = proc.stdout.strip().splitlines()[-1].strip()
    return cid


def ensure_slot(name: str, host_port: int, container_port: int, image: str, volume: str | None) -> dict:
    run(["docker", "rm", "-f", name], check=False)
    cid = start_slot(name, host_port, container_port, image, volume, cap_drop=True)
    time.sleep(3)
    if container_running(name):
        return {"container": cid, "capDrop": True, "port": host_port}
    log(f"{name} exited with --cap-drop ALL; recreating without it")
    logs = subprocess.run(["docker", "logs", name], text=True, capture_output=True)
    log((logs.stderr or logs.stdout or "")[-1500:])
    run(["docker", "rm", "-f", name], check=False)
    cid = start_slot(name, host_port, container_port, image, volume, cap_drop=False)
    return {"container": cid, "capDrop": False, "port": host_port}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        self._proxy()

    def do_HEAD(self) -> None:
        self._proxy()

    def do_POST(self) -> None:
        self._proxy()

    def do_PUT(self) -> None:
        self._proxy()

    def do_DELETE(self) -> None:
        self._proxy()

    def do_OPTIONS(self) -> None:
        self._proxy()

    def _proxy(self) -> None:
        try:
            state = load_state()
        except Exception as exc:
            self._fail(503, f"no state: {exc}")
            return
        upstream = urlsplit(state["upstream"])
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length) if length else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        headers["Host"] = upstream.netloc
        headers["Connection"] = "close"
        conn = HTTPConnection(upstream.hostname, upstream.port, timeout=60)
        try:
            conn.request(self.command, self.path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            status = resp.status
            resp_headers = resp.getheaders()
        except Exception as exc:
            self._fail(502, f"upstream down: {exc}", state)
            return
        finally:
            conn.close()
        self.send_response(status)
        skip = HOP | {"content-length", "content-encoding"}
        # urllib/http.client already decoded chunked; keep content-encoding if present
        # only when we did not transcode. We pass bytes through, so keep encoding.
        skip.discard("content-encoding")
        for key, value in resp_headers:
            if key.lower() not in (HOP | {"content-length"}):
                self.send_header(key, value)
        self.send_header("X-Staging-Slot", state.get("slot", ""))
        self.send_header("X-Staging-Image", state.get("image", ""))
        self.send_header("X-Staging-Digest", state.get("digest", ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _fail(self, status: int, message: str, state: dict | None = None) -> None:
        data = message.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        if state:
            self.send_header("X-Staging-Slot", state.get("slot", ""))
            self.send_header("X-Staging-Image", state.get("image", ""))
            self.send_header("X-Staging-Digest", state.get("digest", ""))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args: object) -> None:
        return


def serve_gateway() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", GATEWAY_PORT), Handler)
    PIDFILE.write_text(str(os.getpid()), encoding="utf-8")
    log(f"gateway listening 127.0.0.1:{GATEWAY_PORT}")
    server.serve_forever()


def stop_old_gateway() -> None:
    if not PIDFILE.exists():
        return
    try:
        pid = int(PIDFILE.read_text().strip())
    except ValueError:
        return
    try:
        os.kill(pid, signal.SIGTERM)
        log(f"stopped previous gateway pid {pid}")
        time.sleep(0.4)
    except ProcessLookupError:
        pass
    PIDFILE.unlink(missing_ok=True)


def spawn_gateway() -> subprocess.Popen[bytes]:
    stop_old_gateway()
    proc = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "gateway"],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    PIDFILE.write_text(str(proc.pid), encoding="utf-8")
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            conn = HTTPConnection("127.0.0.1", GATEWAY_PORT, timeout=1)
            conn.request("GET", "/cd-probe", headers={"Host": f"127.0.0.1:{GATEWAY_PORT}", "Connection": "close"})
            conn.getresponse().read()
            conn.close()
            return proc
        except Exception:
            time.sleep(0.2)
    raise SystemExit("gateway did not start")


def point(slot: str, port: int, image: str, info: dict) -> None:
    digest = info["repoDigests"][0] if info["repoDigests"] else info["id"]
    save_state({
        "slot": slot,
        "upstream": f"http://127.0.0.1:{port}",
        "image": image,
        "digest": digest,
        "imageId": info["id"],
        "switchedAt": now(),
    })
    log(f"gateway -> {slot} {image} {digest}")


def record_probe(name: str, base: str) -> dict:
    status, body, version = probe(base)
    path = EVIDENCE / f"{name}.json"
    path.write_bytes(body if body.startswith(b"{") or body.startswith(b"[") else json.dumps({
        "status": status, "body": body.decode("utf-8", "replace")[:500]
    }, indent=2).encode())
    # always also store a wrapper
    wrapped = {"status": status, "version": version, "bodyFile": path.name, "base": base, "at": now()}
    write_json(EVIDENCE / f"{name}.meta.json", wrapped)
    log(f"probe {name} status={status} version={version}")
    return wrapped


def screenshot(name: str, url: str) -> None:
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not Path(chrome).exists():
        log("chrome missing, skip screenshot")
        return
    out = EVIDENCE / name
    udd = tempfile.mkdtemp(prefix="js-cd-chrome-")
    cmd = [
        chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-device-scale-factor=1", "--window-size=1320,900",
        f"--user-data-dir={udd}", "--virtual-time-budget=20000",
        "--no-first-run", "--no-default-browser-check",
        f"--screenshot={out}", url,
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=60)
    log(f"screenshot {name} exit={proc.returncode} bytes={out.stat().st_size if out.exists() else 0}")
    if proc.stderr.strip():
        log(proc.stderr.strip().splitlines()[-3:][0] if proc.stderr.strip() else "")
    dom = subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={udd}-dom",
         "--virtual-time-budget=20000", "--dump-dom", url],
        text=True, capture_output=True, timeout=60,
    )
    text = dom.stdout or ""
    (EVIDENCE / name.replace(".png", ".dom.html")).write_text(text, encoding="utf-8")
    for token in ("17.3.0", "20.2.0", "OWASP Juice Shop"):
        if token in text:
            log(f"dom {name} contains {token}")
    shutil.rmtree(udd, ignore_errors=True)
    shutil.rmtree(udd + "-dom", ignore_errors=True)


def prepare() -> None:
    global EVIDENCE, LOGF
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    EVIDENCE = ROOT / "evidence" / stamp
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    LOGF = EVIDENCE / "drill.log"
    log(f"evidence {EVIDENCE}")
    run(["docker", "version", "--format", "client={{.Client.Version}} server={{.Server.Version}}"])
    for image in (PREV_IMAGE, CANDIDATE_IMAGE, BAD_IMAGE):
        local = subprocess.run(["docker", "image", "inspect", image], capture_output=True)
        if local.returncode == 0 and image.startswith("juiceshop-patched:"):
            log(f"using local image {image}")
            continue
        run(["docker", "pull", "-q", image])
    run(["docker", "network", "create", NET], check=False)
    for name in ("js-cd-blue", "js-cd-green", "js-cd-bad"):
        run(["docker", "rm", "-f", name], check=False)
    for vol in ("js-cd-data-blue", "js-cd-data-green"):
        run(["docker", "volume", "create", vol])
    infos = {ref: image_info(ref) for ref in (PREV_IMAGE, CANDIDATE_IMAGE, BAD_IMAGE)}
    write_json(EVIDENCE / "images.json", infos)
    for ref, info in infos.items():
        log(f"image {ref} id={info['id']} digests={info['repoDigests']} user={info['user']!r}")
    return infos


def drill() -> None:
    infos = prepare()
    summary: dict = {"startedAt": now(), "steps": []}
    # placeholder so the gateway can boot before the first slot is ready
    save_state({"slot": "none", "upstream": "http://127.0.0.1:9", "image": "", "digest": ""})
    spawn_gateway()

    log("STEP deploy previous release")
    t0 = time.time()
    blue = ensure_slot("js-cd-blue", 3017, 3000, PREV_IMAGE, "js-cd-data-blue")
    version, ready = wait_version("http://127.0.0.1:3017", 180)
    prev_mode = os.environ.get("CD_PREV_SQLI", "")
    if prev_mode:
        expect_sqli("01-previous-sqli", "http://127.0.0.1:3017", prev_mode)
    point("blue", 3017, PREV_IMAGE, infos[PREV_IMAGE])
    via = record_probe("01-initial-via-gateway", f"http://127.0.0.1:{GATEWAY_PORT}")
    if via["version"] != version:
        raise SystemExit(f"gateway version {via['version']} != slot {version}")
    summary["steps"].append({
        "step": "deploy-previous",
        "image": PREV_IMAGE,
        "digest": load_state()["digest"],
        "version": version,
        "readySeconds": round(time.time() - t0, 2),
        "capDrop": blue["capDrop"],
        "directReadySeconds": round(ready, 2),
    })
    log(f"previous live version={version} ready={time.time()-t0:.1f}s")

    log("STEP promote candidate")
    t1 = time.time()
    green = ensure_slot("js-cd-green", 3020, 3000, CANDIDATE_IMAGE, "js-cd-data-green")
    version_b, ready_b = wait_version("http://127.0.0.1:3020", 180)
    cand_mode = os.environ.get("CD_CANDIDATE_SQLI", "")
    if cand_mode:
        expect_sqli("02-candidate-sqli", "http://127.0.0.1:3020", cand_mode)
    # traffic stays on blue until the candidate is healthy
    still = record_probe("02-still-previous-before-switch", f"http://127.0.0.1:{GATEWAY_PORT}")
    if still["version"] != version:
        raise SystemExit("traffic moved before the health gate")
    point("green", 3020, CANDIDATE_IMAGE, infos[CANDIDATE_IMAGE])
    promoted = record_probe("03-promoted-via-gateway", f"http://127.0.0.1:{GATEWAY_PORT}")
    if promoted["version"] != version_b:
        raise SystemExit("promote did not reach the gateway")
    if cand_mode:
        expect_sqli("03-promoted-sqli", f"http://127.0.0.1:{GATEWAY_PORT}", cand_mode)
    summary["steps"].append({
        "step": "promote-candidate",
        "image": CANDIDATE_IMAGE,
        "digest": load_state()["digest"],
        "version": version_b,
        "previousKept": PREV_IMAGE,
        "readySeconds": round(time.time() - t1, 2),
        "capDrop": green["capDrop"],
        "gateHeldPrevious": still["version"],
    })
    log(f"candidate live version={version_b}")
    for shot, url in (
        ("03-promoted-home.png", f"http://127.0.0.1:{GATEWAY_PORT}/#/"),
        ("03-promoted-about.png", f"http://127.0.0.1:{GATEWAY_PORT}/#/about"),
    ):
        try:
            screenshot(shot, url)
        except Exception as exc:
            log(f"screenshot {shot} failed: {exc}")

    log("STEP reject bad release")
    bad = ensure_slot("js-cd-bad", 3099, 80, BAD_IMAGE, None)
    time.sleep(1)
    status, body, bad_version = probe("http://127.0.0.1:3099")
    log(f"bad direct status={status} version={bad_version} body={body[:80]!r}")
    if bad_version:
        raise SystemExit("bad image unexpectedly satisfied the Juice Shop version contract")
    held = record_probe("04-after-bad-promote-gateway", f"http://127.0.0.1:{GATEWAY_PORT}")
    if held["version"] != version_b:
        raise SystemExit("bad release received traffic")
    if cand_mode:
        expect_sqli("04-after-bad-sqli", f"http://127.0.0.1:{GATEWAY_PORT}", cand_mode)
    run(["docker", "rm", "-f", "js-cd-bad"], check=False)
    summary["steps"].append({
        "step": "reject-bad-release",
        "image": BAD_IMAGE,
        "directStatus": status,
        "parsedVersion": bad_version,
        "gatewayUnchanged": held["version"],
        "capDrop": bad["capDrop"],
    })

    log("STEP stop previous slot, then crash the candidate")
    run(["docker", "stop", "-t", "5", "js-cd-blue"])
    held2 = record_probe("05-previous-stopped-gateway-still-candidate", f"http://127.0.0.1:{GATEWAY_PORT}")
    if held2["version"] != version_b:
        raise SystemExit("stopping the idle slot disturbed traffic")

    killed = {"at": 0.0, "go": False}
    result: dict = {}

    def watchdog() -> None:
        fails = 0
        while not killed["go"]:
            time.sleep(0.2)
        while True:
            status_g, _body, ver = probe(f"http://127.0.0.1:{GATEWAY_PORT}")
            if ver:
                fails = 0
                log(f"watchdog healthy version={ver}")
                time.sleep(1)
                continue
            fails += 1
            log(f"watchdog probe fail #{fails} status={status_g}")
            if fails >= 2:
                log("AUTO-ROLLBACK start retained previous slot")
                run(["docker", "start", "js-cd-blue"])
                restored, _ready = wait_version("http://127.0.0.1:3017", 180)
                point("blue", 3017, PREV_IMAGE, infos[PREV_IMAGE])
                confirmed, _ = wait_version(f"http://127.0.0.1:{GATEWAY_PORT}", 30)
                elapsed = time.time() - killed["at"]
                result.update({
                    "restoredDirect": restored,
                    "restoredGateway": confirmed,
                    "elapsedSeconds": round(elapsed, 2),
                    "failCount": fails,
                })
                log(f"AUTO-ROLLBACK confirmed version={confirmed} elapsed={elapsed:.2f}s")
                return
            time.sleep(1)

    thread = threading.Thread(target=watchdog, daemon=True)
    thread.start()
    time.sleep(1.5)
    killed["at"] = time.time()
    killed["go"] = True
    log("chaos: docker kill js-cd-green")
    run(["docker", "kill", "js-cd-green"])
    thread.join(timeout=240)
    if not result:
        raise SystemExit("watchdog did not roll back")
    rolled = record_probe("06-rolled-back-via-gateway", f"http://127.0.0.1:{GATEWAY_PORT}")
    if rolled["version"] != version:
        raise SystemExit(f"rollback gateway version {rolled['version']} != {version}")
    if prev_mode:
        expect_sqli("06-rolled-back-sqli", f"http://127.0.0.1:{GATEWAY_PORT}", prev_mode)
    summary["steps"].append({
        "step": "auto-rollback",
        "killed": CANDIDATE_IMAGE,
        "restored": PREV_IMAGE,
        "digest": load_state()["digest"],
        **result,
    })
    for shot, url in (
        ("06-rolled-back-home.png", f"http://127.0.0.1:{GATEWAY_PORT}/#/"),
        ("06-rolled-back-about.png", f"http://127.0.0.1:{GATEWAY_PORT}/#/about"),
    ):
        try:
            screenshot(shot, url)
        except Exception as exc:
            log(f"screenshot {shot} failed: {exc}")

    ps = subprocess.run(["docker", "ps", "-a", "--filter", "name=js-cd-", "--format", "{{.Names}}\t{{.Status}}\t{{.Image}}\t{{.Ports}}"], text=True, capture_output=True)
    (EVIDENCE / "docker-ps.txt").write_text(ps.stdout, encoding="utf-8")
    log(ps.stdout.rstrip())
    summary["finishedAt"] = now()
    summary["gateway"] = f"http://127.0.0.1:{GATEWAY_PORT}"
    summary["final"] = load_state()
    write_json(EVIDENCE / "summary.json", summary)
    # stable pointer for the write-up
    (ROOT / "evidence" / "LATEST").write_text(str(EVIDENCE) + "\n", encoding="utf-8")
    log("DRILL OK")
    log(json.dumps(summary, indent=2))


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "gateway":
        serve_gateway()
    elif cmd == "run":
        drill()
    elif cmd == "status":
        print(STATE.read_text())
        status, body, version = probe(f"http://127.0.0.1:{GATEWAY_PORT}")
        print(f"gateway status={status} version={version} body={body[:200]!r}")
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
