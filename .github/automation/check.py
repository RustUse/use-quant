"""Read-only checks and Cargo rehearsals. Run from the workspace root."""

import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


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

    # Compile outside the workspace so feature unification cannot hide imports.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Cargo.toml").write_text(
            '[package]\nname = "consumer"\nversion = "0.0.0"\nedition = "2024"\n'
            '[dependencies.use-quant]\nfeatures = ["price-series"]\n'
            f'path = {json.dumps(str(Path.cwd()))}\n', encoding="utf-8")
        (root / "src/main.rs").write_text(
            "use use_quant::prelude::{LogReturn, MarketPrice, PricePoint, PriceSeries, SimpleReturn};\n"
            "fn main() {\n"
            "    let p = PricePoint::new(MarketPrice::new(1.0).unwrap());\n"
            "    let s = PriceSeries::from_points([p.clone(), p]);\n"
            "    let r: Vec<SimpleReturn> = s.adjacent_simple_returns().unwrap();\n"
            "    assert_eq!(r[0].value(), 0.0);\n"
            "    let logs: Vec<LogReturn> = s.adjacent_log_returns().unwrap();\n"
            "    assert_eq!(logs[0].value(), 0.0);\n}\n", encoding="utf-8")
        cargo("run", "--offline", "--manifest-path", str(root / "Cargo.toml"))


def archives(data):
    for doc in ("CONTRIBUTING", "GOVERNANCE", "MAINTAINERS", "RELEASE", "RELEASING"):
        if not Path(f"{doc}.md").read_text(encoding="utf-8").strip():
            raise ValueError(f"Empty {doc}.md")
    cargo("package", "--workspace", "--locked", "--all-features")
    for pkg in data["packages"]:
        prefix = f'{pkg["name"]}-{pkg["version"]}'
        path = Path(data["target_directory"]) / "package" / (prefix + ".crate")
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
                if not package["dependencies"]:
                    cargo("publish", "--dry-run", "--locked", "-p", name)
        case _:
            raise SystemExit("Expected consumers, packages or independent")
