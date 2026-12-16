# Maze Runner

A desktop maze game built with Python and Tkinter. Every board is randomly generated, with extra winding passages at higher difficulties. Use the keyboard to find the exit, or reveal the shortest route.

## Features

- Four maze sizes: Easy, Medium, Hard, and Extra Hard
- Fresh randomized maze every time
- Larger grids and more braided passages at higher difficulties
- Arrow keys or WASD movement
- Move counter and elapsed timer
- Optional shortest-route hint
- Personal best time saved separately for each difficulty
- Finish screen with your time, moves, and best result
- Keyboard shortcuts: H for a hint and R for a new maze
- Responsive board sizing
- No third-party packages

## Run

Open PowerShell in this folder and run:

```bash
python maze_runner.py
```

## Controls

- H: toggle the shortest-path hint
- R: start a new maze

- Arrow keys or `W`, `A`, `S`, `D`: move
- **Show shortest path**: toggle the route hint
- **New maze**: generate a fresh board

## Computer science concepts

The maze is carved with randomized depth-first search, then selected walls are opened to add loops and intersections. Extra Hard has a 40 × 25 grid and the most passages. The optional hint uses breadth-first search to find a shortest path through the maze. The interface uses a warm parchment, olive, terracotta, gold, and plum palette. Personal best times are saved in records.json.
