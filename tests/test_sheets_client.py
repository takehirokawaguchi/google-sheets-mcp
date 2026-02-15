"""Tests for sheets_client.py - written FIRST (TDD)."""

import pytest
from unittest.mock import MagicMock

from tests.conftest import FAKE_SPREADSHEET_ID


class TestRead:
    def test_read_returns_2d_list(self, sheets_client, mock_sheets_service, sample_values):
        """read() が 2D リストを返す"""
        mock_sheets_service.spreadsheets().values().get().execute.return_value = {
            "values": sample_values
        }
        result = sheets_client.read(FAKE_SPREADSHEET_ID, "Sheet1!A1:C3")
        assert result == sample_values

    def test_read_returns_empty_list_when_no_values(self, sheets_client, mock_sheets_service):
        """値が空の場合は空リストを返す"""
        mock_sheets_service.spreadsheets().values().get().execute.return_value = {}
        result = sheets_client.read(FAKE_SPREADSHEET_ID, "Sheet1!A1:C3")
        assert result == []

    def test_read_passes_value_render_option(self, sheets_client, mock_sheets_service):
        """value_render オプションが API に渡される"""
        mock_sheets_service.spreadsheets().values().get().execute.return_value = {"values": []}
        sheets_client.read(FAKE_SPREADSHEET_ID, "Sheet1!A1", value_render="FORMULA")
        mock_sheets_service.spreadsheets().values().get.assert_called_with(
            spreadsheetId=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1",
            valueRenderOption="FORMULA",
        )

    def test_read_default_value_render_is_formatted(self, sheets_client, mock_sheets_service):
        """デフォルトの value_render は FORMATTED_VALUE"""
        mock_sheets_service.spreadsheets().values().get().execute.return_value = {"values": []}
        sheets_client.read(FAKE_SPREADSHEET_ID, "Sheet1!A1")
        mock_sheets_service.spreadsheets().values().get.assert_called_with(
            spreadsheetId=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1",
            valueRenderOption="FORMATTED_VALUE",
        )


class TestWrite:
    def test_write_calls_api_with_correct_body(self, sheets_client, mock_sheets_service, sample_values):
        """write() が正しいボディで API を呼び出す"""
        mock_sheets_service.spreadsheets().values().update().execute.return_value = {
            "updatedCells": 6
        }
        result = sheets_client.write(FAKE_SPREADSHEET_ID, "Sheet1!A1:C2", sample_values)
        assert result["updatedCells"] == 6
        mock_sheets_service.spreadsheets().values().update.assert_called_with(
            spreadsheetId=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1:C2",
            valueInputOption="USER_ENTERED",
            body={"values": sample_values},
        )

    def test_write_uses_raw_input_option(self, sheets_client, mock_sheets_service):
        """value_input=RAW が API に渡される"""
        mock_sheets_service.spreadsheets().values().update().execute.return_value = {}
        sheets_client.write(FAKE_SPREADSHEET_ID, "Sheet1!A1", [["=SUM(A1:A10)"]], value_input="RAW")
        mock_sheets_service.spreadsheets().values().update.assert_called_with(
            spreadsheetId=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1",
            valueInputOption="RAW",
            body={"values": [["=SUM(A1:A10)"]]},
        )

    def test_write_returns_api_response(self, sheets_client, mock_sheets_service):
        """write() が API レスポンスを返す"""
        expected = {"spreadsheetId": FAKE_SPREADSHEET_ID, "updatedRange": "Sheet1!A1:B2"}
        mock_sheets_service.spreadsheets().values().update().execute.return_value = expected
        result = sheets_client.write(FAKE_SPREADSHEET_ID, "Sheet1!A1:B2", [["a", "b"]])
        assert result == expected


class TestAppend:
    def test_append_inserts_rows(self, sheets_client, mock_sheets_service, sample_values):
        """append() が行を追加して更新数を返す"""
        mock_sheets_service.spreadsheets().values().append().execute.return_value = {
            "updates": {"updatedRows": 3}
        }
        result = sheets_client.append(FAKE_SPREADSHEET_ID, "Sheet1", sample_values)
        assert result["updates"]["updatedRows"] == 3

    def test_append_uses_correct_range_format(self, sheets_client, mock_sheets_service):
        """シート名が range に含まれる"""
        mock_sheets_service.spreadsheets().values().append().execute.return_value = {}
        sheets_client.append(FAKE_SPREADSHEET_ID, "MySheet", [["data"]])
        call_kwargs = mock_sheets_service.spreadsheets().values().append.call_args.kwargs
        assert "MySheet" in call_kwargs["range"]

    def test_append_uses_insert_rows_by_default(self, sheets_client, mock_sheets_service):
        """デフォルトの insertDataOption は INSERT_ROWS"""
        mock_sheets_service.spreadsheets().values().append().execute.return_value = {}
        sheets_client.append(FAKE_SPREADSHEET_ID, "Sheet1", [["data"]])
        call_kwargs = mock_sheets_service.spreadsheets().values().append.call_args.kwargs
        assert call_kwargs["insertDataOption"] == "INSERT_ROWS"


class TestCreate:
    def test_create_returns_spreadsheet_id_and_url(self, sheets_client, mock_sheets_service):
        """create() がスプレッドシートの ID と URL を含むレスポンスを返す"""
        mock_sheets_service.spreadsheets().create().execute.return_value = {
            "spreadsheetId": "new-sheet-id",
            "spreadsheetUrl": "https://docs.google.com/spreadsheets/d/new-sheet-id",
            "sheets": [{"properties": {"title": "Sheet1", "sheetId": 0}}],
        }
        result = sheets_client.create("My Sheet", ["Sheet1"])
        assert result["spreadsheetId"] == "new-sheet-id"
        assert "spreadsheetUrl" in result

    def test_create_sends_multiple_sheet_tabs(self, sheets_client, mock_sheets_service):
        """複数のシートタブを作成できる"""
        mock_sheets_service.spreadsheets().create().execute.return_value = {
            "spreadsheetId": "id", "sheets": []
        }
        sheets_client.create("Multi", ["Tab1", "Tab2", "Tab3"])
        body = mock_sheets_service.spreadsheets().create.call_args.kwargs["body"]
        sheet_titles = [s["properties"]["title"] for s in body["sheets"]]
        assert sheet_titles == ["Tab1", "Tab2", "Tab3"]

    def test_create_uses_title_in_request(self, sheets_client, mock_sheets_service):
        """タイトルがリクエストボディに含まれる"""
        mock_sheets_service.spreadsheets().create().execute.return_value = {
            "spreadsheetId": "id", "sheets": []
        }
        sheets_client.create("My Spreadsheet", ["Sheet1"])
        body = mock_sheets_service.spreadsheets().create.call_args.kwargs["body"]
        assert body["properties"]["title"] == "My Spreadsheet"


class TestListSheets:
    def test_list_sheets_returns_sheet_properties(self, sheets_client, mock_sheets_service):
        """list_sheets() がシートのプロパティ一覧を返す"""
        mock_sheets_service.spreadsheets().get().execute.return_value = {
            "sheets": [
                {"properties": {"title": "Sheet1", "sheetId": 0,
                                "gridProperties": {"rowCount": 1000, "columnCount": 26}}},
                {"properties": {"title": "Data", "sheetId": 1,
                                "gridProperties": {"rowCount": 500, "columnCount": 10}}},
            ]
        }
        result = sheets_client.list_sheets(FAKE_SPREADSHEET_ID)
        assert len(result) == 2
        assert result[0]["properties"]["title"] == "Sheet1"
        assert result[1]["properties"]["title"] == "Data"

    def test_list_sheets_returns_empty_for_no_sheets(self, sheets_client, mock_sheets_service):
        """シートがない場合は空リストを返す"""
        mock_sheets_service.spreadsheets().get().execute.return_value = {}
        result = sheets_client.list_sheets(FAKE_SPREADSHEET_ID)
        assert result == []

    def test_list_sheets_requests_only_properties(self, sheets_client, mock_sheets_service):
        """sheets.properties フィールドのみリクエストする"""
        mock_sheets_service.spreadsheets().get().execute.return_value = {"sheets": []}
        sheets_client.list_sheets(FAKE_SPREADSHEET_ID)
        call_kwargs = mock_sheets_service.spreadsheets().get.call_args.kwargs
        assert call_kwargs["spreadsheetId"] == FAKE_SPREADSHEET_ID
        assert "sheets.properties" in call_kwargs["fields"]


class TestClear:
    def test_clear_calls_correct_range(self, sheets_client, mock_sheets_service):
        """clear() が正しいレンジで API を呼び出す"""
        mock_sheets_service.spreadsheets().values().clear().execute.return_value = {
            "clearedRange": "Sheet1!A1:Z1000"
        }
        result = sheets_client.clear(FAKE_SPREADSHEET_ID, "Sheet1!A1:Z1000")
        assert "clearedRange" in result
        mock_sheets_service.spreadsheets().values().clear.assert_called_with(
            spreadsheetId=FAKE_SPREADSHEET_ID,
            range="Sheet1!A1:Z1000",
            body={},
        )

    def test_clear_returns_api_response(self, sheets_client, mock_sheets_service):
        """clear() が API レスポンスを返す"""
        expected = {"spreadsheetId": FAKE_SPREADSHEET_ID, "clearedRange": "Sheet1!A1"}
        mock_sheets_service.spreadsheets().values().clear().execute.return_value = expected
        result = sheets_client.clear(FAKE_SPREADSHEET_ID, "Sheet1!A1")
        assert result == expected
