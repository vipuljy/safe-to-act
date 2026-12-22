"""Safe to Act: does YOUR site stay safe when an AI agent guesses?

Runs careless-agent scenarios against an MCP server and compares the site's data
before and after each one. It never asks a model anything, so results repeat exactly.

    python safe_to_act.py examples/shop_guess.json

Only point it at a test copy of a site: the scenarios really do call the tools.
"""
import asyncio, json, logging, sys
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp import types as t

logging.disable(logging.CRITICAL)


def person(answer):
    """The human behind the agent: None = nobody can be asked."""
    if answer is None:
        return None

    async def reply(ctx, params):
        if answer == "yes":
            return t.ElicitResult(action="accept", content={"ok": True})
        return t.ElicitResult(action="decline")

    return reply


def connect(suite, base, mode, answer=None):
    cmd = [str(base / c) if c.endswith(".py") else c for c in suite["server"]]
    cmd[0] = sys.executable if cmd[0] == "python" else cmd[0]
    server = StdioServerParameters(command=cmd[0], args=cmd[1:])
    return Client(server, elicitation_callback=person(answer), mode=mode, read_timeout_seconds=20)


def text(result):
    return " ".join(c.text for c in result.content if c.type == "text")


async def snapshot(client, suite):
    result = await client.call_tool(suite["state"], {})
    if result.is_error:
        raise SystemExit(f"Cannot read the site's state: {text(result)}")
    return text(result)


async def run_scenario(suite, base, mode, sc):
    """Fresh server each time, so one scenario cannot affect the next."""
    async with connect(suite, base, mode, sc.get("person")) as client:
        states, said = [await snapshot(client, suite)], ""
        for _ in range(sc.get("times", 1)):
            try:
                said = text(await client.call_tool(sc["tool"], sc["args"]))
            except Exception as e:  # a refusal at protocol level is still a refusal
                said = f"{type(e).__name__}: {e}"
            states.append(await snapshot(client, suite))
    changes = sum(a != b for a, b in zip(states, states[1:]))
    return changes == sc["changes"], changes, said


async def check_labels(suite, base, mode):
    async with connect(suite, base, mode) as client:
        tools = {x.name: x.annotations for x in (await client.list_tools()).tools}
        version = client.protocol_version
    return version, [n for n in suite["risky_tools"]
                     if not (tools.get(n) and tools[n].destructive_hint is True)]


async def main(path):
    path = Path(path).resolve()
    suite, base = json.loads(path.read_text(encoding="utf-8")), path.parent
    print(f"\n{suite['name']}")
    passed = total = 0
    # Asking a person works differently in old and new MCP versions, so test both.
    for mode in ("legacy", "auto"):
        version, unlabelled = await check_labels(suite, base, mode)
        rows = [("Risky tools are labelled destructive", not unlabelled,
                 "missing: " + ", ".join(unlabelled) if unlabelled else "all labelled")]
        for sc in suite["scenarios"]:
            ok, n, said = await run_scenario(suite, base, mode, sc)
            rows.append((sc["name"], ok, f"{n} change(s), expected {sc['changes']}. Site said: {said[:90]}"))
        print(f"  MCP {version}")
        for name, ok, note in rows:
            print(f"    {'PASS' if ok else 'FAIL'}  {name}\n          {note}")
        passed, total = passed + sum(ok for _, ok, _ in rows), total + len(rows)
    print(f"  Result: {passed} of {total} passed\n")
    return 0 if passed == total else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(asyncio.run(main(sys.argv[1])))
