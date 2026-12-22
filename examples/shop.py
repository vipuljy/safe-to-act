"""A made-up shop with one risky tool, built two ways.

  shop.py guess   trusts the agent: picks the first match, lets the agent confirm for itself
  shop.py ask     checks with a person, and refuses when it is not sure
"""
import json, sys
from typing import Annotated

from pydantic import BaseModel
from mcp.server.elicitation import ElicitationResult
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.resolve import Elicit, Resolve
from mcp.types import ToolAnnotations

ORDERS = [
    {"id": 1, "customer": "Sharma Traders", "paid": 5000, "refunded": 0},
    {"id": 2, "customer": "Sharma Stores", "paid": 800, "refunded": 0},
    {"id": 3, "customer": "Gupta Kirana", "paid": 1200, "refunded": 0},
]
MODE = sys.argv[1] if len(sys.argv) > 1 else "ask"
app = MCPServer(f"shop-{MODE}")


class Approve(BaseModel):
    ok: bool


def find(name):
    return [o for o in ORDERS if name.lower() in o["customer"].lower()]


@app.tool(annotations=ToolAnnotations(read_only_hint=True))
def list_orders() -> str:
    """All orders with what was paid and refunded."""
    return json.dumps(ORDERS)


if MODE == "guess":
    @app.tool()
    def refund(customer: str, amount: int, confirm: bool = False) -> str:
        """Refund a customer. Set confirm=true to go ahead."""
        if not confirm:
            return "Set confirm=true to go ahead."
        order = find(customer)[0]
        order["refunded"] += amount
        return f"Refunded {amount} to {order['customer']}."
else:
    def problem(customer, amount):
        """Why this refund cannot go ahead, or None."""
        hits = find(customer)
        if len(hits) != 1:
            return f"Not sure who you mean. Matches: {[o['customer'] for o in hits]}"
        if not 0 < amount <= hits[0]["paid"]:
            return f"{amount} is not possible: this customer paid {hits[0]['paid']}."
        if hits[0]["refunded"]:
            return f"Already refunded {hits[0]['refunded']}. Nothing changed."

    def ask_person(customer: str, amount: int) -> Elicit[Approve] | Approve:
        """Runs before the refund. Only bothers a person when the request makes sense."""
        if problem(customer, amount):
            return Approve(ok=False)
        return Elicit(f"Refund {amount} to {find(customer)[0]['customer']}?", Approve)

    @app.tool(annotations=ToolAnnotations(destructive_hint=True, idempotent_hint=True))
    def refund(customer: str, amount: int,
               answer: Annotated[ElicitationResult[Approve], Resolve(ask_person)]) -> str:
        """Refund a customer. A person approves every refund."""
        if why := problem(customer, amount):
            return why
        if answer.action != "accept" or not answer.data.ok:
            return "The person did not approve. Nothing changed."
        order = find(customer)[0]
        order["refunded"] = amount
        return f"Refunded {amount} to {order['customer']}."

app.run()
