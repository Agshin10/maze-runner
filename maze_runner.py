"""Maze Runner: randomized mazes, keyboard controls, and a BFS shortest-path hint."""
from __future__ import annotations

import random
import json
import tkinter as tk
from collections import deque
from pathlib import Path
from time import monotonic
from tkinter import ttk

BG = "#f2eee4"
PANEL = "#fcfaf4"
TEXT = "#2f3028"
MUTED = "#727364"
ACCENT = "#b85f3e"
WALL = "#515946"
START = "#dde6cd"
EXIT = "#eec8a8"
HINT = "#d59e32"
PLAYER = "#6d5478"
BORDER = "#d9d5c8"
PAD = 22
RECORDS_FILE = Path(__file__).with_name("records.json")

SIZES = {
    "Easy": (12, 9, 43),
    "Medium": (18, 12, 35),
    "Hard": (28, 18, 24),
    "Extra Hard": (40, 25, 18),
}
BRAID_CHANCE = {"Easy": 0.025, "Medium": 0.05, "Hard": 0.085, "Extra Hard": 0.12}
DIRECTIONS = [
    ("N", 0, -1, "S"),
    ("E", 1, 0, "W"),
    ("S", 0, 1, "N"),
    ("W", -1, 0, "E"),
]


def format_time(seconds: int) -> str:
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def load_records() -> dict[str, dict[str, int]]:
    try:
        raw = json.loads(RECORDS_FILE.read_text(encoding="utf-8"))
        return {name: {"time": int(value["time"]), "moves": int(value["moves"])} for name, value in raw.items()}
    except (OSError, json.JSONDecodeError, TypeError, KeyError, ValueError, AttributeError):
        return {}


def save_records(records: dict[str, dict[str, int]]) -> None:
    RECORDS_FILE.write_text(json.dumps(records, indent=2), encoding="utf-8")


def make_maze(width: int, height: int, loop_chance: float) -> list[list[dict[str, bool]]]:
    """Carve a randomized maze, then add occasional links to create extra choices."""
    cells = [[{wall: True for wall, *_ in DIRECTIONS} for _ in range(width)] for _ in range(height)]
    visited = {(0, 0)}
    stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        options = []
        for wall, dx, dy, opposite in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in visited:
                options.append((nx, ny, wall, opposite))
        if not options:
            stack.pop()
            continue
        nx, ny, wall, opposite = random.choice(options)
        cells[y][x][wall] = False
        cells[ny][nx][opposite] = False
        visited.add((nx, ny))
        stack.append((nx, ny))
    # Braid a few remaining internal walls so the maze has loops and crossings.
    for y in range(height):
        for x in range(width):
            for wall, dx, dy, opposite in (DIRECTIONS[1], DIRECTIONS[2]):
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and 0 <= ny < height and cells[y][x][wall] and random.random() < loop_chance:
                    cells[y][x][wall] = False
                    cells[ny][nx][opposite] = False
    return cells


def shortest_path(cells: list[list[dict[str, bool]]], start: tuple[int, int], goal: tuple[int, int]) -> list[tuple[int, int]]:
    """Return the shortest route through the maze using breadth-first search."""
    height, width = len(cells), len(cells[0])
    queue = deque([start])
    previous: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    while queue:
        x, y = queue.popleft()
        if (x, y) == goal:
            break
        for wall, dx, dy, _opposite in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if not cells[y][x][wall] and 0 <= nx < width and 0 <= ny < height and (nx, ny) not in previous:
                previous[(nx, ny)] = (x, y)
                queue.append((nx, ny))
    if goal not in previous:
        return []
    route = []
    current: tuple[int, int] | None = goal
    while current is not None:
        route.append(current)
        current = previous[current]
    return list(reversed(route))


class MazeRunner:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.difficulty = tk.StringVar(value="Medium")
        self.status = tk.StringVar(value="Reach the exit. Use the arrow keys or WASD.")
        self.moves = 0
        self.elapsed = 0
        self.started_at = monotonic()
        self.finished = False
        self.show_hint = False
        self.cells: list[list[dict[str, bool]]] = []
        self.position = (0, 0)
        self.records = load_records()
        self.root.title("Maze Runner")
        self.root.geometry("1100x830")
        self.root.minsize(820, 660)
        self.root.configure(bg=BG)
        self._style()
        self._build()
        self.new_maze()
        self.root.bind("<KeyPress>", self._on_key)
        self.root.after(1000, self._tick)

    def _style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TCombobox", font=("Segoe UI", 10), padding=7, fieldbackground=PANEL, background=PANEL, foreground=TEXT)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXT)])
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(13, 9), background=PANEL, foreground=TEXT, bordercolor=BORDER, relief="flat")
        style.map("TButton", background=[("active", "#eee4d5")])
        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff", borderwidth=0, padding=(16, 10))
        style.map("Accent.TButton", background=[("active", "#98472f")])

    def _build(self) -> None:
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 12))
        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left")
        tk.Label(title_box, text="Maze Runner", bg=BG, fg=TEXT, font=("Segoe UI", 25, "bold")).pack(anchor="w")
        tk.Label(title_box, text="Find your way out. Every maze is new.", bg=BG, fg=MUTED, font=("Segoe UI", 11)).pack(anchor="w", pady=(3, 0))

        controls = tk.Frame(header, bg=BG)
        controls.pack(side="right", anchor="center")
        ttk.Label(controls, text="Difficulty", background=BG, foreground=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))
        picker = ttk.Combobox(controls, textvariable=self.difficulty, values=list(SIZES), state="readonly", width=10)
        picker.pack(side="left", padx=(0, 9))
        picker.bind("<<ComboboxSelected>>", lambda _event: self.new_maze())
        ttk.Button(controls, text="New maze", style="Accent.TButton", command=self.new_maze).pack(side="left")

        stats = tk.Frame(self.root, bg=BG)
        stats.pack(fill="x", padx=28, pady=(0, 12))
        self.moves_value = self._stat(stats, "MOVES", "0")
        self.time_value = self._stat(stats, "TIME", "00:00")
        self.level_value = self._stat(stats, "GRID", "Medium")
        self.best_value = self._stat(stats, "BEST TIME", self._best_text())

        board = tk.Frame(self.root, bg=PANEL, padx=12, pady=12, highlightthickness=1, highlightbackground=BORDER)
        board.pack(fill="both", expand=True, padx=28, pady=(0, 10))
        self.canvas = tk.Canvas(board, bg=PANEL, highlightthickness=0, takefocus=True)
        self.canvas.pack(expand=True)
        self.canvas.bind("<Button-1>", lambda _event: self.canvas.focus_set())

        footer = tk.Frame(self.root, bg=BG)
        footer.pack(fill="x", padx=28, pady=(0, 22))
        self.status_label = tk.Label(footer, textvariable=self.status, bg=BG, fg=MUTED, font=("Segoe UI", 10))
        self.status_label.pack(side="left")
        self.hint_button = ttk.Button(footer, text="Show shortest path", command=self.toggle_hint)
        self.hint_button.pack(side="right")
        tk.Label(self.root, text="Move:  ↑ ↓ ← →  or  W A S D       H: hint       R: new maze       ·       Randomized maze with a BFS route hint", bg=BG, fg="#8b8172", font=("Segoe UI", 9)).pack(pady=(0, 12))

    @staticmethod
    def _stat(parent: tk.Frame, label: str, value: str) -> tk.Label:
        card = tk.Frame(parent, bg=PANEL, padx=16, pady=10, highlightthickness=1, highlightbackground=BORDER)
        card.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Label(card, text=label, bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        result = tk.Label(card, text=value, bg=PANEL, fg=TEXT, font=("Segoe UI", 16, "bold"))
        result.pack(anchor="w", pady=(2, 0))
        return result

    def new_maze(self) -> None:
        width, height, self.cell_size = SIZES.get(self.difficulty.get(), SIZES["Medium"])
        self.width, self.height = width, height
        self.cells = make_maze(width, height, BRAID_CHANCE.get(self.difficulty.get(), 0.05))
        self.position = (0, 0)
        self.moves = 0
        self.elapsed = 0
        self.started_at = monotonic()
        self.finished = False
        self.show_hint = False
        self.status.set("Reach the exit. Use the arrow keys or WASD.")
        self.status_label.configure(fg=MUTED)
        self.hint_button.configure(text="Show shortest path")
        self.moves_value.configure(text="0")
        self.level_value.configure(text=f"{width} × {height}")
        self.best_value.configure(text=self._best_text())
        self.time_value.configure(text="00:00")
        self.draw()
        self.canvas.focus_set()

    def _best_text(self) -> str:
        record = self.records.get(self.difficulty.get())
        return format_time(record["time"]) if record else "—"

    def _finish_maze(self) -> None:
        self.finished = True
        self.elapsed = int(monotonic() - self.started_at)
        previous = self.records.get(self.difficulty.get())
        is_record = previous is None or self.elapsed < previous["time"] or (self.elapsed == previous["time"] and self.moves < previous["moves"])
        if is_record:
            self.records[self.difficulty.get()] = {"time": self.elapsed, "moves": self.moves}
            try:
                save_records(self.records)
            except OSError:
                self.status.set("Maze complete! Could not save the personal best.")
            else:
                self.status.set("New personal best! You escaped the maze.")
            self.best_value.configure(text=format_time(self.elapsed))
        else:
            self.status.set(f"Maze complete! {format_time(self.elapsed)} · {self.moves} moves.")
        self.status_label.configure(fg="#46583d")

    def toggle_hint(self) -> None:
        self.show_hint = not self.show_hint
        self.hint_button.configure(text="Hide path" if self.show_hint else "Show shortest path")
        self.draw()

    def _on_key(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        if key == "r":
            self.new_maze()
            return
        if key == "h":
            self.toggle_hint()
            return
        if self.finished:
            return
        moves = {
            "up": ("N", 0, -1), "w": ("N", 0, -1),
            "right": ("E", 1, 0), "d": ("E", 1, 0),
            "down": ("S", 0, 1), "s": ("S", 0, 1),
            "left": ("W", -1, 0), "a": ("W", -1, 0),
        }
        if key not in moves:
            return
        wall, dx, dy = moves[key]
        x, y = self.position
        nx, ny = x + dx, y + dy
        if 0 <= nx < self.width and 0 <= ny < self.height and not self.cells[y][x][wall]:
            self.position = (nx, ny)
            self.moves += 1
            self.moves_value.configure(text=str(self.moves))
            self.show_hint = False
            self.hint_button.configure(text="Show shortest path")
            if self.position == (self.width - 1, self.height - 1):
                self._finish_maze()
            else:
                self.status_label.configure(fg=MUTED)
            self.draw()

    def _tick(self) -> None:
        if not self.finished:
            self.elapsed = int(monotonic() - self.started_at)
            self.time_value.configure(text=format_time(self.elapsed))
        self.root.after(1000, self._tick)

    def draw(self) -> None:
        size = self.cell_size
        self.canvas.configure(width=self.width * size + 2 * PAD, height=self.height * size + 2 * PAD)
        self.canvas.delete("all")
        ox, oy = PAD, PAD
        route = shortest_path(self.cells, self.position, (self.width - 1, self.height - 1)) if self.show_hint else []
        for y, row in enumerate(self.cells):
            for x, _cell in enumerate(row):
                x1, y1 = ox + x * size, oy + y * size
                x2, y2 = x1 + size, y1 + size
                floor = "#f8f5ed" if (x + y) % 2 == 0 else "#fdfbf6"
                self.canvas.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill=floor, outline="")
        for x, y in route[1:-1]:
            cx, cy = ox + x * size + size / 2, oy + y * size + size / 2
            radius = max(3, size * 0.11)
            self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=HINT, outline="")
        for y, row in enumerate(self.cells):
            for x, cell in enumerate(row):
                x1, y1 = ox + x * size, oy + y * size
                x2, y2 = x1 + size, y1 + size
                if (x, y) == (0, 0):
                    self.canvas.create_rectangle(x1 + 2, y1 + 2, x2 - 2, y2 - 2, fill=START, outline="")
                    marker = "START" if size >= 30 else "S"
                    self.canvas.create_text(x1 + size / 2, y1 + size * 0.22, text=marker, fill="#46583d", font=("Segoe UI", max(7, size // 7), "bold"))
                elif (x, y) == (self.width - 1, self.height - 1):
                    self.canvas.create_rectangle(x1 + 2, y1 + 2, x2 - 2, y2 - 2, fill=EXIT, outline="")
                    marker = "EXIT" if size >= 30 else "E"
                    self.canvas.create_text(x1 + size / 2, y1 + size * 0.22, text=marker, fill="#9d5635", font=("Segoe UI", max(7, size // 7), "bold"))
                if cell["N"]:
                    self.canvas.create_line(x1, y1, x2, y1, fill=WALL, width=3, capstyle=tk.ROUND)
                if cell["E"]:
                    self.canvas.create_line(x2, y1, x2, y2, fill=WALL, width=3, capstyle=tk.ROUND)
                if cell["S"]:
                    self.canvas.create_line(x1, y2, x2, y2, fill=WALL, width=3, capstyle=tk.ROUND)
                if cell["W"]:
                    self.canvas.create_line(x1, y1, x1, y2, fill=WALL, width=3, capstyle=tk.ROUND)
        px, py = self.position
        center_x, center_y = ox + px * size + size / 2, oy + py * size + size / 2
        radius = size * 0.25
        self.canvas.create_oval(center_x - radius + 1, center_y - radius + 2, center_x + radius + 1, center_y + radius + 2, fill="#d8ceda", outline="")
        self.canvas.create_oval(center_x - radius, center_y - radius, center_x + radius, center_y + radius, fill=PLAYER, outline="#ffffff", width=2)
        if self.finished:
            canvas_width = self.width * size + 2 * PAD
            canvas_height = self.height * size + 2 * PAD
            panel_width, panel_height = 356, 204
            left = (canvas_width - panel_width) / 2
            top = (canvas_height - panel_height) / 2
            self.canvas.create_rectangle(0, 0, canvas_width, canvas_height, fill="#514638", stipple="gray50", outline="")
            self.canvas.create_rectangle(left + 4, top + 6, left + panel_width + 4, top + panel_height + 6, fill="#c9beaa", outline="")
            self.canvas.create_rectangle(left, top, left + panel_width, top + panel_height, fill=PANEL, outline=BORDER, width=2)
            self.canvas.create_rectangle(left, top, left + panel_width, top + 7, fill=ACCENT, outline="")
            self.canvas.create_text(canvas_width / 2, top + 42, text="MAZE COMPLETE", fill=TEXT, font=("Segoe UI", 17, "bold"))
            self.canvas.create_text(canvas_width / 2, top + 88, text=f"{format_time(self.elapsed)}     ·     {self.moves} moves", fill=ACCENT, font=("Segoe UI", 13, "bold"))
            self.canvas.create_text(canvas_width / 2, top + 124, text=f"{self.difficulty.get()}  |  Best: {self._best_text()}", fill=MUTED, font=("Segoe UI", 10))
            self.canvas.create_text(canvas_width / 2, top + 167, text="Press R or choose New maze to play again", fill=MUTED, font=("Segoe UI", 9))


def main() -> None:
    root = tk.Tk()
    MazeRunner(root)
    root.mainloop()


if __name__ == "__main__":
    main()
