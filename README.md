
# Project-DiscordGPT

## 概要

Project-DiscordGPTは、Discord上でローカルLLMと会話するための
AI Bot「Halluc1nate」を開発する個人プロジェクトです。

一般的なAIチャット機能に加え、Discordのチャンネルや
複数人でのコミュニケーションを活用した機能の実装を目指しています。

## 開発目的

- Pythonを用いたアプリケーション開発の実践
- 外部APIとの連携および非同期処理の習得
- ローカルLLMの導入・運用に関する理解
- 拡張性や保守性を考慮したシステム設計
- 転職活動に向けたポートフォリオの作成

## バージョン

v0.01

## 実装済み機能

- Discord Botの起動・オンラインステータス表示
- DMおよびメンションによるAIとの会話
- LM Studioを介したローカルLLMとの連携
- チャンネル単位・DM単位での短期会話履歴管理
- 推論中の入力中表示
- 長文回答の分割送信
- システムログおよび会話ログの保存
- 通信障害時の例外処理
- テストユーザー限定のアクセス制御

## 使用技術

| 項目 | 使用技術 |
| --- | --- |
| 言語 | Python 3.11.9 |
| Discord連携 | discord.py |
| HTTP通信 | aiohttp |
| 環境変数管理 | python-dotenv |
| LLM実行環境 | LM Studio |
| LLM | Qwen3.5-9B Q4_K_M |
| 推論ランタイム | Vulkan llama.cpp |
| バージョン管理 | Git / GitHub |
| 開発環境 | Windows / Visual Studio Code |

## システム構成

Discord User
        ↓ ↑
Discord API
        ↓ ↑
main.py
        ↓ ↑
llm_client.py
        ↓ ↑
LM Studio Local API
        ↓ ↑
Qwen3.5-9B

会話履歴の管理とログの管理を別モジュールに分離し、
機能の追加やLLMの変更に対応しやすい構成としています。

## ファイル構成

| ファイル | 役割 |
| --- | --- |
| main.py | Discord Botの動作制御 |
| llm_client.py | LLMとのAPI通信 |
| conversation.py | 短期会話履歴の管理 |
| log_manager.py | システムログ・会話ログの管理 |
| requirements.txt | Pythonの依存ライブラリ |
| .env.example | 環境変数の設定例 |
| docs/development-log.md | 開発日誌 |

## セットアップ

Python 3.11、Discord Botの認証情報、
LM Studioおよび対応するLLMが必要です。

リポジトリを取得し、そのルートディレクトリで
以下のコマンドを実行します。

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

.envファイルに以下の環境変数を設定します。

```dotenv
DISCORD_BOT_TOKEN=YOUR_BOT_TOKEN
DISCORD_TEST_USER_ID=YOUR_DISCORD_USER_ID
LLM_BASE_URL=http://127.0.0.1:1234/v1
LLM_MODEL=qwen3.5-9b
```

LM StudioのローカルAPIサーバーを起動した状態で、
以下のコマンドを実行します。

```powershell
python main.py
```

## セキュリティ・プライバシー

- 認証情報は環境変数で管理
- LLMのAPIサーバーはlocalhostに限定
- 認証情報および会話ログはGitの管理対象外
- 開発段階では指定したテストユーザーのみ利用可能

## 現在の制約

- 会話履歴は直近5往復をメモリ上に保持
- Botの再起動時に会話履歴は消去される
- 会話ログはローカルファイルに保存される
- LLMは開発者のPC上で実行される
- 現時点では開発者本人のみが利用可能

## 今後の開発予定

- 会話履歴の永続保存
- 明示的な記憶消去機能
- Botの人格および口調の設定
- 複数のLLM・APIへの対応
- 複数ユーザーの会話への対応
- Discordチャンネルの会話文脈の活用
- ログ閲覧・管理機能

## 開発日誌

[Development Log](docs/development-log.md)

開発における技術選定、設計判断、課題解決、
動作検証などの記録をまとめています。

## 開発方法

AIによるコード生成や技術的な助言を活用しながら、
開発者自身が仕様の検討、環境構築、実装内容の確認、
動作検証および改善方針の決定を行っています。
