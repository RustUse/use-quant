"""Compare all public workspace APIs with the pull request base."""

import re
import subprocess
import sys

from check import metadata


def require_coverage(output, expected):
    # cargo-semver-checks 0.52.0 can succeed with every lint skipped.
    # Match each result to its own crate, even when the facade is a prerelease.
    results = re.findall(
        r"^ *Checking (\S+) v.* -> .*\n *Checked +\[[^\]]+\] +(\d+) checks?:",
        output, re.MULTILINE,
    )
    checked = {name for name, count in results if int(count) > 0}
    missing = set(expected) - checked
    if missing:
        raise ValueError("No SemVer checks ran for " + ", ".join(sorted(missing)))


def main(base):
    packages = [p["name"] for p in metadata()["packages"]]
    # Use a consistent compatibility policy even for unchanged 0.x or beta versions.
    result = subprocess.run([
        "cargo", "semver-checks", "check-release", "--workspace", "--all-features",
        "--baseline-rev", base, "--release-type", "patch", "--color", "never",
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    require_coverage(result.stdout, packages)
    print(f"Verified SemVer coverage for {len(packages)} workspace crates.")


if __name__ == "__main__":
    main(sys.argv[1])
