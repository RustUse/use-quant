"""Coordinate an explicitly authorized wave on the approved main commit."""

import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import urllib.request
from pathlib import Path

from check import cargo, metadata, published_consumers
from provenance import (CHILDREN, FACADE, PLAN, PUBLISHED, VERSIONS, additions,
                        load_plan, pin_for, require)

REPO = "RustUse/use-quant"
VERSION = VERSIONS[FACADE]
TAG = f"v{VERSION}"
NOTES = Path(f".github/release-notes/{TAG}.md")
DEPENDENCIES = {
    "use-bar": {"use-market-price"},
    "use-tick": {"use-market-price"},
    "use-price-series": {"use-market-price", "use-return"},
    FACADE: set(CHILDREN),
}
WAVES = {
    "independent": tuple(n for n in CHILDREN if n not in DEPENDENCIES),
    "dependent": tuple(n for n in CHILDREN if n in DEPENDENCIES),
    "facade": (FACADE,),
}


def validate(packages):
    require({p["name"]: p["version"] for p in packages} == VERSIONS
            and len(packages) == len(VERSIONS), "Unexpected release inventory")
    for p in packages:
        name = p["name"]
        require(p["version"].startswith("0.2."), "Version outside approved 0.2 series")
        require(p["publish"] is None, f"{name} has a publishing restriction")
        deps = p["dependencies"]
        if name == FACADE:
            features = {c.removeprefix("use-"): ["dep:" + c] for c in CHILDREN}
            for child in CHILDREN:
                features[child[4:]].extend(sorted(dep[4:] for dep in DEPENDENCIES.get(child, ())))
            expected = {**features, "default": [], "full": sorted(features)}
            actual = {k: sorted(v) for k, v in p["features"].items()}
            require(actual == expected, "Unexpected facade features")
        require(len(deps) == len(DEPENDENCIES.get(name, set())), "Unexpected dependency count")
        require({d["name"] for d in deps} == DEPENDENCIES.get(name, set()),
                f"Review dependency wave for {name}")
        for d in deps:
            require(d["kind"] is None and d["target"] is None and d["rename"] is None
                    and d["req"] == "^" + VERSIONS[d["name"]] and d["optional"] == (name == FACADE)
                    and d["uses_default_features"] and not d["features"]
                    and d["source"] is None and d.get("path")
                    and Path(d["path"]).resolve() == Path("crates", d["name"]).resolve(),
                    f'Unapproved dependency {name} -> {d["name"]}')
    notes = NOTES.read_text(encoding="utf-8")
    require(notes.startswith(f"# {FACADE} {VERSION}\n") and notes.strip().count("\n") > 1
            and [line for line in notes.splitlines() if line.startswith("- `use-")]
            == [f"- `{n} {VERSIONS[n]}`" for n in sorted(VERSIONS)],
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


def payload(archive):
    """Compare packaged files, including Cargo's normalized manifest, across commits."""
    files = {}
    for item in archive:
        require(item.isfile() and item.name not in files, f"Invalid archive entry: {item.name}")
        if item.name.split("/", 1)[-1] != ".cargo_vcs_info.json":
            files[item.name] = archive.extractfile(item).read()
    return files


def check_reuse(name, prefix, archive):
    # Reused children must be the same packages that were tested locally.
    with tempfile.TemporaryDirectory() as tmp:
        # A clean runner must resolve registry dependencies for bar and tick.
        cargo("package", "--locked", "--no-verify", "-p", name, "--target-dir", tmp)
        with tarfile.open(Path(tmp, "package", f"{prefix}.crate")) as local:
            require(payload(local) == payload(archive), f"Changed child needs a new version: {name}")


def verified(name, sha, *, compare=False, version=None):
    """Only an index with a known prior release can establish absence."""
    version = version or VERSIONS[name]
    pin = PUBLISHED[name].get(version)
    records = [json.loads(line) for line in fetch(
        f"https://index.crates.io/us/e-/{name}").splitlines()]
    require(any(r["vers"] == "0.1.0" for r in records)
            and all(r["name"] == name for r in records), f"Invalid index for {name}")
    matches = [r for r in records if r["vers"] == version]
    if not matches:
        require(pin is None, f"Missing pinned publication: {name} {version}")
        return None
    require(len(matches) == 1 and matches[0]["yanked"] is False, f"Unavailable {name} {version}")
    if pin:
        require(matches[0]["cksum"] == pin["sha256"], f"Pinned checksum changed for {name} {version}")
        sha = pin["commit"]
    prefix = f"{name}-{version}"
    data = fetch(f"https://static.crates.io/crates/{name}/{prefix}.crate")
    digest = hashlib.sha256(data).hexdigest()
    require(digest == matches[0]["cksum"], f"Checksum mismatch for {prefix}")
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for file in (".cargo_vcs_info.json", "Cargo.toml"):
            path = f"{prefix}/{file}"
            members = [m for m in archive if m.name == path]
            require(len(members) == 1 and members[0].isfile(), f"Invalid {path}")
        manifest = tomllib.load(archive.extractfile(f"{prefix}/Cargo.toml"))["package"]
        require((manifest["name"], manifest["version"]) == (name, version),
                f"Unexpected package identity for {prefix}")
        info = json.load(archive.extractfile(f"{prefix}/.cargo_vcs_info.json"))
        require(info["git"]["sha1"] == sha and info["git"].get("dirty", False) is False
                and info["path_in_vcs"] == ("" if name == FACADE else f"crates/{name}"),
                f"Conflicting source for {prefix}")
        if compare and pin and name != FACADE:
            check_reuse(name, prefix, archive)
    print(f"Verified {prefix} {digest} at {sha}", flush=True)
    return digest


def plan(wave, sha, *, tagged=False):
    """Inspect every target before selecting work for the requested wave."""
    require(wave in (*WAVES, "verify", "finalize"), "Unknown wave")
    # A closed release is audited against its archives. For a new release also
    # compare reused child packages before granting any publishing permissions.
    compare = wave == "verify" and any(not pin_for(n) for n in VERSIONS)
    missing = {name for name in VERSIONS if not verified(name, sha, compare=compare)}
    require(not (tagged and missing), "Tag already exists with missing packages")
    if wave == "verify":
        return sorted(missing)
    return pending_for_wave(wave, missing)


def pending_for_wave(wave, missing):
    if wave in ("independent", "dependent"):
        require(any(not pin_for(n) for n in WAVES[wave]), "Whole wave is historical")
    else:
        require(not pin_for(FACADE), "Historical facade is read-only")
    for group, names in WAVES.items():
        if group == wave:
            return [name for name in names if name in missing]
        for name in names:
            require(name not in missing, f"Missing prerequisite {name}")
    return []  # Finalization requires all three waves.


def wait_for_index(name, sha):
    for attempt in range(12):
        if verified(name, sha):
            return
        if attempt < 11:
            time.sleep(10)
    raise TimeoutError(f"Check registry propagation before retrying {name}")


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def check_history(base):
    require(len(base) == 40 and all(c in "0123456789abcdef" for c in base), "Invalid PR base")
    if output("git", "ls-tree", "--name-only", base, "--", str(PLAN)):
        targets, previous = load_plan(tomllib.loads(output("git", "show", f"{base}:{PLAN}")))
        for name, version in targets.items():
            require(VERSIONS[name] == version or version in previous[name],
                    f"Record the publication before advancing {name}")
        for name, version in additions(previous, PUBLISHED):
            require(version == targets[name], f"Unexpected historical version for {name}")
            verified(name, PUBLISHED[name][version]["commit"], version=version)
    else:
        # Only the migration PR can seed the twelve original identities.
        origin = output("git", "rev-parse", "refs/tags/v0.2.0-beta.1^{commit}")
        require(origin == "b57a841a520dee5d83916a90512be8338c1c3f1f", "Unexpected beta.1 tag")
        for name, history in PUBLISHED.items():
            version = "0.2.0-beta.1" if name == FACADE else "0.2.0"
            require(set(history) == {version} and history[version]["commit"] == origin,
                    f"Invalid initial history for {name}")
            verified(name, origin, version=version, compare=bool(pin_for(name)) and name != FACADE)


def guard(sha):
    require(len(sha) == 40 and all(c in "0123456789abcdef" for c in sha), "Invalid approved SHA")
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
    facade = pin_for(FACADE)
    if facade:
        require(tag == facade["commit"], "Missing or conflicting historical tag")
    else:
        require(tag is None or tag == sha, "Existing tag points elsewhere")
    require(not output("git", "status", "--porcelain"), "Dirty checkout")
    return tag


def matching_release(tag):
    """Check all pages, including drafts visible to the finalization token."""
    listing = output("gh", "api", "--paginate", "--jq", "@json", f"repos/{REPO}/releases")
    pages = [json.loads(page) for page in listing.splitlines()]
    require(pages and all(isinstance(p, list) for p in pages),
            "Invalid release listing")
    matches = [release for page in pages for release in page if release["tag_name"] == TAG]
    if not matches:
        require(not pin_for(FACADE), "Missing historical prerelease")
        return False
    require(len(matches) == 1 and tag is not None, "Ambiguous or untagged release")
    release = matches[0]
    require(release["prerelease"] is True and release["draft"] is False
            and release["name"] == f"{FACADE} {TAG}"
            and (release["body"] or "").replace("\r\n", "\n").strip() ==
            NOTES.read_text(encoding="utf-8").strip(), "Review existing release manually")
    return True


def finalize(sha):
    require(not pin_for(FACADE), "Cannot finalize a historical facade")
    plan("finalize", sha)
    tag = guard(sha)
    if matching_release(tag):
        print("Matching prerelease already exists")
        return
    if tag is None:
        output("gh", "api", "--method", "POST", f"repos/{REPO}/git/refs",
               "-f", f"ref=refs/tags/{TAG}", "-f", f"sha={sha}")
    require(guard(sha) == sha, "Tag verification failed")
    # Another operator may have completed the release during tag creation.
    if not matching_release(sha):
        output("gh", "release", "create", TAG, "--repo", REPO, "--verify-tag",
               "--prerelease", "--title", f"{FACADE} {TAG}", "--notes-file", str(NOTES))


def preflight(requested, missing):
    """Reject ineligible waves before the workflow grants any write permissions."""
    require(requested in (*WAVES, "verify", "finalize"), "Unknown wave")
    if requested != "verify":
        pending_for_wave(requested, set(missing))

    # Consumers run without a publishing credential or a writable GitHub token.
    if requested == "finalize" or (requested == "verify" and not missing):
        return "before"
    if requested in WAVES:
        return "after"
    return "defer"


def main(args):
    validate(metadata()["packages"])
    if args == ["check"]:
        return
    if len(args) == 2 and args[0] == "check-history":
        check_history(args[1])
        return
    if args == ["consumers"] or (args == ["readiness"] and pin_for(FACADE)):
        args = ["consumers", "facade"]
    if len(args) == 2 and args[0] == "consumers":
        sha = output("git", "rev-parse", "HEAD")
        wave = args[1]
        require(wave in WAVES, "Invalid consumer wave")
        names = set()
        for group, members in WAVES.items():
            names.update(members)
            if group == wave:
                break
        digests = {name: verified(name, sha) for name in names}
        require(all(digests.values()), "Missing consumer prerequisite")
        published_consumers(VERSIONS, digests)
        return
    if args == ["readiness"]:
        sha = output("git", "rev-parse", "HEAD")
        for name in CHILDREN:
            require(verified(name, sha, compare=True), f"Missing {name}")
        cargo("publish", "--dry-run", "--locked", "--all-features", "-p", FACADE)
        return
    require(len(args) == 2 or (len(args) == 3 and args[0] == "verify"),
            "Expected a wave and approved commit")
    wave, sha = args[:2]
    tag = guard(sha)
    if wave == "finalize":
        finalize(sha)
        return
    matching_release(tag)
    # A prior facade tag does not close a later, child-only release.
    historical = pin_for(FACADE) is not None
    pending = plan(wave, sha, tagged=tag is not None and not historical)
    if wave == "verify":
        if len(args) == 3:
            stage = preflight(args[2], pending)
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as result:
                print(f"consumers={stage}", file=result)
        print("Unpublished targets:", ", ".join(pending) or "none")
        return
    for name in pending:
        cargo("publish", "--dry-run", "--locked", "--all-features", "-p", name)
    for name in pending:
        current_tag = guard(sha)
        if not verified(name, sha):
            require(current_tag is None or historical, "Tag appeared before publication")
            cargo("publish", "--locked", "--all-features", "-p", name)
            wait_for_index(name, sha)


if __name__ == "__main__":
    main(sys.argv[1:])
