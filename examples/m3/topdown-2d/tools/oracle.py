#!/usr/bin/env python3
"""Independent pure-Python IEEE-754 f32 oracle for examples/m3/topdown-2d.

Computes expected movement, 4/8-direction normalization, single-sweep wall stop
(no auto-slide), bare-box segment nearest target + tie-break + out-of-range,
directional/idle-walk frame coordinates, 32-credit Tick budget, and 2:1 Target
instance isolation independently of Auto/Rust code.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

DIAG = struct.unpack("<f", struct.pack("<f", 0.70710677))[0]
DT = struct.unpack("<f", struct.pack("<f", 1.0 / 60.0))[0]
INTERACT_RANGE = struct.unpack("<f", struct.pack("<f", 2.2))[0]

# Exact per-Tick credit breakdown (IF-981-GFX-AV-SEAM / UI058):
# input.x (1) + input.y (1) + tick.dt (1) + row.world x2 (2)
# + query2d.sweep (16) + row.place (1) + query2d.segment (8)
# + render2d.spawn (1) + render2d.frame (1) = 32
CREDITS_PER_TICK = 32


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", float(x)))[0]


@dataclass
class BoxRow:
    ordinal: int
    name: str
    cx: float
    cy: float
    w: float
    h: float
    render_only: bool = False
    visible: bool = True

    @property
    def lo(self) -> tuple[float, float]:
        return (f32(self.cx - f32(self.w * 0.5)), f32(self.cy - f32(self.h * 0.5)))

    @property
    def hi(self) -> tuple[float, float]:
        return (f32(self.cx + f32(self.w * 0.5)), f32(self.cy + f32(self.h * 0.5)))


def default_scene() -> list[BoxRow]:
    """Frozen T-02 minimum scene (declaration order == ordinal 0..5)."""
    return [
        BoxRow(0, "ground",     8.0,   0.0, 12.0, 8.0, render_only=True),
        BoxRow(1, "scout",      5.0,   0.0,  0.8, 1.0, render_only=False),
        BoxRow(2, "wall_east", 10.0,   0.0,  2.0, 6.0, render_only=False),
        BoxRow(3, "wall_north", 7.5,   3.5,  2.0, 2.0, render_only=False),
        BoxRow(4, "lantern_a",  4.5,   2.0,  1.0, 1.0, render_only=False),
        BoxRow(5, "lantern_b",  5.5,   2.0,  1.0, 1.0, render_only=False),
    ]


def _clip_pair(a: float, b: float) -> tuple[float, float]:
    """Bidirectional slab interval (auto-ui D-04 / PLAN-103 `Collider::clip_pair`)."""
    return (a, b) if a <= b else (b, a)


def sweep_2d(rows: list[BoxRow], mover_ord: int, dx: float, dy: float) -> dict:
    """First-contact sweep over Minkowski-shrunk candidates (nearest t, ties by
    declaration order). ``enter`` is clamped at 0 and touching counts as
    overlap, so a mover that touches a wall reports ``t=0, start_overlap=True``
    (the canonical "停位不动" rule). Known consequence recorded as PLAN-023 D-07:
    with the delivered engine a touching mover is pinned in every direction, so
    the verification scripts never rely on backing away from a wall.
    """
    dx, dy = f32(dx), f32(dy)
    mover = rows[mover_ord]
    ox, oy = f32(mover.cx), f32(mover.cy)
    hx, hy = f32(mover.w * 0.5), f32(mover.h * 0.5)

    best_row: BoxRow | None = None
    best_t = f32(2.0)

    for r in rows:
        if r.ordinal == mover_ord or r.render_only or not r.visible:
            continue
        rlo, rhi = r.lo, r.hi
        lo_x = f32(rlo[0] - hx)
        lo_y = f32(rlo[1] - hy)
        hi_x = f32(rhi[0] + hx)
        hi_y = f32(rhi[1] + hy)

        enter = f32(0.0)
        leave = f32(1.0)
        if dx != 0.0:
            near = f32(f32(lo_x - ox) / dx)
            far = f32(f32(hi_x - ox) / dx)
            near, far = _clip_pair(near, far)
            enter = max(enter, near)
            leave = min(leave, far)
            if enter > leave:
                continue
        elif ox < lo_x or ox > hi_x:
            continue

        if dy != 0.0:
            near = f32(f32(lo_y - oy) / dy)
            far = f32(f32(hi_y - oy) / dy)
            near, far = _clip_pair(near, far)
            enter = max(enter, near)
            leave = min(leave, far)
            if enter > leave:
                continue
        elif oy < lo_y or oy > hi_y:
            continue

        if enter >= best_t:
            continue
        best_row = r
        best_t = enter

    if best_row is None:
        return {"hit": False, "node": -1, "t": f32(1.0), "start_overlap": False}

    rlo, rhi = best_row.lo, best_row.hi
    lo_x, lo_y = f32(rlo[0] - hx), f32(rlo[1] - hy)
    hi_x, hi_y = f32(rhi[0] + hx), f32(rhi[1] + hy)
    overlap = (lo_x <= ox <= hi_x) and (lo_y <= oy <= hi_y)
    return {
        "hit": True,
        "node": best_row.ordinal,
        "t": best_t,
        "start_overlap": overlap,
    }


def segment_2d(
    rows: list[BoxRow], mover_ord: int, ax: float, ay: float, bx: float, by: float
) -> dict:
    ax, ay, bx, by = f32(ax), f32(ay), f32(bx), f32(by)
    dx, dy = f32(bx - ax), f32(by - ay)

    best_node = -1
    best_t = f32(2.0)
    hit = False

    for r in rows:
        if r.ordinal == mover_ord or r.render_only or not r.visible:
            continue
        rlo, rhi = r.lo, r.hi
        enter = f32(0.0)
        leave = f32(1.0)
        if dx != 0.0:
            near = f32(f32(rlo[0] - ax) / dx)
            far = f32(f32(rhi[0] - ax) / dx)
            near, far = _clip_pair(near, far)
            enter = max(enter, near)
            leave = min(leave, far)
            if enter > leave:
                continue
        elif ax < rlo[0] or ax > rhi[0]:
            continue

        if dy != 0.0:
            near = f32(f32(rlo[1] - ay) / dy)
            far = f32(f32(rhi[1] - ay) / dy)
            near, far = _clip_pair(near, far)
            enter = max(enter, near)
            leave = min(leave, far)
            if enter > leave:
                continue
        elif ay < rlo[1] or ay > rhi[1]:
            continue

        # Strict `<`: equal t keeps lower declaration ordinal
        if enter >= best_t:
            continue
        hit = True
        best_node = r.ordinal
        best_t = enter

    return {
        "hit": hit,
        "node": best_node if hit else -1,
        "t": best_t if hit else f32(1.0),
    }


class TopdownOracle:
    """Independent stateful simulation matching the frozen Auto rules."""

    def __init__(self, speed: float = 8.0, rows: list[BoxRow] | None = None):
        self.rows = rows if rows is not None else default_scene()
        self.speed = f32(speed)
        self.facing = 0  # 0=south, 1=east, 2=north, 3=west
        self.last_node = -1
        self.lantern_hits = [0, 0]

    def step(self, ix: float, iy: float, interact: bool = False) -> dict:
        ix, iy = f32(ix), f32(iy)
        vx, vy = ix, iy
        if ix != 0.0 and iy != 0.0:
            vx = f32(ix * DIAG)
            vy = f32(iy * DIAG)

        # Facing rule in Auto: default 0 (south) on zero input; horizontal takes
        # precedence on diagonals; stopped against a wall keeps that direction's idle frame.
        facing = 0
        if ix > 0.0:
            facing = 1
        elif ix < 0.0:
            facing = 3
        elif iy > 0.0:
            facing = 2
        elif iy < 0.0:
            facing = 0

        dx = f32(f32(vx * self.speed) * DT)
        dy = f32(f32(vy * self.speed) * DT)
        px = f32(self.rows[1].cx)
        py = f32(self.rows[1].cy)

        q = sweep_2d(self.rows, 1, dx, dy)
        nx = f32(px + f32(dx * q["t"]))
        ny = f32(py + f32(dy * q["t"]))
        self.rows[1].cx = nx
        self.rows[1].cy = ny

        s = segment_2d(self.rows, 1, nx, ny, nx, f32(ny + INTERACT_RANGE))

        moved = (nx != px) or (ny != py)
        frame_col = facing
        frame_row = 1 if moved else 0
        frame_ord = frame_col + (4 if moved else 0)
        frame_x = frame_col * 32
        frame_y = frame_row * 32

        if (ix != 0.0 or iy != 0.0) and (not moved):
            last_node = -2
        else:
            last_node = s["node"]

        self.facing = facing
        self.last_node = last_node

        dispatched_target = None
        if interact and s["hit"] and s["node"] in (4, 5):
            idx = s["node"] - 4
            self.lantern_hits[idx] += 1
            dispatched_target = idx

        return {
            "x": nx,
            "y": ny,
            "dx_actual": f32(nx - px),
            "dy_actual": f32(ny - py),
            "sweep": q,
            "segment": s,
            "facing": facing,
            "frame_ord": frame_ord,
            "frame_x": frame_x,
            "frame_y": frame_y,
            "last_node": last_node,
            "credits": CREDITS_PER_TICK,
            "dispatched_target": dispatched_target,
            "lantern_hits": list(self.lantern_hits),
        }
