"""MCP server (stdio). Lets an MCP client such as Claude call the same engine.

Run:  python -m scaffoldwatch.mcp_server
"""
from typing import Any
from mcp.server import MCPServer
from . import engine, guidance, status
from .structures import classify_smiles

server = MCPServer("scaffoldwatch", instructions=(
    "Triage tool for synthetic-opioid class signatures. Report results as unconfirmed leads, "
    "keep the disclaimer, and never describe a 'no signal' result as safe."))


@server.tool()
def triage_spectrum(precursor_mz: float, peak_list: str,
                    audience: str = "public") -> dict[str, Any]:
    """Screen an MS/MS spectrum. peak_list holds one 'mz intensity' pair per line.
    audience is public, outreach or clinician."""
    return engine.analyze_text(precursor_mz, peak_list, audience)


@server.tool()
def scheduling_status(substance_name: str) -> dict[str, Any]:
    """US federal schedule of a named substance, from a small source-checked table."""
    return status.lookup(substance_name)


@server.tool()
def structure_class(smiles: str) -> dict[str, Any]:
    """Which of the three opioid classes a known structure belongs to."""
    return {"classes": classify_smiles(smiles)}


@server.tool()
def safety_message(opioid_class: str, audience: str = "public") -> str:
    """Fixed overdose-safety wording for fentanyl, nitazene or orphine class signals."""
    if opioid_class not in ("fentanyl", "nitazene", "orphine"):
        raise ValueError("opioid_class must be fentanyl, nitazene or orphine")
    return guidance.alert([opioid_class], audience)


if __name__ == "__main__":
    server.run("stdio")
