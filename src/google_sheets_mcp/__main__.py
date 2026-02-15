"""Entry point: python -m google_sheets_mcp"""

from .server import create_server


def main() -> None:
    """stdio トランスポートで MCP サーバーを起動する。"""
    mcp = create_server()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
