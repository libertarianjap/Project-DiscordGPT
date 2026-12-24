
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
- AIの会話履歴・記憶管理システムの設計
- 拡張性や保守性を考慮したシステム設計
- 転職活動に向けたポートフォリオの作成

## バージョン

**v0.02**

## 実装済み機能

### AIとの会話

- DM・メンション・スラッシュコマンドによる会話
- LM Studioを介したローカルLLMとの連携
- システムプロンプトによる人格・口調の設定
- 推論中の入力中表示および応答待機
- 長文回答の分割送信
- 過剰なReasoningの抑制
- 通信障害およびタイムアウト時の例外処理

### 記憶管理

- SQLiteによる会話履歴の永続保存
- Bot再起動後の会話履歴の保持
- チャンネルおよびDM単位での記憶管理
- トークン予算に応じた動的な履歴取得
- 直近1往復または全会話記憶の消去

### 運用管理

- Discord上でのオンラインステータス表示
- システムログおよび会話ログの保存
- Bot・LLM・データベースの稼働状態確認
- テストユーザー限定のアクセス制御
- 推論処理と記憶削除処理の排他制御

## コマンド

| コマンド | 機能 |
| --- | --- |
| `/chat` | Halluc1nateと会話する |
| `/forget scope:last` | 現在のチャンネルの直近1往復を記憶から消去する |
| `/forget scope:all` | 全記憶の消去に関する確認を表示する |
| `/forget scope:all confirm:True` | 現在のチャンネルの全記憶を消去する |
| `/status` | Botの稼働状態を表示する |
| `/help` | 利用方法を表示する |

会話および管理機能の利用は、現時点では指定された
テストユーザーに限定しています。

## 使用技術

| 項目 | 使用技術 |
| --- | --- |
| 言語 | Python 3.11.9 |
| Discord連携 | discord.py |
| HTTP通信 | aiohttp |
| 非同期処理 | asyncio |
| 環境変数管理 | python-dotenv |
| データベース | SQLite / sqlite3 |
| LLM実行環境 | LM Studio |
| LLM | Qwen3.5-9B Q4_K_M |
| 推論ランタイム | Vulkan llama.cpp |
| トークン計測 | Hugging Face Tokenizers |
| 自動テスト | unittest |
| バージョン管理 | Git / GitHub |
| 開発環境 | Windows / Visual Studio Code |

## システム構成

Discordとの通信、LLMとの通信、記憶管理、
トークン管理、ログ管理をそれぞれ分離しています。

![System Architecture](docs/system-architecture-v0.02.png)

## 記憶管理の設計

v0.01では直近5往復の会話履歴をメモリ上に
保持する方式を採用していました。

v0.02ではSQLiteへの永続保存と、
トークン数に基づく履歴取得方式を採用しています。

### 保存と参照の分離

- 会話履歴はSQLiteに保存する。
- LLMにはトークン予算に収まる範囲の履歴を渡す。
- 履歴は新しい会話から順に取得する。
- ユーザー発言とAI回答は1往復単位で管理する。
- 参照範囲外の履歴は削除せず保持する。

### コンテキスト容量の管理

読み込まれているモデルのコンテキスト長を取得し、
Bot側の設定上限との比較によって入力予算を算出します。

デフォルトの設定例：

| 項目 | トークン数 |
| --- | ---: |
| Bot側のコンテキスト利用上限 | 8192 |
| 最大回答生成トークン数 | 1024 |
| 安全マージン | 512 |
| 入力予算 | 6656 |

トークン計測にはQwen公式のトークナイザーを使用します。
会話テンプレートなどの付加情報による消費量は
推定値として扱います。

## ファイル構成

| ファイル | 役割 |
| --- | --- |
| main.py | Discord Botの動作制御・排他制御 |
| commands.py | スラッシュコマンドの管理 |
| llm_client.py | LLMとのAPI通信・リクエスト構築 |
| conversation.py | 会話履歴の取得・保存 |
| database.py | SQLiteの操作 |
| token_budget.py | トークン計測・入力予算の算出 |
| status.py | バージョン管理・稼働状態の取得 |
| log_manager.py | システムログ・会話ログの管理 |
| prompts/system.txt | Halluc1nateの人格設定 |
| tests/ | 自動テスト |
| requirements.in | 直接利用する外部ライブラリ |
| requirements.txt | バージョン固定済みの依存ライブラリ |
| .env.example | 環境変数の設定例 |
| docs/development-log.md | 開発日誌 |

## セットアップ

### 前提条件

- Python 3.11
- Discord Botの認証情報および利用可能なDiscordサーバー
- LM Studio
- Qwen3.5-9B Q4_K_M

### 1. Python環境の構築

リポジトリのルートディレクトリで実行します。

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. トークナイザーの取得

初回セットアップ時にQwen公式のトークナイザーを取得します。

```powershell
python -c "from huggingface_hub import hf_hub_download; hf_hub_download(repo_id='Qwen/Qwen3.5-9B', filename='tokenizer.json', token=False)"
```

トークナイザーはローカルキャッシュに保存されます。

通常稼働時のトークン計測はローカルで行われるため、
Hugging Faceへの会話内容の送信は行いません。

### 3. 環境変数の設定

初回セットアップ時に設定ファイルを作成します。

```powershell
Copy-Item .env.example .env
```

.envファイルに以下の環境変数を設定します。

```dotenv
DISCORD_BOT_TOKEN=YOUR_BOT_TOKEN
DISCORD_TEST_USER_ID=YOUR_DISCORD_USER_ID
LLM_BASE_URL=http://127.0.0.1:1234/v1
LLM_MODEL=qwen3.5-9b
LLM_CONTEXT_BUDGET=8192
```

### 4. LM Studioの起動

対象のLLMをロードし、
ローカルAPIサーバーを起動します。

本バージョンではOpenAI互換APIに加え、
コンテキスト長の取得にLM StudioのネイティブREST APIを使用します。

### 5. Botの起動

```powershell
python main.py
```

初回起動時にSQLiteデータベースが自動的に作成されます。

Botを停止する場合はCtrl+Cを使用します。

## テスト

Python標準ライブラリのunittestによる
自動テストを実装しています。

```powershell
python -m unittest discover -s tests -v
```

### 検証項目

- 初回会話および空の履歴の処理
- 複数ページにまたがる会話履歴の取得
- チャンネル間の記憶の分離
- トークン予算に基づく取得制限
- 入力容量超過時の例外処理
- チャンネル単位の記憶件数取得
- 直近1往復の記憶削除
- 全会話記憶の削除
- 不完全な会話データの誤削除防止

v0.02ではクリーンなPython仮想環境において、
9件すべての自動テストが成功することを確認しました。

## セキュリティ・プライバシー

- 認証情報は環境変数で管理
- LLMのAPIサーバーはlocalhostに限定して運用
- テストユーザーのDiscord IDによるアクセス制御
- 認証情報、SQLiteデータベース、ログはGitの管理対象外
- 記憶とデバッグ用ログは分離して管理

記憶消去コマンドは、Botが推論時に参照する
SQLite上の会話履歴を対象としています。

Discord上のメッセージやデバッグ用ログの削除、
記憶データの物理的な完全消去を保証するものではありません。

## 現在の制約

- 指定されたテストユーザーのみが会話・管理機能を利用可能
- LLMは開発者のPC上で実行される
- 対象モデルを事前にロードする必要がある
- 過去の会話の参照は直近の履歴を優先する
- 長期記憶の自動要約・意味検索には未対応
- 現在のトークン管理はQwen3.5-9Bを前提とする
- 会話データおよびログの自動保存期限は未設定
- 推論速度・回答品質は実行環境およびモデルに依存する

## 開発ロードマップ

| バージョン | 開発目標 | 状況 |
| --- | --- | --- |
| v0.00 | Discord Botの基本構築 | 完了 |
| v0.01 | ローカルLLMとの連携 | 完了 |
| v0.02 | 継続利用可能なAI Botへの発展 | 完了 |
| v0.03 | 複数ユーザー対応・限定試験公開 | 計画中 |
| v0.04 | マルチモデル対応 | 計画中 |
| v0.05 | コミュニティへの適応・長期記憶 | 計画中 |

詳細な開発課題はGitHub IssuesおよびMilestonesで管理しています。

- [Issues](https://github.com/libertarianjap/Project-DiscordGPT/issues)
- [Milestones](https://github.com/libertarianjap/Project-DiscordGPT/milestones)

## 開発日誌

[Development Log](docs/development-log.md)

開発における技術選定、設計判断、課題解決、
動作検証などの記録をまとめています。

## 開発方法

AIによるコード生成や技術的な助言を活用しながら、
開発者自身が仕様の検討、環境構築、実装内容の確認、
動作検証および改善方針の決定を行っています。
