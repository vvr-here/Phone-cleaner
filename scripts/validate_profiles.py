#!/usr/bin/env python3
"""Zero-dependency validator for profiles, protected denylist, and markdown links."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402

_VALID_BRAND_FAMILIES = {
    "common",
    "xiaomi",
    "samsung",
    "bbk_oplus",
    "vivo",
    "transsion",
    "motorola",
    "nothing",
    "google",
    "lava",
    "generic",
}
_VALID_TIERS = {"safe", "recommended", "advanced"}
_VALID_CATEGORIES = {
    "ads",
    "telemetry",
    "app_store",
    "browser",
    "media",
    "games",
    "social",
    "promo",
    "cloud",
    "utility",
    "carrier",
    "ai_assistant",
    "system_extra",
}
_VALID_ACTIONS = {"uninstall", "disable"}
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


_VALID_TOP_KEYS = {"id", "name", "brand_family", "brands", "skins", "region", "description", "packages"}
_VALID_PKG_KEYS = {
    "id",
    "label",
    "tier",
    "category",
    "description",
    "impact",
    "preferred_action",
    "india_specific",
    "min_sdk",
    "max_sdk",
    "verified_models",
    "last_verified",
}
_PROFILE_ID_RE = re.compile(r"^[a-z0-9-]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_profiles() -> list[str]:
    errors: list[str] = []
    if not c.PROTECTED_FILE.is_file():
        return [f"Missing {c.PROTECTED_FILE}"]

    protected_data = json.loads(c.PROTECTED_FILE.read_text(encoding="utf-8-sig"))
    if not isinstance(protected_data.get("packages"), dict) or not protected_data["packages"]:
        errors.append("protected-packages.json: 'packages' must be a non-empty object")
    if "prefixes" in protected_data and not isinstance(protected_data["prefixes"], dict):
        errors.append("protected-packages.json: 'prefixes' must be an object")

    schema_path = c.PROFILES_DIR / "schema" / "profile.schema.json"
    if not schema_path.is_file():
        errors.append(f"Missing schema file: {schema_path}")
        schema = None
    else:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))

    # Optional jsonschema verification when installed in CI/dev
    jsonschema_validator = None
    if schema is not None:
        try:
            import jsonschema  # type: ignore[import-not-found]

            jsonschema_validator = jsonschema.Draft202012Validator(schema)
        except ImportError:
            pass

    profile_files = sorted(p for p in c.PROFILES_DIR.glob("*.json") if p.name != "protected-packages.json")
    if not profile_files:
        errors.append("No brand profile JSON files found in profiles/")

    for path in profile_files:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if jsonschema_validator is not None:
            for err in jsonschema_validator.iter_errors(raw):
                errors.append(f"{path.name}: schema error: {err.message}")

        for req in ("id", "name", "brand_family", "description", "region", "packages"):
            if req not in raw:
                errors.append(f"{path.name}: missing required key '{req}'")
        extra_top = set(raw.keys()) - _VALID_TOP_KEYS
        if extra_top:
            errors.append(f"{path.name}: unexpected top-level keys {sorted(extra_top)}")
        if not _PROFILE_ID_RE.match(str(raw.get("id", ""))):
            errors.append(f"{path.name}: invalid profile id {raw.get('id')!r}")
        if raw.get("brand_family") not in _VALID_BRAND_FAMILIES:
            errors.append(f"{path.name}: invalid brand_family {raw.get('brand_family')!r}")
        if raw.get("region") not in ("IN", "GLOBAL"):
            errors.append(f"{path.name}: invalid region {raw.get('region')!r}")

        seen: set[str] = set()
        for idx, pkg in enumerate(raw.get("packages", [])):
            loc = f"{path.name}: packages[{idx}]"
            extra_pkg = set(pkg.keys()) - _VALID_PKG_KEYS
            if extra_pkg:
                errors.append(f"{loc}: unexpected keys {sorted(extra_pkg)}")
            for req_pkg in ("id", "label", "tier", "category", "description"):
                if req_pkg not in pkg:
                    errors.append(f"{loc}: missing required key '{req_pkg}'")
            pkg_id = pkg.get("id", "")
            if not c.is_valid_package_id(pkg_id):
                errors.append(f"{loc}: invalid package id {pkg_id!r}")
            elif pkg_id in seen:
                errors.append(f"{loc}: duplicate package id '{pkg_id}'")
            else:
                seen.add(pkg_id)

            if reason := c.get_protected_reason(pkg_id):
                errors.append(f"{loc}: lists protected package '{pkg_id}' ({reason})")
            if pkg.get("tier") not in _VALID_TIERS:
                errors.append(f"{loc}: invalid tier {pkg.get('tier')!r}")
            if pkg.get("category") not in _VALID_CATEGORIES:
                errors.append(f"{loc}: invalid category {pkg.get('category')!r}")
            if pkg.get("preferred_action", "uninstall") not in _VALID_ACTIONS:
                errors.append(f"{loc}: invalid preferred_action {pkg.get('preferred_action')!r}")
            min_sdk = pkg.get("min_sdk")
            max_sdk = pkg.get("max_sdk")
            if min_sdk is not None and (not isinstance(min_sdk, int) or isinstance(min_sdk, bool) or not 21 <= min_sdk <= 40):
                errors.append(f"{loc}: min_sdk must be integer in [21, 40]")
            if max_sdk is not None and (not isinstance(max_sdk, int) or isinstance(max_sdk, bool) or not 21 <= max_sdk <= 40):
                errors.append(f"{loc}: max_sdk must be integer in [21, 40]")
            if isinstance(min_sdk, int) and isinstance(max_sdk, int) and min_sdk > max_sdk:
                errors.append(f"{loc}: min_sdk ({min_sdk}) cannot exceed max_sdk ({max_sdk})")
            if "verified_models" in pkg:
                vm = pkg["verified_models"]
                if not isinstance(vm, list) or not all(isinstance(x, str) and len(x.strip()) >= 2 for x in vm):
                    errors.append(f"{loc}: verified_models must be a list of non-empty strings")
            if "last_verified" in pkg and not _DATE_RE.match(str(pkg["last_verified"])):
                errors.append(f"{loc}: last_verified must match YYYY-MM-DD")

    return errors


def profile_quality_notes() -> tuple[dict[str, list[str]], list[str]]:
    """Return (cross_profile_shared_packages, entries_missing_impact)."""
    owners: dict[str, list[str]] = {}
    missing_impact: list[str] = []
    for prof in c.load_profiles():
        for pkg in prof.get("packages", []):
            owners.setdefault(pkg["id"], []).append(prof["id"])
            if not str(pkg.get("impact", "")).strip():
                missing_impact.append(f"{prof['id']}:{pkg['id']}")
    shared = {pid: ps for pid, ps in sorted(owners.items()) if len(ps) > 1}
    return shared, missing_impact


def validate_markdown_links() -> list[str]:
    errors: list[str] = []
    md_files = list(c.REPO_ROOT.rglob("*.md")) + list(c.REPO_ROOT.rglob("*.mdc"))
    for md in sorted(md_files):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        for match in _MD_LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            target_path = target.split("#", 1)[0]
            if not target_path:
                continue
            resolved = (md.parent / target_path).resolve()
            if not resolved.exists():
                rel = md.relative_to(c.REPO_ROOT)
                errors.append(f"{rel}: broken link -> {target}")
    return errors


def main() -> int:
    profile_errors = validate_profiles()
    link_errors = validate_markdown_links()
    all_errors = profile_errors + link_errors

    if all_errors:
        print("VALIDATION FAILED:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    profiles = c.load_profiles()
    total_rules = sum(len(p.get("packages", [])) for p in profiles)
    exact_prot, pref_prot = c.load_protected_rules()
    shared, missing_impact = profile_quality_notes()
    print(
        f"OK - {len(profiles)} brand profiles ({total_rules} package rules), "
        f"{len(exact_prot)} protected packages (+{len(pref_prot)} prefixes), "
        f"and all markdown/agent links verified."
    )
    if shared:
        summary = ", ".join(f"{pid} ({'/'.join(ps)})" for pid, ps in shared.items())
        print(f"NOTE - Shared across profiles: {summary}")
    if missing_impact:
        print(f"WARN - Missing impact field on: {', '.join(missing_impact)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
