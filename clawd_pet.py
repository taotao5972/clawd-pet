#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Clawd 桌宠 🦀
透明背景 · 桌面乱跑 · 右键玻璃菜单 · 偶尔冒头说话(OpenAI 兼容 API)
依赖: pip install PyQt6 pillow
运行: python3 clawd_pet.py
"""

import json
import math
import os
import random
import sys
import time
import urllib.request

from PyQt6.QtCore import (Qt, QTimer, QPoint, QPointF, QRectF, QUrl,
                          QThread, pyqtSignal)
from PyQt6.QtGui import (QAction, QActionGroup, QColor, QDesktopServices,
                         QFont, QImage, QPainter, QPainterPath, QPen,
                         QPixmap)
from PyQt6.QtWidgets import (QApplication, QLabel, QMenu, QWidget,
                             QVBoxLayout)
from PIL import Image, ImageSequence

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
MEMORY_PATH = os.path.join(BASE_DIR, "memory.md")

DEFAULT_CONFIG = {
    "api": {
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "model": "gpt-4o-mini"
    },
    "pet": {
        "size": 160,
        "walk": True,
        "auto_switch": True,
        "flip_when_left": True,
        "speak_min_minutes": 15,
        "speak_max_minutes": 40,
        "gif_dir": "gallery"
    },
    "persona": ""
}

ACTION_NAMES = {
    "clawd-coding": "敲代码", "clawd-coffee": "喝咖啡", "clawd-reading": "看书",
    "clawd-eating": "干饭", "clawd-sleeping": "睡觉", "clawd-gaming": "打游戏",
    "clawd-singing": "唱歌", "clawd-guitar": "弹吉他", "clawd-painting": "画画",
    "clawd-photo": "拍照", "clawd-listening": "听歌", "clawd-exercise": "锻炼",
    "clawd-watering": "浇花", "clawd-shower": "洗澡", "clawd-spring": "春游",
    "clawd-new-year": "过年", "clawd-lantern": "元宵", "clawd-dragon-boat": "端午",
    "clawd-qixi": "七夕", "clawd-mid-autumn": "中秋", "clawd-halloween": "万圣节",
    "clawd-christmas": "圣诞", "clawd-valentine": "情人节", "clawd-birthday": "生日",
}

FALLBACK_LINES = [
    "在干嘛呢?", "喝口水吧~", "我在这儿陪你。", "久坐了,起来动动!",
    "想我了就戳一下。", "今天也要加油哦", "别皱眉,有我呢。", "摸鱼要适度嘛",
    "看会儿窗外?", "你最棒了。",
]

DEFAULT_PERSONA = (
    "你是桌面上的一只像素小螃蟹桌宠,性格活泼粘人,称呼用户为主人。"
    "只输出一句话,不超过 18 个字,口语化,最多一个 emoji,"
    "不要引号,不要解释。可以结合下面的记忆和当前时间、当前动作,自然一点。"
)

GLASS_QSS = """
QMenu {
    background-color: rgba(250, 250, 252, 0.88);
    border: 1px solid rgba(255, 255, 255, 0.55);
    border-radius: 12px;
    padding: 6px;
    font-size: 13px;
    color: #1d1d1f;
}
QMenu::item {
    background: transparent;
    padding: 6px 26px 6px 14px;
    border-radius: 7px;
}
QMenu::item:selected {
    background-color: rgba(0, 122, 255, 0.85);
    color: white;
}
QMenu::separator {
    height: 1px;
    background: rgba(60, 60, 67, 0.15);
    margin: 5px 10px;
}
QMenu::item:checked { font-weight: 600; }
"""


def load_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                user = json.load(f)
            for k in ("api", "pet"):
                cfg[k].update(user.get(k, {}))
            cfg["persona"] = user.get("persona", "")
        except Exception:
            pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class SpeakWorker(QThread):
    """后台请求 OpenAI 兼容接口,拿一句短话。"""
    done = pyqtSignal(str)

    def __init__(self, cfg, action_name, recent):
        super().__init__()
        self.cfg, self.action_name, self.recent = cfg, action_name, recent

    def run(self):
        api = self.cfg["api"]
        if not api.get("api_key"):
            self.done.emit(random.choice(FALLBACK_LINES))
            return
        memory = ""
        try:
            with open(MEMORY_PATH, "r", encoding="utf-8") as f:
                memory = f.read()[:4000]
        except Exception:
            pass
        persona = self.cfg.get("persona") or DEFAULT_PERSONA
        now = time.strftime("%H:%M,%A")
        sys_prompt = (persona + "\n\n[关于主人的记忆]\n" + memory +
                      f"\n\n[当前时间] {now}\n[你现在的动作] {self.action_name}" +
                      ("\n[最近说过,别重复] " + " / ".join(self.recent)
                       if self.recent else ""))
        payload = {
            "model": api["model"],
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": "冒个头,对主人说一句话。"},
            ],
            "max_tokens": 60,
            "temperature": 0.9,
        }
        try:
            req = urllib.request.Request(
                api["base_url"].rstrip("/") + "/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + api["api_key"]},
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["choices"][0]["message"]["content"].strip()
            text = text.strip('"“”\'').splitlines()[0][:30]
            self.done.emit(text if text else random.choice(FALLBACK_LINES))
        except Exception:
            self.done.emit(random.choice(FALLBACK_LINES))


class SpeechBubble(QWidget):
    """玻璃风格气泡,自动消失。"""

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.NoDropShadowWindowHint
                         | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.label = QLabel(self)
        self.label.setWordWrap(True)
        self.label.setStyleSheet(
            "color:#1d1d1f; font-size:14px; background:transparent;")
        f = QFont(); f.setPointSize(14); self.label.setFont(f)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 20)
        lay.addWidget(self.label)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

    def say(self, text, anchor: QPoint):
        self.label.setText(text)
        self.adjustSize()
        w = max(self.sizeHint().width(), 90)
        self.resize(min(w, 260), self.sizeHint().height())
        x = anchor.x() - self.width() // 2
        y = anchor.y() - self.height() - 6
        scr = QApplication.primaryScreen().availableGeometry()
        x = max(scr.left() + 4, min(x, scr.right() - self.width() - 4))
        y = max(scr.top() + 4, y)
        self.move(x, y)
        self.show()
        self.raise_()
        self.hide_timer.start(3500 + 90 * len(text))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        body = QRectF(0, 0, self.width(), self.height() - 9)
        path = QPainterPath()
        path.addRoundedRect(body, 13, 13)
        # 小尾巴
        cx = self.width() / 2
        tail = QPainterPath()
        tail.moveTo(cx - 8, body.bottom() - 1)
        tail.lineTo(cx, self.height() - 1)
        tail.lineTo(cx + 8, body.bottom() - 1)
        tail.closeSubpath()
        path = path.united(tail)
        p.setPen(QPen(QColor(255, 255, 255, 150), 1))
        p.setBrush(QColor(250, 250, 252, 232))
        p.drawPath(path)


class Pet(QWidget):
    def __init__(self, cfg):
        super().__init__(None, Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.NoDropShadowWindowHint
                         | Qt.WindowType.Tool)
        self.cfg = cfg
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAutoFillBackground(False)
        self.setStyleSheet("background: transparent;")

        gif_dir = os.path.normpath(
            os.path.join(BASE_DIR, cfg["pet"]["gif_dir"]))
        self.gifs = sorted(
            os.path.join(gif_dir, f) for f in os.listdir(gif_dir)
            if f.lower().endswith(".gif"))
        if not self.gifs:
            print("找不到 gif:", gif_dir); sys.exit(1)

        self.label = QLabel(self)
        self.label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.label.setAutoFillBackground(False)
        self.label.setStyleSheet("background: transparent;")
        self.current_gif = None
        self.facing_left = False
        self.frames = []
        self.frame_i = 0
        self._frame_cache = {}
        self.anim_timer = QTimer(self)
        self.anim_timer.setSingleShot(True)
        self.anim_timer.timeout.connect(self._show_frame)
        self.set_size(cfg["pet"]["size"])
        self.load_gif(random.choice(self.gifs))

        self.bubble = SpeechBubble()
        self.recent_lines = []
        self.worker = None

        # 运动状态
        self.dragging = False
        self.drag_off = QPoint()
        self.pos_f = None          # QPointF 精确位置
        self.target = None
        self.idle_until = time.time() + random.uniform(2, 5)

        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self.tick)
        self.tick_timer.start(30)

        self.speak_timer = QTimer(self)
        self.speak_timer.setSingleShot(True)
        self.speak_timer.timeout.connect(self.auto_speak)
        self.schedule_speak(first=True)

        scr = QApplication.primaryScreen().availableGeometry()
        self.move(scr.right() - self.width() - 60,
                  scr.bottom() - self.height() - 60)
        self.pos_f = QPointF(self.pos())
        self.show()

    # ---------- gif ----------
    def set_size(self, size):
        self.cfg["pet"]["size"] = size
        self.resize(size, size)
        self.label.resize(size, size)
        if self.current_gif:
            self.load_gif(self.current_gif)

    def load_gif(self, path):
        self.current_gif = path
        key = (path, self.cfg["pet"]["size"])
        if key not in self._frame_cache:
            if len(self._frame_cache) > 3:      # 控制内存
                self._frame_cache.clear()
            self._frame_cache[key] = self._build_frames(path)
        self.frames = self._frame_cache[key]
        self.frame_i = 0
        self.anim_timer.stop()
        self._show_frame()

    def _build_frames(self, path):
        """用 Pillow 解帧:保透明、按 Retina 像素密度高清缩放。"""
        dpr = QApplication.primaryScreen().devicePixelRatio() or 1.0
        target = int(self.cfg["pet"]["size"] * dpr)
        frames = []
        with Image.open(path) as im:
            for fr in ImageSequence.Iterator(im):
                dur = max(20, int(fr.info.get("duration", 100)))
                rgba = fr.convert("RGBA")
                qimg = QImage(rgba.tobytes(), rgba.width, rgba.height,
                              QImage.Format.Format_RGBA8888).copy()
                qimg = qimg.scaled(
                    target, target,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
                qimg = qimg.convertToFormat(
                    QImage.Format.Format_ARGB32_Premultiplied)
                pm = QPixmap.fromImage(qimg)
                pm.setDevicePixelRatio(dpr)
                pmf = QPixmap.fromImage(qimg.mirrored(True, False))
                pmf.setDevicePixelRatio(dpr)
                frames.append((pm, pmf, dur))
        return frames

    def _show_frame(self):
        if not self.frames:
            return
        pm, pmf, dur = self.frames[self.frame_i]
        flip = self.facing_left and self.cfg["pet"]["flip_when_left"]
        self.label.setPixmap(pmf if flip else pm)
        self.frame_i = (self.frame_i + 1) % len(self.frames)
        self.anim_timer.start(dur)

    def action_name(self):
        stem = os.path.splitext(os.path.basename(self.current_gif))[0]
        return ACTION_NAMES.get(stem, stem)

    # ---------- 移动 ----------
    def tick(self):
        if self.dragging or not self.cfg["pet"]["walk"]:
            return
        now = time.time()
        if self.target is None:
            if now < self.idle_until:
                return
            scr = QApplication.primaryScreen().availableGeometry()
            m = self.width()
            self.target = QPointF(
                random.uniform(scr.left() + 8, scr.right() - m - 8),
                random.uniform(scr.top() + 8, scr.bottom() - m - 8))
            self.facing_left = self.target.x() < self.pos_f.x()
        dx = self.target.x() - self.pos_f.x()
        dy = self.target.y() - self.pos_f.y()
        dist = math.hypot(dx, dy)
        speed = 2.0
        if dist < speed:
            self.pos_f = QPointF(self.target)
            self.target = None
            self.idle_until = now + random.uniform(3, 14)
            if self.cfg["pet"]["auto_switch"] and random.random() < 0.5:
                self.load_gif(random.choice(
                    [g for g in self.gifs if g != self.current_gif]))
        else:
            self.pos_f += QPointF(dx / dist * speed, dy / dist * speed)
        self.move(round(self.pos_f.x()), round(self.pos_f.y()))

    # ---------- 说话 ----------
    def schedule_speak(self, first=False):
        p = self.cfg["pet"]
        lo, hi = p["speak_min_minutes"], p["speak_max_minutes"]
        mins = random.uniform(min(lo, hi), max(lo, hi))
        if first:
            mins = random.uniform(0.3, 1.5)   # 启动后不久先打个招呼
        self.speak_timer.start(int(mins * 60_000))

    def auto_speak(self):
        self.speak_now()
        self.schedule_speak()

    def speak_now(self):
        if self.worker and self.worker.isRunning():
            return
        self.worker = SpeakWorker(self.cfg, self.action_name(),
                                  self.recent_lines[-5:])
        self.worker.done.connect(self.on_line)
        self.worker.start()

    def on_line(self, text):
        self.recent_lines.append(text)
        self.recent_lines = self.recent_lines[-8:]
        anchor = QPoint(self.x() + self.width() // 2, self.y() + 14)
        self.bubble.say(text, anchor)

    # ---------- 鼠标 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_off = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.dragging:
            self.move(e.globalPosition().toPoint() - self.drag_off)

    def mouseReleaseEvent(self, e):
        if self.dragging:
            self.dragging = False
            self.pos_f = QPointF(self.pos())
            self.target = None
            self.idle_until = time.time() + random.uniform(2, 8)

    def mouseDoubleClickEvent(self, e):
        self.speak_now()

    # ---------- 右键玻璃菜单 ----------
    @staticmethod
    def _glassify(m: QMenu):
        m.setWindowFlags(m.windowFlags()
                         | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.NoDropShadowWindowHint)
        m.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        m.setStyleSheet(GLASS_QSS)

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        self._glassify(menu)

        menu.addAction("💬 说句话", self.speak_now)
        menu.addAction("🎲 随机换动作", lambda: self.load_gif(
            random.choice([g for g in self.gifs if g != self.current_gif])))

        act_menu = menu.addMenu("🎬 指定动作")
        self._glassify(act_menu)
        for g in self.gifs:
            stem = os.path.splitext(os.path.basename(g))[0]
            a = act_menu.addAction(ACTION_NAMES.get(stem, stem))
            a.setCheckable(True)
            a.setChecked(g == self.current_gif)
            a.triggered.connect(lambda _, p=g: self.load_gif(p))

        menu.addSeparator()
        walk = menu.addAction("🚶 到处溜达")
        walk.setCheckable(True); walk.setChecked(self.cfg["pet"]["walk"])
        walk.triggered.connect(self.toggle_walk)
        auto = menu.addAction("🔀 自动换动作")
        auto.setCheckable(True); auto.setChecked(self.cfg["pet"]["auto_switch"])
        auto.triggered.connect(self.toggle_auto)

        size_menu = menu.addMenu("📏 大小")
        self._glassify(size_menu)
        grp = QActionGroup(size_menu)
        for name, s in (("小", 120), ("中", 160), ("大", 210)):
            a = size_menu.addAction(name)
            a.setCheckable(True); grp.addAction(a)
            a.setChecked(self.cfg["pet"]["size"] == s)
            a.triggered.connect(lambda _, v=s: (self.set_size(v),
                                                save_config(self.cfg)))

        menu.addSeparator()
        menu.addAction("🧠 打开记忆文件", lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(MEMORY_PATH)))
        menu.addAction("⚙️ 打开配置", lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(CONFIG_PATH)))
        menu.addSeparator()
        menu.addAction("❌ 退出", QApplication.quit)
        menu.exec(e.globalPos())

    def toggle_walk(self, checked):
        self.cfg["pet"]["walk"] = checked
        save_config(self.cfg)

    def toggle_auto(self, checked):
        self.cfg["pet"]["auto_switch"] = checked
        save_config(self.cfg)


def main():
    cfg = load_config()
    if not os.path.exists(CONFIG_PATH):
        save_config(cfg)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    # 注意:不要用 app.setStyleSheet —— 全局样式表会让透明窗口变白底

    pet = Pet(cfg)  # noqa: F841
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
