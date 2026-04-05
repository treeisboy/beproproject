import tkinter as tk
from tkinter import messagebox
import random
import time

# ── 설정 ──────────────────────────────────────────
LEVELS = {
    "쉬움":   {"rows": 9,  "cols": 9,  "mines": 10},
    "보통":   {"rows": 16, "cols": 16, "mines": 40},
    "어려움": {"rows": 16, "cols": 30, "mines": 99},
}

COLOR_MAP = {
    1: "#1565C0", 2: "#2E7D32", 3: "#C62828",
    4: "#4A148C", 5: "#BF360C", 6: "#00838F",
    7: "#4E342E", 8: "#546E7A",
}

BG       = "#FFF8E1"
BTN_UP   = "#A5D6A7"   # 열리지 않은 칸
BTN_DOWN = "#F9FBE7"   # 열린 칸
FLAG_CLR = "#FF7043"


class AppleMinesweeper:
    def __init__(self, root):
        self.root = root
        self.root.title("🍎 사과 지뢰찾기")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.level  = tk.StringVar(value="쉬움")
        self.rows   = 0
        self.cols   = 0
        self.mines  = 0
        self.board  = []   # 숫자/-1(사과)
        self.btns   = []   # Button 위젯
        self.revealed = []
        self.flagged  = []
        self.first_click = True
        self.game_over   = False
        self.start_time  = None
        self.timer_id    = None

        self._build_ui()
        self._new_game()

    # ── UI 구성 ────────────────────────────────────
    def _build_ui(self):
        # 상단 컨트롤
        top = tk.Frame(self.root, bg=BG, pady=6)
        top.pack(fill="x")

        tk.Label(top, text="🍎 사과 지뢰찾기", font=("맑은 고딕", 16, "bold"),
                 bg=BG, fg="#C62828").pack(side="left", padx=10)

        for lv in LEVELS:
            tk.Radiobutton(top, text=lv, variable=self.level, value=lv,
                           command=self._new_game,
                           bg=BG, font=("맑은 고딕", 10),
                           activebackground=BG).pack(side="left", padx=4)

        tk.Button(top, text="🔄 새 게임", command=self._new_game,
                  font=("맑은 고딕", 10, "bold"), bg="#FFCC80",
                  relief="flat", padx=8).pack(side="right", padx=10)

        # 정보 바 (남은 사과 / 타이머)
        info = tk.Frame(self.root, bg="#FFECB3", pady=4)
        info.pack(fill="x")

        self.lbl_mines = tk.Label(info, text="🍎 10", font=("맑은 고딕", 12, "bold"),
                                   bg="#FFECB3", fg="#C62828")
        self.lbl_mines.pack(side="left", padx=16)

        self.lbl_status = tk.Label(info, text="😊", font=("맑은 고딕", 14),
                                    bg="#FFECB3")
        self.lbl_status.pack(side="left", expand=True)

        self.lbl_timer = tk.Label(info, text="⏱ 0s", font=("맑은 고딕", 12, "bold"),
                                   bg="#FFECB3", fg="#555")
        self.lbl_timer.pack(side="right", padx=16)

        # 게임 보드 프레임
        self.board_frame = tk.Frame(self.root, bg=BG)
        self.board_frame.pack(padx=8, pady=8)

    # ── 새 게임 ────────────────────────────────────
    def _new_game(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

        cfg = LEVELS[self.level.get()]
        self.rows, self.cols, self.mines = cfg["rows"], cfg["cols"], cfg["mines"]
        self.board     = [[0]*self.cols for _ in range(self.rows)]
        self.revealed  = [[False]*self.cols for _ in range(self.rows)]
        self.flagged   = [[False]*self.cols for _ in range(self.rows)]
        self.first_click = True
        self.game_over   = False
        self.start_time  = None
        self.remaining   = self.mines

        self.lbl_mines.config(text=f"🍎 {self.remaining}")
        self.lbl_status.config(text="😊")
        self.lbl_timer.config(text="⏱ 0s")

        # 버튼 재생성
        for w in self.board_frame.winfo_children():
            w.destroy()
        self.btns = []

        for r in range(self.rows):
            row_btns = []
            for c in range(self.cols):
                btn = tk.Button(
                    self.board_frame, width=2, height=1,
                    font=("맑은 고딕", 9, "bold"),
                    bg=BTN_UP, relief="raised", bd=2,
                )
                btn.grid(row=r, column=c, padx=1, pady=1)
                btn.bind("<Button-1>",         lambda e, r=r, c=c: self._left_click(r, c))
                btn.bind("<Button-3>",         lambda e, r=r, c=c: self._right_click(r, c))
                btn.bind("<Button-2>",         lambda e, r=r, c=c: self._right_click(r, c))
                row_btns.append(btn)
            self.btns.append(row_btns)

    # ── 지뢰 배치 (첫 클릭 후) ─────────────────────
    def _place_mines(self, safe_r, safe_c):
        safe = {(safe_r + dr, safe_c + dc)
                for dr in range(-1, 2) for dc in range(-1, 2)}
        candidates = [(r, c) for r in range(self.rows) for c in range(self.cols)
                      if (r, c) not in safe]
        for r, c in random.sample(candidates, self.mines):
            self.board[r][c] = -1

        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] == -1:
                    continue
                self.board[r][c] = sum(
                    1 for dr in range(-1, 2) for dc in range(-1, 2)
                    if 0 <= r+dr < self.rows and 0 <= c+dc < self.cols
                    and self.board[r+dr][c+dc] == -1
                )

    # ── 클릭 처리 ──────────────────────────────────
    def _left_click(self, r, c):
        if self.game_over or self.flagged[r][c] or self.revealed[r][c]:
            return
        if self.first_click:
            self.first_click = False
            self._place_mines(r, c)
            self.start_time = time.time()
            self._tick()

        if self.board[r][c] == -1:
            self._lose(r, c)
        else:
            self._reveal(r, c)
            self._check_win()

    def _right_click(self, r, c):
        if self.game_over or self.revealed[r][c]:
            return
        if self.flagged[r][c]:
            self.flagged[r][c] = False
            self.btns[r][c].config(text="", fg="black", bg=BTN_UP)
            self.remaining += 1
        else:
            self.flagged[r][c] = True
            self.btns[r][c].config(text="🚩", fg=FLAG_CLR, bg=BTN_UP)
            self.remaining -= 1
        self.lbl_mines.config(text=f"🍎 {self.remaining}")

    # ── 칸 열기 (BFS) ──────────────────────────────
    def _reveal(self, r, c):
        queue = [(r, c)]
        while queue:
            cr, cc = queue.pop()
            if not (0 <= cr < self.rows and 0 <= cc < self.cols):
                continue
            if self.revealed[cr][cc] or self.flagged[cr][cc]:
                continue
            self.revealed[cr][cc] = True
            n = self.board[cr][cc]
            btn = self.btns[cr][cc]
            btn.config(relief="flat", bg=BTN_DOWN, state="disabled",
                       disabledforeground=COLOR_MAP.get(n, "#333"))
            if n == 0:
                btn.config(text="")
                for dr in range(-1, 2):
                    for dc in range(-1, 2):
                        queue.append((cr+dr, cc+dc))
            else:
                btn.config(text=str(n))

    # ── 승패 ───────────────────────────────────────
    def _lose(self, br, bc):
        self.game_over = True
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
        self.lbl_status.config(text="😵")
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] == -1:
                    self.btns[r][c].config(text="🍎", bg="#FFCDD2",
                                            relief="flat", state="disabled")
        self.btns[br][bc].config(bg="#EF5350")
        messagebox.showinfo("게임 오버", "🍎 사과를 밟았어요!\n다시 도전해 보세요! 😊")

    def _check_win(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] != -1 and not self.revealed[r][c]:
                    return
        self.game_over = True
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
        elapsed = int(time.time() - self.start_time)
        self.lbl_status.config(text="🎉")
        messagebox.showinfo("🎉 성공!", f"모든 사과를 피했어요!\n클리어 시간: {elapsed}초")

    # ── 타이머 ─────────────────────────────────────
    def _tick(self):
        if self.game_over or self.start_time is None:
            return
        elapsed = int(time.time() - self.start_time)
        self.lbl_timer.config(text=f"⏱ {elapsed}s")
        self.timer_id = self.root.after(1000, self._tick)


# ── 실행 ───────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    AppleMinesweeper(root)
    root.mainloop()