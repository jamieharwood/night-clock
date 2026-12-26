#!/usr/bin/env python3
"""Two-layer orthogonal maze router with via support."""

from __future__ import annotations

import heapq


class MazeRouter:
    def __init__(self, width_mm: float, height_mm: float, pitch: float = 0.2, margin: float = 0.8):
        self.pitch = pitch
        self.margin = margin
        self.nx = int(width_mm / pitch) + 1
        self.ny = int(height_mm / pitch) + 1
        self.blocked = [bytearray(self.nx * self.ny), bytearray(self.nx * self.ny)]
        self.via_blocked = bytearray(self.nx * self.ny)

    def _idx(self, ix: int, iy: int) -> int:
        return iy * self.nx + ix

    def cell(self, x: float, y: float) -> tuple[int, int]:
        return int(round(x / self.pitch)), int(round(y / self.pitch))

    def xy(self, ix: int, iy: int) -> tuple[float, float]:
        return ix * self.pitch, iy * self.pitch

    def _mark(self, layer: int, ix: int, iy: int) -> None:
        if 0 <= ix < self.nx and 0 <= iy < self.ny:
            self.blocked[layer][self._idx(ix, iy)] = 1

    def block_circle(self, x: float, y: float, radius: float, layer: int | None = None) -> None:
        cx, cy = self.cell(x, y)
        rc = int(radius / self.pitch) + 1
        r2 = (radius / self.pitch) ** 2
        layers = (0, 1) if layer is None else (layer,)
        for ix in range(cx - rc, cx + rc + 1):
            for iy in range(cy - rc, cy + rc + 1):
                if (ix - cx) ** 2 + (iy - cy) ** 2 <= r2:
                    for lay in layers:
                        self._mark(lay, ix, iy)

    def block_via_rect(self, x1: float, y1: float, x2: float, y2: float, inflate: float) -> None:
        xa, xb = sorted((x1, x2))
        ya, yb = sorted((y1, y2))
        c1 = self.cell(xa - inflate, ya - inflate)
        c2 = self.cell(xb + inflate, yb + inflate)
        for ix in range(c1[0], c2[0] + 1):
            for iy in range(c1[1], c2[1] + 1):
                if 0 <= ix < self.nx and 0 <= iy < self.ny:
                    self.via_blocked[self._idx(ix, iy)] = 1

    def block_rect(self, x1: float, y1: float, x2: float, y2: float, inflate: float, layer: int | None = None) -> None:
        xa, xb = sorted((x1, x2))
        ya, yb = sorted((y1, y2))
        c1 = self.cell(xa - inflate, ya - inflate)
        c2 = self.cell(xb + inflate, yb + inflate)
        layers = (0, 1) if layer is None else (layer,)
        for ix in range(c1[0], c2[0] + 1):
            for iy in range(c1[1], c2[1] + 1):
                for lay in layers:
                    self._mark(lay, ix, iy)

    def unblock_circle(self, x: float, y: float, radius: float, layer: int | None = None) -> None:
        cx, cy = self.cell(x, y)
        rc = int(radius / self.pitch) + 1
        layers = (0, 1) if layer is None else (layer,)
        for ix in range(cx - rc, cx + rc + 1):
            for iy in range(cy - rc, cy + rc + 1):
                if 0 <= ix < self.nx and 0 <= iy < self.ny:
                    for lay in layers:
                        self.blocked[lay][self._idx(ix, iy)] = 0

    def _free(self, layer: int, ix: int, iy: int) -> bool:
        if not (0 <= ix < self.nx and 0 <= iy < self.ny):
            return False
        x, y = self.xy(ix, iy)
        if x < self.margin or y < self.margin:
            return False
        if x > (self.nx - 1) * self.pitch - self.margin or y > (self.ny - 1) * self.pitch - self.margin:
            return False
        return self.blocked[layer][self._idx(ix, iy)] == 0

    def route(self, start: tuple[float, float], goal: tuple[float, float]) -> list[tuple[float, float, int]]:
        # Via keepouts are wider than a 0.35 mm bubble, so open enough
        # copper for the terminal to reach free space without exposing
        # the neighbouring via 1.7 mm away.
        self.unblock_circle(*start, 0.95)
        self.unblock_circle(*goal, 0.95)
        s = self.cell(*start)
        g = self.cell(*goal)
        start_state = (s[0], s[1], 0)
        goal_xy = g
        openh = [(0, start_state)]
        came: dict[tuple[int, int, int], tuple[int, int, int] | None] = {start_state: None}
        cost = {start_state: 0}
        found = None
        while openh:
            _, cur = heapq.heappop(openh)
            # Finish on B.Cu so SMD pads on the back are actually touched.
            if (cur[0], cur[1]) == goal_xy and cur[2] == 0:
                found = cur
                break
            ix, iy, lay = cur
            neighbors = (
                (ix + 1, iy, lay, 1),
                (ix - 1, iy, lay, 1),
                (ix, iy + 1, lay, 1),
                (ix, iy - 1, lay, 1),
                (ix, iy, 1 - lay, 8),
            )
            for nx, ny, nlay, step in neighbors:
                if nlay == lay:
                    if not self._free(nlay, nx, ny) and (nx, ny) != goal_xy:
                        continue
                else:
                    if self.via_blocked[self._idx(nx, ny)] and (nx, ny) != goal_xy and (nx, ny) != s:
                        continue
                    if not self._free(nlay, nx, ny) and (nx, ny) != goal_xy and (nx, ny) != s:
                        continue
                nxt = (nx, ny, nlay)
                nc = cost[cur] + step
                if nc < cost.get(nxt, 1e12):
                    cost[nxt] = nc
                    came[nxt] = cur
                    pri = nc + abs(nx - g[0]) + abs(ny - g[1])
                    heapq.heappush(openh, (pri, nxt))
        if found is None:
            reach0 = sum(1 for v in cost if v[2] == 0)
            reach1 = sum(1 for v in cost if v[2] == 1)
            neigh = []
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = g[0] + dx, g[1] + dy
                neigh.append((dx, dy, self._free(0, nx, ny), self._free(1, nx, ny), any((nx, ny) == (v[0], v[1]) for v in cost)))
            raise RuntimeError(
                f"no route from {start} to {goal}; reached {reach0}+{reach1}; neigh {neigh}"
            )
        states = []
        cur: tuple[int, int, int] | None = found
        while cur is not None:
            states.append(cur)
            cur = came[cur]
        states.reverse()
        pts = []
        for ix, iy, lay in states:
            x, y = self.xy(ix, iy)
            pts.append((x, y, lay))
        # Keep the searched grid path, then add short terminal stubs.
        if abs(pts[0][0] - start[0]) > 0.01 or abs(pts[0][1] - start[1]) > 0.01:
            pts.insert(0, (start[0], start[1], pts[0][2]))
        if abs(pts[-1][0] - goal[0]) > 0.01 or abs(pts[-1][1] - goal[1]) > 0.01:
            pts.append((goal[0], goal[1], 0))
        return pts

    def mark_route(self, pts: list[tuple[float, float, int]], inflate: float = 0.5) -> None:
        for a, b in zip(pts, pts[1:]):
            if a[2] != b[2]:
                self.block_circle(a[0], a[1], 0.7)
                continue
            self.block_rect(a[0], a[1], b[0], b[1], inflate, layer=a[2])
