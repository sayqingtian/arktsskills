---
name: arkts-project-navigator
description: Understand, map, and safely iterate large ArkTS, HarmonyOS, or OpenHarmony projects. Use when Codex needs to read or modify projects containing .ets/.arkts files, DevEco Studio structure, oh-package.json5, build-profile.json5, hvigorfile.ts, module.json5, AppScope/app.json5, ability/pages/resources, or when the user asks to inventory, understand, map, refactor, debug, or implement features in a large ArkTS codebase.
---

# ArkTS Project Navigator

## Operating Contract

Use this skill as an onboarding and change protocol for large ArkTS projects. The goal is to understand enough of the codebase that implementation can proceed directly and safely.

Do not output a final map, plan, or code-change summary until confidence is at least 95% by the criteria below. If confidence is lower, gather more local facts first. If the missing fact cannot be discovered from the repository, ask the user a focused question instead of guessing.

Treat 95% confidence as operational readiness, not a numeric proof. You are ready when all are true:

- The target app/module/feature boundary is identified.
- The relevant entry points, navigation path, state/data flow, resources, and side effects are known.
- The minimal write set is clear and does not collide with unrelated user changes.
- Build/test/lint commands or a reasonable validation fallback are known.
- Remaining uncertainty is low enough that a wrong edit is unlikely.

Ask the user before editing when uncertainty concerns product behavior, target device/API version, credentials, unavailable services, ambiguous acceptance criteria, or multiple plausible modules with different user-facing behavior.

## Fast Inventory

Start with cheap repository facts. Prefer `rg --files`, `rg`, and parallel file reads.

If the project is medium or large, run the bundled inventory script:

```bash
python <skill-dir>/scripts/arkts_inventory.py <project-root>
```

Use `--json` only when structured output is more useful than the default Markdown.

The script is read-only. It surfaces modules, ArkTS files, decorators, route clues, resources, permissions, dependencies, and likely validation commands. Do not treat it as complete truth; use it to choose the next files to read.

## Reading Order

Follow this order unless the user gives a precise file or failure location:

1. Workspace shape: `oh-package.json5`, `package.json`, `ohpm-lock.yaml`, `build-profile.json5`, `hvigorfile.ts`, `hvigor/`, `build-profile*.json5`.
2. App and module manifests: `AppScope/app.json5`, each `src/main/module.json5`, permissions, abilities, pages, metadata, device types.
3. Routes and page registry: `resources/base/profile/main_pages.json`, `route_map.json`, router constants, `router.pushUrl`, `router.replaceUrl`, `Navigation`, `NavPathStack`, `NavDestination`.
4. Feature entry points: files with `@Entry`, pages under `src/main/ets/pages`, ability classes, and top-level app bootstrap files.
5. State and data flow: `@State`, `@Prop`, `@Link`, `@Provide`, `@Consume`, `@Observed`, `@ObjectLink`, `AppStorage`, `LocalStorage`, stores, view models, repositories, API clients.
6. Side effects and platform APIs: network, permissions, files, preferences, relationalStore, background tasks, notifications, webview, native bridge, device APIs.
7. Resources and UX dependencies: `resources/base/element`, media, profile files, string/color/float resources, rawfile assets, locale/device qualifiers.
8. Tests and validation: unit/UI tests, `hvigorw`, npm scripts, ohpm scripts, CI configs, existing snapshots or mock data.

For a requested change, trace from the visible behavior back to source: route/page -> component -> state/view model -> service/repository -> platform/API/resource.

## Project Map

Maintain a private project map while reading. Update it as facts change. Include:

- Modules: purpose, dependencies, build targets, key manifests.
- User flows: route names, pages, components, navigation transitions.
- State model: local component state, shared stores, persistence, cross-page parameters.
- Data model: DTOs, domain models, repositories, network clients, mock layers.
- Platform surface: permissions, abilities, lifecycle hooks, native modules, system APIs.
- Resources: strings/colors/media/profile files and where UI depends on them.
- Validation: exact commands tried, commands inferred, blockers.
- Risk register: fragile decorators, generated files, API-version constraints, concurrency, lifecycle, permissions.

Only present this map to the user when they asked for understanding, when it materially explains the edit, or when uncertainty blocks progress.

## ArkTS Edit Rules

Prefer existing architecture over introducing new abstractions. Keep write scope small.

Respect ArkTS and ArkUI constraints:

- Preserve decorator semantics. Do not casually replace `@State`, `@Prop`, `@Link`, `@Provide`, `@Consume`, `@Observed`, or `@ObjectLink`; these define ownership and reactivity.
- Keep `build()` declarative and synchronous. Move async work to lifecycle, actions, services, or view models.
- Use the repo's navigation style. Do not mix `router` and `Navigation/NavPathStack` unless the codebase already bridges them.
- Use `$r(...)` resources when the surrounding UI does. Do not hardcode user-facing strings/colors if the module uses resources.
- Keep stage-model files and ability lifecycle intact. Read the relevant `module.json5` before changing ability/page entry behavior.
- Preserve json5 comments and formatting where possible.
- Avoid TypeScript patterns that the local ArkTS code avoids, especially broad `any`, dynamic object mutation, prototype tricks, or untyped cross-module payloads.
- Check API-level availability before using a HarmonyOS API that may be version-gated.
- Treat generated/build output as read-only unless the user explicitly asks otherwise.

## Change Workflow

Before editing:

1. State the intended write set internally.
2. Read each target file plus its closest callers/callees.
3. Check for unrelated user changes in target files if git is available.
4. Confirm the code path is actually used by route/manifest/import references.

While editing:

- Patch the smallest coherent unit.
- Keep naming, folder placement, resource usage, and error handling consistent with nearby code.
- Update route/resource/manifest/test files when the code change requires them.
- Do not refactor unrelated code discovered during reading.

After editing:

1. Run the most relevant available validation command.
2. If full validation is unavailable, run narrower checks such as type/build scripts, targeted tests, `rg` reference checks, manifest/resource consistency checks, or a smoke run.
3. Re-read changed files or diff them.
4. Report what changed, what was validated, and any residual risk.

## Question Triggers

Ask one to three concise questions when local evidence cannot answer:

- Which product flow or module should be changed when multiple flows match?
- Which HarmonyOS/OpenHarmony API level, device class, or form factor must be supported?
- What is the expected behavior for ambiguous UX, error, empty, offline, or permission-denied states?
- Can external credentials, services, generated artifacts, or private SDKs be provided?
- Should the work stop at analysis/map, or proceed to code changes?

Do not ask broad "what should I do?" questions after the repository already contains enough evidence. Ask only the missing fact needed to reach implementation confidence.

## References

Read `references/arkts-patterns.md` when you need a compact checklist of ArkTS/HarmonyOS patterns, search terms, and risk areas while tracing a project.
