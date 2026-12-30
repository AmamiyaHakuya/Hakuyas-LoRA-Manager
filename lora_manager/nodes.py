"""Multi LoRA loader node and API registration for Hakuya's LoRA Manager."""

from __future__ import annotations

import inspect
import json
import os
import re
from typing import Any

try:
    from . import manager_api  # noqa: F401 - importing registers HTTP routes
except Exception as exc:
    print(f"[Hakuya's LoRA Manager] Failed to register API routes: {exc}")


def _normalize_lora_entry(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    name = str(value.get("name") or "").strip().replace("\\", "/")
    if not name:
        return None
    try:
        strength = float(value.get("strength_model", 1.0))
    except (TypeError, ValueError):
        strength = 1.0
    normalized = {
        "name": name,
        "strength_model": strength,
        "enabled": value.get("enabled") is not False,
    }
    if value.get("strength_clip") is not None:
        try:
            normalized["strength_clip"] = float(value.get("strength_clip"))
        except (TypeError, ValueError):
            pass
    storage_root_id = str(value.get("storage_root_id") or "").strip()
    if storage_root_id:
        normalized["storage_root_id"] = storage_root_id
    return normalized


def _parse_lora_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
    if not isinstance(value, list):
        return []
    normalized: list[dict[str, Any]] = []
    for entry in value:
        item = _normalize_lora_entry(entry)
        if item:
            normalized.append(item)
    return normalized


def _safe_root_candidate(root: str, relative_name: str) -> str | None:
    root_path = os.path.realpath(root)
    candidate = os.path.realpath(os.path.join(root_path, relative_name.replace("/", os.sep)))
    try:
        if os.path.commonpath([root_path, candidate]) != root_path:
            return None
    except ValueError:
        return None
    return candidate if os.path.isfile(candidate) else None


def _resolve_lora_path(name: str, storage_root_id: str = "") -> str | None:
    import folder_paths

    normalized = str(name or "").strip().replace("\\", "/").lstrip("/")
    if not normalized:
        return None

    if storage_root_id:
        try:
            selected_root = manager_api._storage_root_for_asset("loras", storage_root_id)
            selected = _safe_root_candidate(selected_root, normalized)
        except Exception:
            selected = None
        if selected:
            return selected

    try:
        direct = folder_paths.get_full_path("loras", normalized)
    except Exception:
        direct = None
    if direct and os.path.isfile(direct):
        return direct

    try:
        roots = list(folder_paths.get_folder_paths("loras") or [])
    except Exception:
        roots = []
    for root in roots:
        candidate = _safe_root_candidate(str(root), normalized)
        if candidate:
            return candidate

    wanted_basename = os.path.basename(normalized).casefold()
    try:
        known_names = list(folder_paths.get_filename_list("loras") or [])
    except Exception:
        known_names = []
    basename_matches = [
        str(item).replace("\\", "/")
        for item in known_names
        if os.path.basename(str(item)).casefold() == wanted_basename
    ]
    if len(basename_matches) == 1:
        try:
            matched = folder_paths.get_full_path("loras", basename_matches[0])
        except Exception:
            matched = None
        if matched and os.path.isfile(matched):
            return matched
    return None


_ANIMA_BASE_BLOCK_COUNT = 28
_ANIMA_29B_BLOCK_COUNT = 40
# Verified Gazingstars123/Anima-2.9B expand_manifest.json lineage:
_ANIMA_29B_INSERTION_POSITIONS = (2, 5, 8, 11, 14, 17, 21, 24, 27, 30, 33, 36)
_ANIMA_29B_LEGACY_BLOCK_MAP = tuple(
    idx for idx in range(_ANIMA_29B_BLOCK_COUNT) if idx not in _ANIMA_29B_INSERTION_POSITIONS
)
# (target_inserted_29b_block, source_28b_parent_block)
_ANIMA_29B_INSERTED_TO_SOURCE = (
    (2, 1),
    (5, 3),
    (8, 5),
    (11, 7),
    (14, 9),
    (17, 11),
    (21, 14),
    (24, 16),
    (27, 18),
    (30, 20),
    (33, 22),
    (36, 24),
)
_SOURCE_TO_INSERTED_29B: dict[int, list[int]] = {}
for _ins_idx, _src_idx in _ANIMA_29B_INSERTED_TO_SOURCE:
    _SOURCE_TO_INSERTED_29B.setdefault(_src_idx, []).append(_ins_idx)

ANIMA_29B_MODES = [
    "auto_29b_propagate_50",
    "auto_29b_inherited_28",
    "auto_29b_propagate_100",
    "native_no_remap",
]

_FLAT_BLOCK_RE = re.compile(r"^(?P<prefix>(?:lora_unet|lycoris)_{1,2}blocks_)(?P<index>\d+)(?P<suffix>_.+)$")
_DOT_BLOCK_RES = (
    re.compile(r"^(?P<prefix>(?:model\.)?diffusion_model\.blocks\.)(?P<index>\d+)(?P<suffix>\..+)$"),
    re.compile(r"^(?P<prefix>(?:transformer\.)?blocks\.)(?P<index>\d+)(?P<suffix>\..+)$"),
)


def _match_anima_block_key(k: str):
    m = _FLAT_BLOCK_RE.match(k)
    if m is not None:
        return m
    for pat in _DOT_BLOCK_RES:
        m = pat.match(k)
        if m is not None:
            return m
    return None


def _is_anima_block_architecture(lora_data: dict[str, Any]) -> bool:
    """Confirm block keys belong to Anima/Cosmos (self_attn/cross_attn/mlp/adaln), not Krea2 (attn_wk/attn_gate)."""
    for raw_k in lora_data:
        k = str(raw_k)
        if ("_attn_wk" in k or "_attn_gate" in k or ".attn.wk" in k or ".attn.gate" in k):
            return False
        if any(tok in k for tok in ("self_attn", "cross_attn", "adaln_modulation", "mlp_layer1", "mlp.layer1")):
            return True
    return True


def _is_anima_29b_40block_model(model) -> bool:
    inner = getattr(model, "model", model)
    unet_cfg = getattr(getattr(inner, "model_config", None), "unet_config", None)
    if isinstance(unet_cfg, dict) and unet_cfg.get("image_model") == "anima":
        if unet_cfg.get("num_blocks") == _ANIMA_29B_BLOCK_COUNT:
            return True
    dit = getattr(inner, "diffusion_model", None)
    blocks = getattr(dit, "blocks", None)
    return bool(
        blocks is not None
        and hasattr(blocks, "__len__")
        and len(blocks) == _ANIMA_29B_BLOCK_COUNT
        and dit.__class__.__name__ in ("MiniTrainDIT", "Anima")
    )


def _is_text_encoder_key(k: str) -> bool:
    return (
        k.startswith("lora_te")
        or k.startswith("text_encoders.")
        or k.startswith("text_encoder.")
        or k.startswith("text_encoder_2.")
    )


def _is_anima_any_model(model) -> bool:
    inner = getattr(model, "model", model)
    unet_cfg = getattr(getattr(inner, "model_config", None), "unet_config", None)
    if isinstance(unet_cfg, dict) and unet_cfg.get("image_model") == "anima":
        return True
    dit = getattr(inner, "diffusion_model", None)
    return bool(dit is not None and dit.__class__.__name__ in ("MiniTrainDIT", "Anima"))


def _normalize_qwen_te_keys(
    lora_data: dict[str, Any], has_clip: bool, lora_name: str, is_anima: bool = True
) -> tuple[dict[str, Any], int]:
    """Normalize `lora_te1_layers_*` -> `lora_te_layers_*` for Anima Qwen3 TE, or strip TE keys if CLIP isn't wired."""
    if not isinstance(lora_data, dict):
        return lora_data, 0
    out: dict[str, Any] = {}
    te_count = 0
    for raw_k, val in lora_data.items():
        k = str(raw_k)
        if _is_text_encoder_key(k):
            te_count += 1
            if not has_clip:
                continue
            # OneTrainer / Kohya single-TE exports sometimes use lora_te1_layers_* for Qwen3
            if is_anima and k.startswith("lora_te1_layers_"):
                k = "lora_te_" + k[len("lora_te1_"):]
        out[k] = val
    if te_count and not has_clip:
        print(
            f"[Hakuya's LoRA Manager] Note: LoRA '{lora_name}' contains {te_count} Text-Encoder keys; "
            f"connect CLIP to AnimaMultiLoraLoader to apply its TE weights too."
        )
    return out, te_count


def _format_remapped_block_key(m: re.Match[str], target_idx: int) -> str:
    prefix = m.group("prefix")
    suffix = m.group("suffix")
    if prefix.startswith("lora_unet_") or prefix.startswith("lycoris_"):
        head = "lycoris_blocks_" if prefix.startswith("lycoris_") else "lora_unet_blocks_"
        return f"{head}{target_idx}{suffix}"
    return f"diffusion_model.blocks.{target_idx}{suffix}"


def _prepare_lora_for_anima_29b(
    model,
    lora_data: dict[str, Any],
    lora_name: str,
    mode_29b: str = "auto_29b_propagate_50",
) -> tuple[dict[str, Any], dict[str, Any] | None, float]:
    """Return `(primary_sd, propagated_inserted_sd, inserted_scale)`.

    - Native 40-block 2.9B LoRAs (`max_block >= 28`) pass through untouched.
    - Legacy 28-block Anima 2B LoRAs (`max_block < 28`) remap all 28 source blocks
      onto their exact 28 inherited indices in 2.9B, and optionally propagate
      the 12 expansion-parent blocks onto their 12 cloned child blocks (`50%` or `100%`)
      so 40-block depth does not dilute 2B character/style LoRAs.
    """
    if (
        mode_29b == "native_no_remap"
        or not isinstance(lora_data, dict)
        or not _is_anima_29b_40block_model(model)
        or not _is_anima_block_architecture(lora_data)
    ):
        return lora_data, None, 0.0

    indices: set[int] = set()
    for raw_k in lora_data:
        m = _match_anima_block_key(str(raw_k))
        if m is not None:
            indices.add(int(m.group("index")))

    if not indices:
        return lora_data, None, 0.0

    if any(idx >= _ANIMA_BASE_BLOCK_COUNT for idx in indices):
        print(f"[Hakuya's LoRA Manager] Loaded native 40-block Anima 2.9B LoRA '{lora_name}' directly.")
        return lora_data, None, 0.0

    inserted_scale = 0.0
    if mode_29b == "auto_29b_propagate_50":
        inserted_scale = 0.5
    elif mode_29b == "auto_29b_propagate_100":
        inserted_scale = 1.0

    remapped: dict[str, Any] = {}
    propagated: dict[str, Any] = {}
    changed = 0
    for raw_k, val in lora_data.items():
        k = str(raw_k)
        m = _match_anima_block_key(k)
        if m is not None:
            old_idx = int(m.group("index"))
            if 0 <= old_idx < _ANIMA_BASE_BLOCK_COUNT:
                new_idx = _ANIMA_29B_LEGACY_BLOCK_MAP[old_idx]
                new_k = _format_remapped_block_key(m, new_idx)
                if new_idx != old_idx:
                    changed += 1
                remapped[new_k] = val
                if inserted_scale > 0.0 and old_idx in _SOURCE_TO_INSERTED_29B:
                    for child_idx in _SOURCE_TO_INSERTED_29B[old_idx]:
                        propagated[_format_remapped_block_key(m, child_idx)] = val
                continue
        remapped[k] = val

    if changed:
        prop_msg = (
            f" + {len(propagated)} keys -> 12 expansion blocks @{int(inserted_scale * 100)}%"
            if propagated
            else " (28 inherited blocks only)"
        )
        print(
            f"[Hakuya's LoRA Manager] Auto-adapted 28-block LoRA '{lora_name}' ({changed} keys{prop_msg}) onto 40-block Anima 2.9B."
        )
    return remapped, (propagated or None), inserted_scale


# Keep legacy helper symbol for backward compatibility with external callers/tests
def _maybe_remap_legacy_28b_lora_for_29b(model, lora_data: dict[str, Any], lora_name: str) -> dict[str, Any]:
    remapped, _, _ = _prepare_lora_for_anima_29b(model, lora_data, lora_name, mode_29b="auto_29b_inherited_28")
    return remapped


class AnimaMultiLoraLoader:
    """Apply an ordered list of LoRAs to MODEL and CLIP for any ComfyUI model family.

    Works with SD1.5 / SDXL / Pony / Illustrious / Flux / Qwen / Krea / MOSS / Wan etc. through ComfyUI's
    native LoRA patcher; Anima 2B / 2.9B models additionally get 28->40 block lineage adaptation and
    Qwen3 text-encoder key normalization. Non-Anima models are never remapped.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("MODEL",),
                "lora_list_json": (
                    "STRING",
                    {
                        "default": "[]",
                        "multiline": True,
                        "tooltip": "Managed by the Anima LoRA manager.",
                    },
                ),
            },
            "optional": {
                "clip": (
                    "CLIP",
                    {
                        "tooltip": "Optional CLIP / text encoder (any model family). Connect it so LoRAs that contain text-encoder weights (SD/SDXL lora_te*, Anima Qwen3 lora_te / qwen3_06b, ...) take full effect.",
                    },
                ),
                "mode_29b": (
                    ANIMA_29B_MODES,
                    {
                        "default": "auto_29b_propagate_50",
                        "tooltip": (
                            "Only affects Anima 2.9B (40-block) models loading 28-block Anima 2B LoRAs; every other model family is loaded natively.\n"
                            "• auto_29b_propagate_50 (Recommended): Remaps 28 source blocks 100% + propagates 12 cloned expansion blocks at 50% to prevent 40-layer dilution.\n"
                            "• auto_29b_inherited_28: Remaps only the 28 inherited blocks (12 new blocks stay 0).\n"
                            "• auto_29b_propagate_100: Full 100% propagation across all 40 blocks (strongest style effect).\n"
                            "• native_no_remap: Disable block remapping (native 40-block 2.9B LoRAs always load natively in all modes)."
                        ),
                    },
                ),
            },
        }

    RETURN_TYPES = ("MODEL", "CLIP")
    RETURN_NAMES = ("MODEL", "CLIP")
    FUNCTION = "load_loras"
    CATEGORY = "AnimaArt"
    DESCRIPTION = (
        "Load and apply multiple LoRAs to any model (SD1.5/SDXL/Pony/Illustrious/Flux/Qwen/Krea/MOSS/Anima...). "
        "Anima 2B/2.9B get automatic 28->40 block adaptation and Qwen3 TE support."
    )

    @staticmethod
    def _unet_key_map(model) -> dict[str, Any] | None:
        try:
            import comfy.lora

            return comfy.lora.model_lora_keys_unet(model.model, {})
        except Exception:
            return None

    @staticmethod
    def _warn_if_incompatible(lora_name: str, lora_data: dict[str, Any], key_map: dict[str, Any] | None, has_clip_keys: bool) -> None:
        """Print a clear hint when a LoRA was trained for a different base model (no UNet keys match)."""
        if not key_map or not isinstance(lora_data, dict):
            return
        unet_part = {k: v for k, v in lora_data.items() if not _is_text_encoder_key(str(k))}
        if not unet_part:
            return
        try:
            import comfy.lora
            import comfy.lora_convert

            # Same conversion + matching ComfyUI performs in load_lora_for_models, without logging every key.
            converted = comfy.lora_convert.convert_lora(dict(unet_part))
            try:
                patches = comfy.lora.load_lora(converted, key_map, log_missing=False)
            except TypeError:
                patches = comfy.lora.load_lora(converted, key_map)
        except Exception:
            return
        if not patches:
            print(
                f"[Hakuya's LoRA Manager] WARNING: LoRA '{lora_name}' has no weights matching the current model "
                f"(it was probably trained for a different base model){' - only its text-encoder part can apply' if has_clip_keys else ''}."
            )

    def load_loras(
        self,
        model,
        lora_list_json: str,
        clip=None,
        mode_29b: str = "auto_29b_propagate_50",
    ):
        import comfy.sd
        import comfy.utils

        supports_meta_kw = "lora_metadata" in inspect.signature(comfy.sd.load_lora_for_models).parameters
        supports_return_meta = "return_metadata" in inspect.signature(comfy.utils.load_torch_file).parameters

        current_model = model
        current_clip = clip
        key_map = self._unet_key_map(current_model)
        for entry in _parse_lora_list(lora_list_json):
            if not entry["enabled"]:
                continue
            strength = float(entry["strength_model"])
            clip_override = entry.get("strength_clip")
            if strength == 0.0 and not clip_override:
                continue
            lora_path = _resolve_lora_path(entry["name"], entry.get("storage_root_id", ""))
            if not lora_path:
                print(f"[Hakuya's LoRA Manager] LoRA not found, skipped: {entry['name']}")
                continue
            try:
                if supports_return_meta:
                    loaded = comfy.utils.load_torch_file(lora_path, safe_load=True, return_metadata=True)
                    lora_data, lora_meta = loaded if isinstance(loaded, tuple) and len(loaded) == 2 else (loaded, None)
                else:
                    lora_data, lora_meta = comfy.utils.load_torch_file(lora_path, safe_load=True), None

                lora_data, te_count = _normalize_qwen_te_keys(
                    lora_data,
                    has_clip=(current_clip is not None),
                    lora_name=entry["name"],
                    is_anima=_is_anima_any_model(current_model),
                )
                primary_sd, inserted_sd, inserted_scale = _prepare_lora_for_anima_29b(
                    current_model, lora_data, entry["name"], mode_29b=mode_29b
                )
                self._warn_if_incompatible(entry["name"], primary_sd, key_map, te_count > 0)

                clip_base = float(clip_override) if clip_override is not None else strength
                clip_strength = clip_base if (current_clip is not None and te_count > 0) else 0.0
                extra_kw = {"lora_metadata": lora_meta} if supports_meta_kw else {}
                current_model, patched_clip = comfy.sd.load_lora_for_models(
                    current_model,
                    current_clip if clip_strength != 0.0 else None,
                    primary_sd,
                    strength,
                    clip_strength,
                    **extra_kw,
                )
                if patched_clip is not None:
                    current_clip = patched_clip
                    print(f"[Hakuya's LoRA Manager] Applied {te_count} text-encoder LoRA keys from '{entry['name']}'.")

                if inserted_sd and inserted_scale > 0.0:
                    current_model, _ = comfy.sd.load_lora_for_models(
                        current_model,
                        None,
                        inserted_sd,
                        strength * inserted_scale,
                        0.0,
                        **extra_kw,
                    )
            except Exception as exc:
                print(f"[Hakuya's LoRA Manager] Failed to load LoRA {entry['name']}: {exc}")
        return (current_model, current_clip)
