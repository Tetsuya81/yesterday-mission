# Yesterday Mission v1.0.0 — 中学2年英語アドベンチャー (KNULLI / Pygame)
# エピソード1「きえたメモリーコア」: 過去形・過去進行形・when
import json
import os
import sys

import pygame

from story import SCRIPT, EPISODE_TITLE

VERSION = "v1.0.0"
VW, VH = 1024, 768
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_PATH = os.path.join(BASE_DIR, "save.json")
WHITE = (255, 255, 255)
GRAY = (140, 150, 170)
BLUE = (64, 128, 242)
DARK = (16, 20, 34)

LOC_BG = {
    "教室（放課後）": (58, 48, 38),
    "図書室": (38, 52, 44),
    "校庭": (36, 58, 74),
    "通学路（夕方）": (74, 50, 44),
    "花壇": (40, 64, 40),
}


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


def draw_chrono(surface, x, y, ticks):
    # 小さなロボット「クロノ」を図形で描く
    pygame.draw.rect(surface, (210, 218, 230), (x, y, 110, 96), border_radius=18)
    pygame.draw.rect(surface, (120, 130, 150), (x, y, 110, 96), 3, border_radius=18)
    pygame.draw.line(surface, (210, 218, 230), (x + 55, y), (x + 55, y - 22), 5)
    pygame.draw.circle(surface, (255, 210, 80), (x + 55, y - 28), 8)
    blink = (ticks // 3400) % 2 == 0 and (ticks % 3400) < 200
    if blink:
        pygame.draw.line(surface, (30, 40, 60), (x + 28, y + 42), (x + 44, y + 42), 4)
        pygame.draw.line(surface, (30, 40, 60), (x + 66, y + 42), (x + 82, y + 42), 4)
    else:
        pygame.draw.circle(surface, (40, 200, 230), (x + 36, y + 42), 9)
        pygame.draw.circle(surface, (40, 200, 230), (x + 74, y + 42), 9)
    pygame.draw.arc(surface, (30, 40, 60), (x + 40, y + 58, 30, 18), 3.4, 6.0, 3)


class Game:
    def __init__(self):
        self.fonts, self.font_ok = load_fonts()
        self.sounds = load_sounds()
        self.screen = "title"  # title / play / clear / review
        self.running = True
        self.save = {"boots": 0, "ep1_best": None}
        try:
            if os.path.exists(SAVE_PATH):
                with open(SAVE_PATH, "r", encoding="utf-8") as fh:
                    self.save.update(json.load(fh))
        except Exception:
            pass
        self.save["boots"] = int(self.save.get("boots") or 0) + 1
        self.write_save()
        # プレイ状態
        self.beat = 0
        self.location = "教室（放課後）"
        self.selected = 0
        self.feedback = ""
        self.score = 0
        self.asked = 0
        self.clues = []
        self.missed = []
        self.review_idx = 0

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
        self.selected = 0
        self.feedback = ""
        self.score = 0
        self.asked = 0
        self.clues = []
        self.missed = []
        self.screen = "play"
        self.play("start")
        self.apply_loc()

    def apply_loc(self):
        b = self.current()
        if b and "loc" in b:
            self.location = b["loc"]
            self.beat += 1

    def advance_beat(self):
        self.beat += 1
        self.selected = 0
        self.feedback = ""
        self.apply_loc()
        if self.beat >= len(SCRIPT):
            self.finish()

    def finish(self):
        self.screen = "clear"
        best = self.save.get("ep1_best")
        if best is None or self.score > best:
            self.save["ep1_best"] = self.score
            self.write_save()
        self.play("fanfare")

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
            b = self.current()
            if b is None:
                self.finish()
                return
            if b["type"] == "say":
                if act == "confirm":
                    self.play("move")
                    self.advance_beat()
                elif act == "back":
                    self.screen = "title"
            elif b["type"] == "ask":
                if self.feedback:
                    if act == "confirm":
                        self.advance_beat()
                    elif act == "back":
                        self.screen = "title"
                else:
                    if act == "up":
                        self.selected = (self.selected - 1) % len(b["choices"])
                        self.play("move")
                    elif act == "down":
                        self.selected = (self.selected + 1) % len(b["choices"])
                        self.play("move")
                    elif act == "confirm":
                        self.asked += 1
                        if self.selected == b["answer"]:
                            self.score += 1
                            self.feedback = "正解！ " + b["note"]
                            self.play("ok")
                        else:
                            self.feedback = "残念。正解は「" + b["choices"][b["answer"]] + "」。 " + b["note"]
                            self.missed.append(b)
                            self.play("ng")
                        if b.get("clue"):
                            self.clues.append(b["clue"])
                    elif act == "back":
                        self.screen = "title"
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

    # ---------- 描画 ----------
    def draw(self, surface, ticks=0):
        f = self.fonts
        if self.screen == "title":
            surface.fill((23, 28, 46))
            draw_chrono(surface, VW // 2 - 55, 92, ticks)
            draw_center(surface, f["big"], "Yesterday Mission", 230)
            draw_center(surface, f["mid"], "タイムトラベル英語アドベンチャー", 320)
            draw_center(surface, f["mid"], EPISODE_TITLE, 420)
            best = self.save.get("ep1_best")
            if best is not None:
                draw_center(surface, f["small"], "ベストスコア: " + str(best) + " / 10（クリア済み）", 478, (255, 210, 80))
            draw_center(surface, f["mid"], "Aボタン： エピソード1をはじめる", 540)
            draw_center(surface, f["small"], "エピソード2〜5は近日公開", 610, GRAY)
            draw_center(surface, f["small"], "起動回数: " + str(self.save["boots"]) + " 回 / Bボタン： 終了", 660, GRAY)
        elif self.screen == "play":
            self.draw_play(surface, ticks)
        elif self.screen == "clear":
            surface.fill((23, 28, 46))
            draw_center(surface, f["big"], "エピソード クリア！", 110)
            rank = "S" if self.score >= 10 else "A" if self.score >= 8 else "B" if self.score >= 6 else "C"
            draw_center(surface, f["mid"], "スコア: " + str(self.score) + " / " + str(self.asked) + "　ランク: " + rank, 230)
            draw_center(surface, f["bold"], "手に入れた手がかり", 320)
            y = 372
            for clue in self.clues:
                draw_center(surface, f["mid"], "・" + clue, y, (255, 210, 80))
                y += 44
            if self.missed:
                draw_center(surface, f["mid"], "Aボタン： まちがえた問題を復習する（" + str(len(self.missed)) + "問）", 620)
            else:
                draw_center(surface, f["mid"], "全問正解！ Aボタン： タイトルへ", 620)
            draw_center(surface, f["small"], "Bボタン： タイトルへ", 668, GRAY)
        elif self.screen == "review":
            surface.fill((23, 28, 46))
            b = self.missed[self.review_idx]
            draw_center(surface, f["bold"], "復習 " + str(self.review_idx + 1) + " / " + str(len(self.missed)), 90)
            y = 180
            for line in wrap_text(f["mid"], b["q"], VW - 120):
                img = f["mid"].render(line, True, WHITE)
                surface.blit(img, (60, y))
                y += 46
            img = f["mid"].render("正解: " + b["choices"][b["answer"]], True, (255, 210, 80))
            surface.blit(img, (60, y + 26))
            y += 96
            for line in wrap_text(f["mid"], b["note"], VW - 120):
                img = f["mid"].render(line, True, WHITE)
                surface.blit(img, (60, y))
                y += 46
            draw_center(surface, f["small"], "Aボタン： 次へ", 660, GRAY)
        ver = f["small"].render("Yesterday Mission " + VERSION, True, GRAY)
        surface.blit(ver, (VW - ver.get_width() - 16, VH - 40))

    def draw_play(self, surface, ticks):
        f = self.fonts
        b = self.current()
        surface.fill(LOC_BG.get(self.location, (30, 34, 48)))
        # 場所プレート
        pygame.draw.rect(surface, (0, 0, 0), (24, 20, 330, 52), border_radius=10)
        img = f["mid"].render(self.location, True, WHITE)
        surface.blit(img, (40, 28))
        # 進み具合
        total_q = sum(1 for x in SCRIPT if x.get("type") == "ask")
        img = f["small"].render("手がかり " + str(len(self.clues)) + " / スコア " + str(self.score), True, GRAY)
        surface.blit(img, (VW - img.get_width() - 24, 32))
        if b is None:
            return
        if b["type"] == "say":
            draw_chrono(surface, 70, 150, ticks)
            # 会話ウィンドウ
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
                img = f["small"].render("A ▸", True, (255, 210, 80))
                surface.blit(img, (VW - 110, 668))
        elif b["type"] == "ask":
            draw_chrono(surface, VW - 190, 120, ticks)
            img = f["bold"].render("問題（" + str(self.asked + 1) + "問目）", True, WHITE)
            surface.blit(img, (60, 110))
            y = 170
            for line in wrap_text(f["mid"], b["q"], VW - 260):
                img = f["mid"].render(line, True, WHITE)
                surface.blit(img, (60, y))
                y += 46
            if not self.feedback:
                for i, choice in enumerate(b["choices"]):
                    yy = 320 + i * 96
                    if i == self.selected:
                        pygame.draw.rect(surface, BLUE, (80, yy - 10, VW - 160, 72), border_radius=12)
                    img = f["mid"].render(("▶ " if i == self.selected else "　") + choice, True, WHITE)
                    surface.blit(img, (110, yy))
                draw_center(surface, f["small"], "十字キーで選択、Aボタンで決定", 640, GRAY)
            else:
                pygame.draw.rect(surface, DARK, (40, 330, VW - 80, 300), border_radius=14)
                pygame.draw.rect(surface, BLUE, (40, 330, VW - 80, 300), 3, border_radius=14)
                y = 362
                for line in wrap_text(f["talk"], self.feedback, VW - 160):
                    img = f["talk"].render(line, True, WHITE)
                    surface.blit(img, (70, y))
                    y += 44
                if b.get("clue"):
                    img = f["mid"].render("手がかり「" + b["clue"] + "」を手に入れた！", True, (255, 210, 80))
                    surface.blit(img, (70, 560))
                draw_center(surface, f["small"], "Aボタン： 次へ", 660, GRAY)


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
            elif event.type == pygame.JOYAXISMOTION and event.axis in (1, 3):
                if axis_cooldown <= 0:
                    if event.value < -0.6:
                        game.action("up")
                        axis_cooldown = 12
                    elif event.value > 0.6:
                        game.action("down")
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
