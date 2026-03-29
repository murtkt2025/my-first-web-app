#!/bin/bash
# ===================================================
# 週間動画アルバム自動作成 - セットアップ & 実行スクリプト
# ===================================================
#
# 使い方: bash setup_and_run.sh
#
# このスクリプトは以下を行います:
#   1. iCloud Driveに「おしゅう動画」フォルダを作成（未作成の場合）
#   2. Pythonスクリプトを実行して動画をアルバム化
# ===================================================

set -e

ICLOUD_BASE="$HOME/Library/Mobile Documents/com~apple~CloudDocs"
VIDEO_FOLDER="$ICLOUD_BASE/おしゅう動画"

echo "=================================================="
echo " 週間動画アルバム自動作成 セットアップ"
echo "=================================================="
echo ""

# macOSチェック
if [[ "$(uname)" != "Darwin" ]]; then
    echo "エラー: このスクリプトはmacOSでのみ動作します。"
    exit 1
fi

# iCloud Driveフォルダ確認
if [ ! -d "$ICLOUD_BASE" ]; then
    echo "エラー: iCloud Driveが有効になっていません。"
    echo "  システム設定 → Apple ID → iCloud → iCloud Drive を有効にしてください。"
    exit 1
fi

# 動画フォルダ作成
if [ ! -d "$VIDEO_FOLDER" ]; then
    echo "「おしゅう動画」フォルダを作成します..."
    mkdir -p "$VIDEO_FOLDER"
    echo "  作成しました: $VIDEO_FOLDER"
    echo ""
    echo "動画ファイルをこのフォルダに入れてから再実行してください。"
    open "$VIDEO_FOLDER"
    exit 0
else
    echo "✓ 「おしゅう動画」フォルダが見つかりました。"
fi

# 動画ファイル数の確認
VIDEO_COUNT=$(find "$VIDEO_FOLDER" -maxdepth 1 -type f \( -name "*.mp4" -o -name "*.mov" -o -name "*.m4v" -o -name "*.avi" -o -name "*.mkv" \) | wc -l | tr -d ' ')
echo "  動画ファイル数: ${VIDEO_COUNT}本"
echo ""

if [ "$VIDEO_COUNT" -eq 0 ]; then
    echo "動画ファイルが見つかりません。"
    echo "「おしゅう動画」フォルダに動画を追加してから再実行してください。"
    open "$VIDEO_FOLDER"
    exit 0
fi

# Python3チェック
if ! command -v python3 &> /dev/null; then
    echo "エラー: Python3がインストールされていません。"
    echo "  brew install python3"
    exit 1
fi

# メインスクリプト実行
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
echo "メインスクリプトを実行します..."
echo ""
python3 "$SCRIPT_DIR/weekly_video_album.py"
