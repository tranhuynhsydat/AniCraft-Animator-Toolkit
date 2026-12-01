"""TOOL_LM_PHIM v8.8++ Companion Panel for AniCraft (Live --control 9878 Bridge).

Visual layout and 12-tab Vietnamese workflow cloned faithfully from Adobe Animate's
TOOL_LM_PHIM v8.8++ panel, backed by AniCraft's real-time TCP Control Protocol.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import socket
import subprocess
import sys
import time
import unicodedata
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog

try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent


def _find_anicraft_exe() -> Path:
    """Resolve anicraft.exe portably relative to this tool, PATH, or standard install dirs."""
    candidates = [
        BASE_DIR / "app" / "anicraft.exe",
        BASE_DIR / "anicraft.exe",
    ]
    which_exe = shutil.which("anicraft")
    if which_exe:
        candidates.append(Path(which_exe))
    candidates.extend([
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "AniCraft" / "anicraft.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "AniCraft" / "anicraft.exe",
    ])
    for p in candidates:
        if p and str(p) not in ("", ".") and p.exists():
            return p
    return BASE_DIR / "app" / "anicraft.exe"


ANICRAFT_EXE = _find_anicraft_exe()
CONTROL_CANDIDATES = [
    ANICRAFT_EXE.parent / "control.json",
    ANICRAFT_EXE.parent / "data" / "control.json",
    BASE_DIR / "app" / "control.json",
    BASE_DIR / "app" / "data" / "control.json",
    Path(os.environ.get("APPDATA", "")) / "AniCraft" / "control.json",
]
CUSTOM_SHORTCUTS_PATH = BASE_DIR / "tool_shortcuts.json"

# Colors matching Adobe Animate / TOOL_LM_PHIM v8.8++ dark panel
BG_MAIN = "#323232"
BG_HEADER = "#2a2a2a"
BG_BTN = "#383838"
BG_BTN_HOVER = "#474747"
BG_BTN_PRESS = "#262626"
BORDER_BTN = "#585858"
BORDER_TAB_SEP = "#565656"
TEXT_MAIN = "#cccccc"
TEXT_DIM = "#9a9a9a"
TEXT_ACTIVE = "#161616"
TAB_ACTIVE_BG = "#e2e2e2"
CYAN_NAV = "#2be0ec"


class AniCraftBridge:
    """Persistent TCP client talking to AniCraft --control 9878."""

    def __init__(self) -> None:
        self._req_id = 0
        self._sock: socket.socket | None = None
        self._token: str = ""
        self._port: int = 9878
        self._buf = b""

    def _find_control_info(self) -> tuple[int, str] | None:
        for p in CONTROL_CANDIDATES:
            if p.exists():
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    port = int(data.get("port", 9878))
                    token = str(data.get("token", ""))
                    if token:
                        return port, token
                except Exception:
                    pass
        return None

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except Exception:
                pass
        self._sock = None
        self._buf = b""

    def ensure_connected(self) -> tuple[bool, str]:
        info = self._find_control_info()
        if not info:
            self.close()
            return False, "Chua thay control.json (can mo AniCraft --control 9878)"
        port, token = info
        if self._sock is not None and token == self._token and port == self._port:
            return True, f"Da noi AniCraft :{port}"
        self.close()
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=2.5)
            s.settimeout(4.0)
            self._sock = s
            self._port = port
            self._token = token
            resp = self._rpc("hello", {})
            if resp.get("ok"):
                ver = resp.get("result", {}).get("version", "")
                return True, f"Da noi AniCraft {ver} (:{port})"
            self.close()
            return False, str(resp.get("error", "Loi hello"))
        except Exception as exc:
            self.close()
            return False, f"Chua ket noi duoc :{port} ({exc})"

    def _rpc(self, method: str, params: dict) -> dict:
        if self._sock is None:
            raise RuntimeError("Socket not connected")
        self._req_id += 1
        payload = {"id": self._req_id, "token": self._token, "method": method}
        if params:
            payload["params"] = params
        line = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        self._sock.sendall(line)
        while b"\n" not in self._buf:
            chunk = self._sock.recv(65536)
            if not chunk:
                raise ConnectionResetError("AniCraft dong ket noi")
            self._buf += chunk
        raw_line, self._buf = self._buf.split(b"\n", 1)
        return json.loads(raw_line.decode("utf-8"))

    def run_cmd_json(self, command: str, params: dict | None = None) -> tuple[bool, dict | None, str]:
        ok, msg = self.ensure_connected()
        if not ok:
            return False, None, msg
        try:
            exe = _find_anicraft_exe()
            read_candidates = [
                BASE_DIR,
                exe.parent,
                Path.home() / "Downloads",
                Path.home() / "Desktop",
                Path.cwd(),
            ]
            read_roots = []
            for p in read_candidates:
                sp = str(p)
                if p.is_dir() and sp not in read_roots:
                    read_roots.append(sp)
            resp = self._rpc(
                "tools.call",
                {
                    "name": "anicraft_run",
                    "arguments": {"command": command, "params": params or {}},
                    "roots": {"read": read_roots, "write": str(BASE_DIR)},
                },
            )
            if not resp.get("ok"):
                return False, None, str(resp.get("error", "RPC error"))
            res = resp.get("result", {})
            is_err = bool(res.get("isError"))
            texts = [c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"]
            detail = " ".join(texts).strip()
            if is_err:
                return False, None, detail or f"Loi lenh {command}"
            try:
                parsed = json.loads(detail) if detail else {}
            except Exception:
                parsed = None
            return True, parsed, detail or f"OK: {command}"
        except Exception as exc:
            self.close()
            return False, None, f"Mat ket noi: {exc}"

    def run_cmd(self, command: str, params: dict | None = None) -> tuple[bool, str]:
        ok, _parsed, detail = self.run_cmd_json(command, params)
        return ok, detail


def _draw_btn_icon(cv: tk.Canvas, icon_kind: str, color: str = TEXT_MAIN) -> None:
    """Draw clean crisp vector line icons matching TOOL_LM_PHIM v8.8++ buttons."""
    cv.delete("all")
    c = color
    if icon_kind == "cut":
        cv.create_rectangle(3, 3, 17, 17, outline=c, dash=(2, 2))
        cv.create_line(6, 7, 14, 13, fill=c, width=1.4)
        cv.create_line(14, 7, 6, 13, fill=c, width=1.4)
    elif icon_kind == "paste_place":
        cv.create_rectangle(3, 3, 17, 17, outline=c, dash=(2, 2))
        cv.create_rectangle(6, 6, 14, 14, outline=c, width=1.4)
    elif icon_kind == "flip_h":
        cv.create_line(10, 2, 10, 18, fill=c, width=1.4)
        cv.create_rectangle(3, 5, 8, 15, outline=c)
        cv.create_rectangle(12, 5, 17, 15, outline=c)
    elif icon_kind == "flip_v":
        cv.create_line(2, 10, 18, 10, fill=c, width=1.4)
        cv.create_rectangle(5, 3, 15, 8, outline=c)
        cv.create_rectangle(5, 12, 15, 17, outline=c)
    elif icon_kind in ("copy_dt", "copy_kf"):
        cv.create_rectangle(3, 4, 11, 14, outline=c, width=1.3)
        cv.create_rectangle(8, 7, 16, 17, outline=c, width=1.3)
    elif icon_kind == "dup_group":
        cv.create_rectangle(3, 4, 9, 15, outline=c, width=1.3)
        cv.create_rectangle(11, 4, 17, 15, outline=c, dash=(2, 2))
    elif icon_kind == "align_v":
        cv.create_line(3, 15, 17, 15, fill=c, width=1.5)
        cv.create_line(7, 4, 7, 13, fill=c, width=1.5, arrow="last")
        cv.create_line(13, 4, 13, 13, fill=c, width=1.5, arrow="last")
    elif icon_kind == "center":
        cv.create_rectangle(3, 3, 17, 17, outline=c, dash=(3, 2))
        cv.create_oval(7, 7, 13, 13, outline=c, width=1.5)
    elif icon_kind == "swap":
        cv.create_line(4, 7, 16, 7, fill=c, width=1.5, arrow="last")
        cv.create_line(16, 13, 4, 13, fill=c, width=1.5, arrow="last")
    elif icon_kind == "match_h":
        cv.create_line(3, 4, 17, 4, fill=c, width=1.4)
        cv.create_line(3, 16, 17, 16, fill=c, width=1.4)
        cv.create_line(10, 5, 10, 15, fill=c, width=1.4, arrow="both")
    elif icon_kind == "sound":
        cv.create_polygon(4, 8, 8, 8, 12, 4, 12, 16, 8, 12, 4, 12, outline=c, fill="")
        cv.create_arc(12, 6, 17, 14, start=-55, extent=110, style="arc", outline=c, width=1.4)
    elif icon_kind == "char":
        cv.create_oval(7, 3, 13, 9, outline=c, width=1.4)
        cv.create_arc(4, 10, 16, 19, start=0, extent=180, style="arc", outline=c, width=1.4)
    elif icon_kind == "head":
        cv.create_oval(4, 5, 16, 16, outline=c, width=1.4)
        cv.create_oval(3, 4, 7, 8, outline=c, width=1.2)
        cv.create_oval(13, 4, 17, 8, outline=c, width=1.2)
    elif icon_kind == "cam":
        cv.create_rectangle(3, 6, 13, 14, outline=c, width=1.4)
        cv.create_polygon(13, 9, 17, 6, 17, 14, 13, 11, outline=c, fill="")
    elif icon_kind == "fx":
        cv.create_oval(4, 4, 16, 16, outline=c, dash=(2, 2), width=1.4)
        cv.create_oval(7, 7, 13, 13, outline=c, width=1.4)
    elif icon_kind == "walk":
        cv.create_oval(9, 2, 13, 6, outline=c, width=1.3)
        cv.create_line(11, 6, 9, 12, 6, 18, fill=c, width=1.4)
        cv.create_line(9, 12, 14, 17, fill=c, width=1.4)
        cv.create_line(10, 8, 15, 11, fill=c, width=1.3)
    elif icon_kind == "timeline":
        for yy in (5, 10, 15):
            cv.create_line(3, yy, 17, yy, fill=c, width=1.5)
    elif icon_kind == "nav":
        cv.create_rectangle(3, 4, 17, 16, outline=c, width=1.4)
        cv.create_polygon(8, 7, 14, 10, 8, 13, outline=c, fill="")
    elif icon_kind == "grid":
        for gx in (4, 9, 14):
            for gy in (4, 9, 14):
                cv.create_rectangle(gx, gy, gx + 2, gy + 2, outline=c, fill=c)
    elif icon_kind == "palette":
        cv.create_oval(3, 4, 17, 16, outline=c, width=1.4)
        cv.create_oval(6, 7, 8, 9, outline=c, fill=c)
        cv.create_oval(11, 6, 13, 8, outline=c, fill=c)
        cv.create_oval(12, 11, 14, 13, outline=c, fill=c)
    elif icon_kind == "broom":
        cv.create_line(5, 15, 14, 5, fill=c, width=1.6)
        cv.create_polygon(3, 13, 9, 17, 11, 13, 6, 10, outline=c, fill="")
    elif icon_kind == "folder":
        cv.create_polygon(3, 5, 8, 5, 10, 7, 17, 7, 17, 16, 3, 16, outline=c, fill="")
    elif icon_kind == "magnet":
        cv.create_arc(5, 4, 15, 15, start=0, extent=180, style="arc", outline=c, width=2.0)
        cv.create_line(5, 9, 5, 16, fill=c, width=2.0)
        cv.create_line(15, 9, 15, 16, fill=c, width=2.0)
    elif icon_kind == "mask":
        cv.create_rectangle(3, 4, 13, 14, outline=c, width=1.3)
        cv.create_oval(7, 7, 17, 17, outline=c, width=1.3)
    elif icon_kind == "lightning":
        cv.create_polygon(11, 2, 5, 11, 10, 11, 8, 18, 15, 9, 10, 9, outline=c, fill="")
    elif icon_kind == "feather":
        cv.create_oval(5, 4, 15, 15, outline=c, dash=(2, 2), width=1.3)
        cv.create_line(10, 2, 10, 18, fill=c, width=1.3)
        cv.create_line(2, 10, 18, 10, fill=c, width=1.3)
    elif icon_kind == "bone":
        cv.create_oval(3, 3, 7, 7, outline=c, width=1.3)
        cv.create_oval(13, 13, 17, 17, outline=c, width=1.3)
        cv.create_line(6, 6, 14, 14, fill=c, width=2.0)
    else:
        cv.create_rectangle(4, 4, 16, 16, outline=c, width=1.3)
        cv.create_oval(8, 8, 12, 12, outline=c)


def _draw_ease_curve(cv: tk.Canvas, family: str, direction: str) -> None:
    """Draw real easing curve preview for Tab 5 (NOI SUY)."""
    cv.delete("all")
    w, h = 78, 30
    pts = []
    steps = 26
    for i in range(steps + 1):
        t = i / steps
        if family == "Linear":
            y = t
        elif family == "Sine":
            y = 0.5 * (1 - math.cos(math.pi * t))
        elif family == "Cubic":
            if direction == "In":
                y = t**3
            elif direction == "Out":
                y = 1 - (1 - t) ** 3
            else:
                y = 4 * t**3 if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2
        elif family == "Circ":
            if direction == "In":
                y = 1 - math.sqrt(max(0.0, 1 - t * t))
            elif direction == "Out":
                y = math.sqrt(max(0.0, 1 - (t - 1) ** 2))
            else:
                y = (1 - math.sqrt(max(0.0, 1 - 4 * t * t))) / 2 if t < 0.5 else (math.sqrt(max(0.0, 1 - (-2 * t + 2) ** 2)) + 1) / 2
        elif family == "Quint":
            if direction == "In":
                y = t**5
            elif direction == "Out":
                y = 1 - (1 - t) ** 5
            else:
                y = 16 * t**5 if t < 0.5 else 1 - ((-2 * t + 2) ** 5) / 2
        elif family == "Back":
            c1, c2 = 1.70158, 1.70158 * 1.525
            if direction == "In":
                y = 2.70158 * t**3 - c1 * t**2
            elif direction == "Out":
                y = 1 + 2.70158 * (t - 1) ** 3 + c1 * (t - 1) ** 2
            else:
                y = ((2 * t) ** 2 * ((c2 + 1) * 2 * t - c2)) / 2 if t < 0.5 else (((2 * t - 2) ** 2 * ((c2 + 1) * (2 * t - 2) + c2)) + 2) / 2
        else:  # Bounce
            def bout(x: float) -> float:
                n1, d1 = 7.5625, 2.75
                if x < 1 / d1:
                    return n1 * x * x
                if x < 2 / d1:
                    x -= 1.5 / d1
                    return n1 * x * x + 0.75
                if x < 2.5 / d1:
                    x -= 2.25 / d1
                    return n1 * x * x + 0.9375
                x -= 2.625 / d1
                return n1 * x * x + 0.984375

            if direction == "In":
                y = 1 - bout(1 - t)
            elif direction == "Out":
                y = bout(t)
            else:
                y = (1 - bout(1 - 2 * t)) / 2 if t < 0.5 else (1 + bout(2 * t - 1)) / 2

        px = 7 + t * 34
        py = h - 6 - max(-0.15, min(1.15, y)) * (h - 12)
        pts.extend((px, py))

    cv.create_line(*pts, fill="#d4d4d4", width=1.6, smooth=False)
    short_map = {
        "Linear": "T.T",
        "Sine": "sin",
        "Cubic": "cubic",
        "Circ": "circle",
        "Quint": "quint",
        "Back": "back",
        "Bounce": "boun",
    }
    short = short_map.get(family, family.lower())
    cv.create_text(w - 4, h - 5, text=short, anchor="se", fill="#c8c8c8", font=("Segoe UI", 8))


class ToolLMPhimClone(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("TOOL_LM_PHIM")
        self.geometry("336x492+80+100")
        self.minsize(336, 130)
        self.configure(bg=BG_MAIN)
        self.attributes("-topmost", True)

        self.bridge = AniCraftBridge()
        self.active_tab = 0
        self.collapsed = False
        self.auto_play = False
        self.nav_subtab = 0
        self.shortcuts_data = self._load_shortcuts()

        self._build_ui()
        self.select_tab(0)
        self.after(300, self._poll_connection)

    def _load_shortcuts(self) -> list[dict | None]:
        if CUSTOM_SHORTCUTS_PATH.exists():
            try:
                data = json.loads(CUSTOM_SHORTCUTS_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list) and len(data) == 14:
                    return data
            except Exception:
                pass
        return [None] * 14

    def _save_shortcuts(self) -> None:
        try:
            CUSTOM_SHORTCUTS_PATH.write_text(json.dumps(self.shortcuts_data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _build_ui(self) -> None:
        # Top header matching Adobe panel tab bar
        hdr = tk.Frame(self, bg=BG_HEADER, height=24)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)

        self.lbl_title = tk.Label(hdr, text="TOOL_LM_PHIM", bg="#323232", fg="#f0f0f0", font=("Segoe UI", 9, "bold"), padx=10)
        self.lbl_title.pack(side="left", fill="y")

        self.conn_dot = tk.Label(hdr, text="●", bg=BG_HEADER, fg="#f59e0b", font=("Segoe UI", 9), padx=4)
        self.conn_dot.pack(side="left")

        btn_pin = tk.Label(hdr, text="📌", bg=BG_HEADER, fg="#b0b0b0", font=("Segoe UI", 8), cursor="hand2", padx=4)
        btn_pin.pack(side="right")
        btn_pin.bind("<Button-1>", lambda e: self._toggle_topmost(btn_pin))

        btn_launch = tk.Label(hdr, text="▶ AniCraft", bg=BG_HEADER, fg=CYAN_NAV, font=("Segoe UI", 8, "bold"), cursor="hand2", padx=6)
        btn_launch.pack(side="right")
        btn_launch.bind("<Button-1>", lambda e: self._launch_anicraft())

        # 12 Vertical-2-line Tabs Strip
        self.tab_bar = tk.Frame(self, bg=BG_MAIN, height=42)
        self.tab_bar.pack(fill="x", side="top", padx=6, pady=(6, 2))
        self.tab_bar.pack_propagate(False)

        self.tab_specs = [
            ("T\nI", "T\nI"),
            ("N\nV", "NHÂN\nVẬT"),
            ("Đ\nN", "ĐẦU\nNGƯỜI"),
            ("C\nĐ", "CHIẾN\nĐẤU"),
            ("C\nA", "GÓC\nMÁY"),
            ("N\nS", "NỘI\nSUY"),
            ("L\nE", "LAY\nER"),
            ("T\nƯ", "TỐI\nƯU"),
            ("T\nL", "THEO\nLÔ"),
            ("H\nĐ", "HÀNH\nĐỘNG"),
            ("P\nT", "PHÍM\nTẮT"),
            ("Đ\nH", "ĐIỀU\nHƯỚNG"),
        ]
        self.tab_labels: list[tk.Label] = []
        for idx, (short_lbl, _) in enumerate(self.tab_specs):
            if idx > 0:
                sep = tk.Frame(self.tab_bar, bg=BORDER_TAB_SEP, width=1)
                sep.pack(side="left", fill="y", pady=4)
            lbl = tk.Label(
                self.tab_bar,
                text=short_lbl,
                bg=BG_MAIN,
                fg=TEXT_MAIN,
                font=("Segoe UI", 8),
                justify="center",
                cursor="hand2",
                padx=2,
            )
            lbl.pack(side="left", fill="both", expand=True)
            lbl.bind("<Button-1>", lambda e, i=idx: self.select_tab(i))
            self.tab_labels.append(lbl)

        tk.Frame(self, bg="#191919", height=2).pack(fill="x", padx=6, pady=(2, 6))

        # Main Content Area
        self.content = tk.Frame(self, bg=BG_MAIN)
        self.content.pack(fill="both", expand=True, padx=10)

        # Bottom Playback Control Strip
        self.bottom_wrap = tk.Frame(self, bg=BG_MAIN)
        self.bottom_wrap.pack(fill="x", side="bottom", padx=10, pady=(4, 6))

        self.ctrl_strip = tk.Frame(self.bottom_wrap, bg=BG_MAIN)
        self.ctrl_strip.pack(fill="x", pady=(2, 6))

        self.btn_auto = self._make_small_ctrl(self.ctrl_strip, "Ⓐ", self._toggle_auto)
        self.btn_auto.pack(side="left", padx=(0, 6))

        mid = tk.Frame(self.ctrl_strip, bg=BG_MAIN, highlightbackground=BORDER_BTN, highlightthickness=1)
        mid.pack(side="left", expand=True, fill="x")
        for kind, fn in [
            ("first", lambda: self._exec("timeline.first_frame")),
            ("prev", lambda: self._exec("timeline.prev_frame")),
            ("play", self._play_step_or_test),
            ("next", lambda: self._exec("timeline.next_frame")),
            ("last", lambda: self._exec("timeline.last_frame")),
        ]:
            b = tk.Canvas(mid, width=28, height=24, bg=BG_BTN, highlightthickness=0, cursor="hand2")
            b.pack(side="left", fill="both", expand=True)
            self._draw_transport_icon(b, kind)
            b.bind("<Button-1>", lambda e, f=fn: f())
            b.bind("<Enter>", lambda e, w=b: w.configure(bg=BG_BTN_HOVER))
            b.bind("<Leave>", lambda e, w=b: w.configure(bg=BG_BTN))

        self.btn_collapse = self._make_small_ctrl(self.ctrl_strip, "«", self._toggle_collapse)
        self.btn_collapse.pack(side="right", padx=(6, 0))

        self.ctrl_sep = tk.Frame(self.bottom_wrap, bg="#cccccc", height=1)
        self.ctrl_sep.pack(fill="x", pady=(2, 4))

        foot = tk.Frame(self.bottom_wrap, bg=BG_MAIN)
        foot.pack(fill="x")
        self.lbl_ver = tk.Label(foot, text="v8.8++", bg=BG_MAIN, fg=TEXT_DIM, font=("Segoe UI", 8))
        self.lbl_ver.pack(side="left")
        self.lbl_status = tk.Label(foot, text="Chờ AniCraft", bg=BG_MAIN, fg=TEXT_DIM, font=("Segoe UI", 8))
        self.lbl_status.pack(side="left", padx=8)
        lbl_guide = tk.Label(foot, text="Hướng dẫn", bg=BG_MAIN, fg=TEXT_DIM, font=("Segoe UI", 8), cursor="hand2")
        lbl_guide.pack(side="right")
        lbl_guide.bind("<Button-1>", lambda e: self._show_guide())

    def _draw_transport_icon(self, cv: tk.Canvas, kind: str) -> None:
        c = "#f0f0f0"
        if kind == "first":
            cv.create_arc(9, 6, 21, 18, start=30, extent=250, style="arc", outline=c, width=1.7)
            cv.create_polygon(8, 12, 12, 8, 12, 15, fill=c, outline=c)
            cv.create_line(7, 6, 7, 18, fill=c, width=1.6)
        elif kind == "prev":
            cv.create_arc(10, 6, 22, 18, start=20, extent=220, style="arc", outline=c, width=1.7)
            cv.create_polygon(8, 11, 13, 8, 13, 14, fill=c, outline=c)
        elif kind == "play":
            cv.create_polygon(10, 6, 18, 12, 10, 18, outline=c, fill="", width=1.6)
            cv.create_line(21, 6, 21, 18, fill=c, width=1.8)
        elif kind == "next":
            cv.create_arc(8, 6, 20, 18, start=-60, extent=220, style="arc", outline=c, width=1.7)
            cv.create_polygon(22, 11, 17, 8, 17, 14, fill=c, outline=c)
        elif kind == "last":
            cv.create_arc(9, 6, 21, 18, start=-100, extent=250, style="arc", outline=c, width=1.7)
            cv.create_polygon(22, 12, 18, 8, 18, 15, fill=c, outline=c)
            cv.create_line(23, 6, 23, 18, fill=c, width=1.6)

    def _make_small_ctrl(self, parent: tk.Widget, text: str, cmd) -> tk.Label:
        lbl = tk.Label(
            parent,
            text=text,
            bg=BG_BTN,
            fg="#f0f0f0",
            font=("Segoe UI", 11, "bold"),
            width=3,
            pady=2,
            cursor="hand2",
            highlightbackground=BORDER_BTN,
            highlightthickness=1,
        )
        lbl.bind("<Button-1>", lambda e: cmd())
        lbl.bind("<Enter>", lambda e: lbl.configure(bg=BG_BTN_HOVER))
        lbl.bind("<Leave>", lambda e: lbl.configure(bg=BG_BTN))
        return lbl

    def _toggle_topmost(self, widget: tk.Label) -> None:
        cur = bool(self.attributes("-topmost"))
        self.attributes("-topmost", not cur)
        widget.configure(fg="#2be0ec" if not cur else "#666666")

    def _toggle_collapse(self) -> None:
        self.collapsed = not self.collapsed
        if self.collapsed:
            self.content.pack_forget()
            self.geometry("336x130")
            self.btn_collapse.configure(text="»")
        else:
            self.content.pack(fill="both", expand=True, padx=10, before=self.bottom_wrap)
            self.geometry("336x492")
            self.btn_collapse.configure(text="«")

    def _toggle_auto(self) -> None:
        self.auto_play = not self.auto_play
        self.btn_auto.configure(fg="#22c55e" if self.auto_play else "#f0f0f0")
        self._set_status("AutoPlay: BẬT" if self.auto_play else "AutoPlay: TẮT")

    def _play_step_or_test(self) -> None:
        self._exec("control.test_movie", {"frames": 60})

    def _launch_anicraft(self) -> None:
        exe = _find_anicraft_exe()
        if not exe.exists():
            messagebox.showerror(
                "Không tìm thấy AniCraft",
                f"Chưa thấy AniCraft tại {exe}.\nHãy chạy CapNhat_AniCraft.bat để tự tải AniCraft!",
            )
            return
        subprocess.Popen([str(exe), "--control", "9878"], cwd=str(exe.parent))
        self._set_status("Đang mở AniCraft :9878...")
        self.after(1500, self._poll_connection)

    def _poll_connection(self) -> None:
        ok, msg = self.bridge.ensure_connected()
        self.conn_dot.configure(fg="#22c55e" if ok else "#f59e0b")
        if ok:
            self.lbl_status.configure(text="AniCraft Live OK", fg="#86efac")
        else:
            self.lbl_status.configure(text="Chưa mở AniCraft", fg=TEXT_DIM)
        self.after(3000, self._poll_connection)

    def _set_status(self, msg: str, ok: bool = True) -> None:
        short = msg.replace("\n", " ")[:36]
        self.lbl_status.configure(text=short, fg="#86efac" if ok else "#fca5a5")

    def _exec(self, command: str, params: dict | None = None) -> bool:
        ok, msg = self.bridge.run_cmd(command, params)
        self._set_status(msg if not ok else f"OK: {command}", ok=ok)
        return ok

    def _exec_seq(self, label: str, steps: list[tuple[str, dict]]) -> None:
        for cmd, prm in steps:
            ok, msg = self.bridge.run_cmd(cmd, prm)
            if not ok:
                self._set_status(msg, ok=False)
                return
        self._set_status(f"Xong: {label}", ok=True)

    # ---- High-level Animation Macros on AniCraft ----
    def _macro_shake(self, dx: float = 8.0, dy: float = 0.0, rot: float = 0.0) -> None:
        steps = [
            ("timeline.insert_keyframe", {"advance": True}),
            ("element.translate", {"dx": -dx, "dy": -dy}),
            ("timeline.insert_keyframe", {"advance": True}),
            ("element.translate", {"dx": dx * 2, "dy": dy * 2}),
            ("timeline.insert_keyframe", {"advance": True}),
            ("element.translate", {"dx": -dx * 2, "dy": -dy * 2}),
            ("timeline.insert_keyframe", {"advance": True}),
            ("element.translate", {"dx": dx, "dy": dy}),
        ]
        if rot:
            steps = [
                ("timeline.insert_keyframe", {"advance": True}),
                ("element.set_transform", {"rotation": -rot}),
                ("timeline.insert_keyframe", {"advance": True}),
                ("element.set_transform", {"rotation": rot}),
                ("timeline.insert_keyframe", {"advance": True}),
                ("element.set_transform", {"rotation": 0}),
            ]
        self._exec_seq("Rung/Lắc", steps)

    def _macro_fade(self, fade_in: bool) -> None:
        a1, a2 = (0.0, 1.0) if fade_in else (1.0, 0.0)
        steps = [
            ("element.set_alpha", {"alpha": a1}),
            ("timeline.insert_frame", {"count": 10, "advance": True}),
            ("timeline.insert_keyframe", {"advance": False}),
            ("element.set_alpha", {"alpha": a2}),
            ("timeline.prev_frame", {}),
            ("timeline.create_tween", {"easing": "CubicInOut"}),
        ]
        self._exec_seq("Xuất hiện" if fade_in else "Biến mất", steps)

    def _macro_cam_shake(self) -> None:
        steps = [
            ("camera.add", {}),
            ("timeline.insert_keyframe", {"advance": True}),
            ("camera.set", {"dx": -14, "dy": 8, "rotate_by": -1.5}),
            ("timeline.insert_keyframe", {"advance": True}),
            ("camera.set", {"dx": 28, "dy": -16, "rotate_by": 3.0}),
            ("timeline.insert_keyframe", {"advance": True}),
            ("camera.set", {"dx": -14, "dy": 8, "rotate_by": -1.5}),
        ]
        self._exec_seq("Rung CAM", steps)

    def _macro_walk_bob(self, steps_cnt: int = 2, step_len: int = 4, dx: float = 22.0, dy: float = 8.0) -> None:
        seq: list[tuple[str, dict]] = []
        for i in range(steps_cnt):
            seq.append(("timeline.insert_frame", {"count": step_len, "advance": True}))
            seq.append(("timeline.insert_keyframe", {"advance": False}))
            seq.append(("element.translate", {"dx": dx, "dy": -dy}))
            seq.append(("timeline.insert_frame", {"count": step_len, "advance": True}))
            seq.append(("timeline.insert_keyframe", {"advance": False}))
            seq.append(("element.translate", {"dx": dx, "dy": dy}))
        self._exec_seq("Đi bộ/Chạy", seq)

    @staticmethod
    def _norm_name(s: str) -> str:
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()
        return "".join(ch for ch in s if ch.isalnum())

    def _detect_rig_bones(self) -> tuple[int, int, int, int, dict[str, int]] | None:
        """Query doc.info & bone.info to match limb/head bone IDs on the active armature."""
        ok_d, d_res, _ = self.bridge.run_cmd_json("doc.info", {})
        ok_b, b_res, msg_b = self.bridge.run_cmd_json("bone.info", {})
        if not ok_d or not ok_b or not b_res:
            return None
        doc_payload = d_res.get("result", d_res) if isinstance(d_res, dict) else {}
        bone_payload = b_res.get("result", b_res) if isinstance(b_res, dict) else {}
        arms = bone_payload.get("armatures") or []
        if not arms:
            return None
        arm = arms[0]
        bones = arm.get("bones") or []
        if not bones:
            return None

        arm_layer = int(arm.get("layer") or doc_payload.get("layer"))
        cur_frame = int(doc_payload.get("frame", 0))
        total_frames = int(doc_payload.get("frames", 1))

        aliases = {
            "head": ("codau", "dau", "neck", "head"),
            "l_thigh": ("duitrai", "lthigh", "thighl", "leftthigh"),
            "r_thigh": ("duiphai", "rthigh", "thighr", "rightthigh"),
            "l_shin": ("ongchantrai", "lshin", "shinl", "leftshin", "lcalf"),
            "r_shin": ("ongchanphai", "rshin", "shinr", "rightshin", "rcalf"),
            "l_shoe": ("giaytrai", "banchantrai", "lfoot", "lshoe", "footl"),
            "r_shoe": ("giayphai", "banchanphai", "rfoot", "rshoe", "footr"),
            "l_uarm": ("baptaytrai", "lupperarm", "upperarml", "larm"),
            "r_uarm": ("baptayphai", "rupperarm", "upperarmr", "rarm"),
            "l_farm": ("cangtaytrai", "lforearm", "forearml"),
            "r_farm": ("cangtayphai", "rforearm", "forearmr"),
            "l_hand": ("bantaytrai", "lhand", "handl"),
            "r_hand": ("bantayphai", "rhand", "handr"),
        }
        matched: dict[str, int] = {}
        tail_x: dict[str, tuple[float, float]] = {}
        for b in bones:
            n = self._norm_name(str(b.get("name", "")))
            bid = int(b["id"])
            for key, alts in aliases.items():
                if key not in matched and any(a in n for a in alts):
                    matched[key] = bid
                    hd = b.get("head") or [0.0, 0.0]
                    tl = b.get("tail") or [0.0, 0.0]
                    tail_x[key] = (float(hd[0]), float(tl[0]))
                    break

        # Detect character facing direction: toe left -> facing=-1, toe right -> facing=+1
        facing = -1
        for k in ("r_shoe", "l_shoe"):
            if k in tail_x:
                facing = -1 if tail_x[k][1] <= tail_x[k][0] else 1
                break
        return int(arm_layer), cur_frame, total_frames, facing, matched

    def _macro_bone_motion(self, mode: str = "walk", cycles: int = 1, step_len: int = 7, stride: float = 52.0) -> None:
        """Animate walk / run / stand-talk / reset pose directly on rigged armature bones, or fallback."""
        rig = self._detect_rig_bones()
        if rig is None:
            if mode == "reset":
                self._exec("modify.remove_transform")
            elif mode == "talk":
                self._macro_shake(0, 4, 0)
            else:
                self._macro_walk_bob(cycles * 2, max(2, step_len - 2), stride * 0.5, 10 if mode == "run" else 7)
            return

        arm_layer, cur_f, total_f, facing, m = rig
        # When facing left (-1), forward swing is +angle (f_s = +1); facing right (+1) flips swing sign.
        f_s = -facing
        travel_sign = facing  # move stage root in facing direction

        seq: list[tuple[str, dict]] = []
        if mode == "reset":
            for bid in m.values():
                seq.append(("bone.pose", {"layer": arm_layer, "frame": cur_f, "bone": bid, "angle": 0}))
            self._exec_seq("Dáng chuẩn", seq)
            return

        def pose_at(f: int, angles: dict[str, float], dx: float = 0.0, dy: float = 0.0, easing: str = "SineInOut") -> None:
            if dx != 0.0 or dy != 0.0:
                seq.append(("bone.pose", {"layer": arm_layer, "frame": f, "dx": dx, "dy": dy}))
            for k, ang in angles.items():
                if k in m:
                    seq.append(("bone.pose", {"layer": arm_layer, "frame": f, "bone": m[k], "angle": ang}))
            seq.append(("timeline.set_easing", {"layer": arm_layer, "frame": f, "easing": easing}))

        if mode in ("walk", "run"):
            is_run = mode == "run"
            th_f = (34.0 if is_run else 24.0) * f_s
            th_b = (-30.0 if is_run else -21.0) * f_s
            kn_str = (-14.0 if is_run else -10.0) * f_s
            kn_lift = (-54.0 if is_run else -38.0) * f_s
            kn_bk = (-40.0 if is_run else -26.0) * f_s
            sh_sw = (38.0 if is_run else 22.0) * f_s
            sh_bk = (-34.0 if is_run else -20.0) * f_s
            elb = (56.0 if is_run else 18.0) * f_s
            bob = 11.0 if is_run else 6.0

            need_end = cur_f + cycles * 4 * step_len
            if need_end >= total_f:
                seq.append(("timeline.insert_frame", {"all_layers": True, "count": need_end - total_f + 1, "advance": False}))

            f = cur_f
            for _ in range(cycles):
                pose_at(f, {
                    "head": -3 * f_s, "l_thigh": th_f, "l_shin": kn_str, "l_shoe": 10 * f_s,
                    "r_thigh": th_b, "r_shin": kn_bk, "r_shoe": -8 * f_s,
                    "l_uarm": sh_bk, "l_farm": elb * 0.7, "r_uarm": sh_sw, "r_farm": elb,
                })
                f += step_len
                pose_at(f, {
                    "head": 2 * f_s, "l_thigh": 2 * f_s, "l_shin": kn_str * 0.5, "l_shoe": 0,
                    "r_thigh": 14 * f_s, "r_shin": kn_lift, "r_shoe": 10 * f_s,
                    "l_uarm": 0, "l_farm": elb * 0.5, "r_uarm": 0, "r_farm": elb * 0.7,
                }, dx=travel_sign * stride, dy=-bob)
                f += step_len
                pose_at(f, {
                    "head": -3 * f_s, "l_thigh": th_b, "l_shin": kn_bk, "l_shoe": -8 * f_s,
                    "r_thigh": th_f, "r_shin": kn_str, "r_shoe": 10 * f_s,
                    "l_uarm": sh_sw, "l_farm": elb, "r_uarm": sh_bk, "r_farm": elb * 0.7,
                }, dx=travel_sign * stride, dy=bob)
                f += step_len
                pose_at(f, {
                    "head": 2 * f_s, "l_thigh": 14 * f_s, "l_shin": kn_lift, "l_shoe": 10 * f_s,
                    "r_thigh": 2 * f_s, "r_shin": kn_str * 0.5, "r_shoe": 0,
                    "l_uarm": 2 * f_s, "l_farm": elb * 0.6, "r_uarm": 2 * f_s, "r_farm": elb * 0.6,
                }, dx=travel_sign * stride, dy=-bob)
                f += step_len

            pose_at(f, {
                "head": 0, "l_thigh": 2 * f_s, "l_shin": -2 * f_s, "l_shoe": 0,
                "r_thigh": -2 * f_s, "r_shin": -2 * f_s, "r_shoe": 0,
                "l_uarm": 4 * f_s, "l_farm": 14 * f_s, "r_uarm": 8 * f_s, "r_farm": 20 * f_s,
            }, dx=travel_sign * stride * 0.8, dy=bob, easing="CubicOut")
            self._exec_seq("Chạy trên xương" if is_run else "Đi bộ trên xương", seq)
        elif mode == "talk":
            need_end = cur_f + 24
            if need_end >= total_f:
                seq.append(("timeline.insert_frame", {"all_layers": True, "count": need_end - total_f + 1, "advance": False}))
            pose_at(cur_f, {"head": -6 * f_s, "l_uarm": 38 * f_s, "l_farm": 52 * f_s, "r_uarm": 10 * f_s, "r_farm": 42 * f_s})
            pose_at(cur_f + 8, {"head": 5 * f_s, "l_uarm": 24 * f_s, "l_farm": 34 * f_s, "r_uarm": 16 * f_s, "r_farm": 58 * f_s}, dy=-2)
            pose_at(cur_f + 16, {"head": -5 * f_s, "l_uarm": 42 * f_s, "l_farm": 58 * f_s, "r_uarm": 8 * f_s, "r_farm": 36 * f_s}, dy=2)
            pose_at(cur_f + 24, {"head": 0, "l_uarm": 6 * f_s, "l_farm": 16 * f_s, "r_uarm": 10 * f_s, "r_farm": 28 * f_s}, easing="CubicOut")
            self._exec_seq("Đứng nói chuyện", seq)

    def _macro_head_bone(self, angles: tuple[float, ...], step: int = 3) -> None:
        """Rotate neck/head bone across keyframes when rigged, else fallback to whole-element macro."""
        rig = self._detect_rig_bones()
        if rig and "head" in rig[4]:
            arm_layer, cur_f, total_f, _facing, m = rig
            head_b = m["head"]
            seq: list[tuple[str, dict]] = []
            need = cur_f + len(angles) * step
            if need >= total_f:
                seq.append(("timeline.insert_frame", {"all_layers": True, "count": need - total_f + 1, "advance": False}))
            for i, ang in enumerate(angles):
                f = cur_f + i * step
                seq.append(("bone.pose", {"layer": arm_layer, "frame": f, "bone": head_b, "angle": ang}))
                seq.append(("timeline.set_easing", {"layer": arm_layer, "frame": f, "easing": "SineInOut"}))
            self._exec_seq("Chuyển động đầu", seq)
        else:
            self._macro_shake(0, 0, max(abs(a) for a in angles) or 8)

    def _prompt_rename_layer(self) -> None:
        name = simpledialog.askstring("Đổi tên layer", "Nhập tên layer mới:", parent=self)
        if name:
            self._exec("layer.rename", {"name": name})

    def _prompt_insert_frames(self) -> None:
        cnt = simpledialog.askinteger("Thêm khung hình", "Số frame muốn chèn:", initialvalue=12, minvalue=1, maxvalue=500, parent=self)
        if cnt:
            self._exec("timeline.insert_frame", {"count": cnt, "advance": True})

    def _show_guide(self) -> None:
        messagebox.showinfo(
            "TOOL_LM_PHIM -> AniCraft Guide",
            "1. Bấm '▶ AniCraft' trên thanh tiêu đề để bật AniCraft ở chế độ Live (--control 9878).\n"
            "2. Chọn nhân vật / symbol / khung hình bên cửa sổ AniCraft rồi bấm các nút chức năng tương ứng.\n"
            "3. Mọi thao tác đều chạy trực tiếp lên timeline AniCraft và Undo (Ctrl+Z) được ngay!",
            parent=self,
        )

    def _make_tool_button(self, parent: tk.Widget, label: str, icon: str, action, cyan: bool = False) -> tk.Frame:
        fg_col = CYAN_NAV if cyan else TEXT_MAIN
        box = tk.Frame(parent, bg=BG_BTN, highlightbackground=BORDER_BTN, highlightthickness=1, cursor="hand2", height=33)
        box.pack_propagate(False)
        ic = tk.Canvas(box, width=20, height=20, bg=BG_BTN, highlightthickness=0, cursor="hand2")
        ic.pack(side="left", padx=(8, 4))
        _draw_btn_icon(ic, icon, color=fg_col)
        lbl = tk.Label(box, text=label, bg=BG_BTN, fg=fg_col, font=("Segoe UI", 9), anchor="w", cursor="hand2")
        lbl.pack(side="left", fill="both", expand=True, padx=(0, 6))

        def on_enter(_e=None):
            for w in (box, ic, lbl):
                w.configure(bg=BG_BTN_HOVER)

        def on_leave(_e=None):
            for w in (box, ic, lbl):
                w.configure(bg=BG_BTN)

        def on_click(_e=None):
            box.configure(bg=BG_BTN_PRESS)
            self.after(90, on_enter)
            action()

        for w in (box, ic, lbl):
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)
            w.bind("<Button-1>", on_click)
        return box

    def select_tab(self, idx: int) -> None:
        self.active_tab = idx
        for i, lbl in enumerate(self.tab_labels):
            short_lbl, active_lbl = self.tab_specs[i]
            if i == idx:
                lbl.configure(text=active_lbl, bg=TAB_ACTIVE_BG, fg=TEXT_ACTIVE, font=("Segoe UI", 7, "bold"))
            else:
                lbl.configure(text=short_lbl, bg=BG_MAIN, fg=TEXT_MAIN, font=("Segoe UI", 8))
        if idx == 11:
            self.ctrl_strip.pack_forget()
        elif not self.ctrl_strip.winfo_manager():
            self.ctrl_strip.pack(fill="x", pady=(2, 6), before=self.ctrl_sep)
        self._render_tab_content(idx)

    def _render_grid_buttons(self, items: list[tuple[str, str, object]]) -> None:
        for i in range(0, len(items), 2):
            row = tk.Frame(self.content, bg=BG_MAIN)
            row.pack(fill="x", pady=3)
            for col in range(2):
                if i + col < len(items):
                    lbl, ico, fn = items[i + col]
                    btn = self._make_tool_button(row, lbl, ico, fn)
                    btn.pack(side="left", fill="x", expand=True, padx=(0, 4) if col == 0 else (4, 0))
                else:
                    tk.Frame(row, bg=BG_MAIN, height=33).pack(side="left", fill="x", expand=True, padx=(4, 0))

    def _render_tab_content(self, idx: int) -> None:
        for w in self.content.winfo_children():
            w.destroy()

        if idx == 0:  # T I (Tien Ich)
            self._render_grid_buttons([
                ("Cắt xuyên", "cut", lambda: self._exec("modify.punch")),
                ("Dán tại chỗ", "paste_place", lambda: self._exec("edit.paste_in_place", {"float": True})),
                ("Lật ngang", "flip_h", lambda: self._exec("modify.flip_h")),
                ("Lật dọc", "flip_v", lambda: self._exec("modify.flip_v")),
                ("Copy ĐT", "copy_dt", lambda: self._exec("edit.copy")),
                ("Nhân đôi+nén", "dup_group", lambda: self._exec_seq("Nhân đôi+nén", [("edit.duplicate", {"dx": 20, "dy": 0}), ("modify.group", {})])),
                ("Căn dọc", "align_v", lambda: self._exec("align.vcenter")),
                ("Về tâm", "center", lambda: self._exec_seq("Về tâm", [("align.hcenter", {"to_stage": True}), ("align.vcenter", {"to_stage": True})])),
                ("Hoán đổi", "swap", lambda: self._exec("modify.rotate_cw")),
                ("Bằng cao", "match_h", lambda: self._exec("align.match_height")),
                ("Chỉnh âm", "sound", lambda: self._exec("sound.to_keyframes", {"property": "scale_y", "min": 95, "max": 110})),
                ("Copy full", "copy_kf", lambda: self._exec("frames.copy", {"first": 0, "last": 10})),
                ("Dán magne", "magnet", lambda: self._exec("edit.paste", {"float": True})),
                ("Lặp<>Khung", "timeline", lambda: self._exec("timeline.create_tween", {"easing": "CubicInOut"})),
            ])
        elif idx == 1:  # NHAN VAT
            self._render_grid_buttons([
                ("Xuất hiện", "char", lambda: self._macro_fade(True)),
                ("Biến mất", "char", lambda: self._macro_fade(False)),
                ("Sốc-lớp", "char", lambda: self._macro_shake(10, 4)),
                ("Sốc-symbol", "char", lambda: self._macro_shake(6, 0, 8)),
                ("Phím rung", "char", lambda: self._macro_shake(4, 3)),
                ("Lao tới", "char", lambda: self._exec_seq("Lao tới", [("timeline.insert_frame", {"count": 6, "advance": True}), ("timeline.insert_keyframe", {}), ("element.translate", {"dx": 140, "dy": 0}), ("timeline.prev_frame", {}), ("timeline.create_tween", {"easing": "QuintOut"})])),
                ("Hồn lìa xác", "char", lambda: self._exec_seq("Hồn lìa xác", [("edit.duplicate", {"dx": 30, "dy": -40}), ("element.set_alpha", {"alpha": 0.45})])),
                ("Biến hình", "char", lambda: self._exec("timeline.create_shape_tween")),
                ("Phím che", "mask", lambda: self._exec("layer.set_mask", {"mask": True})),
                ("Lướt nhanh", "char", lambda: self._exec("timeline.create_tween", {"easing": "CubicOut"})),
                ("Hóa đá", "char", lambda: self._exec("filter.preset_apply", {"name": "Greyscale"})),
                ("Mờ dần", "char", lambda: self._exec("element.set_alpha", {"alpha": 0.45})),
            ])
        elif idx == 2:  # DAU NGUOI
            self._render_grid_buttons([
                ("Lắc đầu", "head", lambda: self._macro_head_bone((0, -10, 10, -8, 0), 3)),
                ("Tôm lắc đầu", "head", lambda: self._macro_head_bone((0, -15, 15, -12, 12, 0), 2)),
                ("Gật đầu", "head", lambda: self._macro_head_bone((0, -12, 4, -10, 0), 4)),
                ("Lắc đầu 2", "head", lambda: self._macro_head_bone((0, -7, 7, 0), 3)),
                ("Ngẩng đầu", "head", lambda: self._macro_head_bone((0, 14), 5)),
                ("Cúi đầu", "head", lambda: self._macro_head_bone((0, -14), 5)),
                ("Phím sốc", "head", lambda: self._macro_shake(8, 5, 0)),
                ("Xoay đầu", "head", lambda: self._exec("modify.rotate_cw")),
                ("Lắc đầu 3", "head", lambda: self._macro_head_bone((0, -18, 18, 0), 3)),
                ("Tức giận", "head", lambda: self._exec_seq("Tức giận", [("element.set_color_effect", {"style": "tint", "tint": "#ff3b30", "tint_amount": 35})])),
                ("Ráp đầu v.n", "bone", lambda: self._exec("bone.solve", {})),
                ("Lắp đầu", "bone", lambda: self._exec("layer.set_parent", {"keep": True})),
                ("Tách đầu", "head", lambda: self._exec("layer.remove_parent", {"keep": True})),
            ])
        elif idx == 3:  # CHIEN DAU
            self._render_grid_buttons([
                ("C.động cong", "walk", lambda: self._exec("timeline.create_motion_tween")),
                ("H.ứng bóng", "walk", lambda: self._exec("filter.preset_apply", {"name": "Soft Shadow"})),
                ("Bố trận", "grid", lambda: self._exec("align.distribute_h")),
                ("Phát sáng", "feather", lambda: self._exec("filter.preset_apply", {"name": "Neon Glow"})),
                ("Nền lặp", "timeline", lambda: self._exec("timeline.insert_frame", {"count": 24})),
                ("M.rộng nền", "grid", lambda: self._exec("align.match_size", {"to_stage": True})),
                ("Bay vòng", "fx", lambda: self._macro_walk_bob(2, 5, 45, 22)),
                ("Vạn kiếm", "fx", lambda: self._exec("edit.duplicate", {"dx": 28, "dy": -12})),
                ("Phím vỡ", "fx", lambda: self._exec("modify.break_apart")),
                ("Phím nổ", "lightning", lambda: self._macro_shake(14, 14, 0)),
                ("Bóng mờ", "walk", lambda: self._exec("filter.preset_apply", {"name": "Soft Focus"})),
                ("Lơ lửng", "fx", lambda: self._macro_walk_bob(2, 8, 0, 12)),
            ])
        elif idx == 4:  # GOC MAY (Camera)
            self._render_grid_buttons([
                ("Xoay CAM", "cam", lambda: self._exec_seq("Xoay CAM", [("camera.add", {}), ("camera.set", {"rotate_by": 8})])),
                ("Rung CAM", "cam", self._macro_cam_shake),
                ("Xoay cam 2", "cam", lambda: self._exec_seq("Xoay cam 2", [("camera.add", {}), ("camera.set", {"rotate_by": -8})])),
                ("Xoay vòng", "cam", lambda: self._exec_seq("Xoay vòng", [("camera.add", {}), ("camera.set", {"rotate_by": 25})])),
                ("Camera phụ", "cam", lambda: self._exec_seq("Camera phụ", [("camera.add", {}), ("camera.set", {"zoom": 135})])),
                ("Chia MH", "cam", lambda: self._exec("view.grid_show")),
                ("Phím lấy nét", "cam", lambda: self._exec_seq("Lấy nét", [("camera.add", {}), ("camera.set", {"zoom_by": 1.2})])),
                ("Nền đen ĐT", "cam", lambda: self._exec("doc.set_stage", {"background": "#12141c"})),
                ("Độ sâu lớp", "timeline", lambda: self._exec("layer.set_depth", {"depth": 120})),
                ("Ch.cảnh", "cam", lambda: self._exec_seq("Ch.cảnh", [("camera.add", {}), ("camera.set", {"brightness": -60})])),
                ("Reset CAM", "cam", lambda: self._exec("camera.set", {"reset": True})),
                ("Gỡ bộ lọc", "fx", lambda: self._exec("filter.remove", {})),
            ])
        elif idx == 5:  # NOI SUY (3 cols x 6 rows easing curves)
            hdr = tk.Frame(self.content, bg=BG_MAIN)
            hdr.pack(fill="x", pady=(2, 6))
            for title in ("Vào", "Vào-Ra", "Ra"):
                tk.Label(hdr, text=title, bg=BG_MAIN, fg=TEXT_MAIN, font=("Segoe UI", 10)).pack(side="left", expand=True)

            rows = [
                (("Linear", "In", "Linear"), ("Sine", "InOut", "SineInOut"), ("Linear", "Out", "Linear")),
                (("Cubic", "In", "CubicIn"), ("Cubic", "InOut", "CubicInOut"), ("Cubic", "Out", "CubicOut")),
                (("Circ", "In", "CircIn"), ("Circ", "InOut", "CircInOut"), ("Circ", "Out", "CircOut")),
                (("Quint", "In", "QuintIn"), ("Quint", "InOut", "QuintInOut"), ("Quint", "Out", "QuintOut")),
                (("Back", "In", "BackIn"), ("Back", "InOut", "BackInOut"), ("Back", "Out", "BackOut")),
                (("Bounce", "In", "BounceIn"), ("Bounce", "InOut", "BounceInOut"), ("Bounce", "Out", "BounceOut")),
            ]
            for r in rows:
                rf = tk.Frame(self.content, bg=BG_MAIN)
                rf.pack(fill="x", pady=4)
                for fam, dr, preset_name in r:
                    c = tk.Canvas(rf, width=82, height=32, bg=BG_BTN, highlightbackground=BORDER_BTN, highlightthickness=1, cursor="hand2")
                    c.pack(side="left", expand=True, padx=3)
                    _draw_ease_curve(c, fam, dr)
                    c.bind("<Enter>", lambda e, w=c: w.configure(bg=BG_BTN_HOVER))
                    c.bind("<Leave>", lambda e, w=c: w.configure(bg=BG_BTN))
                    c.bind("<Button-1>", lambda e, pn=preset_name: self._exec("timeline.set_easing", {"easing": pn}))
        elif idx == 6:  # LAYER
            self._render_grid_buttons([
                ("Copy KF", "copy_kf", lambda: self._exec("timeline.copy_frames")),
                ("Dán KF", "paste_place", lambda: self._exec("timeline.paste_frames")),
                ("Tách âm", "sound", lambda: self._exec("sound.analyse", {"what": "visemes"})),
                ("Tự động nói", "head", lambda: self._exec("sound.lip_sync", {})),
                ("Trong suốt", "fx", lambda: self._exec("element.set_alpha", {"alpha": 0.5})),
                ("Mờ C.động", "walk", lambda: self._exec("filter.preset_apply", {"name": "Soft Focus"})),
                ("Độc thoại", "cam", lambda: self._exec("layer.toggle_outline")),
                ("Gỡ đ.thoại", "cam", lambda: self._exec("layer.toggle_visible")),
                ("Phím bóng", "fx", lambda: self._exec("filter.preset_apply", {"name": "Hard Shadow"})),
                ("Gỡ bóng", "fx", lambda: self._exec("filter.remove", {})),
                ("Làm mờ", "fx", lambda: self._exec("filter.preset_apply", {"name": "Soft Focus"})),
                ("Hòa Màu", "fx", lambda: self._exec("element.set_blend", {"mode": "multiply"})),
                ("Xếp sole", "timeline", lambda: self._exec("timeline.move_spans", {"from": 0, "by": 2})),
                ("Sắp xếp KF", "timeline", lambda: self._exec("timeline.insert_keyframe", {"advance": True})),
            ])
        elif idx == 7:  # TOI UU
            self._render_grid_buttons([
                ("Sắc nét", "lightning", lambda: self._exec("view.snap_pixels")),
                ("Phím mượt", "feather", lambda: self._exec("timeline.set_easing", {"easing": "CubicInOut"})),
                ("Đều nét", "timeline", lambda: self._exec("element.set_stroke", {"width": 2.2})),
                ("Đổi màu", "palette", lambda: self._exec("element.set_color_effect", {"style": "brightness", "brightness": 15})),
                ("Lụa bay", "walk", lambda: self._exec("bone.set_spring", {"strength": 60, "damping": 35})),
                ("Sóng trận", "grid", lambda: self._exec("modify.envelope")),
                ("Nén ảnh", "fx", lambda: self._exec("modify.convert_to_bitmap")),
                ("Ảnh sắc nét", "lightning", lambda: self._exec("view.snap_pixels", {"on": True})),
                ("Bay mượt", "walk", lambda: self._exec("timeline.set_keep_area", {"keep_area": True})),
                ("Đàn hồi", "walk", lambda: self._exec("timeline.set_easing", {"easing": "ElasticOut"})),
                ("Bit->Vector", "cut", lambda: self._exec("modify.trace_bitmap")),
                ("Vẽ viền", "feather", lambda: self._exec("filter.preset_apply", {"name": "Outline"})),
                ("Tách group", "dup_group", lambda: self._exec("modify.ungroup")),
                ("Nén h.ứng", "dup_group", lambda: self._exec("modify.group")),
            ])
        elif idx == 8:  # THEO LO
            self._render_grid_buttons([
                ("Đổi tên sll", "timeline", self._prompt_rename_layer),
                ("Copy sll", "copy_kf", lambda: self._exec("edit.duplicate", {"dx": 30, "dy": 0})),
                ("Thư mục...", "folder", lambda: self._exec("layer.new_folder")),
                ("Tạo layer", "timeline", lambda: self._exec("layer.new")),
                ("Thêm KF...", "timeline", lambda: self._exec("timeline.insert_keyframe", {"advance": True})),
                ("Thêm theo số", "timeline", self._prompt_insert_frames),
                ("Xóa KF...", "cut", lambda: self._exec("timeline.clear_keyframe")),
                ("Clean", "broom", lambda: self._exec("timeline.remove_tween")),
                ("Group->Symbol", "dup_group", lambda: self._exec("modify.convert_to_symbol", {"kind": "graphic"})),
                ("Copy ĐT...", "copy_dt", lambda: self._exec("edit.copy")),
                ("Clip->Graphic", "swap", lambda: self._exec("symbol.set_kind", {"kind": "graphic"})),
                ("Đổi dài KF", "timeline", lambda: self._exec("timeline.resize_span", {"frames": 24})),
            ])
        elif idx == 9:  # HANH DONG
            self._render_grid_buttons([
                ("Đồng bộ tâm", "center", lambda: self._exec("modify.transform_origin", {"mode": "registration"})),
                ("Đặt lại tâm", "center", lambda: self._exec("modify.reset_transformation_point")),
                ("Copy h.động", "copy_kf", lambda: self._exec("frames.copy", {"first": 0, "last": 20})),
                ("Dán h.động", "paste_place", lambda: self._exec("frames.paste", {"first": 0, "last": 20})),
                ("Đi bộ-ngắn", "walk", lambda: self._macro_bone_motion("walk", cycles=1, step_len=7, stride=46)),
                ("Đi bộ-dài", "walk", lambda: self._macro_bone_motion("walk", cycles=2, step_len=7, stride=50)),
                ("Chạy-ngắn", "walk", lambda: self._macro_bone_motion("run", cycles=1, step_len=5, stride=74)),
                ("Chạy-dài", "walk", lambda: self._macro_bone_motion("run", cycles=2, step_len=5, stride=78)),
                ("Đứng nói", "head", lambda: self._macro_bone_motion("talk")),
                ("Dáng chuẩn", "bone", lambda: self._macro_bone_motion("reset")),
            ])
        elif idx == 10:  # PHIM TAT (14 customizable slots)
            for r in range(7):
                rf = tk.Frame(self.content, bg=BG_MAIN)
                rf.pack(fill="x", pady=4)
                for c in range(2):
                    slot = r * 2 + c
                    saved = self.shortcuts_data[slot]
                    txt = saved["label"] if saved else "+"
                    btn = tk.Label(
                        rf,
                        text=txt,
                        bg=BG_BTN,
                        fg=CYAN_NAV if saved else "#888888",
                        font=("Segoe UI", 9 if saved else 12, "bold"),
                        height=1,
                        pady=4,
                        cursor="hand2",
                        highlightbackground=BORDER_BTN,
                        highlightthickness=1,
                    )
                    btn.pack(side="left", fill="x", expand=True, padx=(0, 4) if c == 0 else (4, 0))
                    btn.bind("<Button-1>", lambda e, s=slot: self._handle_shortcut(s))
                    btn.bind("<Button-3>", lambda e, s=slot: self._edit_shortcut(s))
        elif idx == 11:  # DIEU HUONG
            subbar = tk.Frame(self.content, bg=BG_MAIN)
            subbar.pack(fill="x", pady=(2, 8))
            for si, stitle in enumerate(("Điều hướng", "Nâng cao", "Bộ lọc", "Cá nhân")):
                lbl = tk.Label(
                    subbar,
                    text=stitle,
                    bg=TAB_ACTIVE_BG if si == self.nav_subtab else BG_MAIN,
                    fg=TEXT_ACTIVE if si == self.nav_subtab else TEXT_DIM,
                    font=("Segoe UI", 8, "bold" if si == self.nav_subtab else "normal"),
                    padx=5,
                    pady=3,
                    cursor="hand2",
                )
                lbl.pack(side="left", expand=True, fill="x")
                lbl.bind("<Button-1>", lambda e, k=si: self._switch_nav_sub(k))

            sub_sets = {
                0: [
                    ("Khóa học", "nav", self._show_guide),
                    ("Lồng tiếng", "sound", lambda: self._exec("sound.lip_sync", {})),
                    ("Phần mềm", "nav", self._launch_anicraft),
                    ("Tài nguyên", "folder", lambda: os.startfile(str(BASE_DIR))),
                    ("Tạo mẫu tay", "bone", lambda: self._exec("file.new_sample", {"which": "arm"})),
                    ("Mở NV Rigged", "char", lambda: self._exec("file.open", {"path": str(BASE_DIR / "NhanVatDoiSong12_Rigged.anicraft")})),
                    ("Gắn xương", "bone", lambda: self._exec("bone.solve", {})),
                    ("FAQ", "nav", self._show_guide),
                ],
                1: [
                    ("Mở Khớp IK", "bone", lambda: self._exec("bone.enable_springs", {"enabled": True})),
                    ("Khóa Góc", "bone", lambda: self._exec("bone.set_limits", {"constrain": True, "min": -45, "max": 45})),
                    ("Gắn Cha/Con", "dup_group", lambda: self._exec("layer.set_parent", {"keep": True})),
                    ("Test Phim", "nav", self._play_step_or_test),
                    ("Xuất MP4", "cam", lambda: self._exec("file.export_video", {"path": str(BASE_DIR / "export_out.mp4"), "confirm": True})),
                    ("Xuất GIF", "copy_kf", lambda: self._exec("file.export_gif", {"path": str(BASE_DIR / "export_out.gif"), "confirm": True})),
                ],
                2: [
                    ("Đổ Bóng Mềm", "feather", lambda: self._exec("filter.preset_apply", {"name": "Soft Shadow"})),
                    ("Phát Sáng", "lightning", lambda: self._exec("filter.preset_apply", {"name": "Neon Glow"})),
                    ("Làm Mờ Nền", "fx", lambda: self._exec("filter.preset_apply", {"name": "Soft Focus"})),
                    ("Đen Trắng", "palette", lambda: self._exec("filter.preset_apply", {"name": "Greyscale"})),
                    ("Vẽ Viền Ngoài", "mask", lambda: self._exec("filter.preset_apply", {"name": "Outline"})),
                    ("Xóa Bộ Lọc", "broom", lambda: self._exec("filter.remove", {})),
                ],
                3: [
                    ("Mở Thư Mục", "folder", lambda: os.startfile(str(BASE_DIR))),
                    ("Lưu File", "copy_dt", lambda: self._exec("file.save", {})),
                    ("Xuất PNG", "copy_kf", lambda: self._exec("file.export_png", {"path": str(BASE_DIR / "frame_out.png"), "confirm": True})),
                    ("Hoàn Tác", "swap", lambda: self._exec("edit.undo", {})),
                ],
            }
            nav_btns = sub_sets.get(self.nav_subtab, sub_sets[0])
            for i in range(0, len(nav_btns), 2):
                rf = tk.Frame(self.content, bg=BG_MAIN)
                rf.pack(fill="x", pady=4)
                for col in range(2):
                    if i + col < len(nav_btns):
                        lbl, ico, fn = nav_btns[i + col]
                        b = self._make_tool_button(rf, lbl, ico, fn, cyan=True)
                        b.pack(side="left", fill="x", expand=True, padx=(0, 4) if col == 0 else (4, 0))
                    else:
                        tk.Frame(rf, bg=BG_MAIN, height=33).pack(side="left", fill="x", expand=True, padx=(4, 0))

    def _switch_nav_sub(self, sub: int) -> None:
        self.nav_subtab = sub
        self._render_tab_content(11)

    def _handle_shortcut(self, slot: int) -> None:
        item = self.shortcuts_data[slot]
        if item:
            self._exec(item["cmd"], item.get("params", {}))
        else:
            self._edit_shortcut(slot)

    def _edit_shortcut(self, slot: int) -> None:
        cmd = simpledialog.askstring("Gắn lệnh AniCraft", "Nhập lệnh AniCraft (vd: modify.flip_h, bone.solve, camera.add):", parent=self)
        if not cmd:
            return
        lbl = simpledialog.askstring("Tên nút", "Tên hiển thị trên nút:", initialvalue=cmd.split(".")[-1], parent=self)
        self.shortcuts_data[slot] = {"label": lbl or cmd, "cmd": cmd.strip(), "params": {}}
        self._save_shortcuts()
        self._render_tab_content(10)


if __name__ == "__main__":
    app = ToolLMPhimClone()
    if "--qa-dir" in sys.argv:
        out_dir = Path(sys.argv[sys.argv.index("--qa-dir") + 1])
        out_dir.mkdir(parents=True, exist_ok=True)
        from PIL import Image
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32

        def _snap_tabs():
            hwnd = app.winfo_id()
            # Walk up to top-level window frame
            top = user32.GetAncestor(hwnd, 2)
            for idx in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11):
                app.select_tab(idx)
                app.update_idletasks()
                app.update()
                r = wintypes.RECT()
                user32.GetWindowRect(top, ctypes.byref(r))
                w, h = r.right - r.left, r.bottom - r.top
                hdc_w = user32.GetDC(top)
                hdc_m = gdi32.CreateCompatibleDC(hdc_w)
                hbmp = gdi32.CreateCompatibleBitmap(hdc_w, w, h)
                gdi32.SelectObject(hdc_m, hbmp)
                user32.PrintWindow(top, hdc_m, 2)
                class BMIH(ctypes.Structure):
                    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]
                bmi = BMIH(); bmi.biSize = ctypes.sizeof(BMIH); bmi.biWidth = w; bmi.biHeight = -h; bmi.biPlanes = 1; bmi.biBitCount = 32
                buf = ctypes.create_string_buffer(w * h * 4)
                gdi32.GetDIBits(hdc_m, hbmp, 0, h, buf, ctypes.byref(bmi), 0)
                Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).save(out_dir / f"tab_{idx:02d}.png")
                gdi32.DeleteObject(hbmp); gdi32.DeleteDC(hdc_m); user32.ReleaseDC(top, hdc_w)
            app.destroy()

        app.after(400, _snap_tabs)
    app.mainloop()
