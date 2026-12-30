"""The MCP server: offers the researcher's actions to any AI that speaks MCP.

Usage: server.py MEMORY_FILE GOAL     (started by agent.py; it talks through stdin and stdout)
It never gets an AI key. INTERNAL actions belong to the program that runs the study, not to the researcher.
"""
import functools
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from config import Config
from study import Refused, Study

FOR_THE_RESEARCHER = ("search_sources", "open_source", "load_prices", "reject_source", "compare_prices", "describe_market",
                      "write_understanding", "create_tool", "propose_idea", "change_value", "run_next_experiment", "recall")
INTERNAL = ("record_opinion", "status", "close")


def in_words(action):
    """A refusal is a normal answer: the researcher gets the reason. Async keeps every action in one thread, as SQLite needs."""
    @functools.wraps(action)
    async def run(*args, **kwargs):
        try:
            return action(*args, **kwargs)
        except Refused as error:
            raise ToolError(str(error)) from error
    return run


def build(study):
    server = MCPServer("prometheus", log_level="ERROR")
    for name in FOR_THE_RESEARCHER + INTERNAL:
        server.add_tool(in_words(getattr(study, name)), structured_output=False)
    return server


if __name__ == "__main__":
    build(Study(sys.argv[2], sys.argv[1], Config())).run()
