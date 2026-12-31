#!/usr/bin/env python3
import argparse
import fcntl
import json
import os
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager

BASE_URL = os.environ.get("MEM0_URL", "http://192.168.120.144:8765").rstrip("/")
MAX_ATTEMPTS = 3
RETRY_STATUS = {502, 503}
SEARCH_TIMEOUT = 30
WRITE_TIMEOUT = 120
MAX_MESSAGE_TOKENS = 512


class Mem0Error(RuntimeError):
    pass


def api_request(method, path, payload=None, timeout=SEARCH_TIMEOUT):
    body = None
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    last_error = "unknown error"
    for attempt in range(MAX_ATTEMPTS):
        request = urllib.request.Request(
            BASE_URL + path,
            data=body,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw.strip() else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace").strip()
            last_error = f"HTTP {exc.code}: {detail[:300]}"
            if exc.code not in RETRY_STATUS or attempt == MAX_ATTEMPTS - 1:
                raise Mem0Error(last_error) from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
            last_error = f"network error: {exc}"
            if attempt == MAX_ATTEMPTS - 1:
                raise Mem0Error(last_error) from exc
        time.sleep(2 ** attempt)
    raise Mem0Error(last_error)


@contextmanager
def write_lock():
    base = "/tmp/opencode"
    if not os.path.isdir(base):
        base = tempfile.gettempdir()
        os.makedirs(base, exist_ok=True)
    lock_file = os.path.join(base, "mem0-write.lock")
    with open(lock_file, "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def scope_user_id(scope, repo):
    return "global" if scope == "global" else f"repo:{repo}"


def one_line(value):
    return " ".join(str(value or "").split())


def join_paths(value):
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    return str(value or "")


def split_csv(value):
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def estimate_tokens(text):
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk + (len(text) - cjk) // 4


def cmd_health(args):
    data = api_request("GET", "/health")
    models = data.get("models") or {}
    print(
        f"status={data.get('status', '-')} version={data.get('mem0_version', '-')} "
        f"llm={models.get('llm_model', '-')} embedder={models.get('embedder_model', '-')} "
        f"graph={models.get('graph_provider', '-')}"
    )


def filter_search_results(results, threshold):
    kept = []
    for item in results:
        score = item.get("score")
        if not isinstance(score, (int, float)) or score >= threshold:
            kept.append(item)
    numeric = [item["score"] for item in kept if isinstance(item.get("score"), (int, float))]
    if not numeric:
        return kept
    floor = max(numeric) * 0.7
    return [
        item
        for item in kept
        if not isinstance(item.get("score"), (int, float)) or item["score"] >= floor
    ]


def cmd_search(args):
    payload = {
        "query": args.query,
        "user_id": scope_user_id(args.scope, args.repo),
        "top_k": args.top_k,
        "threshold": args.threshold,
    }
    filters = {}
    if args.kind:
        filters["kind"] = args.kind
    if args.tag:
        filters["tags"] = args.tag
    if filters:
        payload["filters"] = filters
    data = api_request("POST", "/search", payload)
    results = filter_search_results(data.get("results") or [], args.threshold)
    results = results[: args.top_k]
    for item in results:
        metadata = item.get("metadata") or {}
        score = item.get("score")
        score_text = f"{score:.3f}" if isinstance(score, (int, float)) else "-"
        print(
            " | ".join(
                [
                    score_text,
                    str(metadata.get("kind", "-")),
                    join_paths(metadata.get("paths")) or "-",
                    one_line(item.get("memory", "")),
                    str(item.get("updated_at", "-")),
                ]
            )
        )
    if not results:
        print("(no matches)")


def cmd_add(args):
    message = args.message if args.message is not None else sys.stdin.read()
    message = message.strip()
    if not message:
        print("MEMORY_SKIPPED: empty message")
        return
    tokens = estimate_tokens(message)
    if tokens > MAX_MESSAGE_TOKENS:
        print(f"MEMORY_SKIPPED: message too long (~{tokens} tokens > {MAX_MESSAGE_TOKENS})")
        return
    metadata = {
        "repo": args.repo,
        "kind": args.kind,
        "source": args.source,
    }
    if args.commit:
        metadata["commit"] = args.commit
    if args.branch:
        metadata["branch"] = args.branch
    paths = split_csv(args.paths)
    if paths:
        metadata["paths"] = paths
    tags = split_csv(args.tags)
    if tags:
        metadata["tags"] = tags
    payload = {
        "messages": [{"role": "user", "content": message}],
        "user_id": scope_user_id(args.scope, args.repo),
        "metadata": metadata,
        "infer": args.infer.strip().lower() == "true",
    }
    with write_lock():
        data = api_request("POST", "/memories", payload, timeout=WRITE_TIMEOUT)
    results = data.get("results") or []
    for item in results:
        print(
            f"{item.get('event', '?')} | {item.get('id', '-')} | "
            f"{one_line(item.get('memory', ''))}"
        )
    if not results:
        print("(no events)")


def cmd_list(args):
    query = urllib.parse.urlencode({"user_id": scope_user_id(args.scope, args.repo)})
    data = api_request("GET", f"/memories?{query}")
    results = data.get("results") or []
    if args.kind:
        results = [
            item
            for item in results
            if (item.get("metadata") or {}).get("kind") == args.kind
        ]
    results = results[: args.top_k]
    for item in results:
        metadata = item.get("metadata") or {}
        print(
            " | ".join(
                [
                    str(item.get("id", "-")),
                    str(metadata.get("kind", "-")),
                    join_paths(metadata.get("paths")) or "-",
                    one_line(item.get("memory", "")),
                    str(item.get("updated_at", "-")),
                ]
            )
        )
    if not results:
        print("(no matches)")


def cmd_graph(args):
    query = urllib.parse.urlencode({"user_id": scope_user_id(args.scope, args.repo)})
    data = api_request("GET", f"/graph?{query}")
    relations = data.get("relations") or []
    for item in relations:
        target = item.get("target", item.get("destination", "-"))
        print(
            " | ".join(
                [
                    str(item.get("source", "-")),
                    str(item.get("relationship", "-")),
                    str(target),
                ]
            )
        )
    if not relations:
        print("(no relations)")


def cmd_delete(args):
    path = f"/memories/{urllib.parse.quote(args.id, safe='')}"
    with write_lock():
        data = api_request("DELETE", path)
    print(data.get("message", f"deleted | {args.id}"))


def build_parser():
    parser = argparse.ArgumentParser(
        description="Mem0 memory client (non-blocking: failures print MEMORY_SKIPPED and exit 0)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    health = sub.add_parser("health")
    health.set_defaults(func=cmd_health)

    search = sub.add_parser("search")
    search.add_argument("--query", required=True)
    search.add_argument("--repo", required=True)
    search.add_argument("--scope", choices=["repo", "global"], default="repo")
    search.add_argument("--kind")
    search.add_argument("--top-k", type=int, default=10)
    search.add_argument("--threshold", type=float, default=0.35)
    search.add_argument("--tag")
    search.set_defaults(func=cmd_search)

    add = sub.add_parser("add")
    add.add_argument("--scope", choices=["repo", "global"], required=True)
    add.add_argument("--repo", required=True)
    add.add_argument("--kind", required=True)
    add.add_argument("--source", required=True)
    add.add_argument("--commit")
    add.add_argument("--branch")
    add.add_argument("--paths")
    add.add_argument("--tags")
    add.add_argument("--infer", default="true")
    add.add_argument("--message")
    add.set_defaults(func=cmd_add)

    list_cmd = sub.add_parser("list")
    list_cmd.add_argument("--repo", required=True)
    list_cmd.add_argument("--scope", choices=["repo", "global"], default="repo")
    list_cmd.add_argument("--kind")
    list_cmd.add_argument("--top-k", type=int, default=100)
    list_cmd.set_defaults(func=cmd_list)

    graph = sub.add_parser("graph")
    graph.add_argument("--repo", required=True)
    graph.add_argument("--scope", choices=["repo", "global"], default="repo")
    graph.set_defaults(func=cmd_graph)

    delete = sub.add_parser("delete")
    delete.add_argument("--id", required=True)
    delete.set_defaults(func=cmd_delete)

    return parser


def main():
    args = build_parser().parse_args()
    try:
        args.func(args)
    except Mem0Error as exc:
        print(f"MEMORY_SKIPPED: {exc}")
    except Exception as exc:
        print(f"MEMORY_SKIPPED: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
