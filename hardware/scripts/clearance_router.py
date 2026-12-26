"""Clearance-aware two-layer grid router for the controller board."""

from __future__ import annotations

import heapq
import math


class ClearanceRouter:
    def __init__(self, width: float, height: float, pitch: float = 0.4, margin: float = 1.2):
        self.width = width
        self.height = height
        self.pitch = pitch
        self.margin = margin
        self.nx = int(width / pitch) + 1
        self.ny = int(height / pitch) + 1
        self.blocked = [set(), set()]
        self.via_blocked = set()

    def _cell(self, x: float, y: float) -> tuple[int, int]:
        return int(round(x / self.pitch)), int(round(y / self.pitch))

    def _xy(self, ix: int, iy: int) -> tuple[float, float]:
        return ix * self.pitch, iy * self.pitch

    def _in_bounds(self, ix: int, iy: int) -> bool:
        x, y = self._xy(ix, iy)
        return self.margin <= x <= self.width - self.margin and self.margin <= y <= self.height - self.margin

    def block_rect(self, x1: float, y1: float, x2: float, y2: float, inflate: float, layer: int | None = None) -> None:
        xa, xb = sorted((x1, x2))
        ya, yb = sorted((y1, y2))
        ix0 = int(math.floor((xa - inflate) / self.pitch))
        ix1 = int(math.ceil((xb + inflate) / self.pitch))
        iy0 = int(math.floor((ya - inflate) / self.pitch))
        iy1 = int(math.ceil((yb + inflate) / self.pitch))
        layers = (0, 1) if layer is None else (layer,)
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                cell = (ix, iy)
                for lyr in layers:
                    self.blocked[lyr].add(cell)
                self.via_blocked.add(cell)

    def block_circle(self, x: float, y: float, radius: float) -> None:
        self.block_rect(x, y, x, y, radius)

    def unblock_circle(self, x: float, y: float, radius: float, layer: int | None = None) -> None:
        ix0 = int(math.floor((x - radius) / self.pitch))
        ix1 = int(math.ceil((x + radius) / self.pitch))
        iy0 = int(math.floor((y - radius) / self.pitch))
        iy1 = int(math.ceil((y + radius) / self.pitch))
        layers = (0, 1) if layer is None else (layer,)
        r2 = radius * radius
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                cx, cy = self._xy(ix, iy)
                if (cx - x) ** 2 + (cy - y) ** 2 <= r2:
                    cell = (ix, iy)
                    for lyr in layers:
                        self.blocked[lyr].discard(cell)
                    self.via_blocked.discard(cell)

    def nearest_free(self, x: float, y: float, layer: int, limit: int = 8) -> tuple[float, float] | None:
        ix, iy = self._cell(x, y)
        if self._in_bounds(ix, iy) and (ix, iy) not in self.blocked[layer]:
            return self._xy(ix, iy)
        for radius in range(1, limit + 1):
            best = None
            best_d = 1e9
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if max(abs(dx), abs(dy)) != radius:
                        continue
                    jx, jy = ix + dx, iy + dy
                    if not self._in_bounds(jx, jy) or (jx, jy) in self.blocked[layer]:
                        continue
                    d = dx * dx + dy * dy
                    if d < best_d:
                        best_d = d
                        best = (jx, jy)
            if best:
                return self._xy(*best)
        return None

    def route(self, start: tuple[float, float], goal: tuple[float, float]) -> list[tuple[float, float, int]]:
        starts = []
        goals = []
        for layer in (0, 1):
            s = self.nearest_free(start[0], start[1], layer, limit=6)
            g = self.nearest_free(goal[0], goal[1], layer, limit=6)
            if s:
                starts.append((self._cell(*s)[0], self._cell(*s)[1], layer))
            if g:
                goals.append((self._cell(*g)[0], self._cell(*g)[1], layer))
        if not starts or not goals:
            raise RuntimeError(f"no free start/goal for {start} -> {goal}")
        goal_set = set(goals)
        open_heap: list[tuple[float, int, tuple[int, int, int]]] = []
        came: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
        cost: dict[tuple[int, int, int], float] = {}
        seq = 0
        for node in starts:
            cost[node] = 0.0
            came[node] = None
            heapq.heappush(open_heap, (0.0, seq, node))
            seq += 1
        found = None
        steps = 0
        closed: set[tuple[int, int, int]] = set()
        while open_heap and steps < 2000000:
            steps += 1
            _, _, node = heapq.heappop(open_heap)
            if node in closed:
                continue
            closed.add(node)
            if node in goal_set:
                found = node
                break
            ix, iy, layer = node
            neighbors = []
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = ix + dx, iy + dy
                if self._in_bounds(nx, ny) and (nx, ny) not in self.blocked[layer]:
                    neighbors.append(((nx, ny, layer), 1.0))
            other = 1 - layer
            if (ix, iy) not in self.via_blocked and (ix, iy) not in self.blocked[other]:
                neighbors.append(((ix, iy, other), 6.0))
            for nxt, step in neighbors:
                new_cost = cost[node] + step
                if new_cost < cost.get(nxt, 1e18):
                    cost[nxt] = new_cost
                    came[nxt] = node
                    gx, gy, _ = goals[0]
                    heur = abs(nxt[0] - gx) + abs(nxt[1] - gy)
                    heapq.heappush(open_heap, (new_cost + heur, seq, nxt))
                    seq += 1
        if found is None:
            raise RuntimeError(f"no path {start} -> {goal}")
        path = []
        node = found
        while node is not None:
            path.append(node)
            node = came[node]
        path.reverse()
        return [(self._xy(ix, iy)[0], self._xy(ix, iy)[1], layer) for ix, iy, layer in path]

    def mark_route(self, pts: list[tuple[float, float, int]], inflate: float = 0.45) -> None:
        for a, b in zip(pts, pts[1:]):
            if a[2] != b[2]:
                self.block_circle(a[0], a[1], inflate + 0.15)
                continue
            self.block_rect(a[0], a[1], b[0], b[1], inflate, layer=a[2])
