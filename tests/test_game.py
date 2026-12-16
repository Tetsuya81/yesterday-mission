# Yesterday Mission 自動テスト（標準ライブラリ unittest のみ）
# pygame は本物を使わず、下の簡易モックで置き換える。実行: python3 -m unittest discover -s tests -v
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

RENDERED = []  # FakeFont.render に渡された文字列（描画内容の確認用）


class FakeSurface:
    def __init__(self, size=(1024, 768), *args, **kwargs):
        self._w, self._h = int(size[0]), int(size[1])

    def get_width(self):
        return self._w

    def get_height(self):
        return self._h

    def get_size(self):
        return (self._w, self._h)

    def convert(self):
        return self

    def convert_alpha(self):
        return self

    def __getattr__(self, name):  # blit / fill / set_alpha などは何もしない
        return lambda *a, **k: None


class FakeFont:
    def __init__(self, path=None, size=24):
        self._size = size

    def size(self, text):
        return (len(text) * self._size // 2 + 1, self._size)

    def render(self, text, *args, **kwargs):
        RENDERED.append(text)
        return FakeSurface(self.size(text))


def install_fake_pygame():
    pg = types.ModuleType("pygame")
    pg.Surface = FakeSurface
    pg.SRCALPHA = 65536
    pg.BLEND_RGBA_MULT = 8
    pg.font = types.SimpleNamespace(Font=FakeFont, init=lambda: None)
    pg.mixer = mock.MagicMock()
    pg.draw = mock.MagicMock()
    pg.image = types.SimpleNamespace(load=lambda path: FakeSurface((1024, 768)))
    pg.transform = types.SimpleNamespace(smoothscale=lambda s, size: FakeSurface(size),
                                         scale=lambda s, size: FakeSurface(size))
    pg.time = types.SimpleNamespace(get_ticks=lambda: 0)
    sys.modules["pygame"] = pg
    return pg


install_fake_pygame()
import main  # noqa: E402
import story  # noqa: E402
from episodes import EPISODES  # noqa: E402

EP_BY_ID = {ep["id"]: ep for ep in EPISODES}


class TempSaveMixin:
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.save_path = os.path.join(self.tmp, "save.json")
        self._patch = mock.patch.object(main, "SAVE_PATH", self.save_path)
        self._patch.start()
        RENDERED.clear()

    def tearDown(self):
        self._patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_save(self, data):
        with open(self.save_path, "w", encoding="utf-8") as fh:
            if isinstance(data, str):
                fh.write(data)
            else:
                json.dump(data, fh, ensure_ascii=False)

    def read_save(self):
        with open(self.save_path, encoding="utf-8") as fh:
            return json.load(fh)


def play_through(test, game, wrong=False, draw=True):
    """現在のエピソードを最後まで遊ぶ。wrong=True なら各問題で一度まちがえる。"""
    surface = FakeSurface()
    ticks = 1000
    for _ in range(5000):
        if game.screen != "play":
            return
        b = game.current()
        if draw:
            game.draw(surface, ticks)
        t = b["type"]
        if t == "say" or game.feedback:
            game.action("confirm")
        elif t == "ask":
            target = (b["answer"] + 1) % len(b["choices"]) if wrong else b["answer"]
            while game.selected != target:
                game.action("down")
            game.action("confirm")
        elif t == "order":
            words = list(reversed(b["answer"])) if wrong else list(b["answer"])
            for word in words:
                idx = next(i for i, w in enumerate(b["tiles"]) if w == word and not game.used[i])
                game.pick_tile(idx)
                if draw and not game.feedback:
                    game.draw(surface, ticks)
        elif t == "match":
            for k in range(len(b["pairs"])):
                game.cursor_side, game.cursor_idx = "left", k
                game.action("confirm")
                right = b["right_order"].index(k)
                if wrong and k == 0:
                    game.cursor_idx = (right + 1) % len(b["pairs"])
                    game.action("confirm")
                    test.assertEqual(game.match_msg, "ちがうみたい。もう一度考えてみよう")
                game.cursor_idx = right
                game.action("confirm")
        elif t == "battle":
            for _ in range(500):
                if game.b_state == "done":
                    break
                if game.b_state == "fall":
                    cat = b["items"][game.b_idx][1]
                    game.b_lane = (cat + 1) % len(b["cats"]) if wrong else cat
                    game.action("confirm")
                ticks += 250
                game.update(ticks)
                if draw:
                    game.draw(surface, ticks)
            test.assertEqual(game.b_state, "done")
        ticks += 100
    test.fail("エピソードが終わらない")


class TestEpisodeData(unittest.TestCase):
    def test_registry(self):
        self.assertEqual([ep["id"] for ep in EPISODES], ["ep1", "ep2"])
        self.assertEqual([ep["num"] for ep in EPISODES], [1, 2])
        for ep in EPISODES:
            for key in ("title", "grammar", "time_label", "initial_loc", "locations", "script"):
                self.assertIn(key, ep, ep["id"])

    def test_story_shim(self):
        self.assertIs(story.EPISODES, EPISODES)
        self.assertIs(story.SCRIPT, EP_BY_ID["ep1"]["script"])
        self.assertEqual(story.EPISODE_TITLE, "エピソード1 きえたメモリーコア")

    def test_ep1_not_regressed(self):
        ep1 = EP_BY_ID["ep1"]
        self.assertEqual(main.count_ex(ep1["script"]), 14)
        self.assertEqual(ep1["time_label"], "昨日")
        types_ = [b["type"] for b in ep1["script"] if b.get("type") in main.EX_TYPES]
        self.assertEqual(types_.count("ask"), 7)
        self.assertEqual(types_.count("order"), 3)
        self.assertEqual(types_.count("match"), 2)
        self.assertEqual(types_.count("battle"), 2)
        self.assertEqual(ep1["script"][0], {"loc": "教室（放課後）"})

    def test_ep2_composition(self):
        ep2 = EP_BY_ID["ep2"]
        self.assertEqual(main.count_ex(ep2["script"]), 14)
        self.assertEqual(ep2["time_label"], "明日")
        exs = [b for b in ep2["script"] if b.get("type") in main.EX_TYPES]
        fill = [b for b in exs if b["type"] == "ask" and "___" in b["q"]]
        choose = [b for b in exs if b["type"] == "ask" and "___" not in b["q"]]
        self.assertEqual((len(fill), len(choose)), (5, 2))
        self.assertEqual(sum(1 for b in exs if b["type"] == "order"), 3)
        self.assertEqual(sum(1 for b in exs if b["type"] == "match"), 2)
        self.assertEqual(sum(1 for b in exs if b["type"] == "battle"), 2)
        locs = [b["loc"] for b in ep2["script"] if "loc" in b]
        self.assertEqual(locs, ["屋上", "理科室", "体育館", "駅前広場", "展望台（夜明け）"])
        q6 = [b for b in exs if b["type"] == "order"][1]
        self.assertEqual(q6["punct"], "?")
        self.assertEqual(" ".join(q6["answer"]) + q6["punct"], "Are you going to play soccer?")

    def test_schema(self):
        for ep in EPISODES:
            script = ep["script"]
            self.assertEqual(script[0], {"loc": ep["initial_loc"]}, ep["id"])
            clues = [b["clue"] for b in script if b.get("clue")]
            self.assertLessEqual(len(clues), 6, ep["id"])  # クリア画面は 2列×3行
            for n, b in enumerate(script):
                where = "%s beat %d" % (ep["id"], n)
                with self.subTest(where=where):
                    if "loc" in b:
                        self.assertIn(b["loc"], ep["locations"])
                        continue
                    t = b["type"]
                    self.assertIn(t, ("say",) + main.EX_TYPES)
                    if t == "say":
                        self.assertTrue(b["who"] and b["text"])
                        continue
                    self.assertTrue(b["note"])
                    if t == "ask":
                        self.assertTrue(2 <= len(b["choices"]) <= 4)
                        self.assertEqual(len(set(b["choices"])), len(b["choices"]))
                        self.assertTrue(0 <= b["answer"] < len(b["choices"]))
                    elif t == "order":
                        self.assertLessEqual(len(b["tiles"]), 6)  # 3列×2行
                        self.assertEqual(sorted(b["tiles"]), sorted(b["answer"]))
                        self.assertNotEqual(b["tiles"], b["answer"])
                        self.assertIn(b.get("punct", "."), (".", "?", "!"))
                        sentence = " ".join(b["answer"]) + b.get("punct", ".")
                        self.assertIn(sentence, b["note"])
                    elif t == "match":
                        self.assertEqual(sorted(b["right_order"]), list(range(len(b["pairs"]))))
                        self.assertNotEqual(b["right_order"], list(range(len(b["pairs"]))))
                        for pair in b["pairs"]:
                            self.assertEqual(len(pair), 2)
                    elif t == "battle":
                        self.assertEqual(len(b["cats"]), 3)
                        self.assertTrue(0 < b["hp"] <= len(b["items"]))
                        cats = [c for _, c in b["items"]]
                        self.assertEqual(set(cats), set(range(len(b["cats"]))))
                        self.assertEqual(len({w for w, _ in b["items"]}), len(b["items"]))

    def test_locations_and_images(self):
        img_dir = os.path.join(SRC, "images")
        for ep in EPISODES:
            for loc, (name, color) in ep["locations"].items():
                with self.subTest(ep=ep["id"], loc=loc):
                    self.assertTrue(name.startswith("bg_"))
                    self.assertEqual(len(color), 3)
                    self.assertTrue(all(0 <= c <= 255 for c in color))
        for name, _ in EP_BY_ID["ep1"]["locations"].values():
            self.assertTrue(os.path.exists(os.path.join(img_dir, name + ".jpg")), name)


class TestGame(TempSaveMixin, unittest.TestCase):
    def test_title_episode_switch(self):
        g = main.Game()
        self.assertEqual(g.screen, "title")
        self.assertEqual(g.ep_idx, 0)
        g.action("down")
        self.assertEqual(g.episode["id"], "ep2")
        g.action("down")
        self.assertEqual(g.episode["id"], "ep1")  # 末尾から先頭へ回る
        g.action("up")
        self.assertEqual(g.episode["id"], "ep2")
        g.action("left")
        g.action("right")
        self.assertEqual(g.episode["id"], "ep2")
        g.draw(FakeSurface(), 0)
        self.assertIn("エピソード2 あしたのタイムジャンプ", RENDERED)
        g.action("confirm")
        self.assertEqual(g.screen, "play")
        self.assertEqual(g.location, "屋上")
        self.assertEqual(g.total_ex, 14)

    def test_full_clear_each_episode(self):
        for idx, ep in enumerate(EPISODES):
            with self.subTest(ep=ep["id"]):
                g = main.Game()
                g.start_episode(idx)
                play_through(self, g)
                self.assertEqual(g.screen, "clear")
                self.assertEqual(g.ex_done, 14)
                self.assertEqual(g.score, 14)
                self.assertEqual(g.hearts, 5)
                self.assertEqual(g.missed, [])
                self.assertEqual(len(g.clues), 6)
                self.assertEqual(g.best_xp(), g.xp)
                RENDERED.clear()
                g.draw(FakeSurface(), 0)
                self.assertIn("全問初回正解！ Aボタン： タイトルへ", RENDERED)
                g.action("confirm")
                self.assertEqual(g.screen, "title")
                self.assertEqual(g.ep_idx, idx)  # 選択中のエピソードを保つ

    def test_wrong_and_review_route(self):
        for idx, ep in enumerate(EPISODES):
            with self.subTest(ep=ep["id"]):
                g = main.Game()
                g.start_episode(idx)
                play_through(self, g, wrong=True)
                self.assertEqual(g.screen, "clear")
                self.assertEqual(g.ex_done, 14)
                self.assertEqual(g.score, 0)
                self.assertEqual(len(g.missed), 14)
                g.draw(FakeSurface(), 0)
                g.action("confirm")
                self.assertEqual(g.screen, "review")
                for _ in range(len(g.missed)):
                    g.draw(FakeSurface(), 0)
                    g.action("confirm")
                self.assertEqual(g.screen, "title")

    def test_time_label_and_punct(self):
        g = main.Game()
        g.start_episode(1)
        g.draw(FakeSurface(), 0)
        self.assertIn("@ユイ ・ 明日", RENDERED)
        # Q6（疑問文の並べ替え）まで進めて、わざと逆順に置く
        while not (g.current().get("type") == "order" and g.current().get("punct") == "?"):
            b = g.current()
            if b["type"] == "say" or g.feedback:
                g.action("confirm")
            else:
                play_once(g)
        b = g.current()
        for word in reversed(b["answer"]):
            g.pick_tile(next(i for i, w in enumerate(b["tiles"]) if w == word and not g.used[i]))
        self.assertIn("Are you going to play soccer?", g.feedback)
        RENDERED.clear()
        g.draw(FakeSurface(), 0)
        self.assertTrue(any(t.endswith(" ?") for t in RENDERED))

        g1 = main.Game()
        g1.start_episode(0)
        RENDERED.clear()
        g1.draw(FakeSurface(), 0)
        self.assertTrue(any(t.endswith(" ・ 昨日") for t in RENDERED))

    def test_clear_screen_clue_pills_two_columns(self):
        g = main.Game()
        g.start_episode(0)
        play_through(self, g, draw=False)
        calls = []
        orig = g.pill
        g.pill = lambda surface, x, y, text, *a, **k: calls.append((x, y, text)) or orig(surface, x, y, text, *a, **k)
        g.draw(FakeSurface(), 0)
        clue_pills = [c for c in calls if c[2].startswith("手がかり：")]
        self.assertEqual(len(clue_pills), 6)
        self.assertEqual(len({y for _, y, _ in clue_pills}), 3)
        self.assertEqual(len({x < main.VW // 2 for x, _, _ in clue_pills}), 2)
        self.assertTrue(all(y + 40 < 668 for _, y, _ in clue_pills))  # 下のガイド文字と重ならない


def play_once(g):
    """現在の練習問題に正解する（ask / match / order / battle 共通の最短手順）。"""
    b = g.current()
    t = b["type"]
    if t == "ask":
        g.selected = b["answer"]
        g.action("confirm")
    elif t == "order":
        for word in b["answer"]:
            g.pick_tile(next(i for i, w in enumerate(b["tiles"]) if w == word and not g.used[i]))
    elif t == "match":
        for k in range(len(b["pairs"])):
            g.cursor_side, g.cursor_idx = "left", k
            g.action("confirm")
            g.cursor_idx = b["right_order"].index(k)
            g.action("confirm")
    elif t == "battle":
        ticks = 1000
        while g.b_state != "done":
            if g.b_state == "fall":
                g.b_lane = b["items"][g.b_idx][1]
                g.action("confirm")
            ticks += 250
            g.update(ticks)


class TestSave(TempSaveMixin, unittest.TestCase):
    def test_new_save(self):
        g = main.Game()
        data = self.read_save()
        self.assertEqual(data["boots"], 1)
        self.assertEqual(data["best_xp"], {})
        self.assertIsNone(data["ep1_best_xp"])
        self.assertIsNone(g.best_xp())

    def test_old_save_migration(self):
        self.write_save({"boots": 3, "ep1_best_xp": 120})
        g = main.Game()
        self.assertEqual(g.save["boots"], 4)
        self.assertEqual(g.best_xp(EP_BY_ID["ep1"]), 120)
        self.assertIsNone(g.best_xp(EP_BY_ID["ep2"]))
        data = self.read_save()
        self.assertEqual(data["best_xp"], {"ep1": 120})
        self.assertEqual(data["ep1_best_xp"], 120)
        RENDERED.clear()
        g.draw(FakeSurface(), 0)
        self.assertIn("14問 ・ ベスト 120 XP", RENDERED)

    def test_best_xp_update_and_compat(self):
        self.write_save({"boots": 1, "ep1_best_xp": 50})
        g = main.Game()
        g.start_episode(0)
        play_through(self, g, draw=False)
        ep1_xp = g.xp
        self.assertGreater(ep1_xp, 50)
        data = self.read_save()
        self.assertEqual(data["best_xp"]["ep1"], ep1_xp)
        self.assertEqual(data["ep1_best_xp"], ep1_xp)
        g.start_episode(1)
        play_through(self, g, wrong=True, draw=False)
        data = self.read_save()
        self.assertEqual(data["best_xp"]["ep2"], g.xp)
        self.assertEqual(data["ep1_best_xp"], ep1_xp)  # EP2 のクリアで EP1 の旧キーは変わらない
        # 低いスコアでは上書きしない
        g.start_episode(0)
        play_through(self, g, wrong=True, draw=False)
        self.assertLess(g.xp, ep1_xp)
        self.assertEqual(self.read_save()["best_xp"]["ep1"], ep1_xp)

    def test_broken_save(self):
        for content in ("{ not json", "[1, 2]", json.dumps({"boots": "x", "best_xp": 5})):
            with self.subTest(content=content):
                self.write_save(content)
                g = main.Game()
                self.assertEqual(g.save["best_xp"], {})
                self.assertIsInstance(g.save["boots"], int)
                g.draw(FakeSurface(), 0)


if __name__ == "__main__":
    unittest.main()
