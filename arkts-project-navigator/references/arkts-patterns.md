# ArkTS Project Patterns

Use this reference when the repository is large or unfamiliar and the normal reading order is not enough.

## Search Terms

Entry and navigation:

```text
@Entry
@Component
router.pushUrl
router.replaceUrl
router.back
Navigation(
NavPathStack
NavDestination
main_pages.json
route_map.json
```

State and data:

```text
@State
@Prop
@Link
@Provide
@Consume
@Observed
@ObjectLink
AppStorage
LocalStorage
PersistentStorage
preferences
relationalStore
```

Lifecycle and platform:

```text
UIAbility
onCreate
onWindowStageCreate
onForeground
onBackground
requestPermissionsFromUser
http.createHttp
WebviewController
Want
```

Build and package:

```text
oh-package.json5
build-profile.json5
hvigorfile.ts
module.json5
AppScope/app.json5
ohpm
```

## Common Architecture Shapes

- Small apps often place pages in `entry/src/main/ets/pages` and services under `common`, `model`, `viewmodel`, or `utils`.
- Large apps often have `entry` plus feature/shared modules. Feature modules may own pages, components, and routes; shared modules may own models, services, constants, resources, or native bridges.
- Some projects centralize route constants; others rely directly on page paths from `main_pages.json`.
- State may be local ArkUI decorators, a custom store, AppStorage/PersistentStorage, or service singletons. Identify ownership before changing it.
- Resources may be split by module. A string or media resource used by a page may need to be added to the same module that compiles that page.

## Risk Areas

- Changing a decorator can break update propagation or object ownership.
- Adding async behavior inside `build()` can break ArkUI expectations.
- A page file not listed in `main_pages.json` or route metadata may never be reachable.
- A permission added in code but not in `module.json5` may fail at runtime.
- A resource added to the wrong module may compile in one target and fail in another.
- Native bindings and system APIs may be device/API-level dependent.
- JSON5 files often carry comments and ordering conventions; preserve them.
- Generated files, build outputs, and DevEco metadata should not be edited unless the request is specifically about them.

## Confidence Checklist

Before claiming readiness to implement, verify:

- The user-visible flow maps to concrete files.
- Imports or route manifests prove the target files are active.
- Data/state owners are known.
- Platform side effects and permissions are accounted for.
- Resource updates are in the correct module.
- The validation command or fallback check is known.

If any item is missing and cannot be discovered locally, ask the user.
