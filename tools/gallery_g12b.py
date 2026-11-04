"""PLAN-006 G12b node-authoring subentry routing: the PLAN-007/008 contract,
specialized (not loosened) for the two components-2d-game entries.

Registered subentries declare their own byte-pinned identity: the shipped
auto-ui-023 engine lock, the exact upstream delivery/generator/runner hashes
the products were verified against, the generated scene/8 + hud2d/1 contract
with the full bank/cue/HUD pin, the exact declared variant choices, and the
exact required acceptance-oracle names. Nothing falls back: a lock/hash/
choice/oracle drift is a named refusal, and every extra receipt oracle must
be a named negative control (neg_*).

Differences from the 008 registry (all frozen by the T-02 freeze draft):
- authoring modules live at the project ROOT (main.at / main-alt.at / ...),
  not under src/; closure copies are verified byte-identical against the
  authored files with a per-choice entry-module origin map (the alt choices
  lower a staged main.at byte-copy of the authored main-alt.at, so the
  closure module "main" originates from main-alt.at);
- the scene contract itself is pinned: the bank row (90060 B / 44100 Hz /
  2ch / 22504 frames), the cue tables (id = index, the original bank
  identity), hud.font 4444c236 / embedded OFL license 31d45880 and exactly
  four slots;
- per-project assets carry the original bank/font/license bytes plus the
  bank license provenance copy, so the example's root license_sources stay
  consumed by the migrated entry.
"""
from __future__ import annotations

import hashlib
import json
import posixpath
from pathlib import Path

LOCK_023 = "engine-locks/auto-ui-023.json"
ENGINE_COMMIT = "fc82061cd12a77b8422c4d4b47d5862ee9af7b37"  # PLAN-019 T-03: unified candidate
DELIVERY_COMMIT = "fc82061cd12a77b8422c4d4b47d5862ee9af7b37"  # PLAN-019 T-03: unified candidate
SDK_PIN = "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467"
SDK_FILES = 681
SDK_LOCAL_PACKAGES = 17
GENERATOR_SHA256 = "2139ac153878ae35879dc39c74717b046ec7dbac7790e84a80d265beb724b840"
RUNNER_SHA256 = "7896725d3f18312dc1569d57bdf5f794df3556e190bf365ae3d11f8ce53e29b4"
SCENE_SCHEMA = "autographics.scene/8"
EMBEDDED_API = "autographics.hud2d/1"
VARIANTS_KEYS = {"engine_lock", "acceptance_receipt", "default", "choices"}

BANK = "b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d"
FONT = "4444c23631884f411aa7f2fee35061b1756a9927940c62d2a5572acf470b3ffa"
LICENSE = "31d45880a38de46bc81835329c0c7d964609751e65add92769ea0095ad92c05b"
BANK_LICENSE_ROOT = f"licenses/{BANK}.LICENSE"
WORLD_PIN = {
    "audio-main": "42456729313eb1e5fca7af7a2a4d4028b682f298cfac1fc9c987597a969caaa7",
    "audio-alt": "42456729313eb1e5fca7af7a2a4d4028b682f298cfac1fc9c987597a969caaa7",
    "hud-main": "9b301b24a40e452341285e5806bbb32cf724d761fefd70b483a06d36d07bc001",
    "hud-alt": "313cf12719294aa497d6c7e382692903c5aa7e1e389d9c1555223537f206ffb5",
}

# The Plan-pinned required acceptance-oracle names. g12/audio: the eight
# legacy oracle names preserved verbatim on the new chain (Plan 006 §5.3).
# g12/hud: the twelve H-obligation ids H01..H12 (Plan 006 §5.3); the exact
# test bodies land with the T-05 receipt. Extra receipt oracles must be
# named negative controls (neg_*).
AUDIO_REQUIRED_ORACLES = frozenset({
    "scene7_cue_bank_identity", "real_action_cues_one_shot_pcm",
    "held_and_stay_never_repeats", "alt_gain_changes_real_pcm",
    "pause_step_stop_new_run_lifecycle", "charged_calls_32_pass_33_refused",
    "native_stream_observed", "cue_rejections_named",
})
HUD_REQUIRED_ORACLES = frozenset(f"H{i:02d}" for i in range(1, 13))

AUDIO_SPANS = (("jump", 0, 7403), ("coin", 7403, 20046), ("land", 20046, 22504))
HUD_SPANS = (("coin", 0, 7403), ("win", 7403, 20046), ("fail", 20046, 22504))


def _cues(table, alt_gain=None):
    out = []
    for name, start, end in table:
        gain = alt_gain if (alt_gain is not None and name == "coin") else 1.0
        out.append((name, start, end, gain))
    return tuple(out)


REGISTRY: dict[str, dict] = {
    "g12/audio": {
        "lock": LOCK_023,
        "engine_commit": ENGINE_COMMIT,
        "delivery_commit": DELIVERY_COMMIT,
        "sdk_pin": SDK_PIN,
        "sdk_files": SDK_FILES,
        "sdk_local_packages": SDK_LOCAL_PACKAGES,
        "generator": {"binary": "node2d-lower", "profile": "components-2d-game",
                      "sha256": GENERATOR_SHA256},
        "runner_sha256": RUNNER_SHA256,
        "scene_schema": SCENE_SCHEMA,
        "embedded_api": EMBEDDED_API,
        "behavior": {"script": "audio-node/generated/main/world.at", "api": "hud2d"},
        "default": "main",
        "choices": {
            "main": {"scene": "audio-node/generated/main/scene.agscene",
                     "behavior": "audio-node/generated/main/world.at"},
            "main-alt": {"scene": "audio-node/generated/main-alt/scene.agscene",
                         "behavior": "audio-node/generated/main-alt/world.at"},
        },
        "projects": ["audio-node"],
        "receipt": "acceptance-node2d.json",
        "products": {
            "main": {"world": WORLD_PIN["audio-main"],
                     "scene": "959fca91e37fb3911e5df4ed69dba6fad1bfcfdffd98f9bbc276a603588ba20a",
                     "identity": "8678a6188a67ded4cee12e2e67b8e333ad9d66f281ce752bad4f3b7a4c918163"},
            "main-alt": {"world": WORLD_PIN["audio-alt"],
                         "scene": "7621d9de675807be65b61db1d3431035a7727038641d1b547732dda7e8e83898",
                         "identity": "2a7f6740eb5b810f96b247a3c8d4328fe8e41f351dfed30a565c6c49a3e26ba7"},
        },
        "cue_table": {
            "main": _cues(AUDIO_SPANS),
            "main-alt": _cues(AUDIO_SPANS, alt_gain=0.5),
        },
        # closure module "main" originates from the authored file per choice
        # (the alt product lowers a staged main.at byte-copy of main-alt.at);
        # every other module is the same-named authored file.
        "entry_origin": {"main": "main.at", "main-alt": "main-alt.at"},
        "world_equal_across_choices": True,
        "required_oracles": AUDIO_REQUIRED_ORACLES,
    },
    "g12/hud": {
        "lock": LOCK_023,
        "engine_commit": ENGINE_COMMIT,
        "delivery_commit": DELIVERY_COMMIT,
        "sdk_pin": SDK_PIN,
        "sdk_files": SDK_FILES,
        "sdk_local_packages": SDK_LOCAL_PACKAGES,
        "generator": {"binary": "node2d-lower", "profile": "components-2d-game",
                      "sha256": GENERATOR_SHA256},
        "runner_sha256": RUNNER_SHA256,
        "scene_schema": SCENE_SCHEMA,
        "embedded_api": EMBEDDED_API,
        "behavior": {"script": "hud/generated/world.at", "api": "hud2d"},
        "default": "main",
        "choices": {
            "main": {"scene": "hud/generated/scene.agscene",
                     "behavior": "hud/generated/world.at"},
            "alt": {"scene": "hud/generated-alt/scene.agscene",
                    "behavior": "hud/generated-alt/world.at"},
        },
        "projects": ["hud"],
        "receipt": "acceptance-node2d-hud.json",
        "products": {
            "main": {"world": WORLD_PIN["hud-main"],
                     "scene": "765d86dfa82ef26286105390e756026a6b6cd015ab8bf538f823a8ada411161d",
                     "identity": "7a922da2637538af3f79328d7655dcede7b4b60a6f3a942546954322a3f518aa"},
            "alt": {"world": WORLD_PIN["hud-alt"],
                    "scene": "f67158f77dd0587782d7633ee3ecc9c7e05ce59728cf52bb12398818939226d5",
                    "identity": "789ff1f0a1b49c0edab6e99579b70de1b17d018eabb89d5080c8264e1a0ab6d6"},
        },
        "cue_table": {
            "main": _cues(HUD_SPANS),
            "alt": _cues(HUD_SPANS),
        },
        "entry_origin": {"main": "main.at", "alt": "main-alt.at"},
        "world_equal_across_choices": False,
        "required_oracles": HUD_REQUIRED_ORACLES,
    },
}


class G12bError(Exception):
    """Validation or usage failure with a user-facing message."""


def is_registered(subentry_id: str) -> bool:
    return subentry_id in REGISTRY


def entry(subentry_id: str) -> dict:
    return REGISTRY[subentry_id]


def required_oracles(subentry_id: str) -> frozenset:
    return REGISTRY[subentry_id]["required_oracles"]


def receipt_name(subentry_id: str) -> str:
    return REGISTRY[subentry_id]["receipt"]


def _sha256_file(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_relative(example_dir: Path, rel: str, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise G12bError(f"{what}: path must be a non-empty string")
    if Path(rel).is_absolute() or "\\" in rel or ":" in rel:
        raise G12bError(f"{what}: absolute or non-portable path rejected: {rel}")
    norm = posixpath.normpath(rel)
    if norm.startswith("..") or norm.startswith("/"):
        raise G12bError(f"{what}: escaping path rejected: {rel}")
    resolved = (example_dir / norm).resolve()
    root = example_dir.resolve()
    if root not in resolved.parents and resolved != root:
        raise G12bError(f"{what}: path escapes the example directory: {rel}")
    return example_dir / norm


def _is_regular(path: Path) -> bool:
    if path.is_symlink():
        return False
    try:
        st = path.stat()
    except OSError:
        return False
    return not (st.st_file_attributes & 0x400) if hasattr(st, "st_file_attributes") else True


def _is_regular_beneath(path: Path, base: Path) -> bool:
    try:
        relative = path.relative_to(base)
        resolved_base = base.resolve()
        resolved_path = path.resolve(strict=True)
        if resolved_base not in resolved_path.parents:
            return False
        current = base
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                return False
            info = current.lstat()
            if getattr(info, "st_file_attributes", 0) & 0x400:
                return False
            if current != path and not current.is_dir():
                return False
        return _is_regular(path)
    except (OSError, ValueError):
        return False


def _load_json(path: Path, what: str) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise G12bError(f"{what}: file missing: {path}") from e
    except json.JSONDecodeError as e:
        raise G12bError(f"{what}: invalid JSON: {e}") from e


def validate_lock(root: Path, subentry_id: str) -> dict:
    """Load the declared lock and require the byte-pinned PLAN-023 identity."""
    spec = REGISTRY[subentry_id]
    lock_rel = spec["lock"]
    path = root / lock_rel
    if not _is_regular(path):
        raise G12bError(f"{subentry_id}: {lock_rel} missing or not regular")
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise G12bError(f"{subentry_id}: {lock_rel} invalid JSON: {e}") from e
    engine = lock.get("engine", {})
    generator = lock.get("generator", {})
    runner = lock.get("runner", {})
    if (engine.get("commit") != spec["engine_commit"]
            or engine.get("delivery_commit") != spec["delivery_commit"]
            or engine.get("sdk_pin") != spec["sdk_pin"]
            or engine.get("sdk_files") != spec["sdk_files"]
            or engine.get("sdk_local_packages") != spec["sdk_local_packages"]
            or generator.get("sha256") != spec["generator"]["sha256"]
            or generator.get("binary") != spec["generator"]["binary"]
            or generator.get("profile") != spec["generator"]["profile"]
            or runner.get("sha256") != spec["runner_sha256"]):
        raise G12bError(
            f"{subentry_id}: {lock_rel} does not match the verified PLAN-023 consumer identity")
    products = lock.get("identity", {}).get("products", {})
    for sid, spec_products in (("g12/audio", REGISTRY["g12/audio"]["products"]),
                               ("g12/hud", REGISTRY["g12/hud"]["products"])):
        for choice, want in spec_products.items():
            got = products.get(sid, {}).get(choice, {})
            for key in ("world_sha256", "scene_sha256", "identity_sha256"):
                if got.get(key) != want[key.replace("_sha256", "")]:
                    raise G12bError(
                        f"{subentry_id}: {lock_rel} products pin drift: {sid}/{choice} {key}")
    return lock


def validate_variants(example_dir: Path, sub: dict) -> dict:
    """Shape-check the variants declaration of a registered subentry against
    its registry entry and return its choices."""
    sid = sub["id"]
    spec = REGISTRY[sid]
    variants = sub.get("variants")
    if not isinstance(variants, dict) or set(variants) != VARIANTS_KEYS:
        raise G12bError(
            f"{sid}: variants field set drifted: {sorted(set(variants or {}) ^ VARIANTS_KEYS)}")
    if variants["engine_lock"] != spec["lock"]:
        raise G12bError(f"{sid}: node2d subentry must select {spec['lock']}")
    validate_lock(example_dir.parents[1], sid)
    receipt = variants["acceptance_receipt"]
    if receipt != receipt_name(sid):
        raise G12bError(f"{sid}: acceptance_receipt must be {receipt_name(sid)}")
    if not isinstance(receipt, str) or not receipt.endswith(".json") or \
            "/" in receipt or "\\" in receipt:
        raise G12bError(f"{sid}: acceptance_receipt must be a bare previews/ file name")
    choices = variants["choices"]
    if not isinstance(choices, dict) or set(choices) != set(spec["choices"]):
        raise G12bError(
            f"{sid}: node2d choices must be exactly {sorted(spec['choices'])}")
    if variants["default"] not in choices:
        raise G12bError(f"{sid}: node2d default {variants['default']!r} is not a declared choice")
    for name, choice in sorted(choices.items()):
        if not isinstance(choice, dict) or set(choice) != {"scene", "behavior"}:
            raise G12bError(f"{sid}: choice {name} must declare scene+behavior")
        scene = _check_relative(example_dir, choice["scene"], f"{sid}/{name} scene")
        world = _check_relative(example_dir, choice["behavior"], f"{sid}/{name} behavior")
        if not _is_regular_beneath(scene, example_dir) or not _is_regular_beneath(world, example_dir):
            raise G12bError(f"{sid}: choice {name} scene/world missing or not regular")
    # The subentry-level declaration (scene/behavior) must name the default
    # choice's generated outputs.
    if sub.get("scene") != spec["choices"][variants["default"]]["scene"]:
        raise G12bError(f"{sid}: subentry scene must be the default choice's scene")
    if sub.get("behavior") != spec["behavior"]:
        raise G12bError(f"{sid}: subentry behavior declaration drifted")
    return choices


def _validate_project_assets(example_dir: Path, sid: str, project: str) -> None:
    """The original bytes per project: bank/font/license byte-identity plus
    the bank license provenance copy of the root-relative license file."""
    assets = example_dir / project / "assets"
    bank = assets / f"{BANK}.wav"
    if not _is_regular_beneath(bank, example_dir) or _sha256_file(bank) != BANK:
        raise G12bError(f"{sid}: project bank asset missing or drifted: {project}/assets/{BANK}.wav")
    if bank.stat().st_size != 90060:
        raise G12bError(f"{sid}: bank byte_length drift ({bank.stat().st_size} != 90060)")
    font = assets / "lilita_one_regular.ttf"
    if not _is_regular_beneath(font, example_dir) or _sha256_file(font) != FONT:
        raise G12bError(f"{sid}: font asset missing or drifted: {project}/assets/lilita_one_regular.ttf")
    if font.stat().st_size != 26828:
        raise G12bError(f"{sid}: font byte_length drift ({font.stat().st_size} != 26828)")
    lic = assets / "license.txt"
    if not _is_regular_beneath(lic, example_dir) or _sha256_file(lic) != LICENSE:
        raise G12bError(f"{sid}: OFL license asset missing or drifted: {project}/assets/license.txt")
    if lic.stat().st_size != 4391:
        raise G12bError(f"{sid}: license byte_length drift ({lic.stat().st_size} != 4391)")
    bank_lic = assets / "bank-license.txt"
    if not _is_regular_beneath(bank_lic, example_dir):
        raise G12bError(f"{sid}: bank license provenance copy missing: {project}/assets/bank-license.txt")
    root_lic = example_dir.parents[1] / BANK_LICENSE_ROOT
    if not _is_regular(root_lic) or bank_lic.read_bytes() != root_lic.read_bytes():
        raise G12bError(f"{sid}: bank license copy is not the {BANK_LICENSE_ROOT} bytes")


def validate_choice(example_dir: Path, sub: dict, name: str, choice: dict) -> None:
    """scene/8 binding contract for one generated world of a registered
    subentry: schema, embedded API, scene<->world<->identity source binding,
    closure copies (modules + bank/font/license assets), authored module
    origins and the full scene media pin (bank row, cue table, HUD font and
    license, exactly four slots)."""
    sid = f"{sub['id']}/{name}"
    spec = REGISTRY[sub["id"]]
    project = sub["project"]
    scene = _check_relative(example_dir, choice["scene"], f"{sid} scene")
    world = _check_relative(example_dir, choice["behavior"], f"{sid} behavior")
    doc = _load_json(scene, f"{sid} scene")
    if doc.get("schema") != spec["scene_schema"]:
        raise G12bError(f"{sid}: node2d scene schema {doc.get('schema')!r} not accepted")
    behavior = doc.get("behavior")
    if not isinstance(behavior, dict) or behavior.get("api") != spec["embedded_api"]:
        raise G12bError(f"{sid}: node2d scene must embed {spec['embedded_api']}")
    source = behavior.get("source", {})
    embedded_sha = source.get("sha256")
    if not isinstance(embedded_sha, str) or len(embedded_sha) != 64:
        raise G12bError(f"{sid}: node2d scene binds no source sha256")
    world_sha = _sha256_file(world)
    if world_sha != embedded_sha:
        raise G12bError(f"{sid}: declared world bytes do not match the scene-bound source")
    if source.get("byte_length") != world.stat().st_size:
        raise G12bError(f"{sid}: scene-bound byte_length drift")
    if world_sha != spec["products"][name]["world"]:
        raise G12bError(f"{sid}: generated world is not the pinned product world")
    if _sha256_file(scene) != spec["products"][name]["scene"]:
        raise G12bError(f"{sid}: generated scene bytes are not the pinned product scene")
    ident_path = scene.parent / "identity.json"
    if not _is_regular_beneath(ident_path, example_dir):
        raise G12bError(f"{sid}: identity.json missing next to the generated scene")
    if _sha256_file(ident_path) != spec["products"][name]["identity"]:
        raise G12bError(f"{sid}: identity.json bytes are not the pinned product identity")
    ident = _load_json(ident_path, f"{sid} identity")
    if ident.get("user_source_sha256") != embedded_sha or \
            ident.get("user_source_bytes") != world.stat().st_size:
        raise G12bError(f"{sid}: identity.json does not repeat the scene-bound source")
    provenance = ident.get("provenance", {})
    if not isinstance(provenance, dict) or provenance.get("world_sha256") != embedded_sha:
        raise G12bError(f"{sid}: identity provenance does not repeat the world sha")
    closure_dir = scene.parent / "closure"
    declared = ident.get("closure")
    if not isinstance(declared, list) or not declared:
        raise G12bError(f"{sid}: identity.json closure declaration missing")
    seen: set[str] = set()
    for entry_row in declared:
        if not isinstance(entry_row, dict) or set(entry_row) != {"name", "sha256", "bytes"}:
            raise G12bError(f"{sid}: malformed closure entry")
        module = entry_row["name"]
        if module in seen:
            raise G12bError(f"{sid}: duplicate closure module {module}")
        seen.add(module)
        if module.startswith("asset:"):
            blob_name = module[len("asset:"):]
            copy = closure_dir / "assets" / blob_name
            if not _is_regular_beneath(copy, example_dir):
                raise G12bError(f"{sid}: closure asset copy missing: closure/assets/{blob_name}")
            if _sha256_file(copy) != entry_row["sha256"] or copy.stat().st_size != entry_row["bytes"]:
                raise G12bError(f"{sid}: closure asset hash/bytes drift: {blob_name}")
            project_asset = example_dir / project / "assets" / blob_name
            if not _is_regular_beneath(project_asset, example_dir) or \
                    project_asset.read_bytes() != copy.read_bytes():
                raise G12bError(f"{sid}: closure asset {blob_name} is not the project asset byte")
            continue
        copy = closure_dir / f"{module}.at"
        if not _is_regular_beneath(copy, example_dir):
            raise G12bError(f"{sid}: closure copy missing: closure/{module}.at")
        if _sha256_file(copy) != entry_row["sha256"] or copy.stat().st_size != entry_row["bytes"]:
            raise G12bError(f"{sid}: closure copy hash/bytes drift: closure/{module}.at")
        if ident.get(f"module:{module}") != entry_row["sha256"]:
            raise G12bError(f"{sid}: identity module hash drift: {module}")
        origin_name = spec["entry_origin"][name] if module == "main" else f"{module}.at"
        origin = example_dir / project / origin_name
        if not origin.is_file() or origin.read_bytes() != copy.read_bytes():
            raise G12bError(
                f"{sid}: closure module {module} is not the authored {project}/{origin_name}")
    want_assets = {f"{BANK}.wav", "lilita_one_regular.ttf", "license.txt"}
    got_assets = {m[len("asset:"):] for m in seen if m.startswith("asset:")}
    if got_assets != want_assets:
        raise G12bError(f"{sid}: closure asset set drifted: {sorted(got_assets)}")
    # scene media contract
    assets = doc.get("assets")
    if not isinstance(assets, list) or len(assets) != 2:
        raise G12bError(f"{sid}: scene/8 must declare exactly the bank and font asset rows")
    bank_rows = [a for a in assets if a.get("sha256") == BANK]
    font_rows = [a for a in assets if a.get("sha256") == FONT]
    if len(bank_rows) != 1 or len(font_rows) != 1:
        raise G12bError(f"{sid}: scene asset rows must bind the pinned bank and font")
    bank_row, font_row = bank_rows[0], font_rows[0]
    if bank_row.get("format") != "wav" or bank_row.get("byte_length") != 90060 \
            or bank_row.get("audio") != {"rate": 44100, "channels": 2, "frames": 22504}:
        raise G12bError(f"{sid}: bank asset row drifted (90060 B / 44100 Hz / 2ch / 22504 frames)")
    if font_row.get("format") != "ttf" or font_row.get("byte_length") != 26828:
        raise G12bError(f"{sid}: font asset row drifted (26828 B)")
    hud = doc.get("hud")
    if not isinstance(hud, dict) or hud.get("font") != f"sha256:{FONT}":
        raise G12bError(f"{sid}: scene hud font binding drifted")
    license_text = hud.get("license")
    if not isinstance(license_text, str) or \
            hashlib.sha256(license_text.encode()).hexdigest() != LICENSE:
        raise G12bError(f"{sid}: embedded font license is not the pinned OFL/RFN bytes")
    if not isinstance(hud.get("slots"), list) or len(hud["slots"]) != 4:
        raise G12bError(f"{sid}: scene hud must carry exactly four slots")
    cues = doc.get("cues")
    if not isinstance(cues, list):
        raise G12bError(f"{sid}: scene/8 requires an explicit cues array")
    want_cues = spec["cue_table"][name]
    if len(cues) != len(want_cues):
        raise G12bError(f"{sid}: cue count drifted")
    for i, (cue, want) in enumerate(zip(cues, want_cues)):
        if not isinstance(cue, dict) or set(cue) != {"name", "asset", "start_frame", "end_frame", "gain"}:
            raise G12bError(f"{sid}: cue {i} fields drifted")
        if (cue["name"], cue["start_frame"], cue["end_frame"], cue["gain"]) != want:
            raise G12bError(f"{sid}: cue {i} drifted: {cue} != {want}")
        if cue["asset"] != f"sha256:{BANK}":
            raise G12bError(f"{sid}: cue {i} must reference the shared bank asset")


def validate_sub(example_dir: Path, root: Path, sub: dict) -> set[str]:
    """Full strict validation of one registered g12b subentry: variants shape,
    lock, per-choice products and project assets. Returns the root-relative
    licenses the subentry consumes (for the example-level license ledger)."""
    sid = sub["id"]
    spec = REGISTRY[sid]
    if sub["project"] not in spec["projects"]:
        raise G12bError(f"{sid}: project must be {spec['projects'][0]}")
    choices = validate_variants(example_dir, sub)
    for name, choice in sorted(choices.items()):
        validate_choice(example_dir, sub, name, choice)
    if spec["world_equal_across_choices"]:
        worlds = {_sha256_file(_check_relative(example_dir, c["behavior"], f"{sid}/{n} behavior"))
                  for n, c in choices.items()}
        if len(worlds) != 1:
            raise G12bError(f"{sid}: main/alt worlds must be byte-identical (frozen lowering identity)")
    for project in spec["projects"]:
        _validate_project_assets(example_dir, sid, project)
    return {BANK_LICENSE_ROOT}


def check_receipt_record(subentry_id: str, record: dict, receipt_runner_sha: str,
                         locked_runner_sha: str) -> None:
    """Shape of one registered subentry's record inside its own receipt file:
    passing, exact required-oracle coverage, no unexpected non-neg oracles,
    runner identity equal to both the receipt header and the lock pin."""
    names = [o.get("name") for o in record.get("oracles", [])]
    if any(not isinstance(n, str) or not n for n in names):
        raise G12bError(f"{subentry_id}: node2d oracle names must be non-empty strings")
    if len(names) != len(set(names)):
        raise G12bError(f"{subentry_id}: duplicate node2d oracle names")
    missing = required_oracles(subentry_id) - set(names)
    if missing:
        raise G12bError(f"{subentry_id}: missing required oracle(s): {sorted(missing)}")
    allowed = required_oracles(subentry_id)
    for name in names:
        if name not in allowed and not name.startswith("neg_"):
            raise G12bError(
                f"{subentry_id}: extra oracle {name!r} must be a named negative control (neg_*)")
    for o in record.get("oracles", []):
        if o.get("passed") is not True:
            raise G12bError(
                f"{subentry_id}: node2d oracle {o.get('name')!r} not passed")
        if "runner_sha256" in o and o["runner_sha256"] != locked_runner_sha:
            raise G12bError(
                f"{subentry_id}: node2d oracle {o.get('name')!r} runner mismatch")
    if receipt_runner_sha != locked_runner_sha:
        raise G12bError(
            f"{subentry_id}: node2d receipt runner identity != lock pin")


def declared_sources(example_dir: Path, ex: dict) -> set[str]:
    """The strict example-relative source set a g12b acceptance record must
    bind: the example metadata plus every committed file of the registered
    projects (authored modules, assets, generated products). Launch-time
    materialization never enters the receipt: scripts/<sha>.at next to a
    generated scene, and the scene/8 blob assets (<sha256>.<ext>) the loader
    resolves at generated*/assets/ (derived byte-copies of the committed
    closure/assets files, re-staged by every launch). Excluding the latter
    keeps the declared set stable across repeated launches and re-validates
    from one extracted package root (the A->B battery)."""
    expected: set[str] = {"example.json"}
    for sub in ex["subentries"]:
        spec = REGISTRY.get(sub["id"])
        if spec is None or not sub.get("variants"):
            continue
        for project in spec["projects"]:
            base = example_dir / project
            if not base.is_dir():
                raise G12bError(
                    f"{sub['id']}: declared g12b project dir missing: {project}")
            for p in sorted(base.rglob("*")):
                if not (p.is_file() and _is_regular(p)):
                    continue
                parts = p.relative_to(example_dir).parts
                if "scripts" in parts or "__pycache__" in parts:
                    continue
                # the launch-time blob-asset dir sits directly under the
                # generated scene dir: <project>/generated/assets/,
                # <project>/generated-*/assets/ or
                # <project>/generated/<product>/assets/. The committed
                # closure copies live one level deeper (.../closure/assets/)
                # and the project originals at <project>/assets/ - both stay
                # declared.
                if len(parts) >= 4 and parts[-2] == "assets" and (
                        parts[-3] == "generated" or parts[-3].startswith("generated-")
                        or (parts[-4] == "generated" and parts[-3] != "closure")):
                    continue
                expected.add(p.relative_to(example_dir).as_posix())
    return expected
