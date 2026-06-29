# Workspace Directory

## CRITICAL WARNING — READ BEFORE USING

**This directory is for package skeleton files ONLY.** Runtime session data is created outside this package in the user's invocation directory.

Session subdirectories created at `workspace/<session_id>/` in the invocation directory contain sensitive participant data from GESI reviews. They MUST NEVER be included in package ZIPs, committed to version control, shared with third parties, or uploaded to any external service.

---

## Warning Details

### What This Directory Contains at Runtime

When a GESI review session is started, `hooks/init_workspace.py` creates a session subdirectory in the invocation directory (not inside this package):

```
workspace/
└── <session_id>/        ← SENSITIVE — never zip, never share
    ├── intake.json      ← Participant and project intake data
    ├── inputs/          ← Uploaded files (may contain PII)
    ├── stage-outputs/   ← Intermediate analysis outputs
    ├── final-outputs/   ← Draft reports, decks, dashboards
    ├── logs/            ← Processing logs
    └── workspace_state.json  ← Session state and safety status
```

**Any path matching `workspace/<session_id>/` contains potentially sensitive participant data.**

### What Is Allowed in a Package ZIP

When zipping the `gesi-review-suite/` package for upload or distribution, **only these three files** are permitted inside the `workspace/` directory:

1. `workspace/.gitkeep` — empty placeholder to track the directory in git
2. `workspace/README.md` — this file
3. `workspace/workspace_schema.json` — the JSON Schema stub for workspace state

**Everything else inside `workspace/` is runtime session data and must not be zipped.**

### Automatic Enforcement

The `scripts/zip_package_check.py` script **hard-fails** (exit code 2) if any session subdirectory is found inside `workspace/` in a package ZIP. This is a non-negotiable safety gate.

```
HARD FAIL: Runtime workspace data found in package: workspace/<session_id>/
```

---

## For Practitioners

- Your session data lives in this directory only for the duration of a review.
- When a review is complete, archive session outputs to a secure project folder outside this package.
- Delete the session subdirectory from `workspace/` after archiving.
- Never share the `gesi-review-suite/` folder while a session subdirectory exists inside `workspace/`.

---

**Eyekyam Risk Resolutions — GESI Review Suite v1.0.0**
