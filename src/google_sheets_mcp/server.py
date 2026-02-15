"""MCP server definition and tool registration for Google Sheets."""

import asyncio
from typing import Any

from mcp.server.fastmcp import FastMCP

from .sheets_client import SheetsClient


def get_sheets_client() -> SheetsClient:
    """認証して SheetsClient を作成する（テスト時はこれをモックで差し替える）。"""
    from .auth import get_credentials, build_sheets_service
    creds = get_credentials()
    service = build_sheets_service(creds)
    return SheetsClient(sheets_service=service)


def create_server(client: SheetsClient | None = None) -> FastMCP:
    """FastMCP サーバーを作成し、全 6 ツールを登録して返す。"""
    mcp = FastMCP("google-sheets-mcp")

    if client is None:
        client = get_sheets_client()

    @mcp.tool()
    async def read_cells(
        spreadsheet_id: str,
        range: str,
        value_render: str = "FORMATTED_VALUE",
    ) -> str:
        """Google Spreadsheet のセル値を読み取る。

        Args:
            spreadsheet_id: スプレッドシートの ID（URL に含まれる長い文字列）
            range: A1 記法のレンジ（例: "Sheet1!A1:D5"）
            value_render: 値のレンダリング形式。FORMATTED_VALUE / UNFORMATTED_VALUE / FORMULA
        """
        loop = asyncio.get_event_loop()
        values = await loop.run_in_executor(
            None, lambda: client.read(spreadsheet_id, range, value_render)
        )
        return str(values)

    @mcp.tool()
    async def write_cells(
        spreadsheet_id: str,
        range: str,
        values: list[list[Any]],
        value_input: str = "USER_ENTERED",
    ) -> str:
        """Google Spreadsheet のセルに値を書き込む。

        Args:
            spreadsheet_id: スプレッドシートの ID
            range: A1 記法のレンジ（例: "Sheet1!A1:C2"）
            values: 書き込む 2D 配列（例: [["名前", "年齢"], ["Alice", 30]]）
            value_input: 入力モード。USER_ENTERED（数式を解釈）または RAW（文字列として保存）
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: client.write(spreadsheet_id, range, values, value_input)
        )
        return str(result)

    @mcp.tool()
    async def append_rows(
        spreadsheet_id: str,
        sheet_name: str,
        values: list[list[Any]],
        value_input: str = "USER_ENTERED",
        insert_data_option: str = "INSERT_ROWS",
    ) -> str:
        """Google Spreadsheet のシートの末尾に行を追加する。

        Args:
            spreadsheet_id: スプレッドシートの ID
            sheet_name: シートタブの名前（例: "Sheet1"）
            values: 追加する行の 2D 配列
            value_input: 入力モード。USER_ENTERED または RAW
            insert_data_option: INSERT_ROWS（新しい行を挿入）または OVERWRITE
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: client.append(spreadsheet_id, sheet_name, values, value_input, insert_data_option),
        )
        return str(result)

    @mcp.tool()
    async def create_spreadsheet(
        title: str,
        sheet_names: list[str] | None = None,
    ) -> str:
        """新しい Google Spreadsheet を作成する。

        Args:
            title: スプレッドシートのタイトル
            sheet_names: 作成するシートタブの名前リスト（省略時は ["Sheet1"]）
        """
        if sheet_names is None:
            sheet_names = ["Sheet1"]
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: client.create(title, sheet_names)
        )
        return str(result)

    @mcp.tool()
    async def list_sheets(spreadsheet_id: str) -> str:
        """Google Spreadsheet 内の全シートタブを一覧取得する。

        Args:
            spreadsheet_id: スプレッドシートの ID
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: client.list_sheets(spreadsheet_id)
        )
        return str(result)

    @mcp.tool()
    async def clear_cells(spreadsheet_id: str, range: str) -> str:
        """Google Spreadsheet のセル値をクリアする（書式は保持）。

        Args:
            spreadsheet_id: スプレッドシートの ID
            range: クリアする A1 記法のレンジ（例: "Sheet1!A1:Z100"）
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: client.clear(spreadsheet_id, range)
        )
        return str(result)

    return mcp
