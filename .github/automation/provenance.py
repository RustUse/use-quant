"""Reviewed release targets and immutable crates.io archive identities."""

import re
import tomllib
from pathlib import Path

FACADE = "use-quant"
CHILDREN = (
    "use-bar", "use-drawdown", "use-factor", "use-market-price", "use-portfolio-weight",
    "use-price-series", "use-return", "use-risk", "use-signal-score", "use-tick", "use-volatility",
)
PLAN = Path(".github/release-plan.toml")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def version_key(name, version):
    # The coordinated release workflow creates beta prereleases in the 0.2 series.
    pattern = r"0\.2\.(0|[1-9][0-9]*)"
    if name == FACADE:
        pattern += r"-beta\.([1-9][0-9]*)"
    match = re.fullmatch(pattern, version)
    require(match, f"Invalid release version for {name}: {version}")
    return tuple(map(int, match.groups()))


def load_plan(data):
    names = {FACADE, *CHILDREN}
    require(set(data) == {"targets", "published"}, "Unexpected release plan fields")
    targets, published = data["targets"], data["published"]
    require(set(targets) == set(published) == names, "Incomplete release plan")
    for name, version in targets.items():
        target = version_key(name, version)
        history = published[name]
        require(history, f"Missing publication history for {name}")
        for prior, pin in history.items():
            require(version_key(name, prior) <= target, f"Version rollback for {name}")
            require(set(pin) == {"commit", "sha256"}
                    and re.fullmatch("[0-9a-f]{40}", pin["commit"])
                    and re.fullmatch("[0-9a-f]{64}", pin["sha256"]),
                    f"Invalid publication record for {name} {prior}")
    return targets, published


VERSIONS, PUBLISHED = load_plan(tomllib.loads(PLAN.read_text(encoding="utf-8")))


def pin_for(name):
    return PUBLISHED[name].get(VERSIONS[name])


def additions(previous, current):
    """The PR may add records. An existing identity must never change."""
    for name, records in previous.items():
        for version, record in records.items():
            require(current[name].get(version) == record, f"Immutable record: {name} {version}")
    return [(name, version) for name, records in current.items()
            for version in records if version not in previous.get(name, {})]
