# AGENTS.md — Firefly HSR development conduct

This file is limited to development procedure, permissions and constrains. Do NOT put
technical details into AGENTS.md.

English is major working language.

These rules apply to any coding agent or contributor working on this repository.

## Git authority

- Only the user can authorise a commit.
- Do **not** commit, amend, rebase, reset/rewrite history, tag, or push unless the user explicitly asks for that action.
- Do not add changelog or per-change narrative markdown files (no CHANGELOG.md, REFACTORING*.md, per-version notes). Do not mention removed experiments/dead files in README or code comments: docs describe current behaviour only. Record development notes in the private DEV workspace; when the user asks for a commit, summarise the whole change once in the commit message.

## Conventional Commits and SemVer

- Every commit message must follow Conventional Commits: `<type>[optional scope][!]: <description>` (for example `feat(face): ...` or `fix(rebuild): ...`). Put rationale in an optional body; use a `BREAKING CHANGE:` footer for incompatible changes.
- Versioning follows Semantic Versioning (`MAJOR.MINOR.PATCH`). The single source of truth for the current version remains the `VERSION` file.
- Any change to `VERSION` must be a dedicated, standalone bump-version commit (for example `chore: bump version to X.Y.Z`) with no feature or fix changes mixed in. Never fold the version bump into another commit.
- Every bump-version commit must be tagged with an annotated tag matching the new version, for example `v0.0.33` (`git tag -a v0.0.33 -m "v0.0.33"`). The tag must point at that bump commit.
- Creating, moving, or deleting tags still requires the user's explicit authorisation under Git authority.

## Workspace split

- `Firefly_HSR/` is the clean, publishable git repository.
- `Firefly_HSR_DEV/` is the private development workspace: experiments, backups, logs, renders, test outputs and internal notes belong there (never copy them into this repo).
- The release repo must contain no game sources or derived full assets: no textures, .blend, PMX/FBX/OBJ, logs, renders, backups, temporary outputs, absolute machine paths or personal information.

## Mandatory regression before calling a change good

Every code or pipeline-behaviour change must pass a full rebuild from the user's own inputs before it is considered done (and before any commit the user later authorises). Use a throwaway output directory:

```powershell
python rebuild.py --pmx <流萤3.0.pmx> --source <official asset-tree> --extra-texture <W_168_Miss_FaceMap_00.png> --out-dir <scratch-out> --asset-mode embedded
```

- Must end with `REBUILD_COMPLETE`, `VERIFY_REPORT.json` ok, and a successful export. Also verify embedded and external outputs where affected.
- If a full test cannot be run, say so explicitly; do not claim success.
- Report the exact test run and result to the user, along with the intended change. Do not treat partial checks as a substitute.
- Test from a clean source state where possible: no pre-existing `textures/` or hair source for bootstrap-sensitive changes.

## Licensing and attribution

- Project license: **GPL-3.0-or-later**. Do not switch back to a permissive license while the GPL addon is vendored.
- Vendored MikuMikuToon 4.3.4: GPL-3.0-or-later, Copyright 2025-2026 BVan. Keep its license, source archive and notices. Its 借物表 asks for render credit: **Render: BVan**.
- Do not add third-party code/assets before checking license compatibility.

## Naming and design

- The current semver lives only in the `VERSION` file. Do not repeat or hardcode it in scripts, docs, flags, or filenames; read it from `VERSION` when needed. Do not put version tokens in script filenames or add version-per-step scripts.
- Final deliverables must be self-contained at runtime: do not require a third-party add-on installed to render, and make sure enabling the source add-on does not alter saved nodes/scene state.
- Prefer semantic script names, merged net-effect stages and Blender node flows. Remove dead steps and roundtrips only after checking all downstream dependencies and re-running the full regression.
- Use the terms `asset-tree`, `fbx-bundle`, `pmx-base`; do not name things `SHARED`.
- Do not store source-content hashes/fingerprints in docs/manifests. Byte sizes and runtime integrity checks are allowed.
- Do not commit derived development notes: publishable metadata is limited to explicitly maintained builder data and documentation.
