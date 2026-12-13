"""Generate schema-valid AGE 3D procedural recipes (`*.age3d.json`) and world manifests (`entities.age3d.json`)."""

from __future__ import annotations

import json
import math
from pathlib import Path

from .spline import ROAD_HALF_WIDTH, sample_circuit_spline


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def _track_clearance_guard(control_points, half_width: float):
    frames = sample_circuit_spline(200, control_points)

    def nearest_y(px: float, pz: float) -> float:
        best = min(frames, key=lambda f: (f[0][0] - px) ** 2 + (f[0][2] - pz) ** 2)
        return best[0][1]

    def is_clear(px: float, pz: float, margin: float = 7.0) -> bool:
        min_d2 = (half_width + margin) ** 2
        if -12.0 <= px <= 12.0 and -48.0 <= pz <= -8.0:
            return False
        return all((f[0][0] - px) ** 2 + (f[0][2] - pz) ** 2 >= min_d2 for f in frames)

    return frames, is_clear, nearest_y


def _pbr_mat(preset: str, size: int = 256, *, tint=None, bump: float = 1.1, triplanar: float | None = 0.25, wear: float = 0.20, roughness: float | None = None, metallic: float | None = None) -> dict:
    m: dict = {"preset": preset, "size": size, "bump": bump, "wear": wear}
    if tint is not None:
        m["tint"] = list(tint)
    if triplanar is not None:
        m["triplanar"] = triplanar
    if roughness is not None:
        m["roughness"] = roughness
    if metallic is not None:
        m["metallic"] = metallic
    return m


def _norm_lathe(profile: list[list[float]], segments: int = 20, caps: bool = True) -> tuple[dict, float, float, float]:
    """Normalize world-meter lathe [radius, y] points into AGE's unit cube (r in 0..=0.5, y in -0.5..=0.5)."""
    r_max = max(p[0] for p in profile)
    y_min = profile[0][1]
    y_max = profile[-1][1]
    height = max(y_max - y_min, 1e-4)
    y_mid = 0.5 * (y_min + y_max)
    r_scale = max(2.0 * r_max, 1e-4)
    norm: list[list[float]] = []
    for idx, (r, y) in enumerate(profile):
        if r == 0.0 and (idx == 0 or idx == len(profile) - 1):
            nr = 0.0
        else:
            nr = min(0.5, max(1e-4, round(r / r_scale, 5)))
        ny = min(0.5, max(-0.5, round((y - y_mid) / height, 5)))
        norm.append([nr, ny])
    return {"kind": "lathe", "segments": segments, "caps": caps, "profile": norm}, y_mid, r_scale, height


def _lathe_node(
    mesh: str,
    material: str,
    spec: tuple[dict, float, float, float],
    *,
    position: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
    bone: str | None = None,
) -> dict:
    _, y_mid, r_scale, height = spec
    pos = list(position or [0.0, 0.0, 0.0])
    sc = list(scale or [1.0, 1.0, 1.0])
    dy = y_mid * sc[1]
    if rotation and rotation[0] != 0.0:
        rx = math.radians(rotation[0])
        pos[1] = round(pos[1] + dy * math.cos(rx), 4)
        pos[2] = round(pos[2] + dy * math.sin(rx), 4)
    else:
        pos[1] = round(pos[1] + dy, 4)
    node: dict = {
        "mesh": mesh,
        "material": material,
        "position": pos,
        "scale": [round(r_scale * sc[0], 4), round(height * sc[1], 4), round(r_scale * sc[2], 4)],
    }
    if rotation is not None:
        node["rotation"] = rotation
    if bone is not None:
        node["bone"] = bone
    return node


# ---------------------------------------------------------------------------
# Reusable Architectural Recipe Builders (every recipe includes valid shots!)
# ---------------------------------------------------------------------------

def _recipe_garage_stanchion() -> dict:
    return {
        "version": 1,
        "meshes": {
            "base": {"kind": "lathe", "segments": 24, "profile": [[0.48, 0.0], [0.46, 0.14], [0.26, 0.28], [0.22, 0.35]]},
            "mast": {"kind": "bevel", "radius": 0.04, "segments": 2},
            "ring": {"kind": "torus", "tube": 0.09, "segments": 24},
        },
        "materials": {
            "carbon": _pbr_mat("tactical_polymer", 256, tint=[0.22, 0.24, 0.28], roughness=0.42),
            "steel": _pbr_mat("gunmetal_phosphate", 256, tint=[1.35, 1.40, 1.48], metallic=0.88, roughness=0.22),
            "cyan": {"color": [0.18, 0.92, 1.0], "emission": [0.22, 1.85, 2.20]},
        },
        "root": [
            {"mesh": "base", "material": "carbon", "position": [0, 0, 0]},
            {"mesh": "mast", "material": "steel", "position": [0, 2.2, 0], "scale": [0.22, 3.8, 0.34]},
            {"mesh": "mast", "material": "cyan", "position": [0, 2.3, 0.17], "scale": [0.06, 3.3, 0.04]},
            {"mesh": "ring", "material": "steel", "position": [0, 4.15, 0], "scale": [0.36, 0.12, 0.36]},
        ],
        "shots": [{"name": "hero", "eye": [1.8, 2.2, 4.2], "target": [0, 2.0, 0]}],
    }


def _recipe_garage_arch() -> dict:
    return {
        "version": 1,
        "meshes": {
            "col": {"kind": "bevel", "radius": 0.08, "segments": 2},
            "bar": {"kind": "box"},
        },
        "materials": {
            "slate": _pbr_mat("gunmetal_phosphate", 256, tint=[0.42, 0.46, 0.54], metallic=0.72, roughness=0.34),
            "trim": _pbr_mat("corrugated_steel", 256, tint=[0.78, 0.84, 0.92], metallic=0.84, roughness=0.26),
            "cyan": {"color": [0.16, 0.90, 1.0], "emission": [0.14, 1.55, 1.95]},
            "amber": {"color": [1.0, 0.68, 0.16], "emission": [1.80, 0.92, 0.14]},
        },
        "root": [
            {"mesh": "col", "material": "slate", "position": [-5.2, 2.7, 0], "scale": [0.65, 5.4, 0.85]},
            {"mesh": "col", "material": "slate", "position": [5.2, 2.7, 0], "scale": [0.65, 5.4, 0.85]},
            {"mesh": "col", "material": "trim", "position": [0, 5.35, 0], "scale": [11.6, 0.55, 0.95]},
            {"mesh": "bar", "material": "cyan", "position": [0, 5.04, 0.48], "scale": [9.4, 0.09, 0.06]},
            {"mesh": "bar", "material": "amber", "position": [-4.0, 0.85, 0.42], "scale": [0.10, 0.85, 0.05], "repeat": {"count": 9, "step": [1.0, 0, 0]}},
        ],
        "shots": [{"name": "front", "eye": [0, 2.8, 12.0], "target": [0, 2.6, 0]}],
    }


def _recipe_grandstand(theme: str = "coast") -> dict:
    wall_p = "weathered_concrete"
    roof_p = "painted_plaster" if theme in ("coast", "sky_isles", "skyway") else ("wood_crate" if theme == "plains" else "corrugated_steel")
    accent = (
        [0.14, 0.92, 1.0] if theme in ("neon", "sky_isles", "skyway")
        else ([0.96, 0.34, 0.22] if theme == "coast" else ([0.98, 0.72, 0.18] if theme == "desert" else [0.88, 0.26, 0.20]))
    )
    return {
        "version": 1,
        "meshes": {
            "slab": {"kind": "box"},
            "bevel": {"kind": "bevel", "radius": 0.08, "segments": 2},
            "post": {"kind": "cylinder", "segments": 12},
        },
        "materials": {
            "concrete": _pbr_mat(wall_p, 256, tint=[1.05, 1.05, 1.04]),
            "canopy": _pbr_mat(roof_p, 256, tint=[0.96, 0.96, 0.94] if roof_p != "wood_crate" else [1.08, 0.86, 0.64]),
            "steel": _pbr_mat("gunmetal_phosphate", 256, tint=[0.75, 0.80, 0.86], metallic=0.82, roughness=0.28),
            "glass": {"color": [0.04, 0.10, 0.15], "metallic": 0.84, "roughness": 0.10},
            "accent": {"color": accent, "emission": [c * 0.95 for c in accent]},
        },
        "root": [
            {"mesh": "bevel", "material": "concrete", "position": [0, 0.65, 0], "scale": [28.0, 1.3, 9.2]},
            {"mesh": "bevel", "material": "concrete", "position": [0, 1.45, -0.8], "scale": [27.2, 0.75, 1.4], "repeat": {"count": 5, "step": [0, 0.78, -1.25]}},
            {"mesh": "slab", "material": "accent", "position": [0, 1.88, 0.0], "scale": [26.8, 0.16, 0.16], "repeat": {"count": 4, "step": [0, 0.78, -1.25]}},
            {"mesh": "bevel", "material": "glass", "position": [0, 5.65, -4.6], "scale": [25.6, 1.9, 2.2]},
            {"mesh": "bevel", "material": "canopy", "position": [0, 7.65, -1.2], "rotation": [10, 0, 0], "scale": [29.4, 0.42, 10.6]},
            {"mesh": "slab", "material": "accent", "position": [0, 6.72, 3.85], "scale": [29.4, 0.24, 0.18]},
            {"mesh": "post", "material": "steel", "position": [-12.0, 4.1, -5.2], "scale": [0.36, 7.2, 0.36], "repeat": {"count": 5, "step": [6.0, 0, 0]}},
        ],
        "shots": [{"name": "hero", "eye": [18, 9, 24], "target": [0, 3.5, 0]}],
    }


def _recipe_riviera_tower(accent_rgb=(0.18, 0.84, 0.96)) -> dict:
    return {
        "version": 1,
        "meshes": {
            "block": {"kind": "bevel", "radius": 0.18, "segments": 2},
            "slab": {"kind": "box"},
            "spire": {"kind": "cylinder", "segments": 10},
        },
        "materials": {
            "facade": _pbr_mat("painted_plaster", 256, tint=[1.05, 1.06, 1.08], roughness=0.62),
            "podium": _pbr_mat("weathered_concrete", 256, tint=[0.95, 0.96, 0.98]),
            "glass": {"color": [0.06, 0.16, 0.22], "metallic": 0.85, "roughness": 0.10},
            "trim": {"color": list(accent_rgb), "emission": [c * 0.85 for c in accent_rgb]},
        },
        "root": [
            {"mesh": "block", "material": "podium", "position": [0, 2.5, 0], "scale": [14.0, 5.0, 14.0]},
            {"mesh": "block", "material": "facade", "position": [0, 21.0, 0], "scale": [10.8, 34.0, 10.8]},
            {"mesh": "slab", "material": "glass", "position": [0, 7.5, 0], "scale": [11.1, 2.1, 11.1], "repeat": {"count": 7, "step": [0, 4.2, 0]}},
            {"mesh": "block", "material": "facade", "position": [0, 40.5, 0], "scale": [8.0, 5.4, 8.0]},
            {"mesh": "slab", "material": "trim", "position": [0, 42.8, 0], "scale": [8.3, 0.55, 8.3]},
            {"mesh": "spire", "material": "podium", "position": [0, 47.0, 0], "scale": [0.35, 8.2, 0.35]},
        ],
        "shots": [{"name": "hero", "eye": [34, 24, 38], "target": [0, 20, 0]}],
    }


def _recipe_wind_turbine() -> dict:
    mast = _norm_lathe([[1.45, 0.0], [1.15, 6.0], [0.82, 16.0], [0.58, 25.0]], segments=20)
    return {
        "version": 1,
        "meshes": {
            "mast": mast[0],
            "pod": {"kind": "bevel", "radius": 0.18, "segments": 2},
            "hub": {"kind": "sphere", "segments": 16},
            "blade": {"kind": "bevel", "radius": 0.06, "segments": 2},
        },
        "materials": {
            "paint": _pbr_mat("painted_plaster", 256, tint=[1.08, 1.09, 1.10], roughness=0.38),
            "steel": _pbr_mat("gunmetal_phosphate", 256, tint=[0.78, 0.82, 0.88], metallic=0.82, roughness=0.28),
            "beacon": {"color": [1.0, 0.32, 0.16], "emission": [1.9, 0.42, 0.14]},
        },
        "rigs": {
            "rotor_rig": {
                "bones": [{"name": "rotor", "offset": [0, 25.4, 1.4]}],
                "clips": {"spin": {"duration": 3.6, "tracks": [{"kind": "spin", "bone": "rotor", "axis": [0, 0, 1]}]}},
            }
        },
        "modules": {
            "turbine": {
                "rig": "rotor_rig",
                "clip": "spin",
                "parts": [
                    _lathe_node("mast", "paint", mast),
                    {"mesh": "pod", "material": "paint", "position": [0, 25.4, -0.2], "scale": [1.35, 1.35, 3.2]},
                    {"mesh": "hub", "material": "beacon", "position": [0, 26.3, -1.2], "scale": [0.22, 0.22, 0.22]},
                    {"mesh": "hub", "material": "steel", "bone": "rotor", "scale": [0.75, 0.75, 0.95]},
                    {"mesh": "blade", "material": "paint", "bone": "rotor", "position": [0, 5.6, 0], "scale": [0.52, 11.2, 0.14]},
                    {"mesh": "blade", "material": "paint", "bone": "rotor", "position": [4.85, -2.8, 0], "rotation": [0, 0, -120], "scale": [0.52, 11.2, 0.14]},
                    {"mesh": "blade", "material": "paint", "bone": "rotor", "position": [-4.85, -2.8, 0], "rotation": [0, 0, 120], "scale": [0.52, 11.2, 0.14]},
                ],
            }
        },
        "root": [{"module": "turbine"}],
        "shots": [{"name": "hero", "eye": [24, 22, 34], "target": [0, 18, 0]}],
    }


def _recipe_lighthouse() -> dict:
    tower_w = _norm_lathe([[3.6, 0.0], [2.9, 7.0], [2.2, 16.0], [1.9, 19.0]], segments=20)
    return {
        "version": 1,
        "meshes": {
            "tower_w": tower_w[0],
            "collar": {"kind": "cylinder", "segments": 18},
            "cap": {"kind": "cone", "segments": 18},
            "beam": {"kind": "box"},
        },
        "materials": {
            "white": _pbr_mat("painted_plaster", 256, tint=[1.08, 1.08, 1.06]),
            "coral": _pbr_mat("painted_plaster", 256, tint=[0.96, 0.26, 0.20]),
            "iron": _pbr_mat("gunmetal_phosphate", 256, tint=[0.35, 0.40, 0.48], metallic=0.84, roughness=0.30),
            "lamp": {"color": [1.0, 0.88, 0.42], "emission": [2.4, 1.85, 0.65]},
        },
        "rigs": {
            "beacon_rig": {
                "bones": [{"name": "lens", "offset": [0, 21.0, 0]}],
                "clips": {"spin": {"duration": 4.2, "tracks": [{"kind": "spin", "bone": "lens", "axis": [0, 1, 0]}]}},
            }
        },
        "modules": {
            "beacon": {
                "rig": "beacon_rig",
                "clip": "spin",
                "parts": [
                    _lathe_node("tower_w", "white", tower_w),
                    {"mesh": "collar", "material": "coral", "position": [0, 9.5, 0], "scale": [2.85, 5.2, 2.85]},
                    {"mesh": "collar", "material": "iron", "position": [0, 19.3, 0], "scale": [2.55, 0.75, 2.55]},
                    {"mesh": "collar", "material": "lamp", "position": [0, 21.0, 0], "scale": [1.55, 2.4, 1.55]},
                    {"mesh": "cap", "material": "coral", "position": [0, 23.6, 0], "scale": [2.05, 2.8, 2.05]},
                    {"mesh": "beam", "material": "lamp", "bone": "lens", "position": [0, 0, 2.2], "scale": [0.45, 0.45, 3.2]},
                ],
            }
        },
        "root": [{"module": "beacon"}],
        "shots": [{"name": "hero", "eye": [22, 16, 26], "target": [0, 12, 0]}],
    }


def _recipe_mesa_monolith() -> dict:
    spire = _norm_lathe([[4.8, 0.0], [4.2, 6.0], [3.0, 14.0], [2.4, 20.0], [1.6, 24.0]], segments=12)
    return {
        "version": 1,
        "meshes": {
            "tier": {"kind": "bevel", "radius": 0.45, "segments": 2},
            "spire": spire[0],
        },
        "materials": {
            "terracotta": _pbr_mat("sandstone_brick", 256, tint=[1.02, 0.62, 0.36], bump=1.6, triplanar=0.14),
            "ochre": _pbr_mat("sandstone_brick", 256, tint=[1.14, 0.78, 0.46], bump=1.4, triplanar=0.16),
        },
        "root": [
            {"mesh": "tier", "material": "terracotta", "position": [0, 4.0, 0], "scale": [14.0, 8.0, 12.0]},
            {"mesh": "tier", "material": "ochre", "position": [1.2, 10.5, -0.8], "rotation": [0, 14, 0], "scale": [10.4, 5.5, 9.2]},
            _lathe_node("spire", "terracotta", spire, position=[-2.2, 12.0, 1.0]),
            {"mesh": "tier", "material": "ochre", "position": [1.0, 16.5, -0.5], "scale": [7.2, 4.2, 6.6]},
        ],
        "shots": [{"name": "hero", "eye": [26, 16, 28], "target": [0, 10, 0]}],
    }


def _recipe_radar_observatory() -> dict:
    base = _norm_lathe([[3.8, 0.0], [3.4, 3.0], [2.8, 8.0], [3.2, 9.2]], segments=18)
    dish = _norm_lathe([[0.2, 0.0], [1.6, 0.25], [2.8, 0.85], [3.2, 1.35]], segments=20, caps=False)
    return {
        "version": 1,
        "meshes": {
            "base": base[0],
            "dish": dish[0],
            "mast": {"kind": "cylinder", "segments": 10},
        },
        "materials": {
            "concrete": _pbr_mat("weathered_concrete", 256, tint=[1.02, 0.96, 0.88]),
            "steel": _pbr_mat("gunmetal_phosphate", 256, tint=[0.88, 0.92, 0.96], metallic=0.84, roughness=0.28),
            "cyan": {"color": [0.16, 0.88, 1.0], "emission": [0.14, 1.65, 2.05]},
        },
        "rigs": {
            "dish_rig": {
                "bones": [{"name": "turntable", "offset": [0, 10.2, 0]}],
                "clips": {"scan": {"duration": 5.0, "tracks": [{"kind": "spin", "bone": "turntable", "axis": [0, 1, 0]}]}},
            }
        },
        "modules": {
            "obs": {
                "rig": "dish_rig",
                "clip": "scan",
                "parts": [
                    _lathe_node("base", "concrete", base),
                    {"mesh": "mast", "material": "cyan", "position": [0, 9.5, 0], "scale": [2.9, 0.55, 2.9]},
                    {"mesh": "mast", "material": "steel", "bone": "turntable", "position": [0, 0.8, 0], "scale": [0.55, 1.6, 0.55]},
                    _lathe_node("dish", "concrete", dish, bone="turntable", position=[0, 2.0, 0.6], rotation=[52, 0, 0]),
                    {"mesh": "mast", "material": "cyan", "bone": "turntable", "position": [0, 3.1, 2.2], "rotation": [52, 0, 0], "scale": [0.18, 2.4, 0.18]},
                ],
            }
        },
        "root": [{"module": "obs"}],
        "shots": [{"name": "hero", "eye": [14, 11, 16], "target": [0, 7, 0]}],
    }


def _recipe_skyway_spire() -> dict:
    shaft = _norm_lathe([[4.2, 0.0], [2.4, 5.0], [1.6, 18.0], [2.2, 27.0], [5.8, 30.0], [4.6, 32.5]], segments=24)
    return {
        "version": 1,
        "meshes": {
            "shaft": shaft[0],
            "halo": {"kind": "torus", "tube": 0.06, "segments": 32},
            "fin": {"kind": "bevel", "radius": 0.06, "segments": 2},
            "cone": {"kind": "cone", "segments": 16},
        },
        "materials": {
            "concrete": _pbr_mat("painted_plaster", 256, tint=[1.02, 1.06, 1.10], roughness=0.45),
            "glass": {"color": [0.05, 0.18, 0.26], "metallic": 0.86, "roughness": 0.08},
            "teal": {"color": [0.12, 0.94, 1.0], "emission": [0.12, 1.75, 2.05]},
        },
        "rigs": {
            "vane_rig": {
                "bones": [{"name": "vane", "offset": [0, 36.5, 0]}],
                "clips": {"spin": {"duration": 3.0, "tracks": [{"kind": "spin", "bone": "vane", "axis": [0, 1, 0]}]}},
            }
        },
        "modules": {
            "spire": {
                "rig": "vane_rig",
                "clip": "spin",
                "parts": [
                    _lathe_node("shaft", "concrete", shaft),
                    {"mesh": "halo", "material": "glass", "position": [0, 30.8, 0], "scale": [5.6, 1.8, 5.6]},
                    {"mesh": "halo", "material": "teal", "position": [0, 31.8, 0], "scale": [5.9, 0.25, 5.9]},
                    {"mesh": "cone", "material": "concrete", "position": [0, 34.4, 0], "scale": [2.2, 4.2, 2.2]},
                    {"mesh": "fin", "material": "teal", "bone": "vane", "position": [0, 0.4, 0], "scale": [3.8, 0.28, 0.22]},
                    {"mesh": "fin", "material": "concrete", "bone": "vane", "position": [0, 0.4, 0], "rotation": [0, 90, 0], "scale": [3.2, 0.24, 0.22]},
                ],
            }
        },
        "root": [{"module": "spire"}],
        "shots": [{"name": "hero", "eye": [28, 26, 36], "target": [0, 22, 0]}],
    }


def _recipe_desert_obelisk() -> dict:
    shaft = _norm_lathe([[1.9, 0.0], [1.4, 14.0], [0.1, 18.0]], segments=4)
    return {
        "version": 1,
        "meshes": {
            "plinth": {"kind": "bevel", "radius": 0.16, "segments": 2},
            "shaft": shaft[0],
            "beam": {"kind": "bevel", "radius": 0.14, "segments": 2},
        },
        "materials": {
            "stone": _pbr_mat("sandstone_brick", 256, tint=[1.08, 0.78, 0.48], bump=1.5, triplanar=0.18),
            "gold": {"color": [1.0, 0.76, 0.20], "emission": [1.45, 0.92, 0.12]},
        },
        "root": [
            {"mesh": "plinth", "material": "stone", "position": [-5.2, 1.2, 0], "scale": [4.4, 2.4, 4.4]},
            {"mesh": "plinth", "material": "stone", "position": [5.2, 1.2, 0], "scale": [4.4, 2.4, 4.4]},
            _lathe_node("shaft", "stone", shaft, position=[-5.2, 2.4, 0], rotation=[0, 45, 0]),
            _lathe_node("shaft", "stone", shaft, position=[5.2, 2.4, 0], rotation=[0, 45, 0]),
            {"mesh": "beam", "material": "stone", "position": [0, 11.4, 0], "scale": [11.8, 2.1, 2.8]},
            {"mesh": "beam", "material": "gold", "position": [0, 11.4, 0], "scale": [9.6, 0.26, 2.95]},
        ],
        "shots": [{"name": "hero", "eye": [16, 10, 24], "target": [0, 8, 0]}],
    }


def _recipe_solar_tower() -> dict:
    tower = _norm_lathe([[3.2, 0.0], [2.2, 10.0], [1.8, 26.0], [2.4, 28.0]], segments=20)
    return {
        "version": 1,
        "meshes": {
            "tower": tower[0],
            "core": {"kind": "cylinder", "segments": 18},
            "mirror": {"kind": "bevel", "radius": 0.06, "segments": 2},
            "post": {"kind": "cylinder", "segments": 8},
        },
        "materials": {
            "concrete": _pbr_mat("weathered_concrete", 256, tint=[1.08, 1.00, 0.90]),
            "sun": {"color": [1.0, 0.88, 0.34], "emission": [3.2, 2.2, 0.45]},
            "mirror_m": {"color": [0.16, 0.26, 0.42], "metallic": 0.90, "roughness": 0.14},
            "steel": _pbr_mat("rust_metal", 256, tint=[0.85, 0.80, 0.78]),
        },
        "modules": {
            "panel": {
                "parts": [
                    {"mesh": "post", "material": "steel", "position": [0, 0.9, 10.5], "scale": [0.18, 1.8, 0.18]},
                    {"mesh": "mirror", "material": "mirror_m", "position": [0, 1.9, 10.5], "rotation": [-34, 0, 0], "scale": [3.2, 0.16, 2.2]},
                ]
            }
        },
        "root": [
            _lathe_node("tower", "concrete", tower),
            {"mesh": "core", "material": "sun", "position": [0, 30.8, 0], "scale": [2.2, 5.2, 2.2]},
            {"mesh": "post", "material": "concrete", "position": [0, 34.0, 0], "scale": [2.5, 1.2, 2.5]},
            {"module": "panel", "repeat": {"count": 12, "turn": 30}},
            {"module": "panel", "position": [0, 0, 0], "scale": [1.35, 1.1, 1.48], "repeat": {"count": 16, "turn": 22.5}},
        ],
        "shots": [{"name": "hero", "eye": [24, 18, 34], "target": [0, 14, 0]}],
    }


def _recipe_cyber_tower(band_rgb=(0.10, 0.94, 1.0)) -> dict:
    return {
        "version": 1,
        "meshes": {
            "tier": {"kind": "bevel", "radius": 0.22, "segments": 2},
            "band": {"kind": "box"},
            "spire": {"kind": "cylinder", "segments": 10},
        },
        "materials": {
            "dark": _pbr_mat("gunmetal_phosphate", 256, tint=[0.32, 0.36, 0.48], metallic=0.65, roughness=0.34),
            "glass": {"color": [0.04, 0.08, 0.16], "metallic": 0.86, "roughness": 0.10},
            "neon": {"color": list(band_rgb), "emission": [c * 1.45 for c in band_rgb]},
        },
        "root": [
            {"mesh": "tier", "material": "dark", "position": [0, 19.0, 0], "scale": [18.0, 48.0, 18.0]},
            {"mesh": "band", "material": "glass", "position": [0, 10.0, 0], "scale": [18.3, 3.2, 18.3], "repeat": {"count": 6, "step": [0, 5.4, 0]}},
            {"mesh": "band", "material": "neon", "position": [0, 14.0, 0], "scale": [18.6, 0.55, 18.6], "repeat": {"count": 4, "step": [0, 9.5, 0]}},
            {"mesh": "tier", "material": "dark", "position": [0, 52.0, 0], "scale": [12.8, 16.0, 12.8]},
            {"mesh": "band", "material": "neon", "position": [0, 59.5, 0], "scale": [13.2, 0.72, 13.2]},
            {"mesh": "spire", "material": "dark", "position": [0, 66.0, 0], "scale": [0.45, 12.0, 0.45]},
            {"mesh": "spire", "material": "neon", "position": [0, 71.8, 0], "scale": [0.65, 1.2, 0.65]},
        ],
        "shots": [{"name": "hero", "eye": [42, 34, 52], "target": [0, 32, 0]}],
    }


def _recipe_holo_spire() -> dict:
    return {
        "version": 1,
        "meshes": {
            "tier": {"kind": "bevel", "radius": 0.22, "segments": 2},
            "ring": {"kind": "torus", "tube": 0.05, "segments": 36},
            "mast": {"kind": "cylinder", "segments": 10},
        },
        "materials": {
            "dark": _pbr_mat("gunmetal_phosphate", 256, tint=[0.30, 0.34, 0.46], metallic=0.68, roughness=0.30),
            "cyan": {"color": [0.10, 0.94, 1.0], "emission": [0.14, 1.95, 2.35]},
            "magenta": {"color": [1.0, 0.22, 0.72], "emission": [2.05, 0.26, 1.30]},
        },
        "rigs": {
            "holo_rig": {
                "bones": [{"name": "rings", "offset": [0, 62.0, 0]}],
                "clips": {"spin": {"duration": 4.0, "tracks": [{"kind": "spin", "bone": "rings", "axis": [0, 1, 0]}]}},
            }
        },
        "modules": {
            "tower": {
                "rig": "holo_rig",
                "clip": "spin",
                "parts": [
                    {"mesh": "tier", "material": "dark", "position": [0, 26.0, 0], "scale": [16.0, 52.0, 16.0]},
                    {"mesh": "tier", "material": "cyan", "position": [0, 52.2, 0], "scale": [16.4, 0.75, 16.4]},
                    {"mesh": "mast", "material": "dark", "position": [0, 60.0, 0], "scale": [0.55, 16.0, 0.55]},
                    {"mesh": "ring", "material": "cyan", "bone": "rings", "rotation": [16, 0, 0], "scale": [11.5, 1.0, 11.5]},
                    {"mesh": "ring", "material": "magenta", "bone": "rings", "position": [0, 3.2, 0], "rotation": [-18, 35, 0], "scale": [8.4, 0.9, 8.4]},
                ],
            }
        },
        "root": [{"module": "tower"}],
        "shots": [{"name": "hero", "eye": [42, 42, 54], "target": [0, 40, 0]}],
    }


def _recipe_alpine_turbine() -> dict:
    return _recipe_wind_turbine()


def _recipe_pine_cluster() -> dict:
    trunk = _norm_lathe([[0.42, 0.0], [0.28, 3.5], [0.12, 8.5]], segments=10)
    return {
        "version": 1,
        "meshes": {
            "trunk": trunk[0],
            "bough": {"kind": "cone", "segments": 10},
        },
        "materials": {
            "bark": _pbr_mat("wood_crate", 256, tint=[0.46, 0.30, 0.20], roughness=0.90),
            "pine": {"color": [0.06, 0.28, 0.12], "metallic": 0.02, "roughness": 0.86},
        },
        "modules": {
            "tree": {
                "parts": [
                    _lathe_node("trunk", "bark", trunk),
                    {"mesh": "bough", "material": "pine", "position": [0, 3.8, 0], "scale": [2.6, 3.2, 2.6]},
                    {"mesh": "bough", "material": "pine", "position": [0, 5.8, 0], "scale": [2.1, 2.9, 2.1]},
                    {"mesh": "bough", "material": "pine", "position": [0, 7.8, 0], "scale": [1.5, 2.6, 1.5]},
                ]
            }
        },
        "root": [
            {"module": "tree", "position": [0, 0, 0]},
            {"module": "tree", "position": [3.2, 0, 2.4], "scale": [0.85, 0.88, 0.85]},
            {"module": "tree", "position": [-2.8, 0, 2.1], "scale": [1.12, 1.15, 1.12]},
        ],
        "shots": [{"name": "hero", "eye": [10, 6, 14], "target": [0, 4.5, 0]}],
    }


def _recipe_stone_arch() -> dict:
    return {
        "version": 1,
        "meshes": {
            "pier": {"kind": "bevel", "radius": 0.16, "segments": 2},
            "deck": {"kind": "bevel", "radius": 0.14, "segments": 2},
        },
        "materials": {
            "stone": _pbr_mat("sandstone_brick", 256, tint=[0.84, 0.86, 0.84], bump=1.3, triplanar=0.20),
        },
        "modules": {
            "bay": {
                "parts": [
                    {"mesh": "pier", "material": "stone", "position": [-4.0, 5.5, 0], "scale": [2.2, 11.0, 3.2]},
                    {"mesh": "deck", "material": "stone", "position": [0, 10.2, 0], "scale": [8.4, 2.4, 3.4]},
                ]
            }
        },
        "root": [
            {"module": "bay", "position": [-12, 0, 0], "repeat": {"count": 4, "step": [8.2, 0, 0]}},
            {"mesh": "pier", "material": "stone", "position": [16.8, 5.5, 0], "scale": [2.2, 11.0, 3.2]},
        ],
        "shots": [{"name": "hero", "eye": [18, 9, 28], "target": [0, 5, 0]}],
    }


def _recipe_sky_citadel() -> dict:
    base = _norm_lathe([[0.2, -14.0], [3.5, -5.0], [7.2, 0.0], [7.4, 1.4]], segments=16)
    crystal = _norm_lathe([[0.0, -3.2], [1.2, 0.0], [0.0, 3.4]], segments=6)
    return {
        "version": 1,
        "meshes": {
            "base": base[0],
            "col": {"kind": "cylinder", "segments": 14},
            "dome": {"kind": "sphere", "segments": 20},
            "crystal": crystal[0],
        },
        "materials": {
            "marble": _pbr_mat("painted_plaster", 256, tint=[1.04, 1.02, 0.96], roughness=0.42),
            "bronze": _pbr_mat("gunmetal_phosphate", 256, tint=[1.22, 0.94, 0.46], metallic=0.84, roughness=0.28),
            "rock": _pbr_mat("weathered_concrete", 256, tint=[0.74, 0.78, 0.86]),
            "aether": {"color": [0.16, 0.94, 1.0], "emission": [0.18, 1.95, 2.35]},
        },
        "modules": {
            "pillar": {"parts": [{"mesh": "col", "material": "marble", "position": [0, 4.6, 5.4], "scale": [0.55, 6.4, 0.55]}]}
        },
        "root": [
            _lathe_node("base", "rock", base),
            {"mesh": "col", "material": "marble", "position": [0, 1.6, 0], "scale": [6.4, 0.8, 6.4]},
            {"module": "pillar", "repeat": {"count": 8, "turn": 45}},
            {"mesh": "col", "material": "bronze", "position": [0, 8.2, 0], "scale": [6.2, 0.9, 6.2]},
            {"mesh": "dome", "material": "bronze", "position": [0, 8.8, 0], "scale": [5.2, 4.4, 5.2]},
            _lathe_node("crystal", "aether", crystal, position=[0, 4.6, 0]),
            _lathe_node("crystal", "aether", crystal, position=[0, -14.8, 0], scale=[0.9, 1.2, 0.9]),
        ],
        "shots": [{"name": "hero", "eye": [18, 8, 24], "target": [0, 2, 0]}],
    }


def _recipe_crystal_ring() -> dict:
    crystal = _norm_lathe([[0.0, -3.4], [1.4, 0.0], [0.0, 3.6]], segments=6)
    return {
        "version": 1,
        "meshes": {
            "ring": {"kind": "torus", "tube": 0.06, "segments": 32},
            "crystal": crystal[0],
        },
        "materials": {
            "gold": _pbr_mat("gunmetal_phosphate", 256, tint=[1.35, 1.04, 0.42], metallic=0.88, roughness=0.22),
            "cyan": {"color": [0.16, 0.94, 1.0], "emission": [0.18, 2.05, 2.45]},
        },
        "rigs": {
            "gyro_rig": {
                "bones": [{"name": "outer", "offset": [0, 0, 0]}],
                "clips": {"spin": {"duration": 5.0, "tracks": [{"kind": "spin", "bone": "outer", "axis": [0, 1, 0]}]}},
            }
        },
        "modules": {
            "monument": {
                "rig": "gyro_rig",
                "clip": "spin",
                "parts": [
                    _lathe_node("crystal", "cyan", crystal),
                    {"mesh": "ring", "material": "gold", "bone": "outer", "rotation": [18, 0, 0], "scale": [4.4, 0.48, 4.4]},
                    {"mesh": "ring", "material": "cyan", "bone": "outer", "rotation": [-24, 45, 0], "scale": [3.2, 0.36, 3.2]},
                ],
            }
        },
        "root": [{"module": "monument"}],
        "shots": [{"name": "hero", "eye": [5.5, 2.5, 7.5], "target": [0, 0, 0]}],
    }


# ---------------------------------------------------------------------------
# Per-Stage Procedural Asset & `entities.age3d.json` Emitter
# ---------------------------------------------------------------------------

def emit_all_procedural_scenery(rally_dir: Path, stage_defs: list[dict]) -> list[Path]:
    """Emit all procedural `.age3d.json` recipes and `entities.age3d.json` manifests cleanly."""
    emitted_worlds: list[Path] = []

    # 1. Garage Showroom (`garage/entities.age3d.json`)
    garage_dir = rally_dir / "garage"
    _write_json(garage_dir / "props" / "showroom_stanchion.age3d.json", _recipe_garage_stanchion())
    _write_json(garage_dir / "props" / "showroom_arch.age3d.json", _recipe_garage_arch())
    garage_entities = [
        {"id": "backdrop_arch", "asset": {"source": "props/showroom_arch.age3d.json"}, "position": [0.0, 0.0, -8.5]}
    ]
    for k in range(8):
        ang = math.tau * k / 8.0 + math.pi / 8.0
        px = round(math.cos(ang) * 7.4, 3)
        pz = round(math.sin(ang) * 7.4, 3)
        yaw = round(math.degrees(math.atan2(-px, -pz)), 1)
        garage_entities.append({
            "id": f"stanchion_{k}",
            "asset": {"source": "props/showroom_stanchion.age3d.json"},
            "position": [px, 0.0, pz],
            "rotation": [0, yaw, 0],
        })
    g_world = garage_dir / "entities.age3d.json"
    _write_json(g_world, {"version": 1, "entities": garage_entities})
    emitted_worlds.append(g_world)

    # 2. 7 Race Stages
    for st in stage_defs:
        sid = st["id"]
        stage_root = rally_dir if sid == "prism_coast" else (rally_dir / "stages" / sid)
        prop_prefix = "assets/procedural/coast" if sid == "prism_coast" else "props"
        prop_dir = stage_root / prop_prefix
        pts = st["control_points"]
        hw = st["half_width"]
        frames, is_clear, nearest_y = _track_clearance_guard(pts, hw)
        entities: list[dict] = []

        def add_entity(eid: str, recipe_name: str, pos, rot=(0, 0, 0), scale=(1, 1, 1), *, tint=None, clip=None, phase=None, check_clear: bool = True, margin: float = 6.5):
            if check_clear and not is_clear(pos[0], pos[2], margin=margin):
                return
            ent: dict = {
                "id": eid,
                "asset": {"source": f"{prop_prefix}/{recipe_name}.age3d.json"},
                "position": [round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)],
            }
            if rot != (0, 0, 0):
                ent["rotation"] = [round(r, 1) for r in rot]
            if scale != (1, 1, 1):
                ent["scale"] = [round(s, 3) for s in scale]
            if tint is not None:
                ent["tint"] = [round(c, 3) for c in tint]
            if clip is not None:
                ent["clip"] = clip
            if phase is not None:
                ent["phase"] = round(phase, 2)
            entities.append(ent)

        if sid == "prism_coast":
            _write_json(prop_dir / "grandstand.age3d.json", _recipe_grandstand("coast"))
            _write_json(prop_dir / "riviera_tower.age3d.json", _recipe_riviera_tower((0.16, 0.84, 0.96)))
            _write_json(prop_dir / "wind_turbine.age3d.json", _recipe_wind_turbine())
            _write_json(prop_dir / "lighthouse.age3d.json", _recipe_lighthouse())
            add_entity("coast_grandstand", "grandstand", (-21.0, 0.1, -18.0), rot=(0, 90, 0), margin=4.5)
            add_entity("cape_lighthouse", "lighthouse", (216.0, -1.6, 94.0), clip="spin", margin=6.0)
            for idx, (tx, tz, sc, rot_y, tint) in enumerate((
                (-98.0, 176.0, (1.0, 0.95, 1.0), 12, [0.98, 0.96, 0.92]),
                (-74.0, 194.0, (1.1, 1.25, 1.1), -15, [0.88, 0.96, 1.0]),
                (-46.0, 198.0, (0.95, 1.05, 0.95), 22, [1.0, 0.92, 0.86]),
                (238.0, 152.0, (1.05, 1.18, 1.05), -20, [0.92, 0.98, 1.0]),
                (258.0, 126.0, (0.95, 0.92, 0.95), 10, [1.0, 0.95, 0.90]),
            )):
                add_entity(f"riviera_tower_{idx}", "riviera_tower", (tx, -2.8, tz), rot=(0, rot_y, 0), scale=sc, tint=tint)
            for idx, (wx, wz, wyaw) in enumerate((
                (236.0, -18.0, -90), (242.0, 26.0, -90), (234.0, 64.0, -90),
                (-66.0, 64.0, 90), (112.0, 212.0, 180),
            )):
                add_entity(f"offshore_turbine_{idx}", "wind_turbine", (wx, -2.8, wz), rot=(0, wyaw, 0), clip="spin", phase=idx * 0.65)

        elif sid == "azure_canyon":
            _write_json(prop_dir / "canyon_grandstand.age3d.json", _recipe_grandstand("canyon"))
            _write_json(prop_dir / "mesa_monolith.age3d.json", _recipe_mesa_monolith())
            _write_json(prop_dir / "radar_observatory.age3d.json", _recipe_radar_observatory())
            add_entity("canyon_grandstand", "canyon_grandstand", (-21.0, 0.2, -16.0), rot=(0, 90, 0), margin=4.5)
            for idx, (ox, oz, ph) in enumerate(((62.0, 182.0, 0.0), (168.0, 168.0, 1.2), (114.0, -48.0, 2.4))):
                add_entity(f"radar_{idx}", "radar_observatory", (ox, 16.0 if idx < 2 else 0.0, oz), clip="scan", phase=ph)
            for idx, (mx, mz, sc, ry) in enumerate((
                (-54.0, 56.0, (1.2, 1.15, 1.2), 20), (88.0, 206.0, (1.4, 1.35, 1.3), -15),
                (224.0, 94.0, (1.25, 1.2, 1.2), 45), (218.0, -42.0, (1.1, 1.05, 1.1), -30),
                (82.0, -162.0, (1.3, 1.1, 1.2), 10),
            )):
                add_entity(f"mesa_{idx}", "mesa_monolith", (mx, -2.5, mz), rot=(0, ry, 0), scale=sc)

        elif sid == "skyway_coaster":
            _write_json(prop_dir / "skyway_grandstand.age3d.json", _recipe_grandstand("skyway"))
            _write_json(prop_dir / "skyway_spire.age3d.json", _recipe_skyway_spire())
            add_entity("skyway_grandstand", "skyway_grandstand", (-21.0, 0.3, -18.0), rot=(0, 90, 0), margin=4.5)
            for idx, (sx, sz, ph) in enumerate((
                (44.0, 74.0, 0.0), (154.0, 152.0, 0.9), (238.0, 62.0, 1.8), (116.0, -46.0, 2.5), (-48.0, 28.0, 0.4)
            )):
                add_entity(f"skyway_spire_{idx}", "skyway_spire", (sx, -2.6, sz), clip="spin", phase=ph)

        elif sid == "dune_sea":
            _write_json(prop_dir / "rally_outpost.age3d.json", _recipe_grandstand("desert"))
            _write_json(prop_dir / "desert_obelisk.age3d.json", _recipe_desert_obelisk())
            _write_json(prop_dir / "solar_tower.age3d.json", _recipe_solar_tower())
            add_entity("dune_grandstand", "rally_outpost", (-21.5, 0.2, -20.0), rot=(0, 90, 0), margin=4.5)
            add_entity("solar_collector_hub", "solar_tower", (142.0, -2.4, 24.0), margin=12.0)
            add_entity("solar_collector_east", "solar_tower", (336.0, -2.4, 48.0), scale=(0.85, 0.85, 0.85), margin=10.0)
            for idx, (ax, az, ry) in enumerate(((42.0, 146.0, 38), (242.0, 162.0, -25), (274.0, -82.0, 52), (-52.0, 28.0, 88))):
                add_entity(f"obelisk_gate_{idx}", "desert_obelisk", (ax, nearest_y(ax, az) - 1.5, az), rot=(0, ry, 0))

        elif sid == "neon_metropolis":
            _write_json(prop_dir / "neon_grandstand.age3d.json", _recipe_grandstand("neon"))
            _write_json(prop_dir / "cyber_tower_cyan.age3d.json", _recipe_cyber_tower((0.10, 0.94, 1.0)))
            _write_json(prop_dir / "cyber_tower_rose.age3d.json", _recipe_cyber_tower((1.0, 0.22, 0.72)))
            _write_json(prop_dir / "cyber_tower_gold.age3d.json", _recipe_cyber_tower((1.0, 0.76, 0.16)))
            _write_json(prop_dir / "holo_spire.age3d.json", _recipe_holo_spire())
            add_entity("neon_grandstand", "neon_grandstand", (-21.5, 0.2, -20.0), rot=(0, 90, 0), margin=4.5)
            for idx, (hx, hz, ph) in enumerate(((124.0, 24.0, 0.0), (-56.0, 32.0, 1.1), (324.0, 74.0, 2.2), (176.0, -48.0, 0.7))):
                add_entity(f"holo_spire_{idx}", "holo_spire", (hx, -2.6, hz), clip="spin", phase=ph, margin=10.0)
            towers_cfg = (
                (92.0, -68.0, "cyber_tower_cyan", (1.0, 0.88, 1.0)),
                (192.0, 76.0, "cyber_tower_rose", (1.1, 1.12, 1.1)),
                (-62.0, 118.0, "cyber_tower_gold", (1.05, 0.95, 1.05)),
                (-58.0, -82.0, "cyber_tower_cyan", (0.95, 0.92, 0.95)),
                (334.0, -30.0, "cyber_tower_rose", (1.15, 1.20, 1.15)),
                (148.0, 224.0, "cyber_tower_cyan", (1.2, 1.18, 1.2)),
                (144.0, -210.0, "cyber_tower_gold", (1.1, 1.05, 1.1)),
            )
            for idx, (tx, tz, rname, sc) in enumerate(towers_cfg):
                add_entity(f"cyber_{idx}", rname, (tx, -2.6, tz), scale=sc, margin=9.5)

        elif sid == "verdant_plains":
            _write_json(prop_dir / "alpine_pavilion.age3d.json", _recipe_grandstand("plains"))
            _write_json(prop_dir / "alpine_turbine.age3d.json", _recipe_alpine_turbine())
            _write_json(prop_dir / "pine_cluster.age3d.json", _recipe_pine_cluster())
            _write_json(prop_dir / "stone_arch.age3d.json", _recipe_stone_arch())
            add_entity("alpine_grandstand", "alpine_pavilion", (-21.0, 0.3, -18.0), rot=(0, 90, 0), margin=4.5)
            add_entity("alpine_viaduct_arch", "stone_arch", (134.0, -2.0, -52.0), rot=(0, 24, 0), margin=9.0)
            for idx, (wx, wz, ph) in enumerate(((76.0, -54.0, 0.0), (210.0, 68.0, 1.1), (-46.0, 102.0, 2.0), (144.0, 198.0, 0.5))):
                add_entity(f"alpine_turbine_{idx}", "alpine_turbine", (wx, -2.2, wz), rot=(0, -35 + idx * 25, 0), clip="spin", phase=ph)
            for idx in range(0, len(frames), 12):
                pos, _, right, _, _, _ = frames[idx]
                for side in (-1.0, 1.0):
                    px = pos[0] + right[0] * side * 18.0
                    pz = pos[2] + right[2] * side * 18.0
                    add_entity(f"pines_{idx}_{int(side)}", "pine_cluster", (px, max(pos[1] - 1.6, -2.2), pz), rot=(0, (idx * 37) % 360, 0), margin=6.0)

        elif sid == "sky_isles":
            _write_json(prop_dir / "sky_grandstand.age3d.json", _recipe_grandstand("sky_isles"))
            _write_json(prop_dir / "sky_citadel.age3d.json", _recipe_sky_citadel())
            _write_json(prop_dir / "crystal_ring.age3d.json", _recipe_crystal_ring())
            add_entity("sky_grandstand", "sky_grandstand", (-21.0, 33.8, -16.0), rot=(0, 90, 0), margin=4.5)
            for idx, (cx, cy, cz, sc) in enumerate((
                (132.0, 46.5, 12.0, 1.25), (206.0, 52.5, 44.0, 1.05),
                (138.0, 56.5, 204.0, 1.15), (142.0, 40.5, -190.0, 1.10),
            )):
                add_entity(f"citadel_{idx}", "sky_citadel", (cx, cy, cz), rot=(0, idx * 35, 0), scale=(sc, sc, sc), margin=10.0)
            for idx in range(0, len(frames), 18):
                pos, _, right, _, _, _ = frames[idx]
                side = 1.0 if (idx // 18) % 2 == 0 else -1.0
                rx = pos[0] + right[0] * side * 18.5
                rz = pos[2] + right[2] * side * 18.5
                add_entity(f"crystal_ring_{idx}", "crystal_ring", (rx, pos[1] + 5.2, rz), clip="spin", phase=idx * 0.25, margin=6.5)

        w_path = stage_root / "entities.age3d.json"
        _write_json(w_path, {"version": 1, "entities": entities})
        emitted_worlds.append(w_path)

    return emitted_worlds
