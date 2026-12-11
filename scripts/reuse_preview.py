"""Look up a trusted dev Release Preview before spending GitHub Actions minutes."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

import engine

WORKFLOW = ".github/workflows/android-branch-test.yml"


def lookup(repo, commit):
    endpoint = (f"repos/{repo}/actions/workflows/android-branch-test.yml/runs"
                f"?event=workflow_dispatch&branch=dev&head_sha={commit}&per_page=100")
    page = 1
    seen = set()
    while True:
        data = engine.gh_api(f"{endpoint}&page={page}")
        for run in data["workflow_runs"]:
            identity = run["id"]
            engine.require(type(identity) is int and identity > 0 and identity not in seen,
                           "Changing or invalid run list; retry lookup")
            seen.add(identity)
            if (run["head_sha"] == commit and run["head_branch"] == "dev"
                    and run["head_repository"]["full_name"].lower() == repo.lower()
                    and run["path"] == WORKFLOW and run["event"] == "workflow_dispatch"
                    and run["display_title"] == f"Branch test release APK · dev · {commit}"):
                yield run
        if len(seen) == data["total_count"]:
            return
        engine.require(data["workflow_runs"] and len(seen) < data["total_count"],
                       "Incomplete run list; retry lookup")
        page += 1


def reuse(repo, commit, certificate, app_id, sdk, output):
    repo = engine.repo_id(repo)
    commit = engine.hexstr(commit, 40)
    certificate = engine.hexstr(certificate, 64)
    engine.require(output.name == "app-release.apk" and not output.exists(),
                   "Choose a new app-release.apk output")
    for run in lookup(repo, commit):
        run_id = run["id"]
        if run["status"] != "completed":
            return {"decision": "WAIT", "run_id": run_id}
        if run["conclusion"] != "success":
            continue
        jobs = engine.gh_api(f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100")
        engine.require(jobs["total_count"] == len(jobs["jobs"]), "Incomplete job list")
        if not any(j["name"] == "sign-preview" and j["conclusion"] == "success" for j in jobs["jobs"]):
            continue
        data = engine.gh_api(f"repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100")
        engine.require(data["total_count"] == len(data["artifacts"]), "Incomplete artifact list")
        matches = [a for a in data["artifacts"] if a["name"] == "app-branch-test-apk" and not a["expired"]]
        if not matches:
            continue
        engine.require(len(matches) == 1, "Ambiguous preview artifact")
        artifact = matches[0]
        size = artifact["size_in_bytes"]
        engine.require(0 < size <= engine.MAX_ARCHIVE, "Unexpected archive size")
        with tempfile.TemporaryDirectory(dir=output.parent) as folder, tempfile.TemporaryFile() as archive:
            received = engine.gh_api(f"repos/{repo}/actions/artifacts/{artifact['id']}/zip",
                                     binary=True, output=archive, max_bytes=size)
            engine.require(received == size, "Incomplete download")
            archive.seek(0)
            engine.require("sha256:" + hashlib.file_digest(archive, "sha256").hexdigest() == artifact["digest"],
                           "GitHub artifact digest mismatch")
            expected = engine.artifact_hash(archive)
            apk = Path(folder) / output.name
            with zipfile.ZipFile(archive) as bundle, bundle.open(output.name) as source, apk.open("xb") as sink:
                shutil.copyfileobj(source, sink)
            report = engine.verify_existing(apk, sdk, app_id, certificate, "36.0.0")
            engine.require(expected["sha256"] == report["sha256"], "APK digest mismatch")
            os.link(apk, output)
            return dict(report, decision="REUSED", run_id=run_id, artifact_id=artifact["id"], commit=commit)
    return {"decision": "BUILD_CANDIDATE"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "commit", "certificate", "app_id"):
        parser.add_argument(name)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    print(json.dumps(reuse(**vars(options)), indent=2))
