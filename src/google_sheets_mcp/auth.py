"""Google OAuth2 authentication for Google Sheets MCP server."""

import os
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request

# プロジェクトルートの .env を自動読み込み（環境変数が既にセットされている場合は上書きしない）
load_dotenv()
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

DEFAULT_TOKEN_FILE = Path.home() / ".config" / "google-sheets-mcp" / "token.json"


def get_credentials() -> Credentials:
    """
    OAuth2 認証情報を返す。

    優先順位:
    1. キャッシュ済みトークンが有効 → そのまま使用
    2. トークンが期限切れ + refresh_token あり → リフレッシュ
    3. トークンなし → ブラウザで認証フロー

    環境変数:
      GOOGLE_OAUTH_CLIENT_SECRET_FILE  (必須) クライアントシークレット JSON のパス
      GOOGLE_OAUTH_TOKEN_FILE          (任意) トークンキャッシュファイルのパス
    """
    secret_file = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET_FILE")
    if not secret_file:
        raise EnvironmentError(
            "GOOGLE_OAUTH_CLIENT_SECRET_FILE environment variable is not set. "
            "Please set it to the path of your OAuth2 client secret JSON file."
        )

    token_path = Path(
        os.environ.get("GOOGLE_OAUTH_TOKEN_FILE", str(DEFAULT_TOKEN_FILE))
    )

    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds, token_path)
        return creds

    flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
    creds = flow.run_local_server(port=0)
    _save_token(creds, token_path)
    return creds


def _save_token(creds: Credentials, token_path: Path) -> None:
    """認証トークンをファイルに保存する。"""
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())


def build_sheets_service(credentials: Credentials):
    """Google Sheets v4 API Resource を返す。"""
    return build("sheets", "v4", credentials=credentials)
