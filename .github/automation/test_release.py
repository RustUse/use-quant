import hashlib
import io
import json
import tarfile
import unittest
from unittest.mock import call, patch

import release as r

SHA = "a" * 40
RELEASE = dict(tag_name=r.TAG, name=f"{r.FACADE} {r.TAG}", prerelease=True,
               draft=False, body=r.NOTES.read_text(encoding="utf-8"))
LIST = call("gh", "api", "--paginate", "--jq", "@json", f"repos/{r.REPO}/releases")


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        # Keep the candidate simulation valid when the release is recorded.
        for name in ("use-return", "use-price-series", r.FACADE):
            records = r.PUBLISHED[name]
            self.enterContext(patch.dict(records))
            records.pop(r.VERSIONS[name], None)

    def test_inventory_is_exact_and_order_independent(self):
        packages = r.metadata()["packages"][::-1]
        r.validate(packages)
        with self.assertRaises(ValueError):
            r.validate(packages[1:])
        for version in ("0.3.0", "0.3.0-alpha.1", "0.2.99"):
            with self.assertRaises(ValueError):
                r.validate([dict(packages[0], version=version), *packages[1:]])

    def test_unexpected_dependency_fails(self):
        packages = r.metadata()["packages"]
        next(p for p in packages if p["name"] == "use-price-series")["dependencies"].clear()
        with self.assertRaises(ValueError):
            r.validate(packages)

    def test_partial_wave_and_missing_prerequisite(self):
        with patch.object(r, "verified", side_effect=lambda n, sha, **kw: n != "use-price-series"):
            self.assertEqual(r.plan("dependent", SHA), ["use-price-series"])
            with self.assertRaises(ValueError):
                r.plan("facade", SHA)
            with self.assertRaises(ValueError):
                r.plan("finalize", SHA)

    def test_immutable_archive_identity(self):
        name = "use-return"
        data = io.BytesIO()
        info = json.dumps({"git": {"sha1": SHA}, "path_in_vcs": "crates/use-return"}).encode()
        with tarfile.open(fileobj=data, mode="w:gz") as archive:
            prefix = f"{name}-{r.VERSIONS[name]}"
            manifest = f'[package]\nname="{name}"\nversion="{r.VERSIONS[name]}"'.encode()
            member = tarfile.TarInfo(f"{prefix}/Cargo.toml")
            member.size = len(manifest)
            archive.addfile(member, io.BytesIO(manifest))
            member = tarfile.TarInfo(f"{prefix}/.cargo_vcs_info.json")
            member.size = len(info)
            archive.addfile(member, io.BytesIO(info))
        raw = data.getvalue()
        prior = json.dumps({"vers": "0.1.0", "name": name}).encode()
        current = dict(vers=r.VERSIONS[name], name=name, yanked=False, cksum=hashlib.sha256(raw).hexdigest())
        with patch.object(r, "fetch", return_value=prior):
            self.assertFalse(r.verified(name, SHA))
        for change, sha in [({}, SHA), ({"cksum": "wrong"}, SHA), ({"yanked": True}, SHA),
                            ({}, "b" * 40)]:
            index = prior + b"\n" + json.dumps(current | change).encode()
            with patch.object(r, "fetch", side_effect=[index, raw]), patch("builtins.print"):
                if change or sha != SHA:
                    with self.assertRaises(ValueError):
                        r.verified(name, sha)
                else:
                    self.assertTrue(r.verified(name, sha))

    def test_retry_only_uploads_missing_packages(self):
        with (patch.object(r, "guard", return_value=None), patch.object(r, "cargo") as cargo,
              patch.object(r, "output", return_value="[]"),
              patch.object(r, "verified", side_effect=lambda n, sha, **kw: n != "use-price-series"),
              patch.object(r, "wait_for_index") as wait):
            r.main(["dependent", SHA])
            self.assertEqual(cargo.call_args_list, [
                call("publish", "--dry-run", "--locked", "--all-features", "-p", "use-price-series"),
                call("publish", "--locked", "--all-features", "-p", "use-price-series")])
            wait.assert_called_once_with("use-price-series", SHA)

    def test_guard_rejects_push_moved_main_and_tag_conflicts(self):
        env = dict(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REPOSITORY=r.REPO,
                   GITHUB_REF="refs/heads/main", GITHUB_SHA=SHA)
        with patch.dict(r.os.environ, env | {"GITHUB_EVENT_NAME": "push"}):
            with self.assertRaises(ValueError):
                r.guard(SHA)
        for refs in ["other refs/heads/main", f"{SHA} refs/heads/main\nother refs/tags/{r.TAG}"]:
            with patch.dict(r.os.environ, env), patch.object(r, "output", side_effect=[SHA, refs]):
                with self.assertRaises(ValueError):
                    r.guard(SHA)

    def test_check_all_targets_before_selecting_the_first_wave(self):
        with patch.object(r, "verified", side_effect=lambda n, *a, **kw: r.pin_for(n)) as check:
            self.assertEqual(r.plan("independent", SHA), ["use-return"])
            self.assertCountEqual(check.call_args_list, [call(n, SHA, compare=False) for n in r.VERSIONS])

    def test_later_conflict_blocks_even_the_first_dry_run(self):
        def conflict(name, sha, **kw):
            if name == r.FACADE:
                raise ValueError("conflicting source")
            return False

        with (patch.object(r, "guard", return_value=None), patch.object(r, "cargo") as cargo,
              patch.object(r, "output", return_value="[]") as output,
              patch.object(r, "verified", side_effect=conflict)):
            for wave in ("verify", "independent", "dependent"):
                with self.assertRaisesRegex(ValueError, "conflicting source"):
                    r.main([wave, SHA])
            cargo.assert_not_called()
            self.assertEqual(output.call_args_list, [LIST] * 3)

    def test_verify_only_reads(self):
        with (patch.object(r, "guard", return_value=None), patch.object(r, "cargo") as cargo,
              patch.object(r, "output", return_value="[]") as output,
              patch.object(r, "verified", side_effect=lambda n, *a, **kw: r.pin_for(n)) as check):
            r.main(["verify", SHA])
            cargo.assert_not_called()
            self.assertEqual(output.call_args_list, [LIST])
            self.assertEqual(check.call_count, len(r.VERSIONS))

    def test_incomplete_release_listing_blocks_tag_creation(self):
        for listing in ("", "null", "truncated"):
            with (self.subTest(listing=listing), patch.object(r, "guard", return_value=None),
                  patch.object(r, "verified", return_value=True),
                  patch.object(r, "output", return_value=listing) as output):
                with self.assertRaises(ValueError):
                    r.finalize(SHA)
                self.assertEqual(output.call_args_list, [LIST])

    def test_release_conflict_precedes_tag_creation(self):
        for tag, records in [(None, [RELEASE | {"draft": True}]), (None, [RELEASE]),
                             (SHA, [RELEASE | {"body": "different"}]),
                             (SHA, [RELEASE | {"prerelease": False}]),
                             (SHA, [RELEASE, RELEASE])]:
            pages = json.dumps([{"tag_name": "other"}]) + "\n" + json.dumps(records)
            with (self.subTest(tag=tag, records=records), patch.object(r, "guard", return_value=tag),
                  patch.object(r, "verified", return_value=True),
                  patch.object(r, "output", return_value=pages) as output):
                with self.assertRaises(ValueError):
                    r.finalize(SHA)
                self.assertEqual(output.call_args_list, [LIST])

    def test_finalization_is_idempotent(self):
        pages = json.dumps([RELEASE])
        with (patch.object(r, "guard", return_value=SHA), patch.object(r, "verified", return_value=True),
              patch.object(r, "output", return_value=pages) as output):
            r.finalize(SHA)
            self.assertEqual(output.call_args_list, [LIST])

    def test_creation_and_resume_recheck_releases_before_posting(self):
        for tag in (None, SHA):
            replies = ["[]"] + (["tag created"] if not tag else []) + ["[]", "created"]
            with (patch.object(r, "guard", side_effect=[tag, SHA]),
                  patch.object(r, "verified", return_value=True),
                  patch.object(r, "output", side_effect=replies) as output):
                r.finalize(SHA)
                calls = output.call_args_list
                self.assertEqual(calls[0], LIST)
                if tag is None:
                    self.assertIn("POST", calls[1].args)
                self.assertEqual(calls[-2], LIST)
                self.assertEqual(calls[-1].args[:4], ("gh", "release", "create", r.TAG))
                self.assertIn("--verify-tag", calls[-1].args)

    def test_conflict_appearing_after_tag_blocks_release(self):
        replies = ["[]", "tag created", json.dumps([RELEASE | {"draft": True}])]
        with (patch.object(r, "guard", side_effect=[None, SHA]),
              patch.object(r, "verified", return_value=True),
              patch.object(r, "output", side_effect=replies) as output):
            with self.assertRaises(ValueError):
                r.finalize(SHA)
            self.assertEqual(output.call_args_list[-1], LIST)
