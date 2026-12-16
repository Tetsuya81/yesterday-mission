# Yesterday Mission

中学2年生向け英語アドベンチャーゲーム。TrimUI Brick Pro + KNULLI（Ports）で動作する Pygame 製。

未来から来たロボット「クロノ」と一緒に、昨日の出来事を英語でたどって落としたメモリーコアを探す物語。
問題は会話の中に組み込まれ、正解すると「手がかり」が集まる。間違えた問題はクリア後に復習できる。

- エピソード1「きえたメモリーコア」: 過去形・過去進行形・when（全14問、5形式ミックス）
- Duolingo風の仕組み： XP・コンボ・ハート・進捗バー、問題形式は空欄補充／文選択／並べ替え／ペア合わせ／仕分けバトル
- UIはSNS風デザイン： 会話は投稿カード、選択肢はカード＋文字バッジ、進捗はストーリー風バー
- 仕分けバトル： 落ちてくる単語を「過去形／現在の形／未来の形」などの箱に仕分けて敵ノイズを攻撃（v1.3.0）
- 画像アセット： `src/images/`（場所ごとの背景、クロノの表情、タイトル画）。無くても図形描画で動作する
- エピソード2〜5: 制作予定（未来形、助動詞、不定詞・動名詞、比較）

## 動作環境
- KNULLI (Batocera系) の Ports。実機には Python 3 + Pygame が標準搭載されている前提
- 操作: 十字キーで選択、Aボタン（SDL joy button 6）で決定、Bボタン（同 5）で戻る
- 画面: 1024x768 仮想解像度（レターボックス表示）
- バージョンは画面右下に常時表示

## ファイル構成
- `src/main.py` ゲーム本体（エンジン）
- `src/story.py` エピソードの台本データ（会話と問題）
- `src/fonts/` 日本語フォント（Zen Kaku Gothic New の Regular / Bold、リポジトリに含む。ライセンス本文は `src/fonts/OFL.txt`）
- `src/sounds/` 効果音（wav 本体もリポジトリに含む。生成は `tools/gen_sounds.py`）
- `tools/gen_sounds.py` 効果音の生成スクリプト
- `ports/YesterdayMission.sh` KNULLI Ports 用起動スクリプト

## 実機への入れ方
1. `src/` の中身を実機の `/userdata/roms/ports/yesterday_mission/` へ
2. `ports/YesterdayMission.sh` を `/userdata/roms/ports/` へ置き、実行権限を付ける
3. KNULLI のゲームリストを更新し、Ports から YesterdayMission を起動

USB接続した Mac からは ADB（本体の USB Mode を ADB に設定）で `adb push` できる。

## セーブ
`yesterday_mission/save.json` に起動回数とベストスコアを保存する（リポジトリには含めない）。

## ライセンス
フォントは SIL Open Font License 1.1（Google Fonts 配布の Zen Kaku Gothic New、全文は `src/fonts/OFL.txt`）。
