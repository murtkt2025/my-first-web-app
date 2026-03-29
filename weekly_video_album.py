#!/usr/bin/env python3
"""
週間動画アルバム自動作成スクリプト

iCloudの「おしゅう動画」フォルダ内の動画を1週間ごとにまとめて
「写真」アプリのアルバムに追加し、iMovieのマジックムービーで取り込む。

使い方:
    python3 weekly_video_album.py

必要条件:
    - macOS 13 (Ventura) 以降
    - iCloud Driveが有効
    - 写真アプリにアクセス許可
    - iMovieがインストール済み
"""

import os
import subprocess
import json
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict


# ===== 設定 =====
ICLOUD_FOLDER_NAME = "おしゅう動画"
ALBUM_PREFIX = "おしゅう動画"
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv"}


def get_icloud_video_folder():
    """iCloud Driveの「おしゅう動画」フォルダのパスを取得"""
    icloud_base = Path.home() / "Library" / "Mobile Documents" / "com~apple~CloudDocs"
    video_folder = icloud_base / ICLOUD_FOLDER_NAME

    if not video_folder.exists():
        print(f"エラー: iCloud Driveに「{ICLOUD_FOLDER_NAME}」フォルダが見つかりません。")
        print(f"  期待されるパス: {video_folder}")
        print(f"  iCloud Driveにフォルダを作成してください。")
        return None

    return video_folder


def get_video_files(folder):
    """フォルダ内の動画ファイルを取得し、作成日でソート"""
    videos = []
    for f in folder.iterdir():
        if f.suffix.lower() in VIDEO_EXTENSIONS and f.is_file():
            # ファイルの作成日時を取得（macOSのbirthtime）
            stat = f.stat()
            created = datetime.fromtimestamp(stat.st_birthtime)
            videos.append({"path": str(f), "name": f.name, "created": created})

    videos.sort(key=lambda v: v["created"])
    return videos


def group_by_week(videos):
    """動画を1週間ごとにグループ化（月曜始まり）"""
    weekly_groups = defaultdict(list)

    for video in videos:
        # 週の開始日（月曜日）を算出
        created = video["created"]
        week_start = created - timedelta(days=created.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end = week_start + timedelta(days=6)

        week_key = week_start.strftime("%Y-%m-%d")
        week_label = f"{week_start.strftime('%Y/%m/%d')}〜{week_end.strftime('%m/%d')}"

        weekly_groups[week_key].append({
            **video,
            "week_label": week_label,
        })

    return dict(sorted(weekly_groups.items()))


def run_applescript(script):
    """AppleScriptを実行"""
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"  AppleScript エラー: {result.stderr.strip()}")
        return None
    return result.stdout.strip()


def import_videos_to_photos_album(album_name, video_paths):
    """動画を写真アプリのアルバムにインポート"""
    # POSIX形式のパスリストを作成
    posix_paths = ", ".join(
        f'POSIX file "{p}"' for p in video_paths
    )

    script = f'''
        tell application "Photos"
            activate
            delay 2

            -- アルバムが存在するか確認、なければ作成
            set albumExists to false
            repeat with a in albums
                if name of a is "{album_name}" then
                    set albumExists to true
                    set targetAlbum to a
                    exit repeat
                end if
            end repeat

            if not albumExists then
                set targetAlbum to make new album named "{album_name}"
            end if

            -- 動画ファイルをインポート
            set fileList to {{{posix_paths}}}
            import fileList into targetAlbum skip check duplicates yes
        end tell
    '''

    print(f"  写真アプリにインポート中: {album_name} ({len(video_paths)}本)")
    result = run_applescript(script)
    return result is not None


def open_imovie_magic_movie(album_name):
    """iMovieを起動してマジックムービー作成の案内を表示"""
    script = '''
        tell application "iMovie"
            activate
        end tell

        delay 2

        tell application "System Events"
            tell process "iMovie"
                -- 「新規作成」→「マジックムービー」を選択
                try
                    click menu item "新規マジックムービー" of menu "ファイル" of menu bar 1
                on error
                    try
                        click menu item "New Magic Movie" of menu "File" of menu bar 1
                    end try
                end try
            end tell
        end tell
    '''

    print(f"  iMovieを起動してマジックムービーを開始...")
    run_applescript(script)


def show_summary(weekly_groups):
    """処理結果のサマリーを表示"""
    print("\n" + "=" * 50)
    print("処理完了サマリー")
    print("=" * 50)
    for week_key, videos in weekly_groups.items():
        label = videos[0]["week_label"]
        album_name = f"{ALBUM_PREFIX}_{label}"
        print(f"  {album_name}: {len(videos)}本の動画")
    print("=" * 50)


def main():
    print("=" * 50)
    print("週間動画アルバム自動作成ツール")
    print("=" * 50)
    print()

    # 1. iCloudフォルダの確認
    print("1. iCloud Driveの確認...")
    folder = get_icloud_video_folder()
    if folder is None:
        return

    # 2. 動画ファイルの取得
    print("2. 動画ファイルを検索中...")
    videos = get_video_files(folder)
    if not videos:
        print("  動画ファイルが見つかりませんでした。")
        return
    print(f"  {len(videos)}本の動画が見つかりました。")

    # 3. 週ごとにグループ化
    print("3. 週ごとにグループ化中...")
    weekly_groups = group_by_week(videos)
    print(f"  {len(weekly_groups)}週間分のグループを作成しました。")
    print()

    # 4. 各週のアルバムを作成してインポート
    print("4. 写真アプリにアルバム作成・インポート中...")
    created_albums = []
    for week_key, week_videos in weekly_groups.items():
        label = week_videos[0]["week_label"]
        album_name = f"{ALBUM_PREFIX}_{label}"
        video_paths = [v["path"] for v in week_videos]

        success = import_videos_to_photos_album(album_name, video_paths)
        if success:
            created_albums.append(album_name)
            print(f"    ✓ {album_name} ({len(video_paths)}本)")
        else:
            print(f"    ✗ {album_name} (失敗)")

    print()

    # 5. iMovieでマジックムービー作成
    print("5. iMovieでマジックムービーを作成...")
    print()
    print("  ╔══════════════════════════════════════════════════╗")
    print("  ║  iMovieでの操作手順:                             ║")
    print("  ║  1. iMovieが起動します                           ║")
    print("  ║  2.「新規作成」→「マジックムービー」を選択        ║")
    print("  ║  3.「写真」から以下のアルバムを選択:              ║")
    for album in created_albums:
        print(f"  ║    - {album}")
    print("  ║  4.「マジックムービーを作成」をクリック           ║")
    print("  ╚══════════════════════════════════════════════════╝")
    print()

    for album_name in created_albums:
        open_imovie_magic_movie(album_name)
        print(f"  → アルバム「{album_name}」の動画を選択してください。")
        input("    準備ができたらEnterキーを押してください...")
        print()

    # サマリー表示
    show_summary(weekly_groups)
    print("\nすべての処理が完了しました！")


if __name__ == "__main__":
    main()
