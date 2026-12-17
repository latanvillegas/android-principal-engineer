#!/usr/bin/env python3
"""Read-only provenance gate for signing an existing failed synthetic Preview."""
import os
import re
from pathlib import Path
from engine import gh_api, require

REPO = "latanvillegas/android-principal-engineer"
WORKFLOW = ".github/workflows/preview-signing-validation.yml"


def positive(value):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value), "Invalid recovery run ID")
    return int(value)


def validate(run_id, source_sha, get=gh_api):
    run_id = positive(run_id)
    require(re.fullmatch(r"[a-f0-9]{40}", source_sha), "Exact reviewed source SHA required")
    base = f"repos/{REPO}/actions/runs/{run_id}"
    run = get(base)
    require(run["id"] == run_id and run["head_sha"] == source_sha
            and run["head_branch"] == "dev" and run["path"] == WORKFLOW
            and run["event"] in ("workflow_dispatch", "push")
            and run["status"] == "completed" and run["conclusion"] == "failure"
            and run["repository"]["full_name"] == REPO
            and run["head_repository"]["full_name"] == REPO,
            "Recovery source must be the exact failed trusted dev validation run")
    jobs = get(base + "/jobs?per_page=100")
    rows = jobs["jobs"]
    require(jobs["total_count"] == len(rows) and len(rows) == 3
            and {j["name"] for j in rows} == {"build", "sign-preview", "cleanup-preview"}
            and len({j["name"] for j in rows}) == len(rows),
            "Incomplete or ambiguous validation jobs")
    results = {j["name"]: j["conclusion"] for j in rows}
    require(results == {"build": "success", "sign-preview": "failure", "cleanup-preview": "skipped"},
            "Recovery is limited to a successfully compiled APK with failed signing")
    data = get(base + "/artifacts?per_page=100")
    require(data["total_count"] == len(data["artifacts"]) == 1, "Expected one retained input artifact")
    artifact = data["artifacts"][0]
    owner = artifact.get("workflow_run") or {}
    require(artifact["name"] == "preview-signing-input" and artifact["expired"] is False
            and type(artifact["id"]) is int and artifact["id"] > 0
            and type(artifact["size_in_bytes"]) is int and artifact["size_in_bytes"] > 0
            and re.fullmatch(r"sha256:[a-f0-9]{64}", artifact.get("digest") or "")
            and owner.get("id") == run_id and owner.get("head_sha") == source_sha
            and owner.get("head_branch") == "dev"
            and owner.get("repository_id") == run["repository"]["id"]
            and owner.get("head_repository_id") == run["repository"]["id"],
            "Invalid, expired or foreign recovery artifact")
    return artifact["id"], artifact["digest"]


def main():
    require(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_REPOSITORY") == REPO
            and os.environ.get("GITHUB_REF") == "refs/heads/dev", "Recovery is restricted to trusted dev CI")
    run = os.environ["RECOVERY_RUN_ID"]
    artifact, digest = validate(run, os.environ["RECOVERY_SOURCE_SHA"])
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"run_id={run}\nartifact_id={artifact}\n")
    print(f"RECOVERY_SOURCE_VERIFIED run={run} artifact={artifact} digest={digest}")


if __name__ == "__main__":
    main()
