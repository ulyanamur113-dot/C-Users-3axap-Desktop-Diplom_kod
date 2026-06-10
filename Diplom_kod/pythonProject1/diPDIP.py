"""
Quality AI v2.0 — PyQt6 Edition
6-Axis Robot Manipulator Control System
Black/Yellow premium design with animations
"""

import sys
import os
import json
import math
import time
import threading
import queue
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSlider, QFrame, QStackedWidget, QComboBox,
    QTextEdit, QListWidget, QListWidgetItem, QSplitter, QSizePolicy,
    QGraphicsDropShadowEffect, QCheckBox, QDoubleSpinBox, QSpinBox,
    QFileDialog, QMessageBox, QScrollArea, QLineEdit, QInputDialog
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation,
    QEasingCurve, QPoint, QRect, QSize, QObject, pyqtSlot,
    QVariantAnimation
)
from PyQt6.QtGui import (
    QColor, QPainter, QPen, QBrush, QLinearGradient, QRadialGradient,
    QFont, QPainterPath, QPixmap, QImage, QConicalGradient
)

try:
    import serial
    import serial.tools.list_ports
    SERIAL_OK = True
except ImportError:
    SERIAL_OK = False

try:
    import cv2
    import numpy as np
    CV_OK = True
except ImportError:
    CV_OK = False
    np = None

# ══════════════════════════════════════════════════
#  DESIGN TOKENS
# ══════════════════════════════════════════════════
BG       = "#080808"
BG_PANEL = "#0E0E0E"
BG_CARD  = "#131313"
BG_INPUT = "#1A1A1A"
ACCENT   = "#F5C400"
ACCENT2  = "#FFD700"
ACCENT_D = "#A88800"
TEXT     = "#F0F0F0"
TEXT_DIM = "#888888"
TEXT_MUT = "#3A3A3A"
BORDER   = "#222222"
SUCCESS  = "#3DFF8F"
DANGER   = "#FF4040"
WARNING  = "#FF9500"
AXIS_COL = ["#F5C400","#FF6B35","#4ECDC4","#A8E6CF","#FFD93D","#FF6B9D"]

STYLESHEET = f"""
QMainWindow, QWidget {{
    background: {BG};
    color: {TEXT};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
}}
QScrollBar:vertical {{
    background: {BG_PANEL}; width: 6px; border: none;
}}
QScrollBar::handle:vertical {{
    background: {ACCENT_D}; border-radius: 3px; min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: {BG_PANEL}; height: 6px; border: none;
}}
QScrollBar::handle:horizontal {{
    background: {ACCENT_D}; border-radius: 3px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QComboBox {{
    background: {BG_INPUT}; color: {ACCENT};
    border: 1px solid {BORDER}; border-radius: 4px; padding: 5px 10px;
}}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {BG_CARD}; color: {TEXT};
    border: 1px solid {ACCENT_D};
    selection-background-color: {ACCENT_D};
}}
QTextEdit {{
    background: {BG_INPUT}; color: {TEXT_DIM};
    border: 1px solid {BORDER}; border-radius: 4px;
    padding: 6px; font-family: 'Courier New'; font-size: 11px;
}}
QListWidget {{
    background: {BG_INPUT}; color: {TEXT};
    border: 1px solid {BORDER}; border-radius: 4px; outline: none;
}}
QListWidget::item {{ padding: 6px 10px; border-bottom: 1px solid {BORDER}; }}
QListWidget::item:selected {{ background: {ACCENT_D}; color: {BG}; }}
QListWidget::item:hover {{ background: #1E1E1E; }}
QCheckBox {{ color: {TEXT_DIM}; spacing: 8px; }}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1px solid {BORDER}; border-radius: 3px; background: {BG_INPUT};
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
QDoubleSpinBox, QSpinBox {{
    background: {BG_INPUT}; color: {ACCENT};
    border: 1px solid {BORDER}; border-radius: 4px; padding: 4px 8px;
}}
QLineEdit {{
    background: {BG_INPUT}; color: {ACCENT};
    border: 1px solid {BORDER}; border-radius: 4px; padding: 5px 10px;
    selection-background-color: {ACCENT_D};
}}
QSplitter::handle {{ background: {BORDER}; }}
QToolTip {{
    background: {BG_CARD}; color: {ACCENT};
    border: 1px solid {ACCENT_D}; padding: 4px 8px;
}}
"""


# ══════════════════════════════════════════════════
#  SPLASH SCREEN
# ══════════════════════════════════════════════════
class SplashScreen(QWidget):
    finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(620, 340)
        self._center()
        self._angle    = 0.0
        self._pulse    = 0.0
        self._progress = 0.0
        self._status   = "Инициализация..."

        fade = QPropertyAnimation(self, b"windowOpacity")
        fade.setDuration(500)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

        self._anim_timer = QTimer()
        self._anim_timer.timeout.connect(self._tick)
        self._anim_timer.start(16)

        self._step  = 0
        self._steps = [
            (12,  "Загрузка модулей..."),
            (28,  "Инициализация OpenCV..."),
            (45,  "Поиск Arduino устройств..."),
            (60,  "Загрузка профилей калибровки..."),
            (75,  "Инициализация видеопотока..."),
            (90,  "Подготовка интерфейса..."),
            (100, "Готов к работе!"),
        ]
        self._load_timer = QTimer()
        self._load_timer.timeout.connect(self._load_step)
        self._load_timer.start(380)

    def _center(self):
        scr = QApplication.primaryScreen().geometry()
        self.move((scr.width()-self.width())//2, (scr.height()-self.height())//2)

    def _tick(self):
        self._angle = (self._angle + 3.0) % 360
        self._pulse = (self._pulse + 0.06) % (2*math.pi)
        self.update()

    def _load_step(self):
        if self._step < len(self._steps):
            prog, status = self._steps[self._step]
            self._progress = prog / 100.0
            self._status   = status
            self._step    += 1
        else:
            self._load_timer.stop()
            fo = QPropertyAnimation(self, b"windowOpacity")
            fo.setDuration(400)
            fo.setStartValue(1.0)
            fo.setEndValue(0.0)
            fo.setEasingCurve(QEasingCurve.Type.InCubic)
            fo.finished.connect(self.finished.emit)
            fo.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()

        # Card bg
        p.setBrush(QBrush(QColor("#0C0C0C")))
        p.setPen(QPen(QColor(ACCENT), 1.5))
        p.drawRoundedRect(2, 2, W-4, H-4, 14, 14)

        # Grid
        p.setPen(QPen(QColor("#141414"), 1))
        for x in range(0, W, 30): p.drawLine(x, 0, x, H)
        for y in range(0, H, 30): p.drawLine(0, y, W, y)

        cx, cy = W//2, H//2 - 28

        # Glow rings
        for i in range(3):
            r = 68 + i*9 + 2*math.sin(self._pulse)
            p.setPen(QPen(QColor(245, 196, 0, 50 - i*14), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(int(cx-r), int(cy-r), int(r*2), int(r*2))

        # Spinning arcs
        for i in range(6):
            a = int((self._angle + i*60)*16)
            alpha = 255 - i*32
            pen = QPen(QColor(245, 196, 0, alpha), 3)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(cx-56, cy-56, 112, 112, a, int(40*16))

        # Inner fill
        rg = QRadialGradient(cx, cy, 38)
        rg.setColorAt(0, QColor("#1C1600"))
        rg.setColorAt(1, QColor("#0C0C0C"))
        p.setBrush(QBrush(rg))
        p.setPen(QPen(QColor(ACCENT_D), 1))
        p.drawEllipse(cx-38, cy-38, 76, 76)

        # Q·AI text
        p.setPen(QColor(ACCENT))
        p.setFont(QFont("Consolas", 12, QFont.Weight.Bold))
        p.drawText(QRect(cx-40, cy-11, 80, 22), Qt.AlignmentFlag.AlignCenter, "Q·AI")

        # Title
        p.setPen(QColor(TEXT))
        p.setFont(QFont("Consolas", 20, QFont.Weight.Bold))
        p.drawText(QRect(0, cy+52, W, 32), Qt.AlignmentFlag.AlignCenter, "QUALITY AI")

        p.setPen(QColor(TEXT_DIM))
        p.setFont(QFont("Consolas", 9))
        p.drawText(QRect(0, cy+84, W, 18), Qt.AlignmentFlag.AlignCenter,
                   "Robot Manipulator Control System  v2.0")

        # Progress bar
        bx, by, bw, bh = 60, H-62, W-120, 4
        p.setBrush(QBrush(QColor(BORDER)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(bx, by, bw, bh, 2, 2)
        fw = int(bw * self._progress)
        if fw > 0:
            g = QLinearGradient(bx, 0, bx+fw, 0)
            g.setColorAt(0, QColor(ACCENT_D))
            g.setColorAt(1, QColor(ACCENT2))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(bx, by, fw, bh, 2, 2)

        p.setPen(QColor(ACCENT))
        p.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        p.drawText(QRect(0, H-54, W, 16), Qt.AlignmentFlag.AlignCenter,
                   f"{int(self._progress*100)}%")

        p.setPen(QColor(TEXT_DIM))
        p.setFont(QFont("Consolas", 9))
        p.drawText(QRect(0, H-34, W, 16), Qt.AlignmentFlag.AlignCenter, self._status)
        p.end()


# ══════════════════════════════════════════════════
#  CUSTOM WIDGETS
# ══════════════════════════════════════════════════
class GlowButton(QPushButton):
    def __init__(self, text, accent=ACCENT, parent=None):
        super().__init__(text, parent)
        self._ac = QColor(accent)
        self._hv = 0.0
        self._pr = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(36)
        self.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self._anim = QVariantAnimation()
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(lambda _: self.update())

    def _animate(self, to):
        self._anim.stop()
        try: cur = float(self._anim.currentValue())
        except: cur = self._hv
        self._anim.setStartValue(cur)
        self._anim.setEndValue(to)
        self._anim.start()
        self._hv = to

    def enterEvent(self, e):
        self._animate(1.0); super().enterEvent(e)
    def leaveEvent(self, e):
        self._animate(0.0); super().leaveEvent(e)
    def mousePressEvent(self, e):
        self._pr = True; self.update(); super().mousePressEvent(e)
    def mouseReleaseEvent(self, e):
        self._pr = False; self.update(); super().mouseReleaseEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        try: t = float(self._anim.currentValue())
        except: t = self._hv
        if self._pr:
            bg, tc, bc = self._ac, QColor(BG), self._ac
        else:
            def lerp_c(a, b, t):
                return QColor(
                    int(a.red()   + (b.red()-a.red())*t),
                    int(a.green() + (b.green()-a.green())*t),
                    int(a.blue()  + (b.blue()-a.blue())*t),
                )
            bg = QColor(BG_CARD)
            tc = lerp_c(QColor(TEXT_DIM), self._ac, t)
            bc = lerp_c(QColor(BORDER),   self._ac, t)
        if t > 0.05:
            gl = QColor(self._ac); gl.setAlpha(int(35*t))
            p.setBrush(QBrush(gl)); p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(2, 2, W-4, H-4, 7, 7)
        p.setBrush(QBrush(bg))
        p.setPen(QPen(bc, 1.2))
        p.drawRoundedRect(1, 1, W-2, H-2, 6, 6)
        p.setPen(tc); p.setFont(self.font())
        p.drawText(QRect(0, 0, W, H), Qt.AlignmentFlag.AlignCenter, self.text())
        p.end()


class CardWidget(QFrame):
    def __init__(self, title="", subtitle="", parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"CardWidget{{background:{BG_CARD};border:1px solid {BORDER};border-radius:8px;}}")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        if title:
            hdr = QWidget()
            hdr.setStyleSheet(f"background:transparent;border-bottom:1px solid {BORDER};")
            hl = QHBoxLayout(hdr)
            hl.setContentsMargins(14, 8, 14, 8)
            bar = QFrame(); bar.setFixedSize(3, 26)
            bar.setStyleSheet(f"background:{ACCENT};border-radius:1px;")
            hl.addWidget(bar); hl.addSpacing(10)
            tv = QVBoxLayout()
            t1 = QLabel(title)
            t1.setStyleSheet(f"color:{ACCENT};font-weight:bold;font-size:11px;border:none;")
            tv.addWidget(t1)
            if subtitle:
                t2 = QLabel(subtitle)
                t2.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;border:none;")
                tv.addWidget(t2)
            hl.addLayout(tv); hl.addStretch()
            root.addWidget(hdr)
        self._bl = QVBoxLayout()
        self._bl.setContentsMargins(12, 8, 12, 12)
        body_w = QWidget(); body_w.setStyleSheet("background:transparent;")
        body_w.setLayout(self._bl)
        root.addWidget(body_w)

    def body(self): return self._bl


class NavButton(QPushButton):
    def __init__(self, icon_t, label, parent=None):
        super().__init__(parent)
        self.icon_t = icon_t; self.label_t = label
        self.setFixedHeight(50)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        active = self.isChecked(); hover = self.underMouse()
        if active:
            p.fillRect(0, 0, W, H, QColor("#171200"))
            p.fillRect(0, 0, 3, H, QColor(ACCENT))
            ic = tc = QColor(ACCENT)
        elif hover:
            p.fillRect(0, 0, W, H, QColor("#111111"))
            ic = tc = QColor(TEXT)
        else:
            ic = tc = QColor(TEXT_DIM)
        p.setPen(ic); p.setFont(QFont("Consolas", 13))
        p.drawText(QRect(12, 0, 30, H), Qt.AlignmentFlag.AlignCenter, self.icon_t)
        p.setPen(tc)
        p.setFont(QFont("Consolas", 9, QFont.Weight.Bold if active else QFont.Weight.Normal))
        p.drawText(QRect(46, 0, W-50, H), Qt.AlignmentFlag.AlignVCenter, self.label_t)
        p.end()


class AxisSlider(QWidget):
    valueChanged = pyqtSignal(int, float)
    def __init__(self, idx, label, parent=None):
        super().__init__(parent)
        self.idx = idx
        col = AXIS_COL[idx % 6]
        lo = QVBoxLayout(self); lo.setContentsMargins(8,5,8,5); lo.setSpacing(3)
        hdr = QHBoxLayout()
        dot = QLabel("●"); dot.setStyleSheet(f"color:{col};font-size:8px;")
        hdr.addWidget(dot)
        lbl = QLabel(label); lbl.setStyleSheet(f"color:{col};font-weight:bold;font-size:10px;")
        hdr.addWidget(lbl); hdr.addStretch()
        self.val_lbl = QLabel("90°")
        self.val_lbl.setStyleSheet(f"color:{ACCENT};font-weight:bold;font-size:13px;")
        hdr.addWidget(self.val_lbl); lo.addLayout(hdr)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 180); self.slider.setValue(90)
        self.slider.setStyleSheet(f"""
            QSlider::groove:horizontal{{height:4px;background:{BG_INPUT};border-radius:2px;}}
            QSlider::handle:horizontal{{background:{col};border:2px solid {BG};
                width:16px;height:16px;margin:-6px 0;border-radius:8px;}}
            QSlider::sub-page:horizontal{{background:{col};border-radius:2px;}}
        """)
        self.slider.valueChanged.connect(self._chg); lo.addWidget(self.slider)
        rl = QHBoxLayout()
        for t in ["0°","90°","180°"]:
            lb = QLabel(t); lb.setStyleSheet(f"color:{TEXT_MUT};font-size:8px;")
            rl.addWidget(lb)
            if t != "180°": rl.addStretch()
        lo.addLayout(rl)
        self.setStyleSheet(f"background:{BG_CARD};border-radius:6px;")
    def _chg(self, v):
        self.val_lbl.setText(f"{v}°"); self.valueChanged.emit(self.idx, float(v))
    def set_value(self, v): self.slider.setValue(int(v))
    def get_value(self): return float(self.slider.value())


class ArmVisualizer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.angles = [90.0]*6
        self.setMinimumHeight(260)
        self.setStyleSheet(f"background:#050505;border-radius:6px;")
        t = QTimer(self); t.timeout.connect(self.update); t.start(40)
        self._t = 0.0
    def _tick(self): self._t += 0.025; self.update()
    def set_angles(self, a): self.angles = list(a); self.update()
    def paintEvent(self, _):
        self._t += 0.025
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        p.fillRect(0, 0, W, H, QColor("#050505"))
        p.setPen(QPen(QColor("#0E0E0E"), 1))
        for x in range(0, W, 32): p.drawLine(x, 0, x, H)
        for y in range(0, H, 32): p.drawLine(0, y, W, y)
        fy = H - 36
        p.setPen(QPen(QColor(BORDER), 1)); p.drawLine(0, fy, W, fy)
        cx, cy = W//2, fy
        SEG = [52, 68, 58, 44, 34, 18]
        rg = QRadialGradient(cx, cy, 22)
        rg.setColorAt(0, QColor("#1A1600")); rg.setColorAt(1, QColor("#0A0A0A"))
        p.setBrush(QBrush(rg)); p.setPen(QPen(QColor(ACCENT), 1.5))
        p.drawEllipse(cx-22, cy-8, 44, 16); p.drawEllipse(cx-12, cy-12, 24, 24)
        px_, py_ = float(cx), float(cy)
        total = -90.0
        for i, (ang, slen) in enumerate(zip(self.angles[:5], SEG[:5])):
            total += ang - 90.0
            rad = math.radians(total)
            nx, ny = px_ + slen*math.cos(rad), py_ + slen*math.sin(rad)
            col = QColor(AXIS_COL[i])
            sp = QPen(QColor(0,0,0,70), 7); sp.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(sp); p.drawLine(int(px_)+2, int(py_)+2, int(nx)+2, int(ny)+2)
            bp = QPen(col, 5); bp.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(bp); p.drawLine(int(px_), int(py_), int(nx), int(ny))
            jg = QRadialGradient(nx, ny, 8)
            jg.setColorAt(0, col); jg.setColorAt(1, QColor("#0A0A0A"))
            p.setBrush(QBrush(jg)); p.setPen(QPen(col, 1.5))
            p.drawEllipse(int(nx)-6, int(ny)-6, 12, 12)
            px_, py_ = nx, ny
        rad_end = math.radians(total)
        grip = self.angles[5]/180.0
        for side in [-1, 1]:
            gx = px_ + 12*math.cos(rad_end + side*math.pi/4*grip)
            gy = py_ + 12*math.sin(rad_end + side*math.pi/4*grip)
            p.setPen(QPen(QColor(ACCENT), 3))
            p.drawLine(int(px_), int(py_), int(gx), int(gy))
        pulse = 3.0*abs(math.sin(self._t*2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(245,196,0,100), 1))
        p.drawEllipse(int(px_-10-pulse), int(py_-10-pulse),
                      int(20+pulse*2), int(20+pulse*2))
        p.setPen(QColor(TEXT_DIM)); p.setFont(QFont("Consolas", 8))
        p.drawText(8, H-6, f"TCP  X:{int(px_-cx):+d}  Y:{int(cy-py_):+d} px")
        p.end()


# ══════════════════════════════════════════════════
#  CAMERA THREAD
# ══════════════════════════════════════════════════
class CameraThread(QThread):
    frame_ready = pyqtSignal(QImage, dict)
    status      = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self._running   = False
        self._index     = 0
        self.detection  = True
        self.show_meas  = True
        self.cal_mode   = "auto"
        self.cal_ref_mm = 50.0
        self.cal_px_mm  = 5.0

    @staticmethod
    def scan(max_idx=10):
        """
        Robust camera scanning with multiple backends.
        Returns: [(index, label, backend_name), ...]
        """
        if not CV_OK:
            return [(0, "Demo (нет OpenCV)", "demo")]

        found = []
        is_win = sys.platform == "win32"

        # Try multiple backends in order of reliability
        backends = []
        if is_win:
            backends = [
                ("MSMF", cv2.CAP_MSMF),      # Microsoft Media Foundation
                ("DSHOW", cv2.CAP_DSHOW),    # DirectShow
                ("ANY", cv2.CAP_ANY),        # Auto-detect
            ]
        else:
            backends = [
                ("V4L2", cv2.CAP_V4L2),      # Video4Linux2 (Linux)
                ("ANY", cv2.CAP_ANY),        # Auto-detect
            ]

        print(f"[CameraThread] Scanning cameras 0-{max_idx-1}...")

        for i in range(max_idx):
            for backend_name, backend_flag in backends:
                try:
                    print(f"  [{i}] Trying {backend_name}...")
                    cap = cv2.VideoCapture(i, backend_flag)

                    if not cap.isOpened():
                        cap.release()
                        continue

                    # Actually try to read a frame to verify it works
                    ret, frame = cap.read()
                    if not ret:
                        cap.release()
                        continue

                    # Success! Get camera info
                    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = int(cap.get(cv2.CAP_PROP_FPS))

                    label = f"Камера {i}  [{w}×{h} @ {fps}fps]  ({backend_name})"
                    found.append((i, label, backend_name))
                    print(f"  ✓ Found: {label}")

                    cap.release()
                    break  # Found with this backend, don't try others for this index

                except Exception as e:
                    print(f"  ✗ [{i}] {backend_name} error: {e}")
                    continue

        print(f"[CameraThread] Scan complete. Found {len(found)} camera(s)")

        # If nothing found, return helpful message
        if not found:
            return [(0, "Камеры не найдены — проверьте USB-подключение", "none")]

        return found

    def start_camera(self, idx, backend_hint=None):
        """
        Start camera with optional backend hint from scan.
        backend_hint: 'MSMF', 'DSHOW', 'V4L2', 'ANY', or None
        """
        self._index = idx
        self._backend_hint = backend_hint
        self._running = True
        self.start()

    def stop_camera(self):
        self._running = False; self.wait(1200)

    def run(self):
        if not CV_OK:
            self._demo_run()
            return

        is_win = sys.platform == "win32"

        # Build list of backends to try
        backends_to_try = []

        # If we have a hint from scanning, try it first
        if hasattr(self, '_backend_hint') and self._backend_hint:
            backend_map = {
                'MSMF': cv2.CAP_MSMF,
                'DSHOW': cv2.CAP_DSHOW,
                'V4L2': cv2.CAP_V4L2,
                'ANY': cv2.CAP_ANY,
            }
            if self._backend_hint in backend_map:
                backends_to_try.append((self._backend_hint, backend_map[self._backend_hint]))

        # Add fallback backends
        if is_win:
            for name, flag in [('MSMF', cv2.CAP_MSMF), ('DSHOW', cv2.CAP_DSHOW), ('ANY', cv2.CAP_ANY)]:
                if (name, flag) not in backends_to_try:
                    backends_to_try.append((name, flag))
        else:
            for name, flag in [('V4L2', cv2.CAP_V4L2), ('ANY', cv2.CAP_ANY)]:
                if (name, flag) not in backends_to_try:
                    backends_to_try.append((name, flag))

        # Try to open camera with each backend
        cap = None
        used_backend = None

        for backend_name, backend_flag in backends_to_try:
            try:
                print(f"[CameraThread] Trying to open camera {self._index} with {backend_name}...")
                cap = cv2.VideoCapture(self._index, backend_flag)

                if not cap.isOpened():
                    print(f"  ✗ {backend_name}: not opened")
                    cap.release()
                    continue

                # Try to read a frame to verify
                ret, test_frame = cap.read()
                if not ret:
                    print(f"  ✗ {backend_name}: opened but can't read frame")
                    cap.release()
                    continue

                # Success!
                used_backend = backend_name
                print(f"  ✓ {backend_name}: Success!")
                break

            except Exception as e:
                print(f"  ✗ {backend_name}: Exception: {e}")
                if cap:
                    cap.release()
                continue

        # If nothing worked, fail
        if cap is None or not cap.isOpened():
            self.status.emit(f"Камера {self._index} не найдена после попыток всех бэкендов", "err")
            return

        # Configure camera for best performance
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimal buffer = less lag

        fw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        fh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))

        self.status.emit(
            f"Камера {self._index} запущена [{fw}×{fh}@{fps}fps] ({used_backend})",
            "ok"
        )

        frame_count = 0
        last_fps_time = time.time()

        while self._running:
            if not cap.isOpened():
                print("[CameraThread] Camera disconnected!")
                break

            ret, frame = cap.read()
            if not ret:
                print("[CameraThread] Failed to read frame")
                time.sleep(0.01)
                continue

            # Discard buffered frames to reduce lag
            cap.grab()

            # Process frame
            result, meas = self._process(frame)

            # Convert to QImage
            rh, rw = result.shape[:2]
            rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
            qi = QImage(rgb.data, rw, rh, rw*3, QImage.Format.Format_RGB888).copy()

            # Emit to UI
            self.frame_ready.emit(qi, meas)

            frame_count += 1

            # Debug: print FPS every 2 seconds
            if time.time() - last_fps_time > 2.0:
                fps_actual = frame_count / (time.time() - last_fps_time)
                print(f"[CameraThread] FPS: {fps_actual:.1f}")
                frame_count = 0
                last_fps_time = time.time()

        cap.release()
        print("[CameraThread] Camera capture stopped")

    def _process(self, frame):
        if not self.detection:
            return frame, {}
        fh, fw = frame.shape[:2]
        scale  = 0.5
        small  = cv2.resize(frame, None, fx=scale, fy=scale)
        gray   = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        blur   = cv2.GaussianBlur(gray, (5,5), 0)
        # Adaptive threshold + Canny combined
        thr = cv2.adaptiveThreshold(blur, 255,
              cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 4)
        edg = cv2.Canny(blur, 30, 100)
        cmb = cv2.bitwise_or(thr, edg)
        ker = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
        cmb = cv2.morphologyEx(cmb, cv2.MORPH_CLOSE, ker)
        cnts, _ = cv2.findContours(cmb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return frame, {}
        cnt = max(cnts, key=cv2.contourArea)
        if cv2.contourArea(cnt) < 180:
            return frame, {}
        cnt_f = (cnt / scale).astype(np.int32)
        x, y, bw, bh = cv2.boundingRect(cnt_f)
        # Calibration
        ref_px = max(bw, bh)
        px_mm  = (ref_px / self.cal_ref_mm) if (self.cal_mode=="auto" and ref_px>0) else self.cal_px_mm
        px_mm  = max(px_mm, 0.1)
        w_mm   = round(bw / px_mm, 1)
        h_mm   = round(bh / px_mm, 1)
        area_mm2 = round((cv2.contourArea(cnt_f)) / (px_mm**2), 1)
        meas = {"w_mm": w_mm, "h_mm": h_mm, "area_mm2": area_mm2,
                "px_per_mm": round(px_mm,2), "x": x, "y": y}
        res = frame.copy()
        # Contour (cyan)
        cv2.drawContours(res, [cnt_f], -1, (0,210,255), 2)
        # Hull (yellow)
        hull = cv2.convexHull(cnt_f)
        cv2.drawContours(res, [hull], -1, (245,196,0), 1)
        # Bounding box
        cv2.rectangle(res, (x,y), (x+bw,y+bh), (245,196,0), 1)
        # Corner brackets
        cl = 14
        for cx_,cy_,dx,dy in [(x,y,1,1),(x+bw,y,-1,1),(x,y+bh,1,-1),(x+bw,y+bh,-1,-1)]:
            cv2.line(res,(cx_,cy_),(cx_+dx*cl,cy_),(245,196,0),2)
            cv2.line(res,(cx_,cy_),(cx_,cy_+dy*cl),(245,196,0),2)
        # Width label
        my = max(y-16, 12)
        cv2.arrowedLine(res,(x,my),(x+bw,my),(245,196,0),1,tipLength=0.05)
        cv2.arrowedLine(res,(x+bw,my),(x,my),(245,196,0),1,tipLength=0.05)
        lw_t = f"{w_mm:.1f} mm"
        (tw,th),_ = cv2.getTextSize(lw_t, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        lx = x+(bw-tw)//2
        cv2.rectangle(res,(lx-3,my-th-3),(lx+tw+3,my+2),(12,12,12),-1)
        cv2.putText(res,lw_t,(lx,my),cv2.FONT_HERSHEY_SIMPLEX,0.48,(245,196,0),1)
        # Height label
        mx = x+bw+16
        cv2.arrowedLine(res,(mx,y),(mx,y+bh),(245,196,0),1,tipLength=0.05)
        cv2.arrowedLine(res,(mx,y+bh),(mx,y),(245,196,0),1,tipLength=0.05)
        lh_t = f"{h_mm:.1f} mm"
        (tw2,th2),_ = cv2.getTextSize(lh_t, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        ly = y+(bh+th2)//2
        cv2.rectangle(res,(mx+2,ly-th2-2),(mx+tw2+8,ly+4),(12,12,12),-1)
        cv2.putText(res,lh_t,(mx+4,ly),cv2.FONT_HERSHEY_SIMPLEX,0.48,(245,196,0),1)
        # Center cross
        ccx,ccy = x+bw//2, y+bh//2
        cv2.line(res,(ccx-10,ccy),(ccx+10,ccy),(0,255,180),1)
        cv2.line(res,(ccx,ccy-10),(ccx,ccy+10),(0,255,180),1)
        # HUD
        cv2.rectangle(res,(0,0),(fw,22),(8,8,8),-1)
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        cv2.putText(res,f"Quality AI Vision  |  {ts}  |  {px_mm:.2f}px/mm",
                    (8,15),cv2.FONT_HERSHEY_SIMPLEX,0.42,(245,196,0),1)
        return res, meas

    def _demo_run(self):
        t = 0.0
        while self._running:
            w, h = 640, 400
            frame = np.zeros((h,w,3), dtype=np.uint8) if np else None
            if frame is None: time.sleep(0.1); continue
            for x in range(0,w,40): cv2.line(frame,(x,0),(x,h),(14,14,14),1)
            for y in range(0,h,40): cv2.line(frame,(0,y),(w,y),(14,14,14),1)
            bx=int(w/2-80+28*math.sin(t*0.6)); by=int(h/2-60+18*math.cos(t*0.4))
            bw2,bh2=160,120
            cv2.rectangle(frame,(bx,by),(bx+bw2,by+bh2),(245,196,0),2)
            for cx_,cy_,dx,dy in [(bx,by,1,1),(bx+bw2,by,-1,1),
                                   (bx,by+bh2,1,-1),(bx+bw2,by+bh2,-1,-1)]:
                cv2.line(frame,(cx_,cy_),(cx_+dx*11,cy_),(245,196,0),2)
                cv2.line(frame,(cx_,cy_),(cx_,cy_+dy*11),(245,196,0),2)
            cv2.putText(frame,"32.0 mm",(bx+bw2//2-26,by-8),
                        cv2.FONT_HERSHEY_SIMPLEX,0.45,(245,196,0),1)
            cv2.putText(frame,"24.0 mm",(bx+bw2+6,by+bh2//2),
                        cv2.FONT_HERSHEY_SIMPLEX,0.45,(245,196,0),1)
            cv2.rectangle(frame,(0,0),(w,22),(8,8,8),-1)
            ts=datetime.now().strftime("%H:%M:%S.%f")[:-3]
            cv2.putText(frame,f"DEMO  |  Quality AI  |  {ts}",
                        (8,15),cv2.FONT_HERSHEY_SIMPLEX,0.42,(245,196,0),1)
            rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
            qi=QImage(rgb.data,w,h,w*3,QImage.Format.Format_RGB888).copy()
            self.frame_ready.emit(qi,{"w_mm":32.0,"h_mm":24.0,"area_mm2":768.0,
                                       "px_per_mm":5.0,"x":bx,"y":by})
            t+=0.04; time.sleep(0.030)


# ══════════════════════════════════════════════════
#  CAMERA VIEW
# ══════════════════════════════════════════════════
class CameraView(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"background:#050505;border-radius:6px;")
        self.setMinimumSize(420, 280)
        self._draw_idle()
    def _draw_idle(self):
        pm = QPixmap(640, 380); pm.fill(QColor("#050505"))
        p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W,H = pm.width(),pm.height()
        p.setPen(QPen(QColor("#111111"),1))
        for x in range(0,W,40): p.drawLine(x,0,x,H)
        for y in range(0,H,40): p.drawLine(0,y,W,y)
        p.setPen(QPen(QColor(ACCENT_D),1))
        p.drawLine(W//2-20,H//2,W//2+20,H//2)
        p.drawLine(W//2,H//2-20,W//2,H//2+20)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(ACCENT),1))
        p.drawEllipse(W//2-5,H//2-5,10,10)
        p.setPen(QColor(TEXT_MUT)); p.setFont(QFont("Consolas",12,QFont.Weight.Bold))
        p.drawText(QRect(0,H//2+28,W,26),Qt.AlignmentFlag.AlignCenter,"КАМЕРА НЕ АКТИВНА")
        p.setFont(QFont("Consolas",9))
        p.drawText(QRect(0,H//2+58,W,18),Qt.AlignmentFlag.AlignCenter,
                   "СКАНИРОВАТЬ  →  Выбрать  →  ЗАПУСТИТЬ")
        p.end(); self.setPixmap(pm)
    def update_frame(self, qi: QImage):
        pm = QPixmap.fromImage(qi).scaled(
            self.width(), self.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        self.setPixmap(pm)


# ══════════════════════════════════════════════════
#  ARDUINO MANAGER
# ══════════════════════════════════════════════════
class ArduinoManager:
    KNOWN_VIDS = {0x2341,0x1A86,0x0403,0x10C4,0x067B}
    def __init__(self):
        self.ser = None; self.connected = False
        self._lock = threading.Lock()
    @staticmethod
    def scan():
        if not SERIAL_OK:
            return [("DEMO","Demo mode (нет pyserial)",True)]
        ports = serial.tools.list_ports.comports()
        res = []
        for p in ports:
            is_a = (bool(p.vid and p.vid in ArduinoManager.KNOWN_VIDS) or
                    any(k in (p.description or "").lower()
                        for k in ["arduino","ch340","ftdi","cp210","prolific","usb serial"]))
            res.append((p.device, f"{p.device}  —  {p.description or 'Unknown'}", is_a))
        res.sort(key=lambda x: not x[2]); return res
    def connect(self, port, baud=115200):
        if not SERIAL_OK:
            self.connected=True; return True,"Demo mode"
        try:
            if self.ser and self.ser.is_open: self.ser.close()
            self.ser = serial.Serial(port, baud, timeout=1)
            self.connected=True; return True,f"Подключено: {port} @ {baud}"
        except Exception as e:
            return False,str(e)
    def disconnect(self):
        if self.ser and self.ser.is_open: self.ser.close()
        self.connected=False
    def send(self, cmd):
        if not self.connected: return False
        if not SERIAL_OK or not self.ser: return True
        with self._lock:
            try: self.ser.write((cmd+"\n").encode()); return True
            except: self.connected=False; return False
    def send_axis(self,i,a): return self.send(f"AXIS:{i}:{int(a)}")
    def send_all(self,a):    return self.send("MOVE:"+":".join(str(int(x)) for x in a))
    def home(self):          return self.send("HOME")
    def stop(self):          return self.send("STOP")


# ══════════════════════════════════════════════════
#  SCENARIO ENGINE
# ══════════════════════════════════════════════════
class ScenarioEngine(QObject):
    step_started = pyqtSignal(int, str)
    finished     = pyqtSignal()
    def __init__(self, arduino):
        super().__init__(); self.arduino=arduino
        self.scenarios={}; self._stop=False
    def create(self,name):
        if name not in self.scenarios:
            self.scenarios[name]={"name":name,"steps":[],"created":datetime.now().isoformat()}
    def add_step(self,name,stype,params):
        s=self.scenarios.get(name)
        if s: s["steps"].append({"type":stype,"params":params})
    def remove_step(self,name,idx):
        s=self.scenarios.get(name)
        if s and 0<=idx<len(s["steps"]): s["steps"].pop(idx)
    def run(self,name):
        self._stop=False
        threading.Thread(target=self._exec,args=(name,),daemon=True).start()
    def stop(self): self._stop=True
    def _exec(self,name):
        s=self.scenarios.get(name)
        if not s: return
        for i,step in enumerate(s["steps"]):
            if self._stop: break
            self.step_started.emit(i,step["type"])
            t,p=step["type"],step["params"]
            if t=="move": self.arduino.send_all(p.get("angles",[90]*6)); time.sleep(p.get("duration",1.0))
            elif t=="delay": time.sleep(p.get("seconds",1.0))
            elif t=="home": self.arduino.home(); time.sleep(2.0)
            elif t=="stop": self.arduino.stop()
        self.finished.emit()
    def save(self,path):
        with open(path,"w",encoding="utf-8") as f: json.dump(self.scenarios,f,indent=2,ensure_ascii=False)
    def load(self,path):
        with open(path,"r",encoding="utf-8") as f: self.scenarios=json.load(f)


# ══════════════════════════════════════════════════
#  LOGO WIDGET
# ══════════════════════════════════════════════════
class LogoWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedSize(40,40)
        self._a=0.0; self._t=0.0
        QTimer(self).timeout.connect(self._tick) or None
        t=QTimer(self); t.timeout.connect(self._tick); t.start(32)
    def _tick(self): self._a=(self._a+3.0)%360; self._t+=0.06; self.update()
    def paintEvent(self,_):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx,cy,r=20,20,16
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(ACCENT_D),1))
        p.drawEllipse(cx-r,cy-r,r*2,r*2)
        for i in range(6):
            ang=self._a+i*60; al=255-i*33
            pen=QPen(QColor(245,196,0,al),2); pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(cx-r,cy-r,r*2,r*2,int(ang*16),int(36*16))
        pulse=1.5*abs(math.sin(self._t))
        rg=QRadialGradient(cx,cy,7+pulse)
        rg.setColorAt(0,QColor(ACCENT)); rg.setColorAt(1,QColor(0,0,0,0))
        p.setBrush(QBrush(rg)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(int(cx-7-pulse),int(cy-7-pulse),int(14+pulse*2),int(14+pulse*2))
        p.end()


# ══════════════════════════════════════════════════
#  STATUS BAR
# ══════════════════════════════════════════════════
class StatusBar(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent); self.setFixedHeight(28)
        self.setStyleSheet(f"background:{BG_PANEL};border-top:1px solid {BORDER};")
        lo=QHBoxLayout(self); lo.setContentsMargins(12,0,12,0)
        self._dot=QLabel("●"); self._dot.setStyleSheet(f"color:{DANGER};font-size:9px;")
        lo.addWidget(self._dot)
        self._conn=QLabel("Отключено")
        self._conn.setStyleSheet(f"color:{TEXT_DIM};font-size:10px;")
        lo.addWidget(self._conn)
        sep=QFrame(); sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet(f"color:{BORDER};"); lo.addWidget(sep)
        self._status=QLabel("Готов")
        self._status.setStyleSheet(f"color:{TEXT_DIM};font-size:10px;")
        lo.addWidget(self._status); lo.addStretch()
        self._cam=QLabel(""); self._cam.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;")
        lo.addWidget(self._cam)
        sep2=QFrame(); sep2.setFrameShape(QFrame.Shape.VLine)
        sep2.setStyleSheet(f"color:{BORDER};"); lo.addWidget(sep2)
        self._time=QLabel(); self._time.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;")
        lo.addWidget(self._time)
        t=QTimer(self); t.timeout.connect(self._tick); t.start(1000); self._tick()
    def _tick(self): self._time.setText(datetime.now().strftime("%d.%m.%Y  %H:%M:%S"))
    def set_conn(self,ok,txt=""):
        c=SUCCESS if ok else DANGER
        self._dot.setStyleSheet(f"color:{c};font-size:9px;")
        self._conn.setStyleSheet(f"color:{c};font-size:10px;")
        self._conn.setText(txt or ("Подключено" if ok else "Отключено"))
    def set_status(self,txt,lvl="info"):
        c={"info":TEXT_DIM,"ok":SUCCESS,"warn":WARNING,"err":DANGER}.get(lvl,TEXT_DIM)
        self._status.setStyleSheet(f"color:{c};font-size:10px;")
        self._status.setText(txt)
    def set_cam(self,txt): self._cam.setText(txt)


# ══════════════════════════════════════════════════
#  MAIN WINDOW
# ══════════════════════════════════════════════════
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Quality AI  —  Robot Manipulator Control System")
        self.setMinimumSize(1280, 800); self.resize(1440, 900)
        self.setStyleSheet(STYLESHEET)
        self.arduino  = ArduinoManager()
        self._cam     = CameraThread()
        self._cam.frame_ready.connect(self._on_frame)
        self._cam.status.connect(self._on_cam_status)
        self.scenes   = ScenarioEngine(self.arduino)
        self.scenes.step_started.connect(self._on_step)
        self.scenes.finished.connect(self._on_done)
        self._axes    = [90.0]*6
        self._build()

    def _build(self):
        c=QWidget(); self.setCentralWidget(c)
        root=QVBoxLayout(c); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        root.addWidget(self._topbar())
        body=QHBoxLayout(); body.setContentsMargins(0,0,0,0); body.setSpacing(0)
        body.addWidget(self._sidebar())
        self._stack=QStackedWidget()
        self._stack.addWidget(self._page_control())
        self._stack.addWidget(self._page_camera())
        self._stack.addWidget(self._page_scenarios())
        self._stack.addWidget(self._page_settings())
        body.addWidget(self._stack,1)
        root.addLayout(body,1)
        self._sb=StatusBar(); root.addWidget(self._sb)
        self._goto(0)

    # ── TOP BAR ─────────────────────────
    def _topbar(self):
        bar=QWidget(); bar.setFixedHeight(60)
        bar.setStyleSheet(f"background:{BG_PANEL};border-bottom:1px solid {BORDER};")
        lo=QHBoxLayout(bar); lo.setContentsMargins(18,0,18,0)
        lw=QWidget(); ll=QHBoxLayout(lw); ll.setContentsMargins(0,0,0,0); ll.setSpacing(10)
        self._logo=LogoWidget(); ll.addWidget(self._logo)
        tv=QVBoxLayout()
        t1=QLabel("QUALITY AI"); t1.setStyleSheet(f"color:{ACCENT};font-size:17px;font-weight:bold;")
        t2=QLabel("Robot Manipulator Control System"); t2.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;")
        tv.addWidget(t1); tv.addWidget(t2); ll.addLayout(tv)
        lo.addWidget(lw); lo.addStretch()
        for txt,cb,col in [("⌂  ДОМОЙ",self._home,ACCENT_D),("⬛  СТОП",self._estop,DANGER)]:
            b=GlowButton(txt,col); b.setFixedSize(128,36); b.clicked.connect(cb); lo.addWidget(b); lo.addSpacing(6)
        return bar

    # ── SIDEBAR ─────────────────────────
    def _sidebar(self):
        s=QWidget(); s.setFixedWidth(178)
        s.setStyleSheet(f"background:{BG_PANEL};border-right:1px solid {BORDER};")
        lo=QVBoxLayout(s); lo.setContentsMargins(0,14,0,14); lo.setSpacing(2)
        self._nav=[]
        for i,(ic,lb) in enumerate([("⟳","УПРАВЛЕНИЕ"),("◉","КАМЕРА"),("▶","СЦЕНАРИИ"),("⚙","НАСТРОЙКИ")]):
            b=NavButton(ic,lb); b.clicked.connect(lambda _,x=i: self._goto(x))
            lo.addWidget(b); self._nav.append(b)
        lo.addStretch()
        v=QLabel("v2.0  PyQt6"); v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.setStyleSheet(f"color:{TEXT_MUT};font-size:8px;"); lo.addWidget(v)
        return s

    def _goto(self, idx):
        self._stack.setCurrentIndex(idx)
        for i,b in enumerate(self._nav): b.setActive(i==idx)

    # ── PAGE: CONTROL ───────────────────
    def _page_control(self):
        page=QWidget(); lo=QHBoxLayout(page); lo.setContentsMargins(14,14,14,14); lo.setSpacing(10)
        left=QWidget(); left.setFixedWidth(396); ll=QVBoxLayout(left); ll.setContentsMargins(0,0,0,0); ll.setSpacing(6)
        ac=CardWidget("УПРАВЛЕНИЕ ОСЯМИ","6-Axis Servo Control")
        self._sliders=[]
        for i,n in enumerate(["Ось 1 — Основание","Ось 2 — Плечо","Ось 3 — Локоть",
                               "Ось 4 — Запястье R","Ось 5 — Запястье P","Ось 6 — Захват"]):
            sl=AxisSlider(i,n); sl.valueChanged.connect(self._axis_chg)
            ac.body().addWidget(sl); self._sliders.append(sl)
        ll.addWidget(ac)
        br=QHBoxLayout()
        for t,cb,c in [("⌂ ДОМОЙ",self._home,ACCENT_D),("▶ ОТПРАВИТЬ",self._send_all,ACCENT),
                        ("⊡ ЗАХВАТ",self._grip,AXIS_COL[5])]:
            b=GlowButton(t,c); b.clicked.connect(cb); br.addWidget(b)
        ll.addLayout(br); lo.addWidget(left)
        right=QWidget(); rl=QVBoxLayout(right); rl.setContentsMargins(0,0,0,0); rl.setSpacing(8)
        vc=CardWidget("ВИЗУАЛИЗАТОР","Real-time Arm Pose")
        self._viz=ArmVisualizer(); vc.body().addWidget(self._viz); rl.addWidget(vc,2)
        lc=CardWidget("ЛОГ КОМАНД","Serial Monitor")
        self._log=QTextEdit(); self._log.setReadOnly(True); self._log.setMaximumHeight(120)
        lc.body().addWidget(self._log); rl.addWidget(lc)
        lo.addWidget(right,1); return page

    # ── PAGE: CAMERA ────────────────────
    def _page_camera(self):
        page=QWidget(); lo=QHBoxLayout(page); lo.setContentsMargins(14,14,14,14); lo.setSpacing(10)
        left=QWidget(); left.setFixedWidth(264); ll=QVBoxLayout(left); ll.setContentsMargins(0,0,0,0); ll.setSpacing(8)
        # Camera card
        cc=CardWidget("КАМЕРА","USB Vision Module"); b=cc.body()
        sb=GlowButton("⟳  СКАНИРОВАТЬ"); sb.clicked.connect(self._scan_cams); b.addWidget(sb)
        self._clbl=QLabel("Нажмите сканировать"); self._clbl.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;"); b.addWidget(self._clbl)
        b.addWidget(QLabel("Выбрать камеру:"))
        self._ccmb=QComboBox(); self._ccmb.addItem("— сканируйте —"); b.addWidget(self._ccmb)
        stb=GlowButton("▶  ЗАПУСТИТЬ",SUCCESS); stb.clicked.connect(self._start_cam); b.addWidget(stb)
        spb=GlowButton("■  ОСТАНОВИТЬ",DANGER); spb.clicked.connect(self._stop_cam); b.addWidget(spb)
        self._cstat=QLabel("Камера не запущена"); self._cstat.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;"); b.addWidget(self._cstat)
        ll.addWidget(cc)
        # Vision card
        vc=CardWidget("ДЕТЕКЦИЯ","Contour + Measurement"); bv=vc.body()
        self._det_cb=QCheckBox("Обнаружение контуров"); self._det_cb.setChecked(True)
        self._det_cb.toggled.connect(self._upd_vision); bv.addWidget(self._det_cb)
        self._ms_cb=QCheckBox("Показывать размеры"); self._ms_cb.setChecked(True)
        self._ms_cb.toggled.connect(self._upd_vision); bv.addWidget(self._ms_cb)
        bv.addSpacing(4)
        self._auto_cb=QCheckBox("Авто-калибровка (расстояние)"); self._auto_cb.setChecked(True)
        self._auto_cb.toggled.connect(self._upd_vision); bv.addWidget(self._auto_cb)
        rr=QHBoxLayout(); rr.addWidget(QLabel("Эталон (мм):"))
        self._ref_sp=QDoubleSpinBox(); self._ref_sp.setRange(1,9999); self._ref_sp.setValue(50); self._ref_sp.setDecimals(1)
        self._ref_sp.valueChanged.connect(self._upd_vision); rr.addWidget(self._ref_sp); bv.addLayout(rr)
        mr=QHBoxLayout(); mr.addWidget(QLabel("Ручная (px/мм):"))
        self._cal_sp=QDoubleSpinBox(); self._cal_sp.setRange(0.1,200); self._cal_sp.setValue(5.0); self._cal_sp.setDecimals(2)
        self._cal_sp.valueChanged.connect(self._upd_vision); mr.addWidget(self._cal_sp); bv.addLayout(mr)
        ll.addWidget(vc)
        # Meas card
        mc=CardWidget("ИЗМЕРЕНИЯ","Last Detection"); bm=mc.body()
        self._mlbls={}
        for k,lbl in [("w_mm","Ширина"),("h_mm","Высота"),("area_mm2","Площадь"),("px_per_mm","px/мм")]:
            r=QHBoxLayout(); r.addWidget(QLabel(lbl+":")); v=QLabel("—")
            v.setStyleSheet(f"color:{ACCENT};font-weight:bold;"); r.addWidget(v); r.addStretch()
            bm.addLayout(r); self._mlbls[k]=v
        ll.addWidget(mc); ll.addStretch(); lo.addWidget(left)
        right=QWidget(); rl=QVBoxLayout(right); rl.setContentsMargins(0,0,0,0)
        vc2=CardWidget("ВИДЕОПОТОК","Live Feed  +  Object Detection")
        self._cv=CameraView(); vc2.body().addWidget(self._cv); rl.addWidget(vc2)
        lo.addWidget(right,1); return page

    # ── PAGE: SCENARIOS ─────────────────
    def _page_scenarios(self):
        page=QWidget(); lo=QHBoxLayout(page); lo.setContentsMargins(14,14,14,14); lo.setSpacing(10)
        left=QWidget(); left.setFixedWidth(254); ll=QVBoxLayout(left); ll.setContentsMargins(0,0,0,0); ll.setSpacing(8)
        lc=CardWidget("СЦЕНАРИИ","Saved Programs"); bl=lc.body()
        self._sl=QListWidget(); self._sl.setMaximumHeight(220); self._sl.currentRowChanged.connect(self._sel_scen)
        bl.addWidget(self._sl)
        r1=QHBoxLayout()
        nb=GlowButton("+ Новый"); nb.clicked.connect(self._new_scen); r1.addWidget(nb)
        db=GlowButton("✕ Удалить",DANGER); db.clicked.connect(self._del_scen); r1.addWidget(db)
        bl.addLayout(r1)
        r2=QHBoxLayout()
        svb=GlowButton("⬇ Сохранить",ACCENT_D); svb.clicked.connect(self._save_scen); r2.addWidget(svb)
        ldb=GlowButton("⬆ Загрузить",ACCENT_D); ldb.clicked.connect(self._load_scen); r2.addWidget(ldb)
        bl.addLayout(r2); ll.addWidget(lc); ll.addStretch(); lo.addWidget(left)
        right=QWidget(); rl=QVBoxLayout(right); rl.setContentsMargins(0,0,0,0); rl.setSpacing(8)
        ec=CardWidget("РЕДАКТОР СЦЕНАРИЯ","Step-by-Step Program"); be=ec.body()
        self._steps=QListWidget(); self._steps.setMinimumHeight(180); be.addWidget(self._steps)
        ar=QHBoxLayout(); ar.addWidget(QLabel("Тип:"))
        self._stype=QComboBox(); self._stype.addItems(["move","delay","home","stop"]); ar.addWidget(self._stype)
        ar.addWidget(QLabel("Пауза(с):"))
        self._sdel=QDoubleSpinBox(); self._sdel.setRange(0.1,60); self._sdel.setValue(1.0); ar.addWidget(self._sdel)
        addb=GlowButton("+ Добавить"); addb.clicked.connect(self._add_step); ar.addWidget(addb)
        remb=GlowButton("✕",DANGER); remb.setFixedWidth(36); remb.clicked.connect(self._rem_step); ar.addWidget(remb)
        be.addLayout(ar)
        rr2=QHBoxLayout()
        rnb=GlowButton("▶  ЗАПУСТИТЬ",ACCENT); rnb.setFixedHeight(40); rnb.clicked.connect(self._run_scen); rr2.addWidget(rnb)
        stpb=GlowButton("■  СТОП",DANGER); stpb.setFixedHeight(40); stpb.clicked.connect(self.scenes.stop); rr2.addWidget(stpb)
        be.addLayout(rr2)
        self._sstat=QLabel("Сценарий не запущен"); self._sstat.setStyleSheet(f"color:{TEXT_MUT};font-size:10px;"); be.addWidget(self._sstat)
        rl.addWidget(ec); lo.addWidget(right,1); return page

    # ── PAGE: SETTINGS ──────────────────
    def _page_settings(self):
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet("border:none;")
        wrap=QWidget(); scroll.setWidget(wrap)
        lo=QVBoxLayout(wrap); lo.setContentsMargins(22,22,22,22); lo.setSpacing(14)
        # Arduino
        ac=CardWidget("ARDUINO ПОДКЛЮЧЕНИЕ","Serial Port Settings"); bc=ac.body()
        sr=QHBoxLayout()
        scb=GlowButton("⟳  СКАНИРОВАТЬ ПОРТЫ"); scb.clicked.connect(self._scan_ports); sr.addWidget(scb)
        self._plbl=QLabel(""); self._plbl.setStyleSheet(f"color:{TEXT_DIM};font-size:9px;"); sr.addWidget(self._plbl); sr.addStretch()
        bc.addLayout(sr)
        sel=QHBoxLayout(); sel.addWidget(QLabel("Порт:"))
        self._pcmb=QComboBox(); self._pcmb.setMinimumWidth(250); sel.addWidget(self._pcmb)
        sel.addWidget(QLabel("Baudrate:"))
        self._bcmb=QComboBox(); self._bcmb.addItems(["9600","57600","115200","230400"]); self._bcmb.setCurrentText("115200"); sel.addWidget(self._bcmb)
        sel.addStretch(); bc.addLayout(sel)
        act=QHBoxLayout()
        cnb=GlowButton("▶  ПОДКЛЮЧИТЬ",SUCCESS); cnb.clicked.connect(self._conn_ard); act.addWidget(cnb)
        dsb=GlowButton("■  ОТКЛЮЧИТЬ",DANGER); dsb.clicked.connect(self._disc_ard); act.addWidget(dsb); act.addStretch()
        bc.addLayout(act)
        self._cstlbl=QLabel("Статус: не подключено"); self._cstlbl.setStyleSheet(f"color:{TEXT_DIM};"); bc.addWidget(self._cstlbl)
        lo.addWidget(ac)
        # About
        ab=CardWidget("О ПРОГРАММЕ","System Information"); ba=ab.body()
        cv_v = cv2.__version__ if CV_OK else "N/A"
        ser_v = "OK" if SERIAL_OK else "N/A"
        for ln,col in [("Quality AI  v2.0  (PyQt6 Edition)",ACCENT),
                       ("6-Axis Robot Manipulator Control System",TEXT_DIM),
                       ("Computer Vision  +  Scenario Engine  +  Arduino Serial",TEXT_DIM),
                       ("",BG),("Протокол Arduino:",TEXT_DIM),
                       ("  AXIS:n:deg  |  MOVE:a0:...:a5  |  HOME  |  STOP",TEXT_MUT),
                       ("",BG),(f"Python {sys.version.split()[0]}  |  PyQt6  |  OpenCV {cv_v}  |  pyserial {ser_v}",TEXT_MUT)]:
            lb=QLabel(ln); lb.setStyleSheet(f"color:{col};font-size:10px;"); ba.addWidget(lb)
        lo.addWidget(ab); lo.addStretch()
        QTimer.singleShot(250, self._scan_ports)
        return scroll

    # ── CONTROL CALLBACKS ───────────────
    def _axis_chg(self,idx,val):
        self._axes[idx]=val; self._viz.set_angles(self._axes)
        if self.arduino.connected: self.arduino.send_axis(idx,val); self._logcmd(f"AXIS:{idx}:{int(val)}")
    def _send_all(self):
        self.arduino.send_all(self._axes); self._logcmd("MOVE:"+":".join(str(int(a)) for a in self._axes))
        self._sb.set_status("Позиция отправлена","ok")
    def _home(self):
        for s in self._sliders: s.set_value(90)
        self._axes=[90.0]*6; self._viz.set_angles(self._axes)
        self.arduino.home(); self._logcmd("HOME"); self._sb.set_status("Домой","ok")
    def _grip(self):
        nv=0 if self._axes[5]>90 else 180
        self._sliders[5].set_value(nv); self._axes[5]=nv
        self.arduino.send_axis(5,nv); self._logcmd(f"GRIPPER:{'OPEN' if nv==180 else 'CLOSE'}")
    def _estop(self):
        self.arduino.stop(); self._logcmd("EMERGENCY STOP!","err")
        self._sb.set_status("АВАРИЙНАЯ ОСТАНОВКА","err")
        QMessageBox.warning(self,"Стоп","Аварийная остановка выполнена!")

    # ── CAMERA CALLBACKS ────────────────
    def _scan_cams(self):
        self._clbl.setText("Сканирование..."); self._clbl.setStyleSheet(f"color:{WARNING};font-size:9px;")
        self._ccmb.setEnabled(False)

        def do():
            found = CameraThread.scan(max_idx=10)

            def upd():
                self._ccmb.clear()
                self._ccmb.setEnabled(True)

                if found and found[0][2] != "none":  # Check if real cameras found (not error message)
                    for idx, lbl, backend in found:
                        # Store as tuple: (index, backend)
                        self._ccmb.addItem(lbl, (idx, backend))

                    self._clbl.setText(f"✓ Найдено: {len(found)}")
                    self._clbl.setStyleSheet(f"color:{SUCCESS};font-size:9px;")
                    self._sb.set_status(f"Камер найдено: {len(found)}", "ok")
                else:
                    # No cameras or error
                    self._ccmb.addItem(found[0][1] if found else "Ошибка сканирования")
                    self._clbl.setText("✗ Не найдено")
                    self._clbl.setStyleSheet(f"color:{DANGER};font-size:9px;")
                    self._sb.set_status("Камеры не найдены. Проверьте USB и драйверы.", "err")

            QTimer.singleShot(0, upd)

        threading.Thread(target=do, daemon=True).start()

    def _start_cam(self):
        data = self._ccmb.currentData()
        if data is None:
            QMessageBox.warning(self, "Ошибка", "Сначала нажмите СКАНИРОВАТЬ чтобы найти камеры")
            return

        idx, backend = data

        if self._cam.isRunning():
            self._cam.stop_camera()
            time.sleep(0.2)

        # Create fresh thread
        self._cam = CameraThread()
        self._cam.frame_ready.connect(self._on_frame)
        self._cam.status.connect(self._on_cam_status)

        # Update camera settings from UI
        self._upd_vision()

        # Start with backend hint
        self._cam.start_camera(idx, backend)

        self._cstat.setText("⏳ Подключение...")
        self._cstat.setStyleSheet(f"color:{WARNING};font-size:9px;")
        self._sb.set_status(f"Подключение к камере {idx}...", "info")

    def _stop_cam(self):
        self._cam.stop_camera()
        self._cstat.setText("Остановлено"); self._cstat.setStyleSheet(f"color:{TEXT_MUT};font-size:9px;")
        self._cv._draw_idle()

    @pyqtSlot(QImage,dict)
    def _on_frame(self,img,meas):
        self._cv.update_frame(img)
        if meas:
            suf={"w_mm":" мм","h_mm":" мм","area_mm2":" мм²","px_per_mm":""}
            for k,lbl in self._mlbls.items():
                v=meas.get(k); lbl.setText(f"{v}{suf[k]}" if v is not None else "—")
            self._sb.set_cam(f"W:{meas.get('w_mm','?')}мм  H:{meas.get('h_mm','?')}мм  {meas.get('px_per_mm','?')}px/мм")

    @pyqtSlot(str,str)
    def _on_cam_status(self,msg,lvl):
        c={"ok":SUCCESS,"err":DANGER}.get(lvl,TEXT_DIM)
        self._cstat.setText(msg); self._cstat.setStyleSheet(f"color:{c};font-size:9px;")
        self._sb.set_status(msg,lvl)

    def _upd_vision(self):
        self._cam.detection=self._det_cb.isChecked()
        self._cam.show_meas=self._ms_cb.isChecked()
        self._cam.cal_mode="auto" if self._auto_cb.isChecked() else "manual"
        self._cam.cal_ref_mm=self._ref_sp.value()
        self._cam.cal_px_mm=self._cal_sp.value()

    # ── SCENARIO CALLBACKS ──────────────
    def _new_scen(self):
        n,ok=QInputDialog.getText(self,"Новый сценарий","Название:")
        if ok and n.strip(): self.scenes.create(n.strip()); self._ref_slist()
    def _del_scen(self):
        it=self._sl.currentItem()
        if it: self.scenes.scenarios.pop(it.text(),None); self._ref_slist()
    def _ref_slist(self):
        self._sl.clear()
        for n in self.scenes.scenarios: self._sl.addItem(n)
    def _sel_scen(self,row):
        if row>=0: self._ref_steps(self._sl.item(row).text())
    def _ref_steps(self,name):
        self._steps.clear()
        for i,s in enumerate(self.scenes.scenarios.get(name,{}).get("steps",[])):
            self._steps.addItem(f"[{i:02d}]  {s['type'].upper():8s}  {json.dumps(s['params'],ensure_ascii=False)}")
    def _add_step(self):
        it=self._sl.currentItem()
        if not it: return
        name=it.text(); st=self._stype.currentText(); d=self._sdel.value()
        params={"angles":list(self._axes),"duration":d} if st=="move" else \
               {"seconds":d} if st=="delay" else {}
        self.scenes.add_step(name,st,params); self._ref_steps(name)
    def _rem_step(self):
        it=self._sl.currentItem(); row=self._steps.currentRow()
        if it and row>=0: self.scenes.remove_step(it.text(),row); self._ref_steps(it.text())
    def _run_scen(self):
        it=self._sl.currentItem()
        if not it: return
        self._sstat.setText(f"▶ {it.text()}"); self._sstat.setStyleSheet(f"color:{SUCCESS};font-size:10px;")
        self.scenes.run(it.text())
    @pyqtSlot(int,str)
    def _on_step(self,i,t): self._sstat.setText(f"Шаг {i}: {t}")
    @pyqtSlot()
    def _on_done(self): self._sstat.setText("Выполнен ✓"); self._sstat.setStyleSheet(f"color:{ACCENT};font-size:10px;")
    def _save_scen(self):
        p,_=QFileDialog.getSaveFileName(self,"Сохранить","scenarios.json","JSON (*.json)")
        if p: self.scenes.save(p); self._sb.set_status(f"Сохранено: {p}","ok")
    def _load_scen(self):
        p,_=QFileDialog.getOpenFileName(self,"Загрузить","","JSON (*.json)")
        if p: self.scenes.load(p); self._ref_slist(); self._sb.set_status(f"Загружено: {p}","ok")

    # ── SETTINGS CALLBACKS ──────────────
    def _scan_ports(self):
        def do():
            found=ArduinoManager.scan()
            def upd():
                self._pcmb.clear()
                for dev,lbl,is_a in found:
                    self._pcmb.addItem(("★ " if is_a else "  ")+lbl, dev)
                if found:
                    for i,(_,_,is_a) in enumerate(found):
                        if is_a: self._pcmb.setCurrentIndex(i); break
                    self._plbl.setText(f"Найдено: {len(found)}  (★ = Arduino)")
                else:
                    self._pcmb.addItem("Порты не найдены"); self._plbl.setText("Не найдено")
            QTimer.singleShot(0,upd)
        threading.Thread(target=do,daemon=True).start()

    def _conn_ard(self):
        dev=self._pcmb.currentData() or self._pcmb.currentText().split("—")[0].lstrip("★ ").strip()
        baud=int(self._bcmb.currentText())
        ok,msg=self.arduino.connect(dev,baud)
        self._cstlbl.setText(f"Статус: {msg}"); self._cstlbl.setStyleSheet(f"color:{SUCCESS if ok else DANGER};")
        self._sb.set_conn(ok,msg); self._logcmd(msg,"ok" if ok else "err")
    def _disc_ard(self):
        self.arduino.disconnect(); self._cstlbl.setText("Статус: отключено")
        self._cstlbl.setStyleSheet(f"color:{TEXT_DIM};"); self._sb.set_conn(False)

    def _logcmd(self,txt,lvl="cmd"):
        c={"cmd":ACCENT,"ok":SUCCESS,"warn":WARNING,"err":DANGER}.get(lvl,TEXT_DIM)
        ts=datetime.now().strftime("%H:%M:%S")
        self._log.append(f'<span style="color:{TEXT_MUT}">[{ts}]</span> <span style="color:{c}">{txt}</span>')

    def closeEvent(self,e):
        self._cam.stop_camera(); self.arduino.disconnect(); e.accept()


# ══════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════

from PyQt6.QtCore import QEventLoop

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Quality AI")
    app.setStyleSheet(STYLESHEET)

    splash = SplashScreen()
    splash.show()

    # Сначала создаём локальный цикл событий
    loop = QEventLoop()
    splash.finished.connect(loop.quit)
    loop.exec()  # здесь работают таймеры и анимации сплэш-экрана

    # Заставка завершилась, создаём основное окно
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__=="__main__":
    main()