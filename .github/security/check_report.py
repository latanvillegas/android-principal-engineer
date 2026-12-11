"""Apply individually reviewed SAST exceptions to a complete scanner report."""
import argparse
import hashlib
import json
from pathlib import Path


def verify(scanner, report, exit_code, manifest):
    results = report["results"]
    if not isinstance(results, list) or report["errors"] != []:
        raise ValueError("Incomplete report or scanner errors")
    if exit_code != int(bool(results)):
        raise ValueError(f"Unexpected scanner exit code {exit_code}")

    remaining = set()
    for filename, review in manifest.items():
        if not any(row["scanner"] == scanner for row in review["findings"]):
            continue
        if hashlib.sha256(Path(filename).read_bytes()).hexdigest() != review["sha256"]:
            continue
        for row in review["findings"]:
            if row["scanner"] == scanner and row["reason"].strip():
                remaining.add((filename, row["rule"], row["line"], row["column"]))

    for item in results:
        if scanner == "bandit":
            key = (str(Path(item["filename"])), item["test_id"],
                   item["line_number"], item["col_offset"])
        else:
            key = (str(Path(item["path"])), item["check_id"],
                   item["start"]["line"], item["start"]["col"])
        if key not in remaining:
            raise ValueError(f"Unreviewed finding: {key}")
        remaining.remove(key)
    print(f"Accepted {len(results)} individually reviewed findings; scanner errors: 0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scanner", choices=("bandit", "semgrep"))
    parser.add_argument("report", type=Path)
    parser.add_argument("exit_code", type=int)
    args = parser.parse_args()
    exceptions = Path(__file__).with_name("exceptions.json")
    verify(args.scanner, json.loads(args.report.read_text()), args.exit_code,
           json.loads(exceptions.read_text()))
