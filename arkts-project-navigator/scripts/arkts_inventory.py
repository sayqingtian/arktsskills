#!/usr/bin/env python3
"""Read-only inventory for ArkTS/HarmonyOS/OpenHarmony projects."""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


SKIP_DIRS = {
    ".git",
    ".hvigor",
    ".idea",
    ".preview",
    "build",
    "node_modules",
    "oh_modules",
    "hvigor-cache",
    ".cxx",
}

TEXT_SUFFIXES = {
    ".ets",
    ".arkts",
    ".ts",
    ".js",
    ".json",
    ".json5",
    ".yaml",
    ".yml",
}

DECORATORS = [
    "@Entry",
    "@Component",
    "@State",
    "@Prop",
    "@Link",
    "@Provide",
    "@Consume",
    "@Observed",
    "@ObjectLink",
    "@Builder",
    "@Styles",
    "@Extend",
]

ROUTE_PATTERNS = [
    "router.pushUrl",
    "router.replaceUrl",
    "router.back",
    "Navigation(",
    "NavPathStack",
    "NavDestination",
]

PLATFORM_PATTERNS = [
    "UIAbility",
    "requestPermissionsFromUser",
    "http.createHttp",
    "preferences",
    "relationalStore",
    "WebviewController",
    "Want",
]


def is_skipped(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def read_text(path: Path, limit: int = 700_000) -> str:
    try:
        data = path.read_bytes()
    except OSError:
        return ""
    if len(data) > limit:
        data = data[:limit]
    return data.decode("utf-8", errors="ignore")


def find_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        if is_skipped(current.relative_to(root) if current != root else Path("")):
            continue
        for name in filenames:
            path = current / name
            if path.suffix.lower() in TEXT_SUFFIXES or name in {
                "oh-package.json5",
                "build-profile.json5",
                "hvigorfile.ts",
                "main_pages.json",
                "route_map.json",
                "package.json",
            }:
                files.append(path)
    return files


def module_root_for(path: Path, root: Path) -> Path:
    parts = path.relative_to(root).parts
    for index, part in enumerate(parts):
        if part == "src" and index > 0:
            return root.joinpath(*parts[:index])
    return root


def extract_package_scripts(package_json: Path) -> dict[str, str]:
    try:
        parsed = json.loads(read_text(package_json))
    except Exception:
        return {}
    scripts = parsed.get("scripts")
    return scripts if isinstance(scripts, dict) else {}


def scan(root: Path) -> dict[str, Any]:
    files = find_files(root)
    by_name = defaultdict(list)
    suffix_counts = Counter(path.suffix.lower() or path.name for path in files)
    decorators: dict[str, list[str]] = {decorator: [] for decorator in DECORATORS}
    routes: dict[str, list[str]] = {pattern: [] for pattern in ROUTE_PATTERNS}
    platform: dict[str, list[str]] = {pattern: [] for pattern in PLATFORM_PATTERNS}
    modules: dict[str, dict[str, Any]] = {}
    package_scripts: dict[str, dict[str, str]] = {}

    for path in files:
        relative = rel(path, root)
        by_name[path.name].append(relative)
        module_root = module_root_for(path, root)
        module_key = rel(module_root, root) if module_root != root else "."
        module = modules.setdefault(
            module_key,
            {"ets_files": 0, "arkts_files": 0, "manifests": [], "entry_files": []},
        )

        if path.suffix.lower() == ".ets":
            module["ets_files"] += 1
        if path.suffix.lower() == ".arkts":
            module["arkts_files"] += 1
        if path.name in {"module.json5", "oh-package.json5", "build-profile.json5", "hvigorfile.ts"}:
            module["manifests"].append(relative)
        if path.name == "package.json":
            scripts = extract_package_scripts(path)
            if scripts:
                package_scripts[relative] = scripts

        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = read_text(path)
        if not text:
            continue

        for decorator in DECORATORS:
            if decorator in text:
                decorators[decorator].append(relative)
                if decorator == "@Entry":
                    module["entry_files"].append(relative)
        for pattern in ROUTE_PATTERNS:
            if pattern in text:
                routes[pattern].append(relative)
        for pattern in PLATFORM_PATTERNS:
            if pattern in text:
                platform[pattern].append(relative)

    commands = []
    if (root / "hvigorw").exists() or (root / "hvigorw.bat").exists():
        commands.append("./hvigorw assembleHap")
    if (root / "package.json").exists():
        commands.extend(f"npm run {name}" for name in package_scripts.get("package.json", {}).keys())
    if (root / "oh-package.json5").exists():
        commands.append("ohpm install")

    important_names = [
        "oh-package.json5",
        "build-profile.json5",
        "hvigorfile.ts",
        "module.json5",
        "app.json5",
        "main_pages.json",
        "route_map.json",
    ]

    return {
        "root": str(root),
        "file_count": len(files),
        "suffix_counts": dict(suffix_counts),
        "important_files": {name: by_name.get(name, []) for name in important_names},
        "modules": modules,
        "decorators": {key: value for key, value in decorators.items() if value},
        "routes": {key: value for key, value in routes.items() if value},
        "platform": {key: value for key, value in platform.items() if value},
        "package_scripts": package_scripts,
        "suggested_commands": commands,
    }


def trim(values: list[str], max_items: int) -> list[str]:
    if len(values) <= max_items:
        return values
    return values[:max_items] + [f"... {len(values) - max_items} more"]


def print_markdown(data: dict[str, Any], max_items: int) -> None:
    print(f"# ArkTS Inventory: {data['root']}")
    print()
    print(f"- Files scanned: {data['file_count']}")
    print(f"- Suffix counts: {json.dumps(data['suffix_counts'], ensure_ascii=False, sort_keys=True)}")
    print()

    print("## Important Files")
    for name, values in data["important_files"].items():
        if values:
            print(f"- {name}:")
            for value in trim(values, max_items):
                print(f"  - {value}")
    print()

    print("## Modules")
    for name, module in sorted(data["modules"].items()):
        if not module["ets_files"] and not module["arkts_files"] and not module["manifests"]:
            continue
        print(f"- {name}: {module['ets_files']} .ets, {module['arkts_files']} .arkts")
        for manifest in trim(module["manifests"], max_items):
            print(f"  - manifest: {manifest}")
        for entry in trim(module["entry_files"], max_items):
            print(f"  - entry: {entry}")
    print()

    for title, key in [("Decorators", "decorators"), ("Routes", "routes"), ("Platform Clues", "platform")]:
        print(f"## {title}")
        for pattern, values in data[key].items():
            print(f"- {pattern}:")
            for value in trim(values, max_items):
                print(f"  - {value}")
        print()

    if data["package_scripts"]:
        print("## Package Scripts")
        for file_name, scripts in data["package_scripts"].items():
            print(f"- {file_name}: {', '.join(sorted(scripts.keys()))}")
        print()

    if data["suggested_commands"]:
        print("## Suggested Validation Commands")
        for command in data["suggested_commands"]:
            print(f"- {command}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory ArkTS/HarmonyOS projects.")
    parser.add_argument("root", nargs="?", default=".", help="Project root to scan")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown")
    parser.add_argument("--max-items", type=int, default=12, help="Maximum paths per section")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        raise SystemExit(f"Root does not exist: {root}")
    data = scan(root)

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        print_markdown(data, args.max_items)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
