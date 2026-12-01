"""Real loopback HTTP checks with public synthetic fixtures, never real inference."""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".cache" / "security-012"
WORK.mkdir(parents=True, exist_ok=True)
ADMIN = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
KEY = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
ORIGIN = {"origin": "http://127.0.0.1:5173"}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def available(port):
    with socket.socket() as connection:
        try:
            connection.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def main():
    report = {
        "kind": "real loopback HTTP; synthetic credentials; no LLM inference",
        "checks": [],
        "disk_initial": {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")},
    }
    for port in (8000, 5173, 11434):
        require(available(port), "Required local port already occupied")
    environment = os.environ.copy()
    environment.update(
        AUTH_ENABLED="true",
        ADMIN_AUTH_SECRET=ADMIN,
        LLM_GATEWAY_API_KEY=KEY,
        APP_ENV="development",
        APP_API_PREFIX="/api/v1",
        PYTHONDONTWRITEBYTECODE="1",
        TMP=str(WORK),
        TEMP=str(WORK),
    )
    processes = []
    logs = []
    try:
        for name, command, cwd in (
            (
                "backend",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                    "--no-proxy-headers",
                    "--no-access-log",
                ],
                ROOT / "backend",
            ),
            (
                "vite",
                [shutil.which("node"), "node_modules/vite/bin/vite.js"],
                ROOT / "frontend",
            ),
        ):
            log = (WORK / f"{name}.log").open("wb")
            logs.append(log)
            processes.append(
                subprocess.Popen(
                    command,
                    cwd=cwd,
                    env=environment,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            )
        with httpx.Client(
            base_url="http://127.0.0.1:8000", trust_env=False, timeout=5
        ) as client:
            for _ in range(100):
                try:
                    if client.get("/api/v1/health").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)

            def check(label, response, status):
                require(response.status_code == status, label)
                require(
                    ADMIN not in response.text and KEY not in response.text,
                    "Response leaked credential",
                )
                report["checks"].append({"name": label, "status": status})
                return response

            check("health", client.get("/api/v1/health"), 200)
            check(
                "invalid login",
                client.post(
                    "/api/v1/auth/login", json={"secret": "wrong"}, headers=ORIGIN
                ),
                401,
            )
            response = check(
                "valid login",
                client.post(
                    "/api/v1/auth/login", json={"secret": ADMIN}, headers=ORIGIN
                ),
                200,
            )
            require(
                "HttpOnly" in response.headers.get("set-cookie", ""), "Missing HttpOnly"
            )
            token = client.cookies.get("btc_agent_session")
            csrf = response.json()["csrf_token"]
            check("session", client.get("/api/v1/auth/session"), 200)
            check(
                "logout without CSRF",
                client.post("/api/v1/auth/logout", json={}, headers=ORIGIN),
                403,
            )
            check(
                "logout",
                client.post(
                    "/api/v1/auth/logout",
                    json={},
                    headers={**ORIGIN, "x-csrf-token": csrf},
                ),
                204,
            )
            client.cookies.set("btc_agent_session", token)
            check("revoked cookie", client.get("/api/v1/auth/session"), 401)
            for key, status in ((None, 401), ("wrong", 401), (KEY, 503)):
                check(
                    "gateway "
                    + (
                        "missing"
                        if key is None
                        else "disabled"
                        if key == KEY
                        else "incorrect"
                    ),
                    client.post(
                        "/api/v1/llm/diagnostic/propose",
                        json={},
                        headers={"x-api-key": key} if key else {},
                    ),
                    status,
                )
            check(
                "external Origin",
                client.post(
                    "/api/v1/auth/login",
                    json={"secret": ADMIN},
                    headers={"origin": "http://evil.test"},
                ),
                403,
            )
            check(
                "external Host",
                client.get("/api/v1/health", headers={"host": "evil.test"}),
                400,
            )
        with httpx.Client(
            base_url="http://127.0.0.1:5173", trust_env=False, timeout=5
        ) as browser:
            for _ in range(100):
                try:
                    if browser.get("/").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)
            html = check("Vite HTML", browser.get("/"), 200)
            require("<html" in html.text, "Missing HTML")
            report["html_security_headers"] = {
                k: html.headers.get(k)
                for k in (
                    "x-content-type-options",
                    "referrer-policy",
                    "x-frame-options",
                    "content-security-policy",
                )
            }
            check("proxy health", browser.get("/api/v1/health"), 200)
            response = check(
                "proxy login",
                browser.post(
                    "/api/v1/auth/login", json={"secret": ADMIN}, headers=ORIGIN
                ),
                200,
            )
            check("proxy session", browser.get("/api/v1/auth/session"), 200)
            check(
                "proxy preserves external Origin",
                browser.post(
                    "/api/v1/auth/login",
                    json={"secret": ADMIN},
                    headers={"origin": "http://evil.test"},
                ),
                403,
            )
            check(
                "proxy logout",
                browser.post(
                    "/api/v1/auth/logout",
                    json={},
                    headers={**ORIGIN, "x-csrf-token": response.json()["csrf_token"]},
                ),
                204,
            )
            for path in (
                "/api/v1/llm/diagnostic/propose",
                "/api/v1/health/extra",
                "/api/v1/auth/login/extra",
            ):
                response = browser.post(path, json={})
                require(response.status_code == 404, "Proxy boundary not exact")
                report["checks"].append({"name": "proxy blocks " + path, "status": 404})
        bundle = b"".join(
            p.read_bytes() for p in (ROOT / "frontend/dist").rglob("*") if p.is_file()
        )
        require(
            ADMIN.encode() not in bundle and KEY.encode() not in bundle,
            "Bundle credential leak",
        )
        report["bundle_synthetic_credentials_absent"] = True
        report["visual_interactive_browser"] = "pending; HTTP only"
    finally:
        for process in processes:
            process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        for log in logs:
            log.close()
        for log_path in WORK.glob("*.log"):
            log = log_path.read_text(encoding="utf-8", errors="replace")
            require(ADMIN not in log and KEY not in log, "Server log credential leak")
        report["own_processes_stopped"] = all(p.poll() is not None for p in processes)
        report["ports_free"] = {str(p): available(p) for p in (8000, 5173, 11434)}
        report["disk_final"] = {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")}
        (WORK / "http-result.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
    require(all(report["ports_free"].values()), "Local ports still occupied")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
