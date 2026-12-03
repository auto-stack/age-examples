#!/usr/bin/env python3
"""Independent f32 Python reference oracle for games/farming (PLAN-029).

Does not import or call any runner/Auto engine code. Uses IEEE-754 f32 arithmetic
to mirror the Auto rules in src/{farm,farmer,save,main}.at and the NeutralGfxHost
sweep/segment contract.
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", float(x)))[0]


DIAG_NORM = f32(0.70710677)
DEFAULT_DT = f32(1.0 / 60.0)


@dataclass
class AabbRow:
    ordinal: int
    x: float
    y: float
    hx: float
    hy: float
    layer: str  # "render-only" | "collision"


def default_rows() -> list[AabbRow]:
    return [
        AabbRow(0, f32(4.0), f32(4.0), f32(4.0), f32(4.0), "render-only"),
        AabbRow(1, f32(2.0), f32(2.0), f32(0.4), f32(0.4), "collision"),
        AabbRow(2, f32(2.0), f32(6.0), f32(0.5), f32(0.5), "collision"),
        AabbRow(3, f32(2.0), f32(7.0), f32(0.5), f32(0.5), "collision"),
        AabbRow(4, f32(4.0), f32(0.25), f32(4.0), f32(0.25), "collision"),
        AabbRow(5, f32(0.25), f32(4.0), f32(0.25), f32(4.0), "collision"),
    ]


def is_valid_dt(dt: float) -> bool:
    if math.isnan(dt) or math.isinf(dt):
        return False
    return f32(0.0) <= f32(dt) <= f32(1.0)


def clamp_dt(dt: float) -> float:
    return f32(dt) if is_valid_dt(dt) else f32(0.0)


def norm_axis(a: float, b: float) -> float:
    fa, fb = f32(a), f32(b)
    if fa != 0.0 and fb != 0.0:
        return f32(fa * DIAG_NORM)
    return fa


def next_dir(ix: float, iy: float, cur: int) -> int:
    if ix > 0.0:
        return 1
    if ix < 0.0:
        return 3
    if iy > 0.0:
        return 2
    if iy < 0.0:
        return 0
    return cur


def sweep_aabb(
    rows: list[AabbRow], subject: int, dx: float, dy: float
) -> tuple[float, int]:
    """Swept AABB TOI matching NeutralGfxHost::sweep (t in [0,1], strict <)."""
    sub = rows[subject]
    best_t = f32(1.0)
    hit_node = -1
    for r in rows:
        if r.ordinal == subject or r.layer != "collision":
            continue
        ex = f32(sub.hx + r.hx)
        ey = f32(sub.hy + r.hy)
        min_x = f32(r.x - ex)
        max_x = f32(r.x + ex)
        min_y = f32(r.y - ey)
        max_y = f32(r.y + ey)

        if abs(dx) < 1e-12:
            if not (min_x < sub.x < max_x):
                continue
            tx0, tx1 = float("-inf"), float("inf")
        else:
            inv_x = 1.0 / dx
            t1 = (min_x - sub.x) * inv_x
            t2 = (max_x - sub.x) * inv_x
            tx0, tx1 = (t1, t2) if t1 <= t2 else (t2, t1)

        if abs(dy) < 1e-12:
            if not (min_y < sub.y < max_y):
                continue
            ty0, ty1 = float("-inf"), float("inf")
        else:
            inv_y = 1.0 / dy
            t1 = (min_y - sub.y) * inv_y
            t2 = (max_y - sub.y) * inv_y
            ty0, ty1 = (t1, t2) if t1 <= t2 else (t2, t1)

        t_enter = max(tx0, ty0, 0.0)
        t_exit = min(tx1, ty1, 1.0)
        if t_enter <= t_exit and t_enter < best_t:
            best_t = f32(t_enter)
            hit_node = r.ordinal
    return best_t, hit_node


def segment_aabb(
    rows: list[AabbRow], subject: int, x0: float, y0: float, x1: float, y1: float
) -> int:
    dx = f32(x1 - x0)
    dy = f32(y1 - y0)
    best_t = f32(1.0001)
    hit_node = -1
    for r in rows:
        if r.ordinal == subject or r.layer != "collision":
            continue
        min_x = f32(r.x - r.hx)
        max_x = f32(r.x + r.hx)
        min_y = f32(r.y - r.hy)
        max_y = f32(r.y + r.hy)

        if abs(dx) < 1e-12:
            if not (min_x <= x0 <= max_x):
                continue
            tx0, tx1 = float("-inf"), float("inf")
        else:
            inv_x = 1.0 / dx
            a = (min_x - x0) * inv_x
            b = (max_x - x0) * inv_x
            tx0, tx1 = (a, b) if a <= b else (b, a)

        if abs(dy) < 1e-12:
            if not (min_y <= y0 <= max_y):
                continue
            ty0, ty1 = float("-inf"), float("inf")
        else:
            inv_y = 1.0 / dy
            a = (min_y - y0) * inv_y
            b = (max_y - y0) * inv_y
            ty0, ty1 = (a, b) if a <= b else (b, a)

        t_enter = max(tx0, ty0, 0.0)
        t_exit = min(tx1, ty1, 1.0)
        if t_enter <= t_exit and f32(t_enter) < best_t:
            best_t = f32(t_enter)
            hit_node = r.ordinal
    return hit_node


def validate_save_v1(
    version: int,
    seed: int,
    harvested: int,
    phase_a: int,
    age_a: float,
    phase_b: int,
    age_b: float,
    px: float,
    py: float,
) -> int:
    if version != 1:
        return 1
    if not (0 <= seed <= 99) or not (0 <= harvested <= 99):
        return 2
    if not (0 <= phase_a <= 3) or not (0 <= phase_b <= 3):
        return 3
    for ph, age in ((phase_a, age_a), (phase_b, age_b)):
        if math.isnan(age) or age < 0.0 or age >= 30.0:
            return 4
        if ph in (0, 3) and age != 0.0:
            return 4
    if math.isnan(px) or math.isnan(py):
        return 5
    if px < 0.9 or px > 7.6 or py < 0.9 or py > 7.6:
        return 5
    if 1.1 < px < 2.9 and 5.1 < py < 7.9:
        return 5
    return 0


@dataclass
class FarmingOracle:
    speed: float = f32(4.0)
    grow_stage_secs: float = f32(30.0)
    max_inventory: int = 99
    rows: list[AabbRow] = field(default_factory=default_rows)

    seed: int = 2
    harvested: int = 0
    phase_a: int = 0
    age_a: float = f32(0.0)
    phase_b: int = 0
    age_b: float = f32(0.0)
    facing: int = 0
    target_row: int = -1
    edge_prev: int = 0
    interact_edge: int = 0
    last_status: int = 0

    @property
    def px(self) -> float:
        return self.rows[1].x

    @property
    def py(self) -> float:
        return self.rows[1].y

    def clear_latch(self) -> None:
        self.edge_prev = 0
        self.interact_edge = 0

    def sample_edge(self, pressed: bool) -> bool:
        self.interact_edge = 0
        if pressed:
            if self.edge_prev == 0:
                self.interact_edge = 1
            self.edge_prev = 1
        else:
            self.edge_prev = 0
        return self.interact_edge == 1

    def _grow_field(self, ph: int, age: float, dt: float) -> tuple[int, float]:
        if ph <= 0 or ph >= 3:
            return ph, f32(0.0)
        na = f32(age + dt)
        if na >= self.grow_stage_secs:
            nph = ph + 1
            if nph >= 3:
                return 3, f32(0.0)
            return nph, f32(na - self.grow_stage_secs)
        return ph, na

    def step(
        self,
        ix: float = 0.0,
        iy: float = 0.0,
        pressed: bool = False,
        dt: float = DEFAULT_DT,
        paused: bool = False,
        explicit_interact: bool | None = None,
    ) -> dict:
        if paused:
            self.clear_latch()
            return self.snapshot()

        if explicit_interact is not None:
            do_interact = explicit_interact
        else:
            do_interact = self.sample_edge(pressed)

        # Farmer tick
        fdt = f32(dt) if not (math.isnan(dt) or math.isinf(dt)) else dt
        eff_dt = clamp_dt(fdt)
        nvx = norm_axis(ix, iy)
        nvy = norm_axis(iy, ix)
        dx = f32(f32(nvx * self.speed) * eff_dt)
        dy = f32(f32(nvy * self.speed) * eff_dt)
        px0, py0 = self.rows[1].x, self.rows[1].y
        t, _ = sweep_aabb(self.rows, 1, dx, dy)
        nx = f32(px0 + f32(dx * t))
        ny = f32(py0 + f32(dy * t))
        self.rows[1].x = nx
        self.rows[1].y = ny
        dir_ = next_dir(ix, iy, self.facing)
        tx = f32(nx + 2.0) if dir_ == 1 else (f32(nx - 2.0) if dir_ == 3 else nx)
        ty = f32(ny + 2.0) if dir_ == 2 else (f32(ny - 2.0) if dir_ == 0 else ny)
        s_node = segment_aabb(self.rows, 1, nx, ny, tx, ty)
        self.facing = dir_
        if (ix != 0.0 and nx == px0) or (ix == 0.0 and iy != 0.0 and ny == py0):
            self.target_row = -2
        else:
            self.target_row = s_node

        # Farm tick
        if is_valid_dt(fdt):
            self.phase_a, self.age_a = self._grow_field(self.phase_a, self.age_a, f32(fdt))
            self.phase_b, self.age_b = self._grow_field(self.phase_b, self.age_b, f32(fdt))

        # Interact if edge
        if do_interact:
            self._interact()
        return self.snapshot()

    def _interact(self) -> None:
        px, py = self.rows[1].x, self.rows[1].y
        tx = f32(px + 2.0) if self.facing == 1 else (f32(px - 2.0) if self.facing == 3 else px)
        ty = f32(py + 2.0) if self.facing == 2 else (f32(py - 2.0) if self.facing == 0 else py)
        target = segment_aabb(self.rows, 1, px, py, tx, ty)
        if target == 2:
            if self.phase_a == 0:
                if self.seed > 0:
                    self.seed -= 1
                    self.phase_a = 1
                    self.age_a = f32(0.0)
                    self.last_status = 1
                else:
                    self.last_status = -1
            elif self.phase_a == 3:
                if self.harvested < self.max_inventory:
                    self.harvested += 1
                    self.phase_a = 0
                    self.age_a = f32(0.0)
                    self.last_status = 2
                else:
                    self.last_status = -2
            else:
                self.last_status = -3
        elif target == 3:
            if self.phase_b == 0:
                if self.seed > 0:
                    self.seed -= 1
                    self.phase_b = 1
                    self.age_b = f32(0.0)
                    self.last_status = 1
                else:
                    self.last_status = -1
            elif self.phase_b == 3:
                if self.harvested < self.max_inventory:
                    self.harvested += 1
                    self.phase_b = 0
                    self.age_b = f32(0.0)
                    self.last_status = 2
                else:
                    self.last_status = -2
            else:
                self.last_status = -3
        else:
            self.last_status = 0

    def snapshot(self) -> dict:
        return {
            "x": self.rows[1].x,
            "y": self.rows[1].y,
            "facing": self.facing,
            "seed": self.seed,
            "harvested": self.harvested,
            "phase_a": self.phase_a,
            "age_a": self.age_a,
            "phase_b": self.phase_b,
            "age_b": self.age_b,
            "hud_tens": max(0, min(9, self.harvested // 10)),
            "hud_ones": max(0, min(9, self.harvested % 10)),
            "last_status": self.last_status,
        }
