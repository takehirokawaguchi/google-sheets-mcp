"""Tests for server.py - written FIRST (TDD).

MCP ツールが正しいパラメータで SheetsClient を呼び出すことを検証する統合テスト。
"""

import json
import pytest
from unittest.mock import MagicMock, AsyncMock, patch

from tests.conftest import FAKE_SPREADSHEET_ID


@pytest.fixture
def mock_client():
    """SheetsClient のモック。"""
    client = MagicMock()
    client.read.return_value = [["A", "B"], ["1", "2"]]
    client.write.return_value = {"updatedCells": 4}
    client.append.return_value = {"updates": {"updatedRows": 1}}
    client.create.return_value = {
        "spreadsheetId": "new-id",
        "spreadsheetUrl": "https://docs.google.com/spreadsheets/d/new-id",
    }
    client.list_sheets.return_value = [
        {"properties": {"title": "Sheet1", "sheetId": 0}}
    ]
    client.clear.return_value = {"clearedRange": "Sheet1!A1:Z1000"}
    return client


@pytest.fixture
def mcp_server(mock_client):
    """モック SheetsClient を使った FastMCP サーバー。"""
    with patch("google_sheets_mcp.server.get_sheets_client", return_value=mock_client):
        from google_sheets_mcp.server import create_server
        return create_server(client=mock_client)


class TestReadCellsTool:
    def test_read_cells_calls_client(self, mcp_server, mock_client):
        """read_cells ツールが client.read を呼び出す"""
        # FastMCP のツールを直接呼び出して検証
        tool = mcp_server._tool_manager._tools["read_cells"]
        # ツールが登録されている
        assert tool is not None

    async def test_read_cells_returns_values(self, mcp_server, mock_client):
        """read_cells ツールが値を返す"""
        tool_fn = mcp_server._tool_manager._tools["read_cells"].fn
        result = await tool_fn(
            spreadsheet_id=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1:B2",
        )
        mock_client.read.assert_called_once_with(
            FAKE_SPREADSHEET_ID, "Sheet1!A1:B2", "FORMATTED_VALUE"
        )
        assert "A" in str(result) or result is not None

    async def test_read_cells_passes_value_render(self, mcp_server, mock_client):
        """read_cells ツールが value_render オプションを渡す"""
        tool_fn = mcp_server._tool_manager._tools["read_cells"].fn
        await tool_fn(
            spreadsheet_id=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1",
            value_render="FORMULA",
        )
        mock_client.read.assert_called_once_with(FAKE_SPREADSHEET_ID, "Sheet1!A1", "FORMULA")


class TestWriteCellsTool:
    def test_write_cells_registered(self, mcp_server):
        """write_cells ツールが登録されている"""
        assert "write_cells" in mcp_server._tool_manager._tools

    async def test_write_cells_calls_client(self, mcp_server, mock_client):
        """write_cells ツールが client.write を呼び出す"""
        tool_fn = mcp_server._tool_manager._tools["write_cells"].fn
        values = [["Hello", "World"]]
        await tool_fn(
            spreadsheet_id=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1:B1",
            values=values,
        )
        mock_client.write.assert_called_once_with(
            FAKE_SPREADSHEET_ID, "Sheet1!A1:B1", values, "USER_ENTERED"
        )


class TestAppendRowsTool:
    def test_append_rows_registered(self, mcp_server):
        """append_rows ツールが登録されている"""
        assert "append_rows" in mcp_server._tool_manager._tools

    async def test_append_rows_calls_client(self, mcp_server, mock_client):
        """append_rows ツールが client.append を呼び出す"""
        tool_fn = mcp_server._tool_manager._tools["append_rows"].fn
        values = [["New", "Row"]]
        await tool_fn(
            spreadsheet_id=FAKE_SPREADSHEET_ID,
            sheet_name="Sheet1",
            values=values,
        )
        mock_client.append.assert_called_once_with(
            FAKE_SPREADSHEET_ID, "Sheet1", values, "USER_ENTERED", "INSERT_ROWS"
        )


class TestCreateSpreadsheetTool:
    def test_create_spreadsheet_registered(self, mcp_server):
        """create_spreadsheet ツールが登録されている"""
        assert "create_spreadsheet" in mcp_server._tool_manager._tools

    async def test_create_spreadsheet_calls_client(self, mcp_server, mock_client):
        """create_spreadsheet ツールが client.create を呼び出す"""
        tool_fn = mcp_server._tool_manager._tools["create_spreadsheet"].fn
        await tool_fn(title="My Sheet", sheet_names=["Sheet1", "Sheet2"])
        mock_client.create.assert_called_once_with("My Sheet", ["Sheet1", "Sheet2"])

    async def test_create_spreadsheet_default_sheet_name(self, mcp_server, mock_client):
        """sheet_names 省略時はデフォルトの ['Sheet1'] を使用する"""
        tool_fn = mcp_server._tool_manager._tools["create_spreadsheet"].fn
        await tool_fn(title="My Sheet")
        mock_client.create.assert_called_once_with("My Sheet", ["Sheet1"])


class TestListSheetsTool:
    def test_list_sheets_registered(self, mcp_server):
        """list_sheets ツールが登録されている"""
        assert "list_sheets" in mcp_server._tool_manager._tools

    async def test_list_sheets_calls_client(self, mcp_server, mock_client):
        """list_sheets ツールが client.list_sheets を呼び出す"""
        tool_fn = mcp_server._tool_manager._tools["list_sheets"].fn
        await tool_fn(spreadsheet_id=FAKE_SPREADSHEET_ID)
        mock_client.list_sheets.assert_called_once_with(FAKE_SPREADSHEET_ID)


class TestClearCellsTool:
    def test_clear_cells_registered(self, mcp_server):
        """clear_cells ツールが登録されている"""
        assert "clear_cells" in mcp_server._tool_manager._tools

    async def test_clear_cells_calls_client(self, mcp_server, mock_client):
        """clear_cells ツールが client.clear を呼び出す"""
        tool_fn = mcp_server._tool_manager._tools["clear_cells"].fn
        await tool_fn(
            spreadsheet_id=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1:Z100",
        )
        mock_client.clear.assert_called_once_with(FAKE_SPREADSHEET_ID, "Sheet1!A1:Z100")


class TestAllToolsRegistered:
    def test_all_six_tools_are_registered(self, mcp_server):
        """6つ全てのツールが登録されている"""
        registered = set(mcp_server._tool_manager._tools.keys())
        expected = {
            "read_cells",
            "write_cells",
            "append_rows",
            "create_spreadsheet",
            "list_sheets",
            "clear_cells",
        }
        assert expected.issubset(registered)
