from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime
from typing import Any, Dict, List, Optional

GITHUB_EVENTS_URL = "https://api.github.com/users/{username}/events"

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="github-activity",
                                description="Mostrar actividad reciente de un usuario de GitHub")
    p.add_argument("username", help="Nombre de usuario de GitHub")
    p.add_argument("-n", "--num", type=int, default=10,
                   help="Número máximo de eventos a mostrar (por defecto: 10)")
    p.add_argument("--type", type=str, default=None,
                   help="Filtrar por tipo de evento (ej: PushEvent, IssuesEvent, WatchEvent)")
    return p.parse_args()

def _build_request(username: str) -> urllib.request.Request:
    url = GITHUB_EVENTS_URL.format(username=username)
    headers = {"User-Agent": "github-activity-cli"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
    return urllib.request.Request(url, headers=headers)

def fetch_events(username: str, timeout: int = 10) -> List[Dict[str, Any]]:
    """
    Llama a la API pública de GitHub y devuelve la lista de eventos.
    Lanza ValueError si el usuario no existe y RuntimeError para otros errores.
    """
    req = _build_request(username)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            data = json.loads(raw)
    except urllib.error.HTTPError as e:
        # Intentamos leer el cuerpo de error JSON (si existe)
        try:
            body = e.read().decode("utf-8")
            err = json.loads(body)
            msg = err.get("message", "")
        except Exception:
            msg = ""
        if e.code == 404:
            raise ValueError(f"Usuario '{username}' no encontrado (HTTP 404).")
        if e.code == 403 and "rate limit" in (msg or "").lower():
            raise RuntimeError(f"Límite de API superado: {msg or 'rate limit'}.")
        raise RuntimeError(f"HTTP Error {e.code}: {msg or e.reason}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Error de conexión: {e.reason}")
    except json.JSONDecodeError:
        raise RuntimeError("Respuesta no es JSON válido.")

    # GitHub a veces devuelve un objeto con "message" en errores raros
    if isinstance(data, dict) and data.get("message"):
        msg = data.get("message")
        if "Not Found" in msg:
            raise ValueError(f"Usuario '{username}' no encontrado: {msg}")
        if "rate limit" in msg.lower():
            raise RuntimeError(f"Límite de API superado: {msg}")
        # Otros mensajes de error
        raise RuntimeError(f"Error de la API: {msg}")

    if not isinstance(data, list):
        raise RuntimeError("Respuesta inesperada de la API (no es una lista de eventos).")

    return data

def parse_iso_datetime(s: Optional[str]) -> Optional[datetime]:
    """Convierte '2020-01-01T12:00:00Z' a datetime UTC; devuelve None si s es None/inválido."""
    if not s:
        return None
    try:
        # GitHub usa 'Z' para UTC; strptime lo maneja con el formato siguiente
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        # Intento fallback con fromisoformat (sin Z)
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None

def short_dt(dt: Optional[datetime]) -> str:
    if not dt:
        return "?"
    return dt.strftime("%Y-%m-%d %H:%M:%S UTC")

def format_event(event: Dict[str, Any]) -> str:
    """Devuelve una línea human-readable para un evento de GitHub."""
    etype = event.get("type", "UnknownEvent")
    repo = event.get("repo", {}).get("name", "<repo>")
    payload = event.get("payload", {})

    # Fecha/tiempo si está disponible
    created_at = parse_iso_datetime(event.get("created_at"))
    time_str = short_dt(created_at)

    if etype == "PushEvent":
        commits = len(payload.get("commits", []))
        # Intentamos obtener mensaje del último commit si existe
        last_msg = ""
        if payload.get("commits"):
            last = payload["commits"][-1]
            last_msg = f' — "{last.get("message", "")}"' if last.get("message") else ""
        return f"{time_str} — Pushed {commits} commit{'s' if commits != 1 else ''} to {repo}{last_msg}"
    if etype == "IssuesEvent":
        action = payload.get("action", "performed").capitalize()
        title = payload.get("issue", {}).get("title")
        return f"{time_str} — {action} an issue in {repo}" + (f': "{title}"' if title else "")
    if etype == "IssueCommentEvent":
        title = payload.get("issue", {}).get("title")
        return f"{time_str} — Commented on an issue in {repo}" + (f': "{title}"' if title else "")
    if etype == "PullRequestEvent":
        action = payload.get("action", "performed").capitalize()
        title = payload.get("pull_request", {}).get("title")
        return f"{time_str} — {action} a pull request in {repo}" + (f': "{title}"' if title else "")
    if etype == "WatchEvent":
        # WatchEvent generalmente es "star"
        return f"{time_str} — Starred {repo}"
    if etype == "ForkEvent":
        forkee = payload.get("forkee", {}).get("full_name")
        return f"{time_str} — Forked {repo}" + (f" → {forkee}" if forkee else "")
    if etype == "CreateEvent":
        ref_type = payload.get("ref_type", "resource")
        ref = payload.get("ref")
        return f"{time_str} — Created {ref_type} {ref or ''} in {repo}".strip()
    if etype == "DeleteEvent":
        ref_type = payload.get("ref_type", "resource")
        ref = payload.get("ref")
        return f"{time_str} — Deleted {ref_type} {ref or ''} in {repo}".strip()
    if etype == "ReleaseEvent":
        action = payload.get("action", "performed").capitalize()
        tag = payload.get("release", {}).get("tag_name")
        return f"{time_str} — {action} release {tag or ''} in {repo}".strip()

    # Fallback genérico
    return f"{time_str} — {etype} in {repo}"

def main() -> None:
    args = parse_args()
    try:
        events = fetch_events(args.username)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if not events:
        print(f"El usuario '{args.username}' no tiene actividad reciente disponible.")
        sys.exit(0)

    # Aplicar filtro por tipo si se indicó
    if args.type:
        events = [ev for ev in events if ev.get("type") == args.type]

    to_show = min(args.num, len(events))
    for ev in events[:to_show]:
        try:
            print(f"- {format_event(ev)}")
        except Exception:
            # Nunca queremos que un problema en un solo evento rompa todo el script
            print(f"- [Error formateando evento] raw-type={ev.get('type')} repo={ev.get('repo', {}).get('name')}")
    # Exit normal
    sys.exit(0)

if __name__ == "__main__":
    main()