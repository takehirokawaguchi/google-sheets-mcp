"""Shared pytest fixtures for Google Sheets MCP tests."""

import pytest
from unittest.mock import MagicMock

FAKE_SPREADSHEET_ID = "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms"


@pytest.fixture
def mock_sheets_service():
    """
    googleapiclient Resource のコールチェーンをミミックするモック。

    使い方:
        mock_sheets_service.spreadsheets().values().get().execute.return_value = {...}
    """
    service = MagicMock()
    return service


@pytest.fixture
def sheets_client(mock_sheets_service):
    """SheetsClient インスタンス (モックサービス付き)。"""
    from google_sheets_mcp.sheets_client import SheetsClient
    return SheetsClient(sheets_service=mock_sheets_service)


@pytest.fixture
def sample_values():
    return [["Name", "Age", "City"], ["Alice", "30", "Tokyo"], ["Bob", "25", "Osaka"]]
