"""Thin wrapper around Google Sheets v4 API."""

from typing import Any


class SheetsClient:
    """
    Google Sheets v4 API の薄いラッパー。

    テストでは sheets_service をモックに差し替えてユニットテストを行う。
    """

    def __init__(self, sheets_service):
        self._sheets = sheets_service

    def read(
        self,
        spreadsheet_id: str,
        range_: str,
        value_render: str = "FORMATTED_VALUE",
    ) -> list[list[Any]]:
        """セルの値を読み取る。値が空の場合は空リストを返す。"""
        result = (
            self._sheets.spreadsheets()
            .values()
            .get(
                spreadsheetId=spreadsheet_id,
                range=range_,
                valueRenderOption=value_render,
            )
            .execute()
        )
        return result.get("values", [])

    def write(
        self,
        spreadsheet_id: str,
        range_: str,
        values: list[list[Any]],
        value_input: str = "USER_ENTERED",
    ) -> dict:
        """セルに値を書き込む。"""
        body = {"values": values}
        return (
            self._sheets.spreadsheets()
            .values()
            .update(
                spreadsheetId=spreadsheet_id,
                range=range_,
                valueInputOption=value_input,
                body=body,
            )
            .execute()
        )

    def append(
        self,
        spreadsheet_id: str,
        sheet_name: str,
        values: list[list[Any]],
        value_input: str = "USER_ENTERED",
        insert_data_option: str = "INSERT_ROWS",
    ) -> dict:
        """シートの末尾に行を追加する。"""
        range_ = f"{sheet_name}!A1"
        body = {"values": values}
        return (
            self._sheets.spreadsheets()
            .values()
            .append(
                spreadsheetId=spreadsheet_id,
                range=range_,
                valueInputOption=value_input,
                insertDataOption=insert_data_option,
                body=body,
            )
            .execute()
        )

    def create(
        self,
        title: str,
        sheet_names: list[str],
    ) -> dict:
        """新しいスプレッドシートを作成する。"""
        sheets = [{"properties": {"title": name}} for name in sheet_names]
        body = {
            "properties": {"title": title},
            "sheets": sheets,
        }
        return (
            self._sheets.spreadsheets()
            .create(body=body)
            .execute()
        )

    def list_sheets(self, spreadsheet_id: str) -> list[dict]:
        """スプレッドシート内の全シートタブを一覧取得する。"""
        result = (
            self._sheets.spreadsheets()
            .get(
                spreadsheetId=spreadsheet_id,
                fields="sheets.properties",
            )
            .execute()
        )
        return result.get("sheets", [])

    def clear(self, spreadsheet_id: str, range_: str) -> dict:
        """指定レンジのセル値をクリアする（書式は残す）。"""
        return (
            self._sheets.spreadsheets()
            .values()
            .clear(
                spreadsheetId=spreadsheet_id,
                range=range_,
                body={},
            )
            .execute()
        )
