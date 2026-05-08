import tkinter as tk
from tkinter import messagebox
import time
import winsound
import threading


class PomodoroTimer:
    # Timer durations in seconds
    WORK_DURATION = 25 * 60
    SHORT_BREAK = 5 * 60
    LONG_BREAK = 15 * 60
    SESSIONS_BEFORE_LONG_BREAK = 4

    # Color themes - warm light palette
    WORK_COLOR = "#C65A4A"
    SHORT_BREAK_COLOR = "#8BAE8B"
    LONG_BREAK_COLOR = "#6FA3C9"
    BG_COLOR = "#F7F2EC"
    SECONDARY_BG = "#EAE3DB"
    FG_COLOR = "#6F655E"
    MUTED_COLOR = "#D9D2CC"
    HIGHLIGHT_COLOR = "#F8DCCF"
    DIVIDER_COLOR = "#E5E0DA"

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Pomodoro Timer")
        self.root.resizable(False, False)
        self.root.configure(bg=self.BG_COLOR)

        # State
        self.time_left = self.WORK_DURATION
        self.running = False
        self.current_mode = "work"  # work, short_break, long_break
        self.sessions_completed = 0
        self.timer_thread = None
        self._stop_event = threading.Event()

        self._build_ui()
        self._center_window()
        self._update_display()

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    def _build_ui(self):
        frame = tk.Frame(self.root, bg=self.BG_COLOR, padx=40, pady=30)
        frame.pack()

        # Mode label
        self.mode_label = tk.Label(
            frame, text="Work", font=("Segoe UI", 16, "bold"),
            fg=self.WORK_COLOR, bg=self.BG_COLOR,
        )
        self.mode_label.pack(pady=(0, 5))

        # Session counter
        self.session_label = tk.Label(
            frame, text="Sessions: 0", font=("Segoe UI", 11),
            fg=self.MUTED_COLOR, bg=self.BG_COLOR,
        )
        self.session_label.pack(pady=(0, 10))

        # Timer display
        self.timer_label = tk.Label(
            frame, text="25:00", font=("Segoe UI", 72, "bold"),
            fg=self.FG_COLOR, bg=self.BG_COLOR,
        )
        self.timer_label.pack(pady=10)

        # Progress bar
        self.progress_canvas = tk.Canvas(
            frame, width=300, height=8, bg=self.SECONDARY_BG,
            highlightthickness=0,
        )
        self.progress_canvas.pack(pady=5)
        self.progress_bar = self.progress_canvas.create_rectangle(
            0, 0, 0, 8, fill=self.WORK_COLOR,
        )

        # Buttons
        btn_frame = tk.Frame(frame, bg=self.BG_COLOR)
        btn_frame.pack(pady=20)

        btn_opts = {
            "font": ("Segoe UI", 12, "bold"),
            "width": 8,
        }

        self.start_btn = tk.Button(
            btn_frame, text="Start", fg="#fff", bg=self.WORK_COLOR,
            command=self._toggle_start, relief="flat", bd=0, **btn_opts,
        )
        self.start_btn.grid(row=0, column=0, padx=5)

        self.reset_btn = tk.Button(
            btn_frame, text="Reset", fg=self.FG_COLOR, bg=self.SECONDARY_BG,
            command=self._reset, relief="flat", bd=0, **btn_opts,
        )
        self.reset_btn.grid(row=0, column=1, padx=5)

        self.skip_btn = tk.Button(
            btn_frame, text="Skip", fg="#fff", bg=self.MUTED_COLOR,
            command=self._skip, relief="flat", bd=0, **btn_opts,
        )
        self.skip_btn.grid(row=0, column=2, padx=5)

    # --- Timer logic ---

    def _get_total_for_mode(self, mode):
        if mode == "work":
            return self.WORK_DURATION
        elif mode == "short_break":
            return self.SHORT_BREAK
        return self.LONG_BREAK

    def _update_display(self):
        minutes = self.time_left // 60
        seconds = self.time_left % 60
        self.timer_label.config(text=f"{minutes:02d}:{seconds:02d}")

        # Progress bar
        total = self._get_total_for_mode(self.current_mode)
        elapsed = total - self.time_left
        ratio = elapsed / total if total > 0 else 0
        self.progress_canvas.coords(self.progress_bar, 0, 0, 300 * ratio, 6)
        self.progress_canvas.itemconfig(self.progress_bar, fill=self._get_color())

    def _get_color(self):
        if self.current_mode == "work":
            return self.WORK_COLOR
        elif self.current_mode == "short_break":
            return self.SHORT_BREAK_COLOR
        return self.LONG_BREAK_COLOR

    def _toggle_start(self):
        if self.running:
            self._pause()
        else:
            self._start()

    def _start(self):
        self.running = True
        self.start_btn.config(text="Pause")
        self._stop_event.clear()
        self.timer_thread = threading.Thread(target=self._countdown, daemon=True)
        self.timer_thread.start()

    def _pause(self):
        self.running = False
        self.start_btn.config(text="Start")
        self._stop_event.set()

    def _reset(self):
        self._pause()
        self.current_mode = "work"
        self.sessions_completed = 0
        self.time_left = self.WORK_DURATION
        self._apply_theme()
        self._update_display()

    def _skip(self):
        self._pause()
        self._advance_to_next_mode()

    def _countdown(self):
        while self.time_left > 0 and not self._stop_event.is_set():
            self._stop_event.wait(1)
            if self._stop_event.is_set():
                return
            self.time_left -= 1
            self.root.after(0, self._update_display)

        # Timer finished
        if self.time_left <= 0:
            self.root.after(0, self._on_timer_complete)

    def _on_timer_complete(self):
        self._pause()
        self._play_sound()

        if self.current_mode == "work":
            self.sessions_completed += 1
            self.session_label.config(text=f"Sessions: {self.sessions_completed}")

        messagebox.showinfo(
            "Time's up!",
            f"{'Work session done! Take a break.' if self.current_mode == 'work' else 'Break over, back to work!'}",
        )

        self._advance_to_next_mode()

    def _advance_to_next_mode(self):
        if self.current_mode == "work":
            if self.sessions_completed % self.SESSIONS_BEFORE_LONG_BREAK == 0:
                self.current_mode = "long_break"
            else:
                self.current_mode = "short_break"
        else:
            self.current_mode = "work"

        self.time_left = self._get_total_for_mode(self.current_mode)
        self._apply_theme()
        self._update_display()
        # Auto-start next phase
        self._start()

    def _apply_theme(self):
        color = self._get_color()
        mode_names = {"work": "Work", "short_break": "Short Break", "long_break": "Long Break"}
        self.mode_label.config(text=mode_names[self.current_mode], fg=color)
        self.start_btn.config(bg=color)

    def _play_sound(self):
        """Play a simple Windows beep sound."""
        try:
            for _ in range(3):
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
                time.sleep(0.3)
        except Exception:
            pass

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    PomodoroTimer().run()
