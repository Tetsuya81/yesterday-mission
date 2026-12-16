# Yesterday Mission v1.4.0 — 中学2年英語アドベンチャー (KNULLI / Pygame)
# Duolingo風 + 仕分けバトル + 複数エピソード（タイトル画面でエピソードを選ぶ）
import json
import math
import os
import sys

import pygame

from episodes import EPISODES

VERSION = "v1.4.0"
VW, VH = 1024, 768
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_PATH = os.path.join(BASE_DIR, "save.json")
WHITE = (255, 255, 255)
GRAY = (140, 150, 170)
BLUE = (64, 128, 242)
GREEN = (46, 160, 80)
RED = (200, 70, 60)
GOLD = (255, 210, 80)
DARK = (16, 20, 34)
PINK = (240, 100, 140)

PRAISES = ["すごい！", "その調子！", "Perfect!", "よくできました！", "ナイス！"]
EX_TYPES = ("ask", "order", "match", "battle")


def count_ex(script):
    """台本に含まれる練習問題の数。"""
    return sum(1 for b in script if b.get("type") in EX_TYPES)


def load_save(path):
    """save.json を読み、複数エピソード形式（best_xp 辞書）へ移行して返す。

    旧形式 {"boots": n, "ep1_best_xp": x} もそのまま読める。ep1_best_xp は互換のため残す。
    """
    save = {"boots": 0, "ep1_best_xp": None, "best_xp": {}}
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                save.update(data)
    except Exception:
        pass
    if not isinstance(save.get("best_xp"), dict):
        save["best_xp"] = {}
    old = save.get("ep1_best_xp")
    if old is not None and save["best_xp"].get("ep1") is None:
        save["best_xp"]["ep1"] = old
    if save["best_xp"].get("ep1") is not None and save.get("ep1_best_xp") is None:
        save["ep1_best_xp"] = save["best_xp"]["ep1"]
    return save


def load_fonts():
    reg = os.path.join(BASE_DIR, "fonts", "ZenKakuGothicNew-Regular.ttf")
    bold = os.path.join(BASE_DIR, "fonts", "ZenKakuGothicNew-Bold.ttf")
    try:
        return {
            "big": pygame.font.Font(bold, 60),
            "mid": pygame.font.Font(reg, 32),
            "bold": pygame.font.Font(bold, 32),
            "small": pygame.font.Font(reg, 24),
            "talk": pygame.font.Font(reg, 31),
        }, True
    except Exception:
        f = pygame.font.Font(None, 36)
        return {"big": f, "mid": f, "bold": f, "small": f, "talk": f}, False


def load_sounds():
    sounds = {}
    try:
        pygame.mixer.init()
        for name in ("ok", "ng", "move", "start", "fanfare"):
            sounds[name] = pygame.mixer.Sound(os.path.join(BASE_DIR, "sounds", name + ".wav"))
    except Exception:
        return {}
    return sounds


def load_images(episodes=EPISODES):
    """images/ フォルダの画像を読む。無い場合は空（描画フォールバック）。

    背景は各エピソードの locations に書かれた画像名で読み、imgs["bg"][画像名] に入れる。
    """
    imgs = {"bg": {}, "face": {}}
    base = os.path.join(BASE_DIR, "images")
    def try_load(name):
        for ext in (".png", ".jpg", ".webp"):
            path = os.path.join(base, name + ext)
            if os.path.exists(path):
                try:
                    return pygame.image.load(path)
                except Exception:
                    return None
        return None
    names = []
    for ep in episodes:
        for name, _color in ep.get("locations", {}).values():
            if name not in names:
                names.append(name)
    for name in names:
        img = try_load(name)
        if img is not None:
            try:
                imgs["bg"][name] = pygame.transform.smoothscale(img.convert(), (VW + 16, VH))
            except Exception:
                imgs["bg"][name] = pygame.transform.smoothscale(img, (VW + 16, VH))
    for mood, name in (("normal", "chrono_normal"), ("happy", "chrono_happy"), ("sad", "chrono_sad")):
        img = try_load(name)
        if img is not None:
            imgs["face"][mood] = img
    img = try_load("title")
    if img is not None:
        try:
            imgs["title"] = pygame.transform.smoothscale(img.convert(), (VW + 16, VH))
        except Exception:
            imgs["title"] = pygame.transform.smoothscale(img, (VW + 16, VH))
    return imgs


def wrap_text(font, text, max_width):
    lines, cur = [], ""
    for ch in text:
        if font.size(cur + ch)[0] > max_width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def draw_center(surface, font, text, y, color=WHITE):
    img = font.render(text, True, color)
    surface.blit(img, ((VW - img.get_width()) // 2, y))


def draw_chrono(surface, x, y, ticks, mood="normal"):
    pygame.draw.rect(surface, (210, 218, 230), (x, y, 110, 96), border_radius=18)
    pygame.draw.rect(surface, (120, 130, 150), (x, y, 110, 96), 3, border_radius=18)
    pygame.draw.line(surface, (210, 218, 230), (x + 55, y), (x + 55, y - 22), 5)
    pygame.draw.circle(surface, GOLD, (x + 55, y - 28), 8)
    if mood == "happy":
        pygame.draw.arc(surface, (30, 40, 60), (x + 26, y + 32, 20, 16), 0.3, 2.8, 4)
        pygame.draw.arc(surface, (30, 40, 60), (x + 64, y + 32, 20, 16), 0.3, 2.8, 4)
        pygame.draw.arc(surface, (30, 40, 60), (x + 38, y + 56, 34, 22), 3.4, 6.0, 4)
    elif mood == "sad":
        pygame.draw.arc(surface, (30, 40, 60), (x + 26, y + 36, 20, 16), 3.4, 6.1, 4)
        pygame.draw.arc(surface, (30, 40, 60), (x + 64, y + 36, 20, 16), 3.4, 6.1, 4)
        pygame.draw.line(surface, (30, 40, 60), (x + 42, y + 72), (x + 68, y + 72), 4)
    else:
        blink = (ticks // 3400) % 2 == 0 and (ticks % 3400) < 200
        if blink:
            pygame.draw.line(surface, (30, 40, 60), (x + 28, y + 42), (x + 44, y + 42), 4)
            pygame.draw.line(surface, (30, 40, 60), (x + 66, y + 42), (x + 82, y + 42), 4)
        else:
            pygame.draw.circle(surface, (40, 200, 230), (x + 36, y + 42), 9)
            pygame.draw.circle(surface, (40, 200, 230), (x + 74, y + 42), 9)
        pygame.draw.arc(surface, (30, 40, 60), (x + 40, y + 58, 30, 18), 3.4, 6.0, 3)


def draw_heart(surface, x, y, filled):
    color = PINK if filled else (70, 74, 90)
    pygame.draw.circle(surface, color, (x + 8, y + 8), 8)
    pygame.draw.circle(surface, color, (x + 24, y + 8), 8)
    pygame.draw.polygon(surface, color, [(x, y + 12), (x + 32, y + 12), (x + 16, y + 30)])


class Game:
    def __init__(self):
        self.fonts, self.font_ok = load_fonts()
        self.sounds = load_sounds()
        self.images = load_images()
        self._face_cache = {}
        self.screen = "title"
        self.running = True
        self.save = load_save(SAVE_PATH)
        try:
            self.save["boots"] = int(self.save.get("boots") or 0) + 1
        except (TypeError, ValueError):
            self.save["boots"] = 1
        self.write_save()
        self.ep_idx = 0
        self.beat = 0
        self.location = self.episode.get("initial_loc", "")
        self.reset_run()

    # ---------- エピソード ----------
    @property
    def episode(self):
        return EPISODES[self.ep_idx]

    @property
    def script(self):
        return self.episode["script"]

    @property
    def total_ex(self):
        return count_ex(self.script)

    def best_xp(self, ep=None):
        ep = ep or self.episode
        return self.save.get("best_xp", {}).get(ep["id"])

    def select_episode(self, step):
        self.ep_idx = (self.ep_idx + step) % len(EPISODES)
        self.play("move")

    def reset_run(self):
        self.selected = 0
        self.feedback = ""
        self.feedback_good = True
        self.score = 0
        self.xp = 0
        self.combo = 0
        self.max_combo = 0
        self.hearts = 5
        self.ex_done = 0
        self.clues = []
        self.missed = []
        self.review_idx = 0
        self.ex_mistake = False
        # order 用
        self.built = []
        self.used = []
        self.tile_cursor = 0
        # battle 用
        self.b_lane = 1
        self.b_idx = 0
        self.b_hp = 0
        self.b_fall = 0.0
        self.b_state = "fall"
        self.b_state_t = 0
        self.b_now = 0
        self.b_last_tick = None
        self.b_missed_words = []
        # アニメーション用
        self._seen_beat = -1
        self.beat_t0 = 0
        self.fb_t0 = 0
        # match 用
        self.sel_left = None
        self.locked_left = set()
        self.locked_right = set()
        self.cursor_side = "left"
        self.cursor_idx = 0
        self.match_msg = ""

    def write_save(self):
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as fh:
                json.dump(self.save, fh, ensure_ascii=False)
        except Exception:
            pass

    def play(self, name):
        snd = self.sounds.get(name)
        if snd:
            try:
                snd.play()
            except Exception:
                pass

    def current(self):
        if self.beat < len(self.script):
            return self.script[self.beat]
        return None

    def start_episode(self, idx=None):
        if idx is not None:
            self.ep_idx = idx % len(EPISODES)
        self.beat = 0
        self.location = self.episode.get("initial_loc", "")
        self.reset_run()
        self.screen = "play"
        self.play("start")
        self.apply_loc()
        self.init_exercise()

    def apply_loc(self):
        b = self.current()
        if b and "loc" in b:
            self.location = b["loc"]
            self.beat += 1

    def init_exercise(self):
        b = self.current()
        self.selected = 0
        self.feedback = ""
        self.ex_mistake = False
        if b and b.get("type") == "order":
            self.built = []
            self.used = [False] * len(b["tiles"])
            self.tile_cursor = 0
        if b and b.get("type") == "match":
            self.sel_left = None
            self.locked_left = set()
            self.locked_right = set()
            self.cursor_side = "left"
            self.cursor_idx = 0
            self.match_msg = ""
        if b and b.get("type") == "battle":
            self.b_lane = 1
            self.b_idx = 0
            self.b_hp = b["hp"]
            self.b_fall = 0.0
            self.b_state = "fall"
            self.b_state_t = 0
            self.b_last_tick = None
            self.b_missed_words = []

    def advance_beat(self):
        self.beat += 1
        self.apply_loc()
        self.init_exercise()
        if self.beat >= len(self.script):
            self.finish()

    def register_mistake(self, force=False):
        if force or not self.ex_mistake:
            self.hearts = max(0, self.hearts - 1)
        self.ex_mistake = True
        self.combo = 0

    def judge(self, answer_text, note):
        """練習問題の完了処理。self.ex_mistake が立っていなければ初回正解。"""
        b = self.current()
        if not self.ex_mistake:
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
            gained = 10 + min(self.combo, 5)
            self.score += 1
            self.feedback = PRAISES[self.combo % len(PRAISES)] + " +" + str(gained) + " XP"
            self.feedback_good = True
            self.play("ok")
        else:
            gained = 4
            self.feedback = "正解は「" + answer_text + "」。 " + note
            self.feedback_good = False
            self.missed.append(b)
            self.play("ng")
        self.xp += gained
        self.ex_done += 1
        try:
            self.fb_t0 = pygame.time.get_ticks()
        except Exception:
            self.fb_t0 = 0
        if b.get("clue"):
            self.clues.append(b["clue"])

    def finish(self):
        self.screen = "clear"
        ep_id = self.episode["id"]
        best = self.best_xp()
        if best is None or self.xp > best:
            self.save.setdefault("best_xp", {})[ep_id] = self.xp
            if ep_id == "ep1":
                self.save["ep1_best_xp"] = self.xp  # 旧形式との互換
            self.write_save()
        self.play("fanfare")

    # ---------- 仕分けバトル ----------
    def battle_resolve(self):
        b = self.current()
        if not b or b.get("type") != "battle":
            return
        word, cat = b["items"][self.b_idx]
        if self.b_lane == cat:
            self.b_hp -= 1
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
            self.xp += 5
            self.b_state = "hit"
            self.play("ok")
        else:
            self.register_mistake(force=True)
            if self.hearts <= 0:
                self.hearts = 3
            self.b_missed_words.append([word, b["cats"][cat]])
            self.b_state = "hurt"
            self.play("ng")
        self.b_state_t = self.b_now
        self.b_fall = 0.0

    def battle_finish(self):
        b = self.current()
        win = self.b_hp <= 0
        if win and not self.ex_mistake:
            self.score += 1
            self.xp += 20
            self.feedback = b["enemy"] + "をたおした！ ノーミス +20 XP"
            self.feedback_good = True
            self.play("fanfare")
        elif win:
            self.xp += 10
            self.feedback = b["enemy"] + "をたおした！ 仕分けミス " + str(len(self.b_missed_words)) + " 件。 " + b["note"]
            self.feedback_good = False
            self.play("ok")
        else:
            self.feedback = b["enemy"] + "は逃げていった…… 仕分けミスを確認しよう。 " + b["note"]
            self.feedback_good = False
            self.play("ng")
        if self.b_missed_words:
            self.missed.append({"type": "battle", "enemy": b["enemy"],
                                "words": self.b_missed_words, "note": b["note"]})
        self.ex_done += 1
        if b.get("clue"):
            self.clues.append(b["clue"])
        self.b_state = "done"
        try:
            self.fb_t0 = pygame.time.get_ticks()
        except Exception:
            self.fb_t0 = 0

    def update(self, ticks):
        """バトルの落下を進める。メインループから毎フレーム呼ばれる。"""
        self.b_now = ticks
        if self.screen != "play" or self.feedback:
            self.b_last_tick = None
            return
        b = self.current()
        if not b or b.get("type") != "battle" or self.b_state == "done":
            self.b_last_tick = None
            return
        if self.b_last_tick is None:
            self.b_last_tick = ticks
            return
        dt = ticks - self.b_last_tick
        self.b_last_tick = ticks
        if self.b_state == "fall":
            dur = max(1600, 3000 - self.b_idx * 130)
            self.b_fall += dt / dur
            if self.b_fall >= 1.0:
                self.battle_resolve()
        elif self.b_state in ("hit", "hurt"):
            if ticks - self.b_state_t >= 420:
                if self.b_hp <= 0 or self.b_idx + 1 >= len(b["items"]):
                    self.battle_finish()
                else:
                    self.b_idx += 1
                    self.b_fall = 0.0
                    self.b_state = "fall"

    # ---------- 練習問題の操作（入力層とテストの両方から使う） ----------
    def pick_tile(self, idx):
        b = self.current()
        if not b or b.get("type") != "order" or self.feedback:
            return
        if idx < 0 or idx >= len(b["tiles"]) or self.used[idx]:
            return
        self.used[idx] = True
        self.built.append(idx)
        self.play("move")
        if len(self.built) == len(b["tiles"]):
            built_words = [b["tiles"][i] for i in self.built]
            if built_words != b["answer"]:
                self.register_mistake()
            self.judge(" ".join(b["answer"]) + b.get("punct", "."), b["note"])

    def undo_tile(self):
        if self.built and not self.feedback:
            idx = self.built.pop()
            self.used[idx] = False
            self.play("move")

    def match_select(self):
        b = self.current()
        if not b or b.get("type") != "match" or self.feedback:
            return
        if self.cursor_side == "left":
            if self.cursor_idx in self.locked_left:
                return
            self.sel_left = self.cursor_idx
            self.cursor_side = "right"
            self.cursor_idx = 0
            while self.cursor_idx in self.locked_right and self.cursor_idx < len(b["pairs"]):
                self.cursor_idx += 1
            self.play("move")
        else:
            if self.sel_left is None or self.cursor_idx in self.locked_right:
                return
            right_pair_id = b["right_order"][self.cursor_idx]
            if right_pair_id == self.sel_left:
                self.locked_left.add(self.sel_left)
                self.locked_right.add(self.cursor_idx)
                self.sel_left = None
                self.cursor_side = "left"
                self.cursor_idx = 0
                while self.cursor_idx in self.locked_left and self.cursor_idx < len(b["pairs"]):
                    self.cursor_idx += 1
                self.match_msg = ""
                self.play("ok")
                if len(self.locked_left) == len(b["pairs"]):
                    self.judge("ペア完成", b["note"])
            else:
                self.register_mistake()
                self.match_msg = "ちがうみたい。もう一度考えてみよう"
                self.play("ng")

    # ---------- 入力 ----------
    def action(self, act):
        if act == "quit":
            self.running = False
            return
        if self.screen == "title":
            if act == "confirm":
                self.start_episode()
            elif act in ("up", "left"):
                self.select_episode(-1)
            elif act in ("down", "right"):
                self.select_episode(1)
            elif act == "back":
                self.running = False
        elif self.screen == "play":
            self.action_play(act)
        elif self.screen == "clear":
            if act == "confirm":
                if self.missed:
                    self.screen = "review"
                    self.review_idx = 0
                    self.play("start")
                else:
                    self.screen = "title"
            elif act == "back":
                self.screen = "title"
        elif self.screen == "review":
            if act == "confirm":
                self.review_idx += 1
                self.play("move")
                if self.review_idx >= len(self.missed):
                    self.screen = "title"
            elif act == "back":
                self.screen = "title"

    def action_play(self, act):
        b = self.current()
        if b is None:
            self.finish()
            return
        t = b["type"]
        if t == "say":
            if act == "confirm":
                self.play("move")
                self.advance_beat()
            elif act == "back":
                self.screen = "title"
            return
        if self.feedback:
            if act == "confirm":
                self.advance_beat()
            elif act == "back":
                self.screen = "title"
            return
        if t == "ask":
            if act == "up":
                self.selected = (self.selected - 1) % len(b["choices"])
                self.play("move")
            elif act == "down":
                self.selected = (self.selected + 1) % len(b["choices"])
                self.play("move")
            elif act == "confirm":
                if self.selected == b["answer"]:
                    self.judge(b["choices"][b["answer"]], b["note"])
                else:
                    self.register_mistake()
                    self.judge(b["choices"][b["answer"]], b["note"])
            elif act == "back":
                self.screen = "title"
        elif t == "order":
            n = len(b["tiles"])
            if act in ("left", "right", "up", "down"):
                cur = self.tile_cursor
                for _ in range(n):
                    if act == "left":
                        cur = (cur - 1) % n
                    elif act == "right":
                        cur = (cur + 1) % n
                    elif act == "up":
                        cur = (cur - 3) % n
                    else:
                        cur = (cur + 3) % n
                    if not self.used[cur]:
                        break
                self.tile_cursor = cur
                self.play("move")
            elif act == "confirm":
                self.pick_tile(self.tile_cursor)
                # 次の未使用タイルへカーソルを進める
                for k in range(n):
                    cand = (self.tile_cursor + k) % n
                    if not self.used[cand]:
                        self.tile_cursor = cand
                        break
            elif act == "back":
                if self.built:
                    self.undo_tile()
                else:
                    self.screen = "title"
        elif t == "battle":
            if act == "left":
                self.b_lane = max(0, self.b_lane - 1)
                self.play("move")
            elif act == "right":
                self.b_lane = min(len(b["cats"]) - 1, self.b_lane + 1)
                self.play("move")
            elif act == "confirm":
                if self.b_state == "fall":
                    self.battle_resolve()
            elif act == "back":
                self.screen = "title"
        elif t == "match":
            n = len(b["pairs"])
            locked = self.locked_left if self.cursor_side == "left" else self.locked_right
            if act in ("up", "down"):
                cur = self.cursor_idx
                for _ in range(n):
                    cur = (cur + (1 if act == "down" else -1)) % n
                    if cur not in locked:
                        break
                self.cursor_idx = cur
                self.play("move")
            elif act == "confirm":
                self.match_select()
            elif act == "back":
                if self.sel_left is not None:
                    self.sel_left = None
                    self.cursor_side = "left"
                    self.cursor_idx = 0
                else:
                    self.screen = "title"

    # ---------- 描画（SNS風デザイン） ----------
    _bg_cache = None
    _accent_cache = None

    def bg_gradient(self):
        if Game._bg_cache is None:
            surf = pygame.Surface((VW, VH))
            top, bottom = (16, 16, 26), (34, 24, 54)
            for y in range(VH):
                t = y / VH
                surf.fill(tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)), (0, y, VW, 1))
            Game._bg_cache = surf
        return Game._bg_cache

    _loc_bg_cache = {}

    def loc_gradient(self, color):
        """背景画像が無い場所のフォールバック: 場所の色から暗い色へのグラデーション。"""
        color = tuple(color)
        if color not in Game._loc_bg_cache:
            surf = pygame.Surface((VW, VH))
            bottom = (16, 16, 26)
            for y in range(VH):
                t = y / VH
                surf.fill(tuple(int(color[i] + (bottom[i] - color[i]) * t) for i in range(3)), (0, y, VW, 1))
            Game._loc_bg_cache[color] = surf
        return Game._loc_bg_cache[color]

    def accent_bar(self, width):
        if Game._accent_cache is None:
            surf = pygame.Surface((256, 8))
            c1, c2 = (46, 200, 120), (60, 170, 255)
            for x in range(256):
                t = x / 255
                surf.fill(tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)), (x, 0, 1, 8))
            Game._accent_cache = surf
        if width <= 0:
            return None
        return pygame.transform.scale(Game._accent_cache, (max(1, width), 8))

    def card(self, surface, rect, color=(28, 30, 42), radius=20, border=None):
        x, y, w, h = rect
        pygame.draw.rect(surface, (8, 8, 14), (x, y + 6, w, h), border_radius=radius)
        pygame.draw.rect(surface, color, rect, border_radius=radius)
        if border:
            pygame.draw.rect(surface, border, rect, 3, border_radius=radius)

    def pill(self, surface, x, y, text, font, fg=WHITE, bg=(44, 48, 64), pad=18):
        w = font.size(text)[0] + pad * 2
        pygame.draw.rect(surface, bg, (x, y, w, 40), border_radius=20)
        img = font.render(text, True, fg)
        surface.blit(img, (x + pad, y + 6))
        return w

    def avatar(self, surface, cx, cy, r, mood="normal", ticks=0):
        bob = int(3 * math.sin(ticks / 480.0)) if ticks else 0
        face = self.face_circle(mood, r)
        if face is not None:
            pygame.draw.circle(surface, (120, 130, 150), (cx, cy + bob), r + 3)
            surface.blit(face, (cx - r, cy + bob - r))
            return
        cy = cy + bob
        pygame.draw.circle(surface, (214, 220, 232), (cx, cy), r)
        pygame.draw.circle(surface, (120, 130, 150), (cx, cy), r, 3)
        pygame.draw.line(surface, (214, 220, 232), (cx, cy - r), (cx, cy - r - r // 3), 4)
        pygame.draw.circle(surface, GOLD, (cx, cy - r - r // 3 - 4), max(4, r // 6))
        er = max(3, r // 6)
        ey = cy - r // 8
        if mood == "happy":
            pygame.draw.arc(surface, (30, 40, 60), (cx - r // 2, ey - er, er * 2, er * 2), 0.3, 2.8, 3)
            pygame.draw.arc(surface, (30, 40, 60), (cx + r // 6, ey - er, er * 2, er * 2), 0.3, 2.8, 3)
        elif mood == "sad":
            pygame.draw.arc(surface, (30, 40, 60), (cx - r // 2, ey, er * 2, er * 2), 3.4, 6.1, 3)
            pygame.draw.arc(surface, (30, 40, 60), (cx + r // 6, ey, er * 2, er * 2), 3.4, 6.1, 3)
        else:
            pygame.draw.circle(surface, (40, 200, 230), (cx - r // 3, ey), er)
            pygame.draw.circle(surface, (40, 200, 230), (cx + r // 3, ey), er)
        pygame.draw.arc(surface, (30, 40, 60), (cx - r // 4, cy + r // 6, r // 2, r // 3), 3.4, 6.0, 3)

    _dim_cache = None

    def dim(self, surface, alpha):
        if Game._dim_cache is None:
            Game._dim_cache = pygame.Surface((VW, VH))
            Game._dim_cache.fill((0, 0, 0))
        Game._dim_cache.set_alpha(alpha)
        surface.blit(Game._dim_cache, (0, 0))

    def face_circle(self, mood, r):
        key = (mood, r)
        if key in self._face_cache:
            return self._face_cache[key]
        src = self.images.get("face", {}).get(mood)
        if src is None:
            return None
        try:
            img = pygame.transform.smoothscale(src, (r * 2, r * 2)).convert_alpha()
        except Exception:
            return None
        mask = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (r, r), r)
        img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self._face_cache[key] = img
        return img

    def draw_particles(self, surface, ticks):
        for i in range(14):
            x = (i * 197 + 60) % VW
            y = VH - ((ticks // 30 + i * 97) % (VH + 40)) + 20
            col = GOLD if i % 3 else (110, 200, 240)
            pygame.draw.circle(surface, col, (x, y), 3 if i % 2 else 2)

    def draw_battle(self, surface, b, ticks):
        f = self.fonts
        self.type_chip(surface, b, "仕分けバトル")
        img = f["small"].render("単語 " + str(min(self.b_idx + 1, len(b["items"]))) + " / " + str(len(b["items"])), True, GRAY)
        surface.blit(img, (60, 190))
        # 敵ノイズ
        cx, cy = VW // 2, 300
        shake = int(5 * abs(((ticks // 40) % 3) - 1)) if self.b_state == "hit" else 0
        for k in range(10):
            ang = k * (math.pi * 2 / 10) + ticks / 2600.0
            x1 = cx + shake + int(66 * math.cos(ang))
            y1 = cy + int(66 * math.sin(ang))
            pygame.draw.line(surface, (48, 32, 70), (cx + shake, cy), (x1, y1), 12)
        pygame.draw.circle(surface, (48, 32, 70), (cx + shake, cy), 58)
        pygame.draw.circle(surface, (62, 42, 90), (cx + shake, cy), 46)
        pygame.draw.circle(surface, (255, 80, 80), (cx + shake - 18, cy - 8), 8)
        pygame.draw.circle(surface, (255, 80, 80), (cx + shake + 18, cy - 8), 8)
        pygame.draw.line(surface, (255, 80, 80), (cx + shake - 28, cy - 26), (cx + shake - 8, cy - 18), 4)
        pygame.draw.line(surface, (255, 80, 80), (cx + shake + 28, cy - 26), (cx + shake + 8, cy - 18), 4)
        for k in range(4):
            x0 = cx + shake - 24 + k * 14
            pygame.draw.line(surface, (230, 230, 240), (x0, cy + 22), (x0 + 7, cy + 32), 3)
            pygame.draw.line(surface, (230, 230, 240), (x0 + 7, cy + 32), (x0 + 14, cy + 22), 3)
        # 敵の名前とHP
        name = b["enemy"]
        nw = f["bold"].size(name)[0] + 40
        pygame.draw.rect(surface, (34, 36, 50), ((VW - nw) // 2, 116, nw, 44), border_radius=22)
        img = f["bold"].render(name, True, (255, 150, 150))
        surface.blit(img, ((VW - img.get_width()) // 2, 122))
        pygame.draw.rect(surface, (40, 42, 56), (312, 176, 400, 18), border_radius=9)
        hpw = int(400 * max(0, self.b_hp) / b["hp"])
        if hpw > 0:
            pygame.draw.rect(surface, GREEN if self.b_hp * 2 > b["hp"] else RED, (312, 176, hpw, 18), border_radius=9)
        if self.b_state == "hit":
            img = f["big"].render("ヒット！", True, GOLD)
            surface.blit(img, (cx + 100, cy - 40))
        elif self.b_state == "hurt":
            word, cat = b["items"][self.b_idx]
            img = f["bold"].render("ミス！ 正しくは「" + b["cats"][cat] + "」", True, (255, 150, 130))
            surface.blit(img, ((VW - img.get_width()) // 2, 420))
        # 落ちてくる単語
        n = len(b["cats"])
        centers = [VW * (2 * i + 1) // (2 * n) for i in range(n)]
        if self.b_state == "fall" and self.b_idx < len(b["items"]):
            word = b["items"][self.b_idx][0]
            w = f["mid"].size(word)[0] + 56
            wy = 430 + int(self.b_fall * 180)
            x = centers[self.b_lane] - w // 2
            pygame.draw.rect(surface, (8, 8, 14), (x, wy + 5, w, 58), border_radius=29)
            pygame.draw.rect(surface, BLUE, (x, wy, w, 58), border_radius=29)
            img = f["mid"].render(word, True, WHITE)
            surface.blit(img, (centers[self.b_lane] - img.get_width() // 2, wy + 12))
        # レーン（箱）
        for i, cat in enumerate(b["cats"]):
            x = i * (VW // n) + 10
            w = VW // n - 20
            selected = i == self.b_lane
            self.card(surface, (x, 656, w, 60), (38, 44, 66) if selected else (26, 28, 40), 16, BLUE if selected else None)
            img = f["mid"].render(cat, True, WHITE)
            surface.blit(img, (x + (w - img.get_width()) // 2, 670))
            if selected:
                self.avatar(surface, centers[i], 622, 17, "normal", ticks)
        draw_center(surface, f["small"], "左右で移動、Aボタンで落とす", 730, GRAY)

    def header(self, surface):
        f = self.fonts
        # ストーリー風プログレスバー（一番上）
        pygame.draw.rect(surface, (40, 42, 56), (0, 0, VW, 8))
        total = self.total_ex
        if total:
            bar = self.accent_bar(int(VW * self.ex_done / total))
            if bar:
                surface.blit(bar, (0, 0))
        self.pill(surface, 24, 24, self.location, f["small"], WHITE, (34, 36, 50))
        # 右上: XPピル + ハート
        xp_text = str(self.xp) + " XP"
        w = f["small"].size(xp_text)[0] + 36
        self.pill(surface, VW - 24 - w - 200, 24, xp_text, f["small"], GOLD, (34, 36, 50))
        for i in range(5):
            draw_heart(surface, VW - 216 + i * 38, 30, i < self.hearts)
        if self.combo >= 2:
            img = f["small"].render(str(self.combo) + "コンボ中！", True, (255, 150, 90))
            surface.blit(img, (24, 76))

    def draw(self, surface, ticks=0):
        f = self.fonts
        if self.screen == "title":
            if "title" in self.images:
                pan = -8 + int(4 * math.sin(ticks / 5200.0))
                surface.blit(self.images["title"], (pan, 0))
                self.dim(surface, 100)
            else:
                surface.blit(self.bg_gradient(), (0, 0))
            self.draw_particles(surface, ticks)
            self.avatar(surface, VW // 2, 108, 52, "normal", ticks)
            draw_center(surface, f["big"], "Yesterday Mission", 172)
            draw_center(surface, f["small"], "@yesterday_mission ・ 中学2年英語", 248, GRAY)
            self.draw_episode_list(surface)
            draw_center(surface, f["small"], "十字キーでえらぶ ・ Aボタン： はじめる ・ Bボタン： 終了", 656, GRAY)
            draw_center(surface, f["small"], "起動回数 " + str(self.save["boots"]) + " 回", 692, GRAY)
        elif self.screen == "play":
            self.draw_play(surface, ticks)
        elif self.screen == "clear":
            surface.blit(self.bg_gradient(), (0, 0))
            self.draw_confetti(surface, ticks)
            self.avatar(surface, VW // 2, 120, 56, "happy", ticks)
            draw_center(surface, f["big"], "エピソード クリア！", 196)
            total = self.total_ex
            rank = "S" if self.score >= total else "A" if self.score >= total - 2 else "B" if self.score >= total - 4 else "C"
            # 統計カード（3カラム）
            self.card(surface, (112, 292, 800, 128), (26, 28, 40), 20)
            stats = [(str(self.xp), "獲得XP"), (str(self.max_combo), "最大コンボ"), (str(self.score) + "/" + str(total), "初回正解")]
            for i, (num, label) in enumerate(stats):
                cx = 112 + 800 * (2 * i + 1) // 6
                img = f["big"].render(num, True, GOLD if i == 0 else WHITE)
                surface.blit(img, (cx - img.get_width() // 2, 306))
                img = f["small"].render(label, True, GRAY)
                surface.blit(img, (cx - img.get_width() // 2, 378))
            draw_center(surface, f["mid"], "ランク " + rank + " ・ 残りハート " + str(self.hearts), 446)
            # 手がかりピル: 2列×3行（下のガイド文字と重ならないように）
            for i, clue in enumerate(self.clues[:6]):
                text = "手がかり：" + clue
                col_cx = VW // 4 + 24 if i % 2 == 0 else VW * 3 // 4 - 24
                w = f["small"].size(text)[0] + 36
                self.pill(surface, col_cx - w // 2, 496 + (i // 2) * 52, text, f["small"], GOLD, (40, 38, 26))
            if self.missed:
                draw_center(surface, f["mid"], "Aボタン： まちがえた問題を復習する（" + str(len(self.missed)) + "問）", 668)
            else:
                draw_center(surface, f["mid"], "全問初回正解！ Aボタン： タイトルへ", 668)
        elif self.screen == "review":
            surface.blit(self.bg_gradient(), (0, 0))
            b = self.missed[self.review_idx]
            self.pill(surface, 24, 24, "復習 " + str(self.review_idx + 1) + " / " + str(len(self.missed)), f["small"], WHITE, (34, 36, 50))
            self.card(surface, (60, 110, VW - 120, 470), (26, 28, 40), 20)
            lines = []
            if b["type"] == "ask":
                lines = wrap_text(f["mid"], b["q"], VW - 220) + ["", "正解: " + b["choices"][b["answer"]]]
            elif b["type"] == "order":
                lines = [b["hint"], "", "正解: " + " ".join(b["answer"]) + b.get("punct", ".")]
            elif b["type"] == "match":
                lines = [p[0] + " = " + p[1] for p in b["pairs"]]
            elif b["type"] == "battle":
                lines = [w + " → " + c for w, c in b["words"]]
            y = 146
            for line in lines:
                if line:
                    img = f["mid"].render(line, True, GOLD if line.startswith("正解") else WHITE)
                    surface.blit(img, (100, y))
                y += 48
            y += 8
            for line in wrap_text(f["mid"], b["note"], VW - 220):
                img = f["mid"].render(line, True, WHITE)
                surface.blit(img, (100, y))
                y += 48
            draw_center(surface, f["small"], "Aボタン： 次へ", 640, GRAY)
        ver = f["small"].render("Yesterday Mission " + VERSION, True, GRAY)
        surface.blit(ver, (VW - ver.get_width() - 16, VH - 40))

    def draw_episode_list(self, surface, top=296, visible=3):
        """タイトル画面のエピソードカード一覧。数が増えたら選択中が見える位置までスクロールする。"""
        f = self.fonts
        n = len(EPISODES)
        first = min(max(0, self.ep_idx - visible + 1), max(0, n - visible))
        first = min(first, self.ep_idx)
        x, w, h, gap = 80, VW - 160, 98, 112
        for row, i in enumerate(range(first, min(n, first + visible))):
            ep = EPISODES[i]
            y = top + row * gap
            selected = i == self.ep_idx
            self.card(surface, (x, y, w, h), (38, 44, 66) if selected else (26, 28, 40), 20, BLUE if selected else None)
            # 番号バッジ
            pygame.draw.circle(surface, GREEN if selected else (70, 76, 96), (x + 52, y + h // 2), 30)
            img = f["bold"].render(str(ep.get("num", i + 1)), True, WHITE)
            surface.blit(img, (x + 52 - img.get_width() // 2, y + h // 2 - img.get_height() // 2))
            img = f["bold"].render(ep["title"], True, WHITE)
            surface.blit(img, (x + 100, y + 12))
            img = f["small"].render(ep.get("grammar", ""), True, GRAY)
            surface.blit(img, (x + 100, y + 58))
            best = self.best_xp(ep)
            info = str(count_ex(ep["script"])) + "問"
            if best is not None:
                info += " ・ ベスト " + str(best) + " XP"
                img = f["small"].render("クリア済み", True, GOLD)
                surface.blit(img, (x + w - 28 - img.get_width(), y + 16))
            img = f["small"].render(info, True, GOLD if best is not None else GRAY)
            surface.blit(img, (x + w - 28 - img.get_width(), y + 58))
        # スクロールの目印
        if first > 0:
            draw_center(surface, f["small"], "▲", top - 34, GRAY)
        if first + visible < n:
            draw_center(surface, f["small"], "▼", top + visible * gap - 12, GRAY)

    def draw_confetti(self, surface, ticks):
        colors = [GOLD, (100, 200, 255), PINK, (120, 230, 150), (255, 150, 90)]
        for i in range(42):
            x = (i * 173) % VW
            y = ((ticks // 12) + i * 61) % (VH + 60) - 30
            pygame.draw.rect(surface, colors[i % len(colors)], (x, y, 10, 16))

    def draw_play(self, surface, ticks):
        f = self.fonts
        b = self.current()
        if self._seen_beat != self.beat:
            self._seen_beat = self.beat
            self.beat_t0 = ticks
        name, color = self.episode.get("locations", {}).get(self.location, (None, None))
        bg = self.images.get("bg", {}).get(name) if name else None
        if bg is not None:
            pan = -8 + int(4 * math.sin(ticks / 5200.0))
            surface.blit(bg, (pan, 0))
            self.dim(surface, 95)
        elif color is not None:
            surface.blit(self.loc_gradient(color), (0, 0))
        else:
            surface.blit(self.bg_gradient(), (0, 0))
        self.draw_particles(surface, ticks)
        self.header(surface)
        if b is None:
            return
        mood = "normal"
        if self.feedback:
            mood = "happy" if self.feedback_good else "sad"
        if b["type"] == "say":
            self.draw_say(surface, b, ticks)
        elif b["type"] == "ask":
            self.draw_ask(surface, b)
        elif b["type"] == "order":
            self.draw_order(surface, b)
        elif b["type"] == "match":
            self.draw_match(surface, b)
        elif b["type"] == "battle":
            self.draw_battle(surface, b, ticks)
        if self.feedback and b["type"] in EX_TYPES:
            self.draw_feedback(surface, b, mood, ticks)

    def draw_say(self, surface, b, ticks):
        f = self.fonts
        # SNS投稿カード（スライドイン）
        t = max(0.0, 1.0 - (ticks - self.beat_t0) / 280.0)
        off = int(44 * t * t)
        self.card(surface, (80 + off, 150, VW - 160, 330), (26, 28, 40), 22)
        if b["who"] == "クロノ":
            self.avatar(surface, 150 + off, 216, 34, "normal", ticks)
        else:
            colors = [(240, 150, 110), (120, 200, 150), (130, 170, 250), (230, 170, 90)]
            col = colors[sum(b["who"].encode("utf-8")) % len(colors)]
            pygame.draw.circle(surface, col, (150 + off, 216), 34)
            img = f["bold"].render(b["who"][0], True, DARK)
            surface.blit(img, (150 + off - img.get_width() // 2, 216 - img.get_height() // 2))
        img = f["bold"].render(b["who"], True, WHITE)
        surface.blit(img, (204 + off, 182))
        img = f["small"].render("@" + b["who"] + " ・ " + self.episode.get("time_label", "昨日"), True, GRAY)
        surface.blit(img, (204 + off, 224))
        y = 286
        for line in wrap_text(f["talk"], b["text"], VW - 260):
            img = f["talk"].render(line, True, WHITE)
            surface.blit(img, (120 + off, y))
            y += 46
        # リアクション行
        draw_heart(surface, 120 + off, 428, True)
        img = f["small"].render("24", True, GRAY)
        surface.blit(img, (162 + off, 430))
        pygame.draw.rect(surface, GRAY, (250 + off, 430, 30, 22), 2, border_radius=8)
        img = f["small"].render("8", True, GRAY)
        surface.blit(img, (292 + off, 430))
        if (ticks // 600) % 2 == 0:
            label = "A ▸ つぎへ"
            w = f["small"].size(label)[0] + 40
            pygame.draw.rect(surface, BLUE, ((VW - w) // 2, 540, w, 46), border_radius=23)
            img = f["small"].render(label, True, WHITE)
            surface.blit(img, ((VW - w) // 2 + 20, 549))

    def draw_feedback(self, surface, b, mood, ticks=0):
        f = self.fonts
        # 下からせり出すシート風パネル（スライドアップ）
        t = max(0.0, 1.0 - (ticks - self.fb_t0) / 220.0) if ticks else 0.0
        off = int(268 * t * t)
        color = (22, 64, 40) if self.feedback_good else (74, 30, 30)
        border = GREEN if self.feedback_good else RED
        pygame.draw.rect(surface, color, (0, 500 + off, VW, 268))
        pygame.draw.line(surface, border, (0, 500 + off), (VW, 500 + off), 4)
        self.avatar(surface, 96, 596 + off, 44, mood, ticks)
        y = 536 + off
        for line in wrap_text(f["talk"], self.feedback, VW - 260):
            img = f["talk"].render(line, True, GOLD if self.feedback_good else WHITE)
            surface.blit(img, (170, y))
            y += 46
        if self.feedback_good and b.get("clue"):
            self.pill(surface, 170, 648 + off, "手がかり「" + b["clue"] + "」ゲット！", f["small"], GOLD, (16, 44, 28))
        draw_center(surface, f["small"], "Aボタン： 次へ", 724 + off, GRAY)

    def type_chip(self, surface, b, label):
        f = self.fonts
        self.pill(surface, 60, 128, label, f["small"], WHITE, BLUE)
        img = f["small"].render(str(self.ex_done + 1) + " / " + str(self.total_ex) + " 問", True, GRAY)
        surface.blit(img, (VW - img.get_width() - 60, 134))

    def draw_ask(self, surface, b):
        f = self.fonts
        self.type_chip(surface, b, "空欄補充" if "___" in b["q"] else "文選択")
        self.card(surface, (60, 186, VW - 120, 150), (26, 28, 40), 20)
        y = 216
        for line in wrap_text(f["mid"], b["q"], VW - 220):
            img = f["mid"].render(line, True, WHITE)
            surface.blit(img, (100, y))
            y += 48
        if not self.feedback:
            letters = ["A", "B", "C", "D"]
            for i, choice in enumerate(b["choices"]):
                yy = 372 + i * 104
                selected = i == self.selected
                self.card(surface, (60, yy, VW - 120, 84), (38, 44, 66) if selected else (26, 28, 40), 18, BLUE if selected else None)
                pygame.draw.circle(surface, BLUE if selected else (70, 76, 96), (112, yy + 42), 22)
                img = f["bold"].render(letters[i], True, WHITE)
                surface.blit(img, (112 - img.get_width() // 2, yy + 24))
                img = f["mid"].render(choice, True, WHITE)
                surface.blit(img, (156, yy + 24))
            draw_center(surface, f["small"], "十字キーで選択、Aボタンで決定", 716, GRAY)

    def draw_order(self, surface, b):
        f = self.fonts
        self.type_chip(surface, b, "並べ替え")
        self.card(surface, (60, 186, VW - 120, 120), (26, 28, 40), 20)
        img = f["mid"].render("「" + b["hint"] + "」", True, WHITE)
        surface.blit(img, (100, 226))
        # 作った文（コンポーザー風）
        self.card(surface, (60, 330, VW - 120, 96), (20, 22, 32), 18, (70, 76, 96))
        sentence = " ".join(b["tiles"][i] for i in self.built)
        punct = b.get("punct", ".")
        img = f["mid"].render(sentence + (" " + punct if self.built else "（下の単語を順にタップ）"), True, GOLD if self.built else GRAY)
        surface.blit(img, (100, 360))
        if not self.feedback:
            for i, word in enumerate(b["tiles"]):
                col, row = i % 3, i // 3
                x, y = 60 + col * 306, 466 + row * 104
                w = f["mid"].size(word)[0] + 56
                if self.used[i]:
                    pygame.draw.rect(surface, (34, 36, 48), (x, y, w, 66), border_radius=33)
                    img = f["mid"].render(word, True, (90, 96, 112))
                else:
                    pygame.draw.rect(surface, (8, 8, 14), (x, y + 5, w, 66), border_radius=33)
                    pygame.draw.rect(surface, BLUE if i == self.tile_cursor else (52, 58, 78), (x, y, w, 66), border_radius=33)
                    img = f["mid"].render(word, True, WHITE)
                surface.blit(img, (x + 28, y + 15))
            draw_center(surface, f["small"], "十字キーで移動、Aで置く、Bで1つ戻す", 716, GRAY)

    def draw_match(self, surface, b):
        f = self.fonts
        self.type_chip(surface, b, "ペア合わせ")
        img = f["mid"].render("英語と日本語のペアを作ろう", True, WHITE)
        surface.blit(img, (60, 190))
        if not self.feedback:
            for i, pair in enumerate(b["pairs"]):
                y = 252 + i * 108
                if i in self.locked_left:
                    lcol, ltcol, lbord = (24, 70, 42), WHITE, GREEN
                elif self.sel_left == i:
                    lcol, ltcol, lbord = GOLD, DARK, GOLD
                elif self.cursor_side == "left" and self.cursor_idx == i:
                    lcol, ltcol, lbord = (38, 44, 66), WHITE, BLUE
                else:
                    lcol, ltcol, lbord = (26, 28, 40), WHITE, None
                self.card(surface, (60, y, 400, 80), lcol, 18, lbord)
                img = f["mid"].render(pair[0], True, ltcol)
                surface.blit(img, (92, y + 22))
                j = i
                pair_id = b["right_order"][j]
                if j in self.locked_right:
                    rcol, rbord = (24, 70, 42), GREEN
                elif self.cursor_side == "right" and self.cursor_idx == j:
                    rcol, rbord = (38, 44, 66), BLUE
                else:
                    rcol, rbord = (26, 28, 40), None
                self.card(surface, (500, y, 400, 80), rcol, 18, rbord)
                img = f["mid"].render(b["pairs"][pair_id][1], True, WHITE)
                surface.blit(img, (532, y + 22))
            if self.match_msg:
                img = f["mid"].render(self.match_msg, True, (255, 150, 130))
                surface.blit(img, (60, 700))
            else:
                draw_center(surface, f["small"], "上下で移動、Aで選ぶ（左→右の順）", 716, GRAY)



def main():
    print("Yesterday Mission " + VERSION + " starting", flush=True)
    pygame.init()
    pygame.joystick.init()
    joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
    for joy in joysticks:
        joy.init()
    try:
        display = pygame.display.set_mode((VW, VH), pygame.FULLSCREEN)
    except Exception:
        display = pygame.display.set_mode((VW, VH))
    pygame.display.set_caption("Yesterday Mission")
    canvas = pygame.Surface((VW, VH))
    game = Game()
    clock = pygame.time.Clock()
    axis_cooldown = 0
    while game.running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    game.action("up")
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    game.action("down")
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    game.action("left")
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    game.action("right")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    game.action("confirm")
                elif event.key in (pygame.K_x, pygame.K_ESCAPE):
                    game.action("back")
            elif event.type == pygame.JOYBUTTONDOWN:
                # Brick Pro + KNULLI 実機確認 (2026-12-16): Aボタン = 6、Bボタン = 5
                if event.button in (0, 6):
                    game.action("confirm")
                elif event.button in (1, 5):
                    game.action("back")
            elif event.type == pygame.JOYHATMOTION:
                if event.value[1] == 1:
                    game.action("up")
                elif event.value[1] == -1:
                    game.action("down")
                elif event.value[0] == -1:
                    game.action("left")
                elif event.value[0] == 1:
                    game.action("right")
            elif event.type == pygame.JOYAXISMOTION and event.axis in (0, 1, 2, 3):
                if axis_cooldown <= 0:
                    if event.axis in (1, 3) and event.value < -0.6:
                        game.action("up")
                        axis_cooldown = 12
                    elif event.axis in (1, 3) and event.value > 0.6:
                        game.action("down")
                        axis_cooldown = 12
                    elif event.axis in (0, 2) and event.value < -0.6:
                        game.action("left")
                        axis_cooldown = 12
                    elif event.axis in (0, 2) and event.value > 0.6:
                        game.action("right")
                        axis_cooldown = 12
        if axis_cooldown > 0:
            axis_cooldown -= 1
        now = pygame.time.get_ticks()
        game.update(now)
        game.draw(canvas, now)
        dw, dh = display.get_size()
        scale = min(dw / VW, dh / VH)
        scaled = pygame.transform.smoothscale(canvas, (int(VW * scale), int(VH * scale)))
        display.fill((0, 0, 0))
        display.blit(scaled, ((dw - scaled.get_width()) // 2, (dh - scaled.get_height()) // 2))
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
