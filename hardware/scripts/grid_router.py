"""Tiny orthogonal grid router for headless PCB generation."""

from __future__ import annotations

import heapq


class GridRouter:
    def __init__(self, width_mm: float, height_mm: float, pitch: float = 0.5, margin: float = 1.5):
        self.pitch = pitch
        self.margin = margin
        self.nx = int(width_mm / pitch) + 1
        self.ny = int(height_mm / pitch) + 1
        self.blocked = set()

    def _cell(self, x: float, y: float) -> tuple[int, int]:
        return int(round(x / self.pitch)), int(round(y / self.pitch))

    def _xy(self, cell: tuple[int, int]) -> tuple[float, float]:
        return cell[0] * self.pitch, cell[1] * self.pitch

    def block_rect(self, x1: float, y1: float, x2: float, y2: float, inflate: float = 0.4) -> None:
        xa, xb = sorted((x1 - inflate, x2 + inflate))
        ya, yb = sorted((y1 - inflate, y2 + inflate))
        c1 = self._cell(xa, ya)
        c2 = self._cell(xb, yb)
        for ix in range(max(0, c1[0]), min(self.nx, c2[0] + 1)):
            for iy in range(max(0, c1[1]), min(self.ny, c2[1] + 1)):
                self.blocked.add((ix, iy))

    def unblock_point(self, x: float, y: float, radius: int = 1) -> None:
        cx, cy = self._cell(x, y)
        for ix in range(cx - radius, cx + radius + 1):
            for iy in range(cy - radius, cy + radius + 1):
                self.blocked.discard((ix, iy))

    def route(self, start: tuple[float, float], goal: tuple[float, float]) -> list[tuple[float, float]]:
        s = self._cell(*start)
        g = self._cell(*goal)
        self.unblock_point(*start, 2)
        self.unblock_point(*goal, 2)
        openh = [(0, s)]
        came = {s: None}
        cost = {s: 0}
        while openh:
            _, cur = heapq.heappop(openh)
            if cur == g:
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (cur[0] + dx, cur[1] + dy)
                if not (0 <= nxt[0] < self.nx and 0 <= nxt[1] < self.ny):
                    continue
                if nxt in self.blocked and nxt != g:
                    continue
                nc = cost[cur] + 1
                if nc < cost.get(nxt, 1e9):
                    cost[nxt] = nc
                    came[nxt] = cur
                    pri = nc + abs(nxt[0] - g[0]) + abs(nxt[1] - g[1])
                    heapq.heappush(openh, (pri, nxt))
        if g not in came:
            raise RuntimeError(f"no route from {start} to {goal}")
        cells = []
        cur = g
        while cur is not None:
            cells.append(cur)
            cur = came[cur]
        cells.reverse()
        # compress colinear points
        pts = [self._xy(c) for c in cells]
        if len(pts) <= 2:
            return [start, goal]
        # Keep every grid step so a simplified segment cannot cut through
        # copper that the search itself avoided.
        pts[0] = start
        pts[-1] = goal
        return pts

    def mark_path(self, pts: list[tuple[float, float]], inflate: float = 0.35) -> None:
        for a, b in zip(pts, pts[1:]):
            self.block_rect(a[0], a[1], b[0], b[1], inflate)
