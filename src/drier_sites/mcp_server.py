"""An MCP server, so an AI assistant can ask the same questions: drier-sites-mcp"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, tool

server = MCPServer(
    "drier-sites-england",
    version=__version__,
    instructions="Finds sites on councils' brownfield land registers in England at lower mapped flood risk than a proposal: a first list for a flood sequential test. "
    "Ask the user for the area of search, the number of homes and their own site's mapped risk; do not choose them yourself. Call the results candidates, never "
    "reasonably available sites, say how many of them give no number of homes, and pass on the note about what registers leave out. An empty list does not show that there is no drier site. If area_of_search has outside_england, say that first. "
    "Each site also has way_out: whether a walk along mapped roads can leave without crossing Flood Zones 2 or 3. Give it beside the risk level, never as part of it, always with way_out_note, "
    "and never call a way out safe. Where it says not known, say not known. Name the flood zone beside every number of metres. Where the answer says that the site itself is in a flood zone, or that the dry road "
    "is only a patch, say that too.",
)


def _told(ask, *args, **more):
    """The answer, or the reason there is none in words the assistant can pass on."""
    try:
        return ask(*args, **more)
    except ValueError as e:  # NotFound is one too
        raise ToolError(str(e)) from e


@server.tool()
def find_lower_risk_sites(place: str | None = None, km: float = 5.0, councils: list[str] | None = None, homes: int = 1, own_risk: str = "high", min_hectares: float = 0.0, share_that_may_be_at_risk: float = 0.1) -> dict:
    """Register sites in an area of search at lower mapped flood risk than the proposal, those at the same level to compare by hand, and the others with the reason each is ruled out.

    place is an English postcode or "latitude, longitude", searched to km around it (a postcode is read as the middle of its sector, so prefer the coordinates); councils limits or replaces it. own_risk is the proposal's: "high" is Flood Zone 3 or
    surface water high or medium, "medium" is Flood Zone 2 or surface water low.
    """
    r = _told(tool.search, place, km, councils, homes, own_risk, min_hectares, share_that_may_be_at_risk, most=25)
    r["ruled_out_count"] = len(r["ruled_out"])
    r["ruled_out"] = r["ruled_out"][:25]
    return r


@server.tool()
def rank_council_register(council: str, share_that_may_be_at_risk: float = 0.1) -> dict:
    """A council's brownfield register ranked by mapped flood risk: totals in each class and the first 40 sites, lowest risk first."""
    r = _told(tool.council, council, share_that_may_be_at_risk)
    r["sites"] = r["sites"][:40]
    return r


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
