"""Read-only checks and Cargo rehearsals. Run from the workspace root."""

import json
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

from provenance import CHILDREN, FACADE, VERSIONS, pin_for


def cargo(*args):
    subprocess.run(["cargo", *args], check=True)


def metadata():
    return json.loads(subprocess.check_output(
        ["cargo", "metadata", "--no-deps", "--format-version", "1", "--locked"]
    ))


def consumers(packages):
    facade = packages["use-quant"]
    for name in sorted(packages.keys() - {"use-quant"}):
        cargo("test", "--locked", "-p", name)
    features = facade["features"].keys() - {"default", "full"}
    cargo("test", "--locked", "-p", FACADE)
    for feature in sorted(features | {"full"}):
        # A prerequisite test can pass even when the requested feature's own
        # test is missing. Require the named consumer test for each export.
        result = subprocess.run([
            "cargo", "test", "--locked", "-p", "use-quant", "--no-default-features",
            "--features", feature, "--test", "facade", "--", "--format", "pretty",
            "--color", "never",
        ], stdout=subprocess.PIPE, text=True, check=False)
        print(result.stdout, flush=True)
        result.check_returncode()
        lines = result.stdout.splitlines()
        expected = features if feature == "full" else {feature}
        for name in sorted(expected):
            test = "feature_" + name.replace("-", "_")
            if f"test {test} ... ok" not in lines:
                raise ValueError(f"Missing passing facade test {test} for {feature}")
    for target in facade["targets"]:
        if "example" in target["kind"]:
            cargo("run", "--locked", "-p", "use-quant", "--example", target["name"],
                  "--features", ",".join(target["required-features"]))

    external({name: Path(pkg["manifest_path"]).parent for name, pkg in packages.items()})


RETURNS = """
    let simple = SimpleReturn::new(0.05).unwrap();
    let log: LogReturn = simple.to_log().unwrap();
    assert!((log.value() - 1.05_f64.ln()).abs() < 1e-12);
    assert!((log.to_simple().unwrap().value() - 0.05).abs() < 1e-12);
    assert!(SimpleReturn::new(-1.0).unwrap().to_log().is_err());
"""
SERIES = """
    let p = PricePoint::new(MarketPrice::new(1.0).unwrap());
    let q = PricePoint::new(MarketPrice::new(2.0).unwrap());
    let series = PriceSeries::from_points([p.clone(), p, q]);
    let simple = series.adjacent_simple_returns().unwrap();
    assert_eq!(simple[0].value(), 0.0);
    let logs = series.adjacent_log_returns().unwrap();
    assert_eq!(logs[0].value(), 0.0);
    assert!((logs[1].value() - 2_f64.ln()).abs() < 1e-12);
"""


def cases():
    # Direct dependencies, requested facade features, expected closure, program.
    yield ["use-return"], [], {"use-return"}, "use use_return::{SimpleReturn, LogReturn};" + RETURNS
    series = {"use-price-series", "use-market-price", "use-return"}
    yield (["use-price-series", "use-market-price"], [], series,
           "use use_price_series::{PricePoint, PriceSeries}; use use_market_price::MarketPrice;" + SERIES)
    for flags in (None, [], ["return"], ["price-series"], ["return", "price-series"], ["full"]):
        expected = {FACADE}
        body = ""
        if flags:
            body = "use use_quant::prelude::*;" + RETURNS
            expected.add("use-return")
            if flags != ["return"]:
                body += SERIES
                expected.update(series)
            if flags == ["full"]:
                expected.update(CHILDREN)
        yield [FACADE], flags, expected, body


def check_registry_lock(packages, expected, versions, digests):
    registry = "registry+https://github.com/rust-lang/crates.io-index"
    locked = [(p["name"], p["version"], p.get("source"), p.get("checksum"))
              for p in packages if p["name"] != "consumer"]
    required = {(name, versions[name], registry, digests[name]) for name in expected}
    if len(packages) != len(required) + 1 or len(locked) != len(required) or set(locked) != required:
        raise ValueError(f"Unexpected crates.io graph or checksum for {sorted(expected)}")


def published_consumers(versions, digests):
    external(None, versions=versions, digests=digests)


def external(paths, *, packaged=False, versions=VERSIONS, digests=None):
    """Give each consumer a fresh resolver and check the graph before execution."""
    for direct, flags, expected, body in cases():
        if paths is None and not expected.issubset(digests):
            continue  # A later wave supplies the remaining packages.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            lines = ['[package]', 'name = "consumer"', 'version = "0.0.0"', 'edition = "2024"',
                     '[workspace]']
            for name in direct:
                lines.extend([f"[dependencies.{name}]", f'version = "={versions[name]}"'])
                if paths is not None:
                    lines.append(f"path = {json.dumps(str(paths[name]))}")
                if name == FACADE and flags is not None:
                    lines.extend(["default-features = false", f"features = {json.dumps(flags)}"])
            if packaged:
                lines.append("[patch.crates-io]")
                for name in sorted(expected - {FACADE}):
                    lines.append(f"{name} = {{ path = {json.dumps(str(paths[name]))} }}")
            (root / "Cargo.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
            # Even the empty facade must expose its prelude module.
            imports = "pub use use_quant::prelude;\n" if FACADE in direct else ""
            program = imports + "fn main() { " + body + " }\n"
            (root / "src/main.rs").write_text(program, encoding="utf-8")
            if paths is None:
                subprocess.run(["cargo", "generate-lockfile"], cwd=root, check=True)
                lock = tomllib.loads((root / "Cargo.lock").read_text(encoding="utf-8"))
                check_registry_lock(lock["package"], expected, versions, digests)
                subprocess.run(["cargo", "fetch", "--locked"], cwd=root, check=True)
            else:
                graph = json.loads(subprocess.check_output(
                    ["cargo", "metadata", "--offline", "--format-version", "1"], cwd=root))
                resolved = [(p["name"], Path(p["manifest_path"]).parent.resolve(), p["version"])
                            for p in graph["packages"] if p["name"] != "consumer"]
                required = {(n, paths[n].resolve(), versions[n]) for n in expected}
                if set(resolved) != required or len(resolved) != len(required):
                    raise ValueError(f"Expected {required}, resolved {resolved}")
            subprocess.run(["cargo", "run", "--frozen"], cwd=root, check=True)
            print(f"Verified {direct} features={flags} with {sorted(expected)}")


def archives(data):
    for doc in ("CONTRIBUTING", "GOVERNANCE", "MAINTAINERS", "RELEASE", "RELEASING"):
        if not Path(f"{doc}.md").read_text(encoding="utf-8").strip():
            raise ValueError(f"Empty {doc}.md")
    cargo("package", "--workspace", "--locked", "--all-features")
    unpacked = {}
    for pkg in data["packages"]:
        prefix = f'{pkg["name"]}-{pkg["version"]}'
        path = Path(data["target_directory"]) / "package" / (prefix + ".crate")
        unpacked[pkg["name"]] = path.parent / prefix
        with tarfile.open(path) as archive:
            for name in ("LICENSE-MIT", "LICENSE-APACHE", "README.md", "src/lib.rs",
                         "Cargo.toml.orig"):
                content = archive.extractfile(f"{prefix}/{name}").read()
                if not content or (name.startswith("LICENSE") and content != Path(name).read_bytes()):
                    raise ValueError(f"{prefix} has invalid {name}")
            if pkg["name"] == "use-quant":
                for name in ("src/prelude.rs", "CHANGELOG.md", "tests/facade.rs"):
                    archive.getmember(f"{prefix}/{name}")
                if any(n.startswith(f"{prefix}/crates/") for n in archive.getnames()):
                    raise ValueError("Facade contains nested packages")
    external(unpacked, packaged=True)


if __name__ == "__main__":
    data = metadata()
    packages = {p["name"]: p for p in data["packages"]}
    match sys.argv[1:]:
        case ["consumers"]:
            consumers(packages)
        case ["packages"]:
            archives(data)
        case ["independent"]:
            for name, package in packages.items():
                if not package["dependencies"] and not pin_for(name):
                    cargo("publish", "--dry-run", "--locked", "-p", name)
        case _:
            raise SystemExit("Expected consumers, packages or independent")
