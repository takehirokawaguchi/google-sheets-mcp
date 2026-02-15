"""Tests for auth.py - written FIRST (TDD)."""

import pytest
from unittest.mock import MagicMock, patch


class TestGetCredentials:
    def test_raises_when_no_env_var_set(self, monkeypatch):
        """環境変数が未設定の場合は EnvironmentError を発生させる"""
        monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET_FILE", raising=False)
        from google_sheets_mcp.auth import get_credentials
        with pytest.raises(EnvironmentError, match="GOOGLE_OAUTH_CLIENT_SECRET_FILE"):
            get_credentials()

    def test_loads_valid_cached_token(self, tmp_path, monkeypatch):
        """有効なキャッシュ済みトークンがある場合はそれを使用する"""
        secret_file = tmp_path / "client_secret.json"
        secret_file.write_text('{"installed": {"client_id": "test"}}')
        token_file = tmp_path / "token.json"
        token_file.write_text('{"token": "fake"}')

        monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET_FILE", str(secret_file))
        monkeypatch.setenv("GOOGLE_OAUTH_TOKEN_FILE", str(token_file))

        mock_creds = MagicMock()
        mock_creds.valid = True

        with patch("google_sheets_mcp.auth.Credentials.from_authorized_user_file", return_value=mock_creds):
            from google_sheets_mcp.auth import get_credentials
            result = get_credentials()

        assert result == mock_creds

    def test_refreshes_expired_token(self, tmp_path, monkeypatch):
        """トークンが期限切れの場合はリフレッシュする"""
        secret_file = tmp_path / "client_secret.json"
        secret_file.write_text('{"installed": {"client_id": "test"}}')
        token_file = tmp_path / "token.json"
        token_file.write_text('{"token": "expired"}')

        monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET_FILE", str(secret_file))
        monkeypatch.setenv("GOOGLE_OAUTH_TOKEN_FILE", str(token_file))

        mock_creds = MagicMock()
        mock_creds.valid = False
        mock_creds.expired = True
        mock_creds.refresh_token = "some_refresh_token"
        mock_creds.to_json.return_value = '{"token": "refreshed"}'

        with patch("google_sheets_mcp.auth.Credentials.from_authorized_user_file", return_value=mock_creds), \
             patch("google_sheets_mcp.auth.Request") as MockRequest:
            from google_sheets_mcp.auth import get_credentials
            result = get_credentials()

        mock_creds.refresh.assert_called_once()
        assert result == mock_creds

    def test_runs_oauth_flow_when_no_token_file(self, tmp_path, monkeypatch):
        """トークンファイルがない場合は OAuth2 フローを実行する"""
        secret_file = tmp_path / "client_secret.json"
        secret_file.write_text('{"installed": {"client_id": "test"}}')
        token_file = tmp_path / "nonexistent_token.json"  # 存在しないファイル

        monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET_FILE", str(secret_file))
        monkeypatch.setenv("GOOGLE_OAUTH_TOKEN_FILE", str(token_file))

        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_creds.to_json.return_value = '{"token": "new"}'

        with patch("google_sheets_mcp.auth.InstalledAppFlow") as MockFlow:
            mock_flow_instance = MagicMock()
            MockFlow.from_client_secrets_file.return_value = mock_flow_instance
            mock_flow_instance.run_local_server.return_value = mock_creds

            from google_sheets_mcp.auth import get_credentials
            result = get_credentials()

        MockFlow.from_client_secrets_file.assert_called_once()
        assert result == mock_creds

    def test_credentials_use_spreadsheets_scope(self, tmp_path, monkeypatch):
        """認証スコープに spreadsheets が含まれる"""
        secret_file = tmp_path / "client_secret.json"
        secret_file.write_text('{"installed": {"client_id": "test"}}')
        token_file = tmp_path / "nonexistent.json"

        monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET_FILE", str(secret_file))
        monkeypatch.setenv("GOOGLE_OAUTH_TOKEN_FILE", str(token_file))

        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_creds.to_json.return_value = '{"token": "new"}'

        with patch("google_sheets_mcp.auth.InstalledAppFlow") as MockFlow:
            mock_flow_instance = MagicMock()
            MockFlow.from_client_secrets_file.return_value = mock_flow_instance
            mock_flow_instance.run_local_server.return_value = mock_creds

            from google_sheets_mcp.auth import get_credentials, SCOPES
            get_credentials()

        call_args = MockFlow.from_client_secrets_file.call_args
        passed_scopes = call_args[0][1] if len(call_args[0]) > 1 else call_args[1].get("scopes", [])
        assert any("spreadsheets" in s for s in passed_scopes)

    def test_build_sheets_service_returns_resource(self):
        """build_sheets_service が Google Sheets v4 Resource を返す"""
        mock_creds = MagicMock()

        with patch("google_sheets_mcp.auth.build") as mock_build:
            mock_resource = MagicMock()
            mock_build.return_value = mock_resource

            from google_sheets_mcp.auth import build_sheets_service
            result = build_sheets_service(mock_creds)

        mock_build.assert_called_once_with("sheets", "v4", credentials=mock_creds)
        assert result == mock_resource
