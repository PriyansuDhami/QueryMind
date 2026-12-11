"""Private stdio MCP server. Tools expose metadata only, never records or arbitrary SQL."""
from mcp.server.fastmcp import FastMCP
from .schema import inspect_schema
import os
import json
from .connections import DatabaseAccess

mcp = FastMCP('QueryMind schema tools')


def authorized_schema():
    config = os.environ.get('QM_MCP_CONNECTION_CONFIG')
    access = DatabaseAccess(**json.loads(config)) if config else None
    return inspect_schema(access)


@mcp.tool()
def inspect_database_schema() -> dict:
    """Return live authorized table/column and foreign-key metadata, without sample records."""
    return authorized_schema()


@mcp.tool()
def describe_table(table_name: str) -> dict:
    """Describe a single authorized table; rejects all non-allowlisted names."""
    for table in authorized_schema()['tables']:
        if table['name'] == table_name:
            return table
    raise ValueError('Table is not authorized.')


if __name__ == '__main__':
    mcp.run(transport='stdio')
