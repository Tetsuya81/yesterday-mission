# Yesterday Mission v1.1.0 — 中学2年英語アドベンチャー (KNULLI / Pygame)
# Duolingo風: 問題形式ミックス（空欄補充・文選択・並べ替え・ペア合わせ）、XP、コンボ、ハート、進捗バー
import json
import os
import sys

import pygame

from story import SCRIPT, EPISODE_TITLE

VERSION = "v1.1.0"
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

LOC_BG = {
    "教室（放課後）": (58, 48, 38),
    "図書室": (38, 52, 44),
    "校庭": (36, 58, 74),
    "通学路（夕方）": (74, 50, 44),
    "花壇": (40, 64, 40),
}
PRAISES = ["すごい！", "その調子！", "Perfect!", "よくできました！", "ナイス！"]
EX_TYPES = ("ask", "order", "match")
TOTAL_EX = sum(1 for b in SCRIPT if b.get("type") in EX_TYPES)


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
        self.screen = "title"
        self.running = True
        self.save = {"boots": 0, "ep1_best_xp": None}
        try:
            if os.path.exists(SAVE_PATH):
                with open(SAVE_PATH, "r", encoding="utf-8") as fh:
                    self.save.update(json.load(fh))
        except Exception:
            pass
        self.save["boots"] = int(self.save.get("boots") or 0) + 1
        self.write_save()
        self.beat = 0
        self.location = "教室（放課後）"
        self.reset_run()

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
        if self.beat < len(SCRIPT):
            return SCRIPT[self.beat]
        return None

    def start_episode(self):
        self.beat = 0
        self.location = "教室（放課後）"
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

    def advance_beat(self):
        self.beat += 1
        self.apply_loc()
        self.init_exercise()
        if self.beat >= len(SCRIPT):
            self.finish()

    def register_mistake(self):
        if not self.ex_mistake:
            self.ex_mistake = True
            self.hearts = max(0, self.hearts - 1)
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
        if b.get("clue"):
            self.clues.append(b["clue"])

    def finish(self):
        self.screen = "clear"
        best = self.save.get("ep1_best_xp")
        if best is None or self.xp > best:
            self.save["ep1_best_xp"] = self.xp
            self.write_save()
        self.play("fanfare")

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
            self.judge(" ".join(b["answer"]) + ".", b["note"])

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

    # ---------- 描画 ----------
    def draw(self, surface, ticks=0):
        f = self.fonts
        if self.screen == "title":
            surface.fill((23, 28, 46))
            draw_chrono(surface, VW // 2 - 55, 92, ticks)
            draw_center(surface, f["big"], "Yesterday Mission", 230)
            draw_center(surface, f["mid"], "タイムトラベル英語アドベンチャー", 320)
            draw_center(surface, f["mid"], EPISODE_TITLE, 420)
            best = self.save.get("ep1_best_xp")
            if best is not None:
                draw_center(surface, f["small"], "ベスト: " + str(best) + " XP（クリア済み）", 478, GOLD)
            draw_center(surface, f["mid"], "Aボタン： エピソード1をはじめる", 540)
            draw_center(surface, f["small"], "問題は4種類：空欄補充・文選択・並べ替え・ペア合わせ", 606, GRAY)
            draw_center(surface, f["small"], "起動回数: " + str(self.save["boots"]) + " 回 / Bボタン： 終了", 656, GRAY)
        elif self.screen == "play":
            self.draw_play(surface, ticks)
        elif self.screen == "clear":
            surface.fill((23, 28, 46))
            self.draw_confetti(surface, ticks)
            draw_center(surface, f["big"], "エピソード クリア！", 100)
            total = TOTAL_EX
            rank = "S" if self.score >= total else "A" if self.score >= total - 2 else "B" if self.score >= total - 4 else "C"
            draw_center(surface, f["mid"], "獲得 XP: " + str(self.xp) + "　初回正解: " + str(self.score) + " / " + str(total) + "　ランク: " + rank, 210)
            draw_center(surface, f["mid"], "最大コンボ: " + str(self.max_combo) + "　残りハート: " + str(self.hearts), 262)
            draw_center(surface, f["bold"], "手に入れた手がかり", 330)
            y = 382
            for clue in self.clues:
                draw_center(surface, f["mid"], "・" + clue, y, GOLD)
                y += 44
            if self.missed:
                draw_center(surface, f["mid"], "Aボタン： まちがえた問題を復習する（" + str(len(self.missed)) + "問）", 640)
            else:
                draw_center(surface, f["mid"], "全問初回正解！ Aボタン： タイトルへ", 640)
            draw_center(surface, f["small"], "Bボタン： タイトルへ", 686, GRAY)
        elif self.screen == "review":
            surface.fill((23, 28, 46))
            b = self.missed[self.review_idx]
            draw_center(surface, f["bold"], "復習 " + str(self.review_idx + 1) + " / " + str(len(self.missed)), 90)
            lines = []
            if b["type"] == "ask":
                lines = wrap_text(f["mid"], b["q"], VW - 120) + ["", "正解: " + b["choices"][b["answer"]]]
            elif b["type"] == "order":
                lines = [b["hint"], "", "正解: " + " ".join(b["answer"]) + "."]
            elif b["type"] == "match":
                lines = [p[0] + " = " + p[1] for p in b["pairs"]]
            y = 170
            for line in lines:
                if line:
                    img = f["mid"].render(line, True, GOLD if line.startswith("正解") else WHITE)
                    surface.blit(img, (60, y))
                y += 46
            y += 10
            for line in wrap_text(f["mid"], b["note"], VW - 120):
                img = f["mid"].render(line, True, WHITE)
                surface.blit(img, (60, y))
                y += 46
            draw_center(surface, f["small"], "Aボタン： 次へ", 660, GRAY)
        ver = f["small"].render("Yesterday Mission " + VERSION, True, GRAY)
        surface.blit(ver, (VW - ver.get_width() - 16, VH - 40))

    def draw_confetti(self, surface, ticks):
        colors = [GOLD, (100, 200, 255), PINK, (120, 230, 150), (255, 150, 90)]
        for i in range(42):
            x = (i * 173) % VW
            y = ((ticks // 12) + i * 61) % (VH + 60) - 30
            pygame.draw.rect(surface, colors[i % len(colors)], (x, y, 10, 16))

    def draw_play(self, surface, ticks):
        f = self.fonts
        b = self.current()
        surface.fill(LOC_BG.get(self.location, (30, 34, 48)))
        # 進捗バー
        pygame.draw.rect(surface, (50, 56, 72), (24, 18, VW - 240, 20), border_radius=10)
        if TOTAL_EX:
            w = int((VW - 240) * self.ex_done / TOTAL_EX)
            if w > 0:
                pygame.draw.rect(surface, GREEN, (24, 18, w, 20), border_radius=10)
        for i in range(5):
            draw_heart(surface, VW - 200 + i * 38, 10, i < self.hearts)
        # 場所プレートとステータス
        pygame.draw.rect(surface, (0, 0, 0), (24, 52, 330, 52), border_radius=10)
        img = f["mid"].render(self.location, True, WHITE)
        surface.blit(img, (40, 60))
        status = str(self.xp) + " XP"
        if self.combo >= 2:
            status += "　" + str(self.combo) + "コンボ！"
        img = f["small"].render(status, True, GOLD)
        surface.blit(img, (VW - img.get_width() - 24, 58))
        if b is None:
            return
        mood = "normal"
        if self.feedback:
            mood = "happy" if self.feedback_good else "sad"
        if b["type"] == "say":
            draw_chrono(surface, 70, 150, ticks)
            pygame.draw.rect(surface, DARK, (40, 470, VW - 80, 240), border_radius=14)
            pygame.draw.rect(surface, BLUE, (40, 470, VW - 80, 240), 3, border_radius=14)
            pygame.draw.rect(surface, BLUE, (64, 440, 190, 48), border_radius=8)
            img = f["bold"].render(b["who"], True, WHITE)
            surface.blit(img, (78, 447))
            y = 512
            for line in wrap_text(f["talk"], b["text"], VW - 160):
                img = f["talk"].render(line, True, WHITE)
                surface.blit(img, (70, y))
                y += 44
            if (ticks // 600) % 2 == 0:
                img = f["small"].render("A ▸", True, GOLD)
                surface.blit(img, (VW - 110, 668))
        elif b["type"] == "ask":
            draw_chrono(surface, VW - 190, 120, ticks, mood)
            self.draw_ask(surface, b)
        elif b["type"] == "order":
            draw_chrono(surface, VW - 190, 110, ticks, mood)
            self.draw_order(surface, b)
        elif b["type"] == "match":
            draw_chrono(surface, VW - 190, 100, ticks, mood)
            self.draw_match(surface, b)
        if self.feedback and b["type"] in EX_TYPES:
            self.draw_feedback(surface, b)

    def draw_feedback(self, surface, b):
        f = self.fonts
        color = GREEN if self.feedback_good else RED
        pygame.draw.rect(surface, DARK, (40, 500, VW - 80, 190), border_radius=14)
        pygame.draw.rect(surface, color, (40, 500, VW - 80, 190), 4, border_radius=14)
        y = 528
        for line in wrap_text(f["talk"], self.feedback, VW - 160):
            img = f["talk"].render(line, True, GOLD if self.feedback_good else WHITE)
            surface.blit(img, (70, y))
            y += 44
        if not self.feedback_good and b["type"] == "ask":
            pass
        elif not self.feedback_good:
            pass
        else:
            img = f["mid"].render("手がかり「" + b["clue"] + "」を手に入れた！", True, GOLD) if b.get("clue") else None
            if img:
                surface.blit(img, (70, 622))
        draw_center(surface, f["small"], "Aボタン： 次へ", 700, GRAY)

    def draw_ask(self, surface, b):
        f = self.fonts
        img = f["bold"].render("問題（" + str(self.ex_done + 1) + "問目）", True, WHITE)
        surface.blit(img, (60, 120))
        y = 180
        for line in wrap_text(f["mid"], b["q"], VW - 260):
            img = f["mid"].render(line, True, WHITE)
            surface.blit(img, (60, y))
            y += 46
        if not self.feedback:
            base = max(y + 16, 300)
            for i, choice in enumerate(b["choices"]):
                yy = base + i * 88
                if i == self.selected:
                    pygame.draw.rect(surface, BLUE, (80, yy - 8, VW - 160, 68), border_radius=12)
                img = f["mid"].render(("▶ " if i == self.selected else "　") + choice, True, WHITE)
                surface.blit(img, (110, yy))
            draw_center(surface, f["small"], "十字キーで選択、Aボタンで決定", 700, GRAY)

    def draw_order(self, surface, b):
        f = self.fonts
        img = f["bold"].render("並べ替え（" + str(self.ex_done + 1) + "問目）", True, WHITE)
        surface.blit(img, (60, 120))
        img = f["mid"].render("「" + b["hint"] + "」", True, WHITE)
        surface.blit(img, (60, 172))
        # 作った文
        pygame.draw.rect(surface, DARK, (60, 236, VW - 300, 84), border_radius=12)
        sentence = " ".join(b["tiles"][i] for i in self.built)
        img = f["mid"].render(sentence + (" ." if self.built else "（下の単語を順に選ぼう）"), True, GOLD if self.built else GRAY)
        surface.blit(img, (84, 260))
        if not self.feedback:
            # タイル（3列）
            for i, word in enumerate(b["tiles"]):
                col, row = i % 3, i // 3
                x, y = 60 + col * 250, 360 + row * 104
                w = f["mid"].size(word)[0] + 56
                if self.used[i]:
                    pygame.draw.rect(surface, (50, 56, 72), (x, y, w, 64), border_radius=12)
                    img = f["mid"].render(word, True, (90, 96, 112))
                else:
                    color = BLUE if i == self.tile_cursor else (70, 80, 100)
                    pygame.draw.rect(surface, color, (x, y, w, 64), border_radius=12)
                    img = f["mid"].render(word, True, WHITE)
                surface.blit(img, (x + 28, y + 14))
            draw_center(surface, f["small"], "十字キーで移動、Aで置く、Bで1つ戻す", 700, GRAY)

    def draw_match(self, surface, b):
        f = self.fonts
        img = f["bold"].render("ペア合わせ（" + str(self.ex_done + 1) + "問目）", True, WHITE)
        surface.blit(img, (60, 120))
        img = f["mid"].render("英語と日本語のペアを作ろう", True, WHITE)
        surface.blit(img, (60, 168))
        if not self.feedback:
            for i, pair in enumerate(b["pairs"]):
                y = 240 + i * 104
                # 左（英語）
                if i in self.locked_left:
                    color, tcol = GREEN, WHITE
                elif self.sel_left == i:
                    color, tcol = GOLD, DARK
                elif self.cursor_side == "left" and self.cursor_idx == i:
                    color, tcol = BLUE, WHITE
                else:
                    color, tcol = (70, 80, 100), WHITE
                pygame.draw.rect(surface, color, (60, y, 360, 72), border_radius=12)
                img = f["mid"].render(pair[0], True, tcol)
                surface.blit(img, (88, y + 18))
                # 右（日本語）: right_order[j] がペア番号
                j = i
                pair_id = b["right_order"][j]
                if j in self.locked_right:
                    color, tcol = GREEN, WHITE
                elif self.cursor_side == "right" and self.cursor_idx == j:
                    color, tcol = BLUE, WHITE
                else:
                    color, tcol = (70, 80, 100), WHITE
                pygame.draw.rect(surface, color, (470, y, 360, 72), border_radius=12)
                img = f["mid"].render(b["pairs"][pair_id][1], True, tcol)
                surface.blit(img, (498, y + 18))
            if self.match_msg:
                img = f["mid"].render(self.match_msg, True, (255, 150, 130))
                surface.blit(img, (60, 668))
            else:
                draw_center(surface, f["small"], "上下で移動、Aで選ぶ（左→右の順）", 700, GRAY)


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
        game.draw(canvas, pygame.time.get_ticks())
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
