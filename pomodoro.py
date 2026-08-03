"""番茄钟桌面应用。

这个脚本通过 tkinter 创建一个可交互的番茄钟界面，支持：
- 工作计时、短休息、长休息三种模式切换
- 开始、暂停、跳过、重置等操作
- 窗口置顶和快捷键控制
- 记录今日完成番茄次数，并保存到本地 JSON 文件
"""

import tkinter as tk
from tkinter import ttk, messagebox
import winsound
import json
import os
from datetime import date, datetime

# ====== 默认时长配置 ======
# 工作时长、短休息时长、长休息时长，单位都是分钟
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
# 完成多少个番茄工作后，进入一次长休息
SESSIONS_BEFORE_LONG = 4
# 历史记录文件保存路径，存放今日完成的番茄次数
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_history.json")

# ====== 字体配置 ======
FONT_TITLE = ("Microsoft YaHei", 14, "bold")
FONT_MODE = ("Microsoft YaHei", 20, "bold")
FONT_TIMER = ("Consolas", 56, "bold")
FONT_LABEL = ("Microsoft YaHei", 10)
FONT_SESSION = ("Microsoft YaHei", 10)
FONT_STATS = ("Microsoft YaHei", 9)

# ====== 颜色配置 ======
# 通过统一的配色方案让界面更像一个现代桌面应用
COLOR_BG = "#1e1e2e"
COLOR_FRAME = "#2a2a3c"
COLOR_TEXT = "#cdd6f4"
COLOR_ACCENT = "#89b4fa"
COLOR_BREAK = "#a6e3a1"
COLOR_LONG_BREAK = "#f9e2af"
COLOR_BUTTON = "#45475a"
COLOR_BUTTON_ACTIVE = "#585b70"
COLOR_PROGRESS = "#89b4fa"
COLOR_PAUSE_BG = "#2a1a2e"


class PomodoroApp:
    def __init__(self, root):
        # 保存根窗口对象，后续所有界面操作都基于它
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("380x590")
        self.root.resizable(False, False)
        self.root.configure(bg=COLOR_BG)
        # 拦截关闭窗口事件，防止在计时器运行时直接退出
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # ====== 初始化计时相关状态 ======
        # 将分钟转换为秒，便于后续用秒级倒计时
        self.work_sec = WORK_MIN * 60
        self.short_break_sec = SHORT_BREAK_MIN * 60
        self.long_break_sec = LONG_BREAK_MIN * 60

        # 当前模式：work 表示工作中，short_break 表示短休息，long_break 表示长休息
        self.mode = "work"
        # 剩余时间，初始为工作时长
        self.remaining = self.work_sec
        # 计时器是否正在运行
        self.running = False
        # 已完成的番茄工作次数，用于 UI 中显示小圆点和轮次提示
        self.completed_sessions = 0
        # 今日已完成的番茄次数，用于统计和历史记录
        self.today_sessions = 0
        # 保存定时器任务的 ID，便于取消后续事件
        self.after_id = None
        # 结束提示闪烁计数器
        self.flash_count = 0

        # ====== 初始化应用 ======
        # 先读取历史记录，再创建界面，最后刷新显示和绑定快捷键
        self._load_history()
        self._build_ui()
        self._update_display()
        self._bind_keys()

    # ========== 历史记录 ==========
    # 通过一个 JSON 文件保存“今日完成番茄数”，即使关闭程序也不会丢失

    def _load_history(self):
        # 读取本地历史文件；如果文件不存在或者内容损坏，则视为今天还没有记录
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            today_str = str(date.today())
            self.today_sessions = data.get("daily", {}).get(today_str, 0)
        except (FileNotFoundError, json.JSONDecodeError):
            self.today_sessions = 0

    def _save_history(self):
        # 每次完成一个工作阶段后，更新当天的番茄计数并写回文件
        today_str = str(date.today())
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            data = {"daily": {}}

        data["daily"][today_str] = self.today_sessions
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ========== UI ==========

    def _build_ui(self):
        # --- 标题 ---
        title = tk.Label(
            self.root, text="番茄钟", font=FONT_TITLE,
            bg=COLOR_BG, fg=COLOR_ACCENT
        )
        title.pack(pady=(20, 4))

        # --- 模式标签 ---
        self.mode_label = tk.Label(
            self.root, text="工作中", font=FONT_MODE,
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.mode_label.pack(pady=(0, 10))

        # --- 计时器 ---
        self.timer_label = tk.Label(
            self.root, text="25:00", font=FONT_TIMER,
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.timer_label.pack(pady=(0, 10))

        # --- 进度条 ---
        self.progress = ttk.Progressbar(
            self.root, length=300, mode="determinate",
            style="Pomodoro.Horizontal.TProgressbar"
        )
        self.progress.pack(pady=(0, 12))

        # --- 今日统计 ---
        self.stats_label = tk.Label(
            self.root, text="", font=FONT_STATS,
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.stats_label.pack(pady=(0, 4))

        # --- 会话计数 ---
        self.session_label = tk.Label(
            self.root, text="完成: 0 个番茄", font=FONT_SESSION,
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.session_label.pack(pady=(0, 6))

        # --- 番茄图标 ---
        self.tomato_frame = tk.Frame(self.root, bg=COLOR_BG)
        self.tomato_frame.pack(pady=(0, 10))

        # --- 时长设置区域 ---
        settings_frame = tk.Frame(self.root, bg=COLOR_FRAME, padx=16, pady=12)
        settings_frame.pack(pady=(0, 10))

        tk.Label(settings_frame, text="时长设置（分钟）", font=FONT_LABEL,
                 bg=COLOR_FRAME, fg=COLOR_TEXT).pack(anchor="w", pady=(0, 8))

        self._make_spin_row(settings_frame, "工作时间", self.work_sec // 60, 1, 120, "work")
        self._make_spin_row(settings_frame, "短休息", self.short_break_sec // 60, 1, 60, "short")
        self._make_spin_row(settings_frame, "长休息", self.long_break_sec // 60, 1, 60, "long")

        # --- 按钮 ---
        btn_frame = tk.Frame(self.root, bg=COLOR_BG)
        btn_frame.pack(pady=(0, 4))

        self.start_btn = tk.Button(
            btn_frame, text="开 始", font=("Microsoft YaHei", 12, "bold"),
            width=9, bg=COLOR_ACCENT, fg="#1e1e2e",
            activebackground=COLOR_BUTTON_ACTIVE,
            relief="flat", borderwidth=0, cursor="hand2",
            command=self._toggle_run
        )
        self.start_btn.pack(side="left", padx=4)

        self.skip_btn = tk.Button(
            btn_frame, text="跳 过", font=("Microsoft YaHei", 12, "bold"),
            width=9, bg=COLOR_BUTTON, fg=COLOR_TEXT,
            activebackground=COLOR_BUTTON_ACTIVE,
            relief="flat", borderwidth=0, cursor="hand2",
            command=self._skip
        )
        self.skip_btn.pack(side="left", padx=4)

        self.reset_btn = tk.Button(
            btn_frame, text="重 置", font=("Microsoft YaHei", 12, "bold"),
            width=9, bg=COLOR_BUTTON, fg=COLOR_TEXT,
            activebackground=COLOR_BUTTON_ACTIVE,
            relief="flat", borderwidth=0, cursor="hand2",
            command=self._reset
        )
        self.reset_btn.pack(side="left", padx=4)

        # --- 窗口置顶 ---
        self.top_var = tk.BooleanVar(value=True)
        top_cb = tk.Checkbutton(
            self.root, text="窗口置顶", variable=self.top_var,
            command=self._toggle_top, font=FONT_LABEL,
            bg=COLOR_BG, fg=COLOR_TEXT, selectcolor=COLOR_FRAME,
            activebackground=COLOR_BG, activeforeground=COLOR_TEXT
        )
        top_cb.pack(pady=(6, 2))

        # --- 快捷键提示 ---
        hint = tk.Label(
            self.root, text="快捷键: 空格=开始/暂停  R=重置  S=跳过",
            font=("Microsoft YaHei", 8), bg=COLOR_BG, fg="#585b70"
        )
        hint.pack(pady=(2, 0))

        # --- 进度条样式 ---
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Pomodoro.Horizontal.TProgressbar",
            troughcolor=COLOR_FRAME, background=COLOR_PROGRESS,
            thickness=8, borderwidth=0
        )

        self.root.attributes("-topmost", True)

    def _make_spin_row(self, parent, label, value, min_val, max_val, tag):
        row = tk.Frame(parent, bg=COLOR_FRAME)
        row.pack(fill="x", pady=2)

        tk.Label(row, text=label, font=FONT_LABEL,
                 bg=COLOR_FRAME, fg=COLOR_TEXT, width=8, anchor="w").pack(side="left")

        var = tk.IntVar(value=value)
        setattr(self, f"_{tag}_var", var)

        sb = tk.Spinbox(
            row, from_=min_val, to=max_val, increment=1,
            textvariable=var, width=5, font=FONT_LABEL,
            justify="center", relief="flat",
            bg=COLOR_BUTTON, fg=COLOR_TEXT,
            buttonbackground=COLOR_BUTTON,
            selectbackground=COLOR_ACCENT,
            command=lambda t=tag: self._on_setting_change(t)
        )
        sb.pack(side="right")

    # ========== 键盘快捷键 ==========

    def _bind_keys(self):
        self.root.bind("<space>", lambda e: self._toggle_run())
        self.root.bind("<r>", lambda e: self._reset())
        self.root.bind("<R>", lambda e: self._reset())
        self.root.bind("<s>", lambda e: self._skip())
        self.root.bind("<S>", lambda e: self._skip())

    # ========== 逻辑 ==========
    # 这一部分是程序的核心控制流，负责处理用户操作、倒计时以及模式切换

    def _on_setting_change(self, tag):
        # 当用户修改“工作时间/短休息/长休息”的数值后，更新对应的秒数
        minutes = getattr(self, f"_{tag}_var").get()
        seconds = minutes * 60
        if tag == "work":
            self.work_sec = seconds
        elif tag == "short":
            self.short_break_sec = seconds
        else:
            self.long_break_sec = seconds

        # 如果当前没有运行，且正在显示的正是被修改的那个模式，就立刻刷新显示
        if not self.running and self.mode == tag:
            self.remaining = seconds
            self._update_display()

    def _toggle_run(self):
        # 开始/暂停切换逻辑
        if self.running:
            # 当前正在运行，点击后暂停：取消下一个 1 秒的计时任务
            self.running = False
            if self.after_id:
                self.root.after_cancel(self.after_id)
                self.after_id = None
            self.start_btn.config(text="继 续", bg=COLOR_ACCENT)
            self.root.configure(bg=COLOR_PAUSE_BG)
            self.timer_label.config(fg=COLOR_ACCENT)
        else:
            # 当前未运行，点击后开始：设置为运行状态并触发计时器
            self.running = True
            self.start_btn.config(text="暂 停", bg="#f38ba8")
            self.root.configure(bg=COLOR_BG)
            self.timer_label.config(fg=COLOR_TEXT)
            self._tick()

    def _skip(self):
        # 跳过当前阶段：直接把剩余时间置为 0，然后触发完成逻辑
        if self.running:
            self.running = False
            if self.after_id:
                self.root.after_cancel(self.after_id)
                self.after_id = None
        self.remaining = 0
        self.start_btn.config(text="开 始", bg=COLOR_ACCENT)
        self.root.configure(bg=COLOR_BG)
        self.timer_label.config(fg=COLOR_TEXT)
        self._on_finish()

    def _reset(self):
        # 重置整个番茄钟状态：回到工作模式、清空完成数、重置计时器
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.mode = "work"
        self.completed_sessions = 0
        self.remaining = self.work_sec
        self.start_btn.config(text="开 始", bg=COLOR_ACCENT)
        self.root.configure(bg=COLOR_BG)
        self.timer_label.config(fg=COLOR_TEXT)
        self._update_display()

    def _tick(self):
        # 每隔 1 秒执行一次，减少剩余时间并持续刷新界面
        if not self.running:
            return

        if self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            # 使用 after() 安排下一次执行，避免阻塞主线程
            self.after_id = self.root.after(1000, self._tick)
        else:
            # 计时结束，停止运行，并进入结束处理流程
            self.running = False
            self.start_btn.config(text="开 始", bg=COLOR_ACCENT)
            self._on_finish()

    def _on_finish(self):
        # 计时结束后执行的统一处理逻辑：提示音、闪烁、更新完成计数、切换模式
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        self._flash()

        if self.mode == "work":
            # 完成一个工作阶段后，增加完成计数和今日统计
            self.completed_sessions += 1
            self.today_sessions += 1
            self._save_history()
            # 每完成指定数量个番茄，进入长休息，否则进入短休息
            if self.completed_sessions % SESSIONS_BEFORE_LONG == 0:
                self.mode = "long_break"
                self.remaining = self.long_break_sec
            else:
                self.mode = "short_break"
                self.remaining = self.short_break_sec
        else:
            # 休息结束后回到工作模式
            self.mode = "work"
            self.remaining = self.work_sec

        self._update_display()

    def _flash(self):
        # 结束提示的闪烁效果，给用户一个明显的“完成”反馈
        if self.flash_count >= 6:
            self.flash_count = 0
            self.root.configure(bg=COLOR_BG)
            self.timer_label.config(fg=COLOR_TEXT)
            return
        current = self.root.cget("bg")
        self.root.configure(bg=COLOR_ACCENT if current == COLOR_BG else COLOR_BG)
        self.flash_count += 1
        self.root.after(200, self._flash)

    def _update_display(self):
        # 根据当前状态刷新界面上的所有内容：时间、模式、进度条、统计、图标
        mins, secs = divmod(self.remaining, 60)
        self.timer_label.config(text=f"{mins:02d}:{secs:02d}")

        mode_text = {"work": "工作中", "short_break": "短休息", "long_break": "长休息"}
        mode_color = {"work": COLOR_ACCENT, "short_break": COLOR_BREAK, "long_break": COLOR_LONG_BREAK}
        self.mode_label.config(text=mode_text[self.mode], fg=mode_color[self.mode])

        total = {"work": self.work_sec, "short_break": self.short_break_sec,
                 "long_break": self.long_break_sec}[self.mode]
        self.progress["maximum"] = total
        self.progress["value"] = total - self.remaining

        # 今日统计：以“番茄个数 × 工作时长”估算专注分钟数
        focus_min = self.today_sessions * (self.work_sec // 60)
        self.stats_label.config(text=f"今日: {self.today_sessions} 个番茄  |  专注: {focus_min} 分钟")

        # 番茄图标：用圆点表示已完成的番茄工作次数
        for w in self.tomato_frame.winfo_children():
            w.destroy()
        row_sessions = self.completed_sessions
        for i in range(row_sessions):
            color = COLOR_LONG_BREAK if (i + 1) % SESSIONS_BEFORE_LONG == 0 else "#ef4444"
            tk.Label(
                self.tomato_frame, text="●", font=("", 11),
                bg=COLOR_BG, fg=color
            ).pack(side="left", padx=3)

        # 下一轮提示：说明接下来是短休息还是长休息
        if self.mode == "work":
            next_hint = "长休息" if (self.completed_sessions + 1) % SESSIONS_BEFORE_LONG == 0 else "短休息"
            self.session_label.config(
                text=f"本轮: {self.completed_sessions % SESSIONS_BEFORE_LONG + 1}/{SESSIONS_BEFORE_LONG}  |  下一轮: {next_hint}"
            )
        else:
            self.session_label.config(
                text=f"已完成 {self.completed_sessions} 个番茄，休息一下吧"
            )

        self.root.title(f"番茄钟 - {mins:02d}:{secs:02d} [{mode_text[self.mode]}]")

    def _toggle_top(self):
        # 切换窗口置顶状态，方便用户在工作时始终看到计时器
        self.root.attributes("-topmost", self.top_var.get())

    def _on_close(self):
        # 如果正在运行，弹出确认框，避免误关窗口导致计时中断
        if self.running:
            ok = messagebox.askokcancel("确认退出", "计时器正在运行，确定要退出吗？")
            if not ok:
                return
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroApp(root)
    root.mainloop()
