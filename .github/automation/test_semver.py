import unittest

from check_semver import require_coverage


def result(name, version, checks):
    return (
        f"    Checking {name} v{version} -> v{version} (assume patch change)\n"
        f"     Checked [   0.010s] {checks} checks: {checks} pass, 44 skip\n"
    )


class SemVerCoverageTests(unittest.TestCase):
    packages = {"use-quant", "use-risk"}
    facade = result("use-quant", "0.2.0-beta.1", 235)
    child = result("use-risk", "0.2.0", 235)

    def test_all_members_checked(self):
        require_coverage(self.child + self.facade, self.packages)

    def test_repeated_facade_cannot_mask_missing_child(self):
        with self.assertRaisesRegex(ValueError, "use-risk"):
            require_coverage(self.facade * 2, self.packages)

    def test_all_skipped_facade_is_not_coverage(self):
        skipped = (
            "    Checking use-quant v0.2.0-beta.1 -> v0.2.0-beta.1 (no change; assume major)\n"
            "     Checked [   0.000s] 0 checks: 0 pass, 279 skip\n"
        )
        with self.assertRaisesRegex(ValueError, "use-quant"):
            require_coverage(skipped + self.child, self.packages)
