"""画面テスト一式。使い方: python3 tests/run.py
準備: pip install playwright pillow && playwright install chromium
（インストール済みの Chrome を使うなら CHROME_PATH=/usr/bin/google-chrome を付ける）
Gemini と Google Health はダミー応答。本物の API には接続しない。"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
# 出力にこの文字列が全部あれば合格
EXPECT = {
  'capture_flow.py': ['error keeps text: True', 'text req images 0 True False | not autosaved 0', 'reset keeps: True', 'recalc: True',
    "label: images 1 ['チャーハン冷食', 'クラムチャウダー']", "saved 1 cleared '' icon 1", 'detail text shown: True', 'edit can recalc: True', 'photo: images 1 True True False', 'errors []'],
  'data_flow.py': ['card hidden on balance: True marks 1', 'card opens: 今日', "web items: ['カットキャベツA', 'ドレッシング']", 'hi model: gemini-3.6-flash', 'history days 30 -> 60',
    'bad file: SnapHealth のバックアップファイルではないようです', 'identical: True 73 True', 'photo renders: True', 'old format: 2件',
    "edit during send: local [('EDITED', 'synced'), ('m2', 'synced')] health ['EDITED', 'm2'] queue []", "delete during send: local [('m2', 'synced')] health ['m2'] queue []", 'bad delete: health {} queue []'],
}
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8775', '-d', os.path.dirname(HERE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
bad = 0
try:
    time.sleep(1)
    for f, want in EXPECT.items():
        r = subprocess.run([sys.executable, os.path.join(HERE, f)], capture_output=True, text=True, timeout=240)
        miss = [w for w in want if w not in r.stdout]
        ok = r.returncode == 0 and not miss
        print(('OK   ' if ok else 'FAIL ') + f)
        if not ok:
            bad = 1
            print('足りない出力:', miss, '\n--- 出力 ---\n' + r.stdout + r.stderr[-1500:])
finally:
    srv.terminate()
sys.exit(bad)
