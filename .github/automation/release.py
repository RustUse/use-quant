"""Coordinate an explicitly authorized wave on the approved main commit."""

import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import time
import tomllib
import urllib.request
from pathlib import Path

from check import cargo, metadata

REPO = "RustUse/use-quant"
FACADE = "use-quant"
VERSION = "0.2.0-beta.1"
CHILD = "0.2.0"
TAG = f"v{VERSION}"
NOTES = Path(f".github/release-notes/{TAG}.md")
WAVES = {
    "independent": ("use-market-price", "use-return", "use-drawdown", "use-factor",
                    "use-portfolio-weight", "use-risk", "use-signal-score", "use-volatility"),
    "dependent": ("use-bar", "use-tick", "use-price-series"),
    "facade": (FACADE,),
}
VERSIONS = {n: CHILD for wave in WAVES.values() for n in wave}
VERSIONS[FACADE] = VERSION
DEPENDENCIES = {
    "use-bar": {"use-market-price"},
    "use-tick": {"use-market-price"},
    "use-price-series": {"use-market-price", "use-return"},
    FACADE: set(VERSIONS) - {FACADE},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(packages):
    require({p["name"]: p["version"] for p in packages} == VERSIONS
            and len(packages) == len(VERSIONS), "Unexpected release inventory")
    for p in packages:
        name = p["name"]
        require(p["version"].startswith("0.2."), "Version outside approved 0.2 series")
        require(p["publish"] is None, f"{name} has a publishing restriction")
        deps = [d for d in p["dependencies"] if d["kind"] != "dev"]
        require({d["name"] for d in deps} == DEPENDENCIES.get(name, set()),
                f"Review dependency wave for {name}")
        for d in deps:
            require(d["req"] == "^" + CHILD and d["optional"] == (name == FACADE)
                    and d["source"] is None and d.get("path")
                    and Path(d["path"]).resolve() == Path("crates", d["name"]).resolve(),
                    f'Unapproved dependency {name} -> {d["name"]}')
    require(NOTES.read_text(encoding="utf-8").startswith(f"# {FACADE} {VERSION}\n"),
            "Missing or mismatched release notes")
    policy = tomllib.loads(Path("release-plz.toml").read_text(encoding="utf-8"))
    require(policy["workspace"]["release"] is False and not policy.get("package"),
            "Automatic release-plz selection must stay disabled")


def fetch(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": "RustUse-use-quant-release (https://github.com/RustUse/use-quant)",
        "Cache-Control": "no-cache",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def verified(name, sha):
    """Only an index with a known prior release can establish absence."""
    version = VERSIONS[name]
    records = [json.loads(line) for line in fetch(
        f"https://index.crates.io/us/e-/{name}").splitlines()]
    require(any(r["vers"] == "0.1.0" for r in records)
            and all(r["name"] == name for r in records), f"Invalid index for {name}")
    matches = [r for r in records if r["vers"] == version]
    if not matches:
        return False
    require(len(matches) == 1 and not matches[0]["yanked"], f"Unavailable {name} {version}")
    prefix = f"{name}-{version}"
    data = fetch(f"https://static.crates.io/crates/{name}/{prefix}.crate")
    digest = hashlib.sha256(data).hexdigest()
    require(digest == matches[0]["cksum"], f"Checksum mismatch for {prefix}")
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        info = json.load(archive.extractfile(f"{prefix}/.cargo_vcs_info.json"))
        require(info["git"]["sha1"] == sha and not info["git"].get("dirty")
                and info["path_in_vcs"] == ("" if name == FACADE else f"crates/{name}"),
                f"Conflicting source for {prefix}")
    print(f"Verified {prefix} {digest} at {sha}", flush=True)
    return True


def plan(wave, sha):
    """Check completed waves and all current targets before allowing any upload."""
    pending = []
    for group, names in WAVES.items():
        for name in names:
            if not verified(name, sha):
                require(group == wave, f"Missing prerequisite {name}")
                pending.append(name)
        if group == wave:
            break
    return pending


def wait_for_index(name, sha):
    for attempt in range(12):
        if verified(name, sha):
            return
        if attempt < 11:
            time.sleep(10)
    raise TimeoutError(f"Check registry propagation before retrying {name}")


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def guard(sha):
    require(os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
            and os.environ.get("GITHUB_REPOSITORY") == REPO
            and os.environ.get("GITHUB_REF") == "refs/heads/main"
            and sha == os.environ.get("GITHUB_SHA") == output("git", "rev-parse", "HEAD"),
            "Require an approved manual dispatch on main")
    remote = output("git", "ls-remote", "--refs", f"https://github.com/{REPO}.git",
                    "refs/heads/main", f"refs/tags/{TAG}")
    refs = dict(line.split()[::-1] for line in remote.splitlines())
    require(refs.get("refs/heads/main") == sha, "Main moved")
    tag = refs.get(f"refs/tags/{TAG}")
    require(tag is None or tag == sha, "Existing tag points elsewhere")
    require(not output("git", "status", "--porcelain"), "Dirty checkout")
    return tag


def finalize(sha):
    plan("finalize", sha)
    tag = guard(sha)
    if not tag:
        output("gh", "api", "--method", "POST", f"repos/{REPO}/git/refs",
               "-f", f"ref=refs/tags/{TAG}", "-f", f"sha={sha}")
    require(guard(sha) == sha, "Tag verification failed")
    releases = output("gh", "api", "--paginate", f"repos/{REPO}/releases",
                      "--jq", f'.[] | select(.tag_name == "{TAG}") | @json')
    if releases:
        release = json.loads(releases)
        require(release["prerelease"] and not release["draft"]
                and release["body"].replace("\r\n", "\n").strip() ==
                NOTES.read_text(encoding="utf-8").strip(), "Review existing release manually")
        print("Matching prerelease already exists")
        return
    output("gh", "release", "create", TAG, "--repo", REPO, "--verify-tag",
           "--prerelease", "--title", f"{FACADE} {TAG}", "--notes-file", str(NOTES))


def main(args):
    validate(metadata()["packages"])
    if args == ["check"]:
        return
    if args == ["readiness"]:
        for name in DEPENDENCIES[FACADE]:
            require(verified(name, output("git", "rev-parse", "HEAD")), f"Missing {name}")
        cargo("publish", "--dry-run", "--locked", "--all-features", "-p", FACADE)
        return
    require(len(args) == 2, "Expected a wave and approved commit")
    wave, sha = args
    guard(sha)
    if wave == "finalize":
        finalize(sha)
        return
    require(wave in WAVES, "Unknown wave")
    pending = plan(wave, sha)
    for name in pending:
        cargo("publish", "--dry-run", "--locked", "--all-features", "-p", name)
    for name in pending:
        guard(sha)
        if not verified(name, sha):
            cargo("publish", "--locked", "--all-features", "-p", name)
            wait_for_index(name, sha)


if __name__ == "__main__":
    main(sys.argv[1:])
