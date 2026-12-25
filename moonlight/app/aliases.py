"""Ticket ALIAS1. Every earlier panel address keeps working: hosts cache an MCP panel by its address.

EVER lists every ui:// address a panel has had (from git history: git log --all -p -G'ui://'), by the tool the panel
belongs to. With MCP_APP_ENABLED on, hook.attach makes resources/read of any of them, other than the panel's current
address, give the current panel for that tool, body for body. Only the current address is in resources/list.
A real resource served at an address always wins (SHAPE2's own panel at shape3d.html while MCP_SHAPE_VIEW_ENABLED
is on). An address not in EVER is answered as before: "Unknown resource". No words change.
A new panel address goes on the end of its tool's line here.
"""

from typing import Dict, Tuple

from mcp.server.mcpserver.exceptions import ResourceNotFoundError

APP = "ui://moonlight/app/"

EVER: Dict[str, Tuple[str, ...]] = {
    "moonlight_get_disease": (APP + "disease.html", APP + "disease-2.html", APP + "disease-3.html",
                              APP + "disease-4.html", APP + "disease-5.html", APP + "disease-6.html"),  # SAFE8
    "moonlight_get_medicine": (APP + "medicine.html", APP + "medicine-2.html", APP + "medicine-3.html",
                               APP + "medicine-4.html"),
    "moonlight_show_protein_shape": ("ui://moonlight/shape3d.html", APP + "protein.html", APP + "protein-2.html",
                                     APP + "protein-3.html"),
    "moonlight_check_claim": (APP + "claim.html", APP + "claim-2.html", APP + "claim-3.html",
                              APP + "claim-4.html"),  # SAFE8
    "moonlight_find_trials": (APP + "trials.html", APP + "trials-2.html", APP + "trials-3.html"),
    "moonlight_get_protein": (APP + "science-1.html",),  # ticket SCI1g
}


def old_addresses(tool: str, current: str) -> Tuple[str, ...]:
    """Every address the tool's panel has had, other than the current one."""
    return tuple(uri for uri in EVER.get(tool, ()) if uri != current)


def install(made, served: Dict[str, str]) -> None:
    """served: each attached panel's tool -> its current address. resources/read of an old address reads the
    current one; a real resource at that address, or any other address, is read as before."""
    table = {old: current for tool, current in served.items() for old in old_addresses(tool, current)}
    inner = getattr(made, "read_resource", None)
    if not table or inner is None:  # nothing to alias, or a server that reads no resource
        return

    async def read_resource(uri, context=None):
        try:
            return await inner(uri, context)
        except ResourceNotFoundError:
            current = table.get(str(uri))
            if current is None:
                raise
            return await inner(current, context)

    made.read_resource = read_resource
