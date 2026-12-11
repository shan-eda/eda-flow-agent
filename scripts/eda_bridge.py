"""Connect to JLCEDA Pro via official native CLI (lceda-pro.exe) and invoke verified code.

Uses only the Python 3.8+ standard library; never retries a code-execution request.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WINDOWS_CLI_CANDIDATES = (
    r"D:\LCEDA-Pro\lceda-pro.exe",
    r"C:\Program Files\LCEDA-Pro\lceda-pro.exe",
    r"C:\Program Files\lceda-pro\lceda-pro.exe",
    r"C:\LCEDA-Pro\lceda-pro.exe",
    r"D:\Program Files\LCEDA-Pro\lceda-pro.exe",
)

PROBE = """return {
  project: await eda.dmt_Project.getCurrentProjectInfo(),
  document: await eda.dmt_SelectControl.getCurrentDocumentInfo()
};"""


def resolve_cli_bin() -> str | None:
    """Locate the official lceda-pro CLI executable."""
    env_bin = os.environ.get("LCEDA_PRO_BIN", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin
    which_bin = shutil.which("lceda-pro")
    if which_bin:
        return which_bin
    if os.name == "nt":
        for candidate in WINDOWS_CLI_CANDIDATES:
            if Path(candidate).is_file():
                return candidate
    return None


def _parse_envelope(raw_stdout: str, raw_stderr: str, returncode: int) -> dict:
    text = (raw_stdout or "").strip()
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last != -1 and last >= first:
        try:
            return json.loads(text[first : last + 1])
        except json.JSONDecodeError:
            pass
    detail = (raw_stderr or text or f"exit code {returncode}").strip()
    raise RuntimeError(f"lceda-pro CLI returned invalid output: {detail[:500]}")


def _run_cli(
    args: list[str],
    stdin_text: str | None = None,
    timeout: float = 60.0,
    bin_path: str | None = None,
) -> tuple[str, dict]:
    cli = bin_path or resolve_cli_bin()
    if not cli:
        raise RuntimeError(
            "Official JLCEDA Pro CLI (lceda-pro.exe) not found; install V4.1.60+ or set LCEDA_PRO_BIN."
        )
    try:
        proc = subprocess.run(
            [cli, *args],
            input=stdin_text,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"lceda-pro CLI timed out ({timeout}s): {' '.join(args)}") from exc
    except OSError as exc:
        raise RuntimeError(f"Failed to launch lceda-pro CLI ({cli}): {exc}") from exc

    env = _parse_envelope(proc.stdout, proc.stderr, proc.returncode)
    return cli, env


def _format_cli_error(env: dict, fallback: str) -> str:
    err = env.get("error")
    if isinstance(err, dict):
        code = err.get("code") or ""
        msg = err.get("message") or str(err)
        prefix = f"[{code}] " if code else ""
        base_msg = f"{prefix}{msg}"
    elif err:
        base_msg = str(err)
    else:
        base_msg = fallback
    logs = env.get("logs") or []
    if logs:
        tail = "; ".join(str(x) for x in logs[-5:])
        base_msg = f"{base_msg} (logs: {tail})"
    return base_msg


def discover() -> tuple[str | None, dict]:
    """Check lceda-pro doctor; return (cli_path, doctor_value) when connected."""
    cli = resolve_cli_bin()
    if not cli:
        return None, {"error": "lceda-pro.exe not found"}
    try:
        _, env = _run_cli(["doctor"], timeout=15.0, bin_path=cli)
    except RuntimeError as exc:
        return None, {"error": str(exc)}
    if not env.get("ok"):
        return None, {"error": _format_cli_error(env, "lceda-pro doctor failed"), "raw": env}
    val = env.get("value") or {}
    if not val.get("connected"):
        return None, val
    return cli, val


def list_sessions(bin_path: str | None = None) -> list[dict]:
    """Return alive editor sessions from `lceda-pro session list`."""
    _, env = _run_cli(["session", "list"], timeout=15.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to list EDA sessions"))
    sessions = []
    for item in env.get("value") or []:
        if item.get("status") != "alive":
            continue
        enriched = dict(item)
        enriched["windowId"] = item.get("sessionId")
        enriched["connected"] = True
        sessions.append(enriched)
    return sessions


def resolve_session(bin_path: str | None, requested: str | None) -> str:
    """Resolve target sessionId from requested ID or require a single alive session."""
    sessions = list_sessions(bin_path)
    if not sessions:
        raise RuntimeError("No alive JLCEDA Pro session found; open JLCEDA Pro and the target project first.")
    if requested:
        if not any(s.get("sessionId") == requested for s in sessions):
            raise RuntimeError(f"Requested EDA session is not alive: {requested}; run sessions to inspect current IDs.")
        return requested
    if len(sessions) != 1:
        raise RuntimeError("Multiple EDA sessions found; run sessions and specify --session (or --window-id).")
    return sessions[0]["sessionId"]


def invoke(
    bin_path: str | None,
    session_id: str,
    code: str,
    timeout: float = 60.0,
    args_json: str | None = None,
):
    """Execute JS snippet in the target session via `lceda-pro invoke --code-file -`. Never retries."""
    timeout_ms = max(1000, int(float(timeout) * 1000))
    proc_timeout = max(float(timeout) + 15.0, 20.0)
    cli_args = ["invoke", "--session", str(session_id), "--code-file", "-", "--timeout", str(timeout_ms)]
    if args_json is not None:
        parsed = json.loads(args_json)
        if not isinstance(parsed, dict):
            raise ValueError("--args must be a JSON object (e.g. '{\"a\":1}').")
        cli_args.extend(["--args", json.dumps(parsed, ensure_ascii=False)])
    _, env = _run_cli(
        cli_args,
        stdin_text=code,
        timeout=proc_timeout,
        bin_path=bin_path,
    )
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "EDA invoke failed"))
    return env.get("value")


def guarded_code(code: str, project: str, document: str) -> str:
    # Serialize expected project/document UUIDs as JSON data before running payload.
    expected = json.dumps({"project": project, "document": document})
    return """const __edaflowTarget = %s;
const __edaflowProj = await eda.dmt_Project.getCurrentProjectInfo();
const __edaflowDoc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (__edaflowProj?.uuid !== __edaflowTarget.project ||
    __edaflowDoc?.uuid !== __edaflowTarget.document) {
  throw new Error('Active project or document UUID mismatch; re-run probe before writing.');
}
return await (async () => {
%s
})();""" % (expected, code)


def doc_api(
    class_name: str | None = None,
    method_name: str | None = None,
    search: str | None = None,
    bin_path: str | None = None,
) -> dict:
    """Query static `eda` API reference via `lceda-pro doc api`."""
    if search and (class_name or method_name):
        raise RuntimeError("--search cannot be combined with --class-name or --method-name.")
    args = ["doc", "api"]
    if search:
        args.extend(["--search", search])
    else:
        if class_name:
            args.extend(["--class-name", class_name])
        if method_name:
            if not class_name:
                raise RuntimeError("--method-name requires class_name.")
            args.extend(["--method-name", method_name])
    _, env = _run_cli(args, timeout=25.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to query doc api"))
    return env.get("value") or {}


def doc_format(
    class_name: str | None = None,
    search: str | None = None,
    bin_path: str | None = None,
) -> dict:
    """Query eprj3 design format reference via `lceda-pro doc format`."""
    if search and class_name:
        raise RuntimeError("--search cannot be combined with type_name.")
    args = ["doc", "format"]
    if search:
        args.extend(["--search", search])
    elif class_name:
        args.extend(["--class-name", class_name])
    _, env = _run_cli(args, timeout=25.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to query doc format"))
    return env.get("value") or {}


def doc_external(
    session_id: str,
    class_name: str | None = None,
    method_name: str | None = None,
    bin_path: str | None = None,
) -> dict:
    """Query extension-injected external API reference via `lceda-pro doc external`."""
    args = ["doc", "external", "--session", str(session_id)]
    if class_name:
        args.extend(["--class-name", class_name])
    if method_name:
        if not class_name:
            raise RuntimeError("--method-name requires --class-name.")
        args.extend(["--method-name", method_name])
    _, env = _run_cli(args, timeout=25.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to query doc external"))
    return env.get("value") or {}


def api_search(query: str, limit: int = 30, bin_path: str | None = None) -> dict:
    """Search classes and methods via native `doc api --search`, with bilingual token fallback."""
    cleaned = query.strip()
    if not cleaned:
        raise RuntimeError("api search requires at least one keyword.")

    native_val = doc_api(search=cleaned, bin_path=bin_path)
    native_matches = native_val.get("matches") or []
    if native_matches:
        return {
            "query": cleaned,
            "mode": "native-search",
            "total": native_val.get("total", len(native_matches)),
            "matched_count": len(native_matches),
            "matches": native_matches[:limit],
            "hint": "Use `eda_bridge.py api class <Name>` to inspect methods/fields, then `eda_bridge.py api method <ClassName> <MethodName>` for signature and examples.",
        }

    val = doc_api(bin_path=bin_path)
    types = val.get("types") or []
    tokens = [t.casefold() for t in cleaned.split() if t.strip()]
    matches = []
    for item in types:
        haystack = f"{item.get('name', '')} {item.get('comment', '')}".casefold()
        if all(tok in haystack for tok in tokens):
            matches.append(item)
    return {
        "query": cleaned,
        "mode": "token-fallback",
        "total_types": len(types),
        "matched_count": len(matches),
        "matches": matches[:limit],
        "hint": "Use `eda_bridge.py api class <Name>` to inspect methods/fields, then `eda_bridge.py api method <ClassName> <MethodName>` for signature and examples.",
    }


def query_mode(bin_path: str | None = None) -> dict:
    """Query current JLCEDA Pro run mode via `lceda-pro mode query`."""
    _, env = _run_cli(["mode", "query"], timeout=15.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to query run mode"))
    return env.get("value") or {}


def list_functions(session_id: str, bin_path: str | None = None):
    """List extensions known to the target session via `lceda-pro functions`."""
    _, env = _run_cli(["functions", "--session", str(session_id)], timeout=20.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to list session functions"))
    return env.get("value")


def format_validate(
    file_path: Path,
    lenient: bool = False,
    no_schema: bool = False,
    max_problems: int | None = None,
    bin_path: str | None = None,
) -> dict:
    """Validate an eprj3 source file via `lceda-pro format validate`."""
    args = ["format", "validate", "--file", str(file_path)]
    if lenient:
        args.append("--lenient")
    if no_schema:
        args.append("--no-schema")
    if max_problems is not None:
        args.extend(["--max-problems", str(max_problems)])
    _, env = _run_cli(args, timeout=30.0, bin_path=bin_path)
    if not env.get("ok"):
        raise RuntimeError(_format_cli_error(env, "Failed to run format validate"))
    return env


def _add_session_arg(parser: argparse.ArgumentParser, required: bool = False) -> None:
    parser.add_argument(
        "--session", "--window-id", "--window",
        dest="session_id",
        required=required,
        help="Target EDA sessionId (aliases: --window-id, --window)",
    )


def _write_output(result: dict, output_path: Path | None) -> int:
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(text, encoding="utf-8")
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("discover", "status"):
        p = sub.add_parser(name, help="Check official lceda-pro CLI connectivity and alive sessions")
        p.add_argument("--output", type=Path)

    for name in ("sessions", "windows"):
        p = sub.add_parser(name, help="List alive JLCEDA Pro sessions")
        p.add_argument("--output", type=Path)

    p_mode = sub.add_parser("mode", help="Query current JLCEDA Pro run mode (OFFLINE / HALF_OFFLINE / ONLINE)")
    p_mode.add_argument("--output", type=Path)

    p_fn = sub.add_parser("functions", help="List extensions known to the target EDA session")
    _add_session_arg(p_fn, required=False)
    p_fn.add_argument("--output", type=Path)

    p_val = sub.add_parser("validate", help="Validate an eprj3 source file (.esch2/.epcb2/.epan2)")
    p_val.add_argument("--file", required=True, type=Path)
    p_val.add_argument("--lenient", action="store_true")
    p_val.add_argument("--no-schema", action="store_true")
    p_val.add_argument("--max-problems", type=int)
    p_val.add_argument("--output", type=Path)

    p_probe = sub.add_parser("probe", help="Read current project and active document UUIDs")
    _add_session_arg(p_probe, required=False)
    p_probe.add_argument("--timeout", type=float, default=30.0)
    p_probe.add_argument("--output", type=Path)

    for name in ("execute", "exec"):
        p_exec = sub.add_parser(name, help="Execute guarded JS file in a verified project/document")
        _add_session_arg(p_exec, required=True)
        p_exec.add_argument("--project", required=True)
        p_exec.add_argument("--document", required=True)
        p_exec.add_argument("--file", required=True, type=Path, help="JS file path, or - for stdin")
        p_exec.add_argument("--args", dest="args_json", help="Optional JSON object passed as __CLI__.args")
        p_exec.add_argument("--timeout", type=float, default=60.0)
        p_exec.add_argument("--output", type=Path)

    p_api = sub.add_parser("api", help="Query built-in official API and format docs via lceda-pro doc")
    api_sub = p_api.add_subparsers(dest="api_cmd", required=True)

    p_search = api_sub.add_parser("search", help="Keyword search across classes, methods, and doc comments")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=30)
    p_search.add_argument("--output", type=Path)

    p_cls = api_sub.add_parser("class", help="Show methods/fields of a class, interface, or enum")
    p_cls.add_argument("class_name")
    p_cls.add_argument("--output", type=Path)

    p_meth = api_sub.add_parser("method", help="Show signature, parameters, and examples for a method")
    p_meth.add_argument("class_name")
    p_meth.add_argument("method_name")
    p_meth.add_argument("--output", type=Path)

    p_fmt = api_sub.add_parser("format", help="Query or search eprj3 design format types")
    p_fmt.add_argument("type_name", nargs="?")
    p_fmt.add_argument("--search", help="Keyword to search design format types")
    p_fmt.add_argument("--output", type=Path)

    p_ext = api_sub.add_parser("external", help="Query extension-injected external API reference")
    _add_session_arg(p_ext, required=False)
    p_ext.add_argument("--class-name")
    p_ext.add_argument("--method-name")
    p_ext.add_argument("--output", type=Path)

    args = parser.parse_args()

    if args.command in ("discover", "status"):
        cli, info = discover()
        if not cli:
            payload = {
                "success": False,
                "cli_found": False,
                "binary": resolve_cli_bin(),
                "doctor": info,
                "sessions": [],
                "connected_windows": [],
                "message": "Official JLCEDA Pro CLI is not connected; ensure JLCEDA Pro (V4.1.60+) is open.",
            }
            _write_output(payload, args.output)
            return 1
        sessions = list_sessions(cli)
        payload = {
            "success": True,
            "cli_found": True,
            "binary": cli,
            "doctor": info,
            "sessions": sessions,
            "connected_windows": sessions,
            "message": "Connected to official JLCEDA Pro CLI" if sessions else "CLI connected, waiting for an open project window.",
        }
        return _write_output(payload, args.output)

    if args.command in ("sessions", "windows"):
        cli, _ = discover()
        if not cli:
            raise RuntimeError("Official JLCEDA Pro CLI is not connected; run discover first.")
        sessions = list_sessions(cli)
        return _write_output({"success": True, "binary": cli, "sessions": sessions, "windows": sessions}, args.output)

    if args.command == "mode":
        cli = resolve_cli_bin()
        if not cli:
            raise RuntimeError("Official JLCEDA Pro CLI (lceda-pro.exe) not found.")
        return _write_output({"success": True, "binary": cli, "result": query_mode(cli)}, args.output)

    if args.command == "validate":
        cli = resolve_cli_bin()
        if not cli:
            raise RuntimeError("Official JLCEDA Pro CLI (lceda-pro.exe) not found.")
        env = format_validate(
            args.file,
            lenient=args.lenient,
            no_schema=args.no_schema,
            max_problems=args.max_problems,
            bin_path=cli,
        )
        val = env.get("value") or {}
        return _write_output(
            {"success": bool(env.get("ok")) and bool(val.get("ok", True)), "binary": cli, **env},
            args.output,
        )

    if args.command == "api":
        cli = resolve_cli_bin()
        if not cli:
            raise RuntimeError("Official JLCEDA Pro CLI (lceda-pro.exe) not found.")
        if args.api_cmd == "search":
            res = api_search(args.query, limit=args.limit, bin_path=cli)
        elif args.api_cmd == "class":
            res = doc_api(class_name=args.class_name, bin_path=cli)
        elif args.api_cmd == "method":
            res = doc_api(class_name=args.class_name, method_name=args.method_name, bin_path=cli)
        elif args.api_cmd == "format":
            res = doc_format(class_name=args.type_name, search=args.search, bin_path=cli)
        else:
            cli_conn, _ = discover()
            if not cli_conn:
                raise RuntimeError("Querying external API requires a connected JLCEDA Pro session.")
            session_id = resolve_session(cli_conn, args.session_id)
            res = doc_external(
                session_id,
                class_name=args.class_name,
                method_name=args.method_name,
                bin_path=cli_conn,
            )
        return _write_output({"success": True, "binary": cli, "result": res}, args.output)

    cli, _ = discover()
    if not cli:
        raise RuntimeError("Official JLCEDA Pro CLI is not connected; run discover first.")
    session_id = resolve_session(cli, args.session_id)

    if args.command == "functions":
        res = list_functions(session_id, bin_path=cli)
        return _write_output({"success": True, "binary": cli, "sessionId": session_id, "result": res}, args.output)

    if args.command == "probe":
        code = PROBE
        timeout = args.timeout
        args_json = None
    else:
        raw_code = (
            sys.stdin.buffer.read().decode("utf-8-sig")
            if str(args.file) == "-"
            else args.file.read_text(encoding="utf-8-sig")
        )
        code = guarded_code(raw_code, args.project, args.document)
        timeout = args.timeout
        args_json = args.args_json

    res = invoke(cli, session_id, code, timeout=timeout, args_json=args_json)
    payload = {
        "success": True,
        "binary": cli,
        "sessionId": session_id,
        "windowId": session_id,
        "result": res,
    }
    return _write_output(payload, args.output)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        err_text = json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False) + "\n"
        sys.stderr.buffer.write(err_text.encode("utf-8"))
        raise SystemExit(1)
