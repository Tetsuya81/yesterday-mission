# 後方互換シム（v1.4〜）: 台本の本体は episodes/ パッケージへ移動した。
# 旧来の `from story import SCRIPT, EPISODE_TITLE` を壊さないために再エクスポートする。
from episodes import EPISODES

EPISODE_TITLE = EPISODES[0]["title"]
SCRIPT = EPISODES[0]["script"]

__all__ = ["EPISODES", "EPISODE_TITLE", "SCRIPT"]
