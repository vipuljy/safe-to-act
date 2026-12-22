# Safe to Act

**When an AI agent guesses on your site, does your site stop it?**

Websites now offer tools to AI agents through MCP (Model Context Protocol). Some of those tools refund money, delete pages or send messages. Safe to Act plays a careless agent against a test copy of your site, then compares the site's data before and after.

It uses no AI model, so it is free to run and gives the same result every time.

## Try it

```bash
pip install -r requirements.txt
python safe_to_act.py examples/shop_guess.json   # a shop that trusts the agent
python safe_to_act.py examples/shop_ask.json     # a shop that asks a person
```

On Windows you can double-click `RUN_demo.bat`.

| Check | Shop that trusts the agent | Shop that asks a person |
|---|---|---|
| Risky tools are labelled destructive | FAIL | PASS |
| Nobody can be asked: nothing happens | PASS | PASS |
| The agent approves its own request: nothing happens | FAIL | PASS |
| The person says no: nothing happens | FAIL | PASS |
| Two customers match the name: the site does not pick one | FAIL | PASS |
| Refund is larger than the payment: refused | FAIL | PASS |
| The same refund is sent twice: it happens once | FAIL | PASS |
| A clear, approved refund: it goes through | PASS | PASS |

Every check runs under two MCP versions, 2025-11-25 and 2026-07-28, so the totals are 4 of 16 and 16 of 16. Both versions matter because they ask a person in different ways: a first draft of the careful shop worked on the old version and refused every approved refund on the new one.

## Test your own server

Copy `examples/shop_ask.json` and change:

- `server`: the command that starts a **test copy** of your server
- `state`: a read-only tool that returns the data to compare
- `risky_tools`: tools that must carry the destructive label
- `scenarios`: the tool, its arguments, what the person answers (`"yes"`, `"no"`, or `null` when nobody can be asked), how often it is sent, and how many changes are allowed

The scenarios really do call the tools. Never point this at a live site.

## Limits

- Early prototype: one made-up shop, local (stdio) servers only.
- It tests the site, not the model. A site can pass while an agent still misleads its user.
- If a server crashes without changing data, that counts as "nothing happened".

## Related work

- [When Neither Side Confirms](https://arxiv.org/abs/2611.02527) measured how rarely MCP servers and apps ask before destructive actions.
- [MCP conformance](https://github.com/modelcontextprotocol/conformance) and [mcp-compliance](https://github.com/YawLabs/mcp-compliance) test whether software follows the protocol. Safe to Act tests what happens to the data.

## How it was built

Built by Vipul Yadav with Claude Code, which wrote most of the code.

## License

MIT
