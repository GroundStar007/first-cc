# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

A single-file tkinter Pomodoro timer desktop app for Windows. No external dependencies — uses only Python standard library (`tkinter`, `winsound`, `json`, `datetime`).

## Commands

```bash
# Run the app
python pomodoro.py
```

There is no build step, package manager, linter, or test suite configured.

## Architecture

`pomodoro.py` — the entire application (~440 lines), structured as a single `PomodoroApp` class.

**State machine:**
- Three modes: `work` → `short_break` ↔ `work`; every 4th work cycle goes to `long_break` instead of `short_break`.
- `_tick()` runs a 1-second countdown loop via `tk.after()` (non-blocking). When `remaining` hits 0, `_on_finish()` transitions modes and triggers a beep + background flash.

**Persistence:**
- `pomodoro_history.json` stores daily Pomodoro counts (`{"daily": {"YYYY-MM-DD": N}}`).
- `_load_history()` reads on startup; `_save_history()` writes after every completed work session.

**UI:**
- Built with `tk.Label`, `ttk.Progressbar`, `tk.Button`, `tk.Spinbox`, and `tk.Checkbutton`.
- Dark theme defined via `COLOR_*` constants at module level.
- Window is always-on-top by default (`-topmost`).
- Keyboard shortcuts: Space (start/pause), R (reset), S (skip).

**Key variables on `PomodoroApp`:**
| Variable | Purpose |
|---|---|
| `mode` | `"work"`, `"short_break"`, or `"long_break"` |
| `remaining` | Seconds left in current session |
| `completed_sessions` | Pomodoros completed this session (resets on `_reset`) |
| `today_sessions` | Pomodoros completed today (persisted) |
| `after_id` | `tk.after()` job ID for the active tick loop |

**Style notes:**
- All fonts reference "Microsoft YaHei" (Chinese system font) and Consolas.
- Comments are in Chinese.
- `winsound.MessageBeep` is Windows-only — the app won't beep on other platforms.
