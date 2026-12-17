"""Look up a trusted dev Release Preview before spending GitHub Actions minutes."""
import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from urllib.parse import quote
from pathlib import Path

import engine

WORKFLOW = ".github/workflows/android-branch-test.yml"


def lookup(repo, commit, branch):
    endpoint = (f"repos/{repo}/actions/workflows/android-branch-test.yml/runs"
                f"?event=workflow_dispatch&branch={quote(branch, safe='')}&head_sha={commit}&per_page=100")
    page = 1
    seen = set()
    while True:
        data = engine.gh_api(f"{endpoint}&page={page}")
        for run in data["workflow_runs"]:
            identity = run["id"]
            engine.require(type(identity) is int and identity > 0 and identity not in seen,
                           "Changing or invalid run list; retry lookup")
            seen.add(identity)
            if (run["head_sha"] == commit and run["head_branch"] == branch
                    and run["head_repository"]["full_name"].lower() == repo.lower()
                    and run["path"] == WORKFLOW and run["event"] == "workflow_dispatch"
                    and run["display_title"] == f"Branch test release APK · {branch} · {commit}"):
                yield run
        if len(seen) == data["total_count"]:
            return
        engine.require(data["workflow_runs"] and len(seen) < data["total_count"],
                       "Incomplete run list; retry lookup")
        page += 1


def signing_evidence(repo, job):
    job_id = job["id"]
    engine.require(type(job_id) is int and job_id > 0, "Invalid signing job ID")
    with tempfile.TemporaryFile() as log:
        engine.gh_api(f"repos/{repo}/actions/jobs/{job_id}/logs", binary=True, output=log, max_bytes=2*1024*1024)
        log.seek(0)
        content = log.read().decode("utf-8")
    matches = re.findall(r"^(?:[0-9T:.+Z-]+ )?APE_EPHEMERAL_PREVIEW_VERIFIED ([a-f0-9]{64}) ([a-f0-9]{64})\s*$", content, re.M)
    engine.require(len(matches) == 1, "Missing or ambiguous independent preview signing evidence")
    return matches[0]


def reuse(repo, commit, app_id, sdk, output, branch="dev"):
    repo = engine.repo_id(repo)
    commit = engine.hexstr(commit, 40)
    engine.require(branch != "main" and re.fullmatch(r"[A-Za-z0-9_./-]+", branch) and ".." not in branch, "Invalid development branch")
    engine.require(app_id.endswith(".preview"), "Expected isolated preview identity")
    engine.require(output.name == "app-release.apk" and not output.exists(),
                   "Choose a new app-release.apk output")
    runs = list(lookup(repo, commit, branch))
    for run in runs:
        if run["status"] != "completed":
            return {"decision": "WAIT", "run_id": run["id"]}
    for run in runs:
        run_id = run["id"]
        if run["conclusion"] != "success":
            continue
        engine.require(type(run.get("run_attempt")) is int and run["run_attempt"] > 0, "Invalid run attempt")
        jobs = engine.gh_api(f"repos/{repo}/actions/runs/{run_id}/attempts/{run['run_attempt']}/jobs?per_page=100")
        engine.require(jobs["total_count"] == len(jobs["jobs"]), "Incomplete job list")
        signers = [j for j in jobs["jobs"] if j["name"] == "sign-preview" and j["conclusion"] == "success"]
        if not signers or not any(j["name"] == "cleanup-preview" and j["conclusion"] == "success" for j in jobs["jobs"]):
            continue
        engine.require(len(signers) == 1, "Ambiguous signing job")
        data = engine.gh_api(f"repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100")
        engine.require(data["total_count"] == len(data["artifacts"]), "Incomplete artifact list")
        matches = [a for a in data["artifacts"] if a["name"] == "app-branch-test-apk" and not a["expired"]]
        if not matches:
            continue
        engine.require(len(matches) == 1 and len(data["artifacts"]) == 1, "Ambiguous preview artifact or unfinished cleanup")
        certificate, signed_digest = signing_evidence(repo, signers[0])
        artifact = matches[0]
        size = artifact["size_in_bytes"]
        engine.require(type(size) is int and 0 < size <= engine.MAX_ARCHIVE, "Unexpected archive size")
        engine.require(type(artifact["id"]) is int and artifact["id"] > 0, "Invalid artifact ID")
        engine.require(re.fullmatch(r"sha256:[a-f0-9]{64}", artifact.get("digest") or ""), "Missing artifact digest")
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
            engine.require(expected["sha256"] == report["sha256"] == signed_digest, "APK digest mismatch")
            os.link(apk, output)
            return dict(report, decision="REUSED", run_id=run_id, artifact_id=artifact["id"], commit=commit)
    return {"decision": "BUILD_CANDIDATE"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "commit", "app_id"):
        parser.add_argument(name)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--branch", default="dev")
    options = parser.parse_args()
    print(json.dumps(reuse(**vars(options)), indent=2))
