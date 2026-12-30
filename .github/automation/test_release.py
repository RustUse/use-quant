import hashlib
import io
import json
import tarfile
import unittest
from unittest.mock import call, patch

import release as r

SHA = "a" * 40


class ReleaseTests(unittest.TestCase):
    def test_inventory_is_exact_and_order_independent(self):
        packages = r.metadata()["packages"][::-1]
        r.validate(packages)
        with self.assertRaises(ValueError):
            r.validate(packages[1:])
        for version in ("0.3.0", "0.3.0-alpha.1", "0.2.1"):
            with self.assertRaises(ValueError):
                r.validate([dict(packages[0], version=version), *packages[1:]])

    def test_unexpected_dependency_fails(self):
        packages = r.metadata()["packages"]
        next(p for p in packages if p["name"] == "use-bar")["dependencies"].clear()
        with self.assertRaises(ValueError):
            r.validate(packages)

    def test_partial_wave_and_missing_prerequisite(self):
        with patch.object(r, "verified", side_effect=lambda n, sha: n != "use-tick"):
            self.assertEqual(r.plan("dependent", SHA), ["use-tick"])
            with self.assertRaises(ValueError):
                r.plan("facade", SHA)
            with self.assertRaises(ValueError):
                r.plan("finalize", SHA)

    def test_immutable_archive_identity(self):
        name = "use-return"
        data = io.BytesIO()
        info = json.dumps({"git": {"sha1": SHA}, "path_in_vcs": "crates/use-return"}).encode()
        with tarfile.open(fileobj=data, mode="w:gz") as archive:
            member = tarfile.TarInfo("use-return-0.2.0/.cargo_vcs_info.json")
            member.size = len(info)
            archive.addfile(member, io.BytesIO(info))
        raw = data.getvalue()
        prior = json.dumps({"vers": "0.1.0", "name": name}).encode()
        current = dict(vers=r.CHILD, name=name, yanked=False, cksum=hashlib.sha256(raw).hexdigest())
        with patch.object(r, "fetch", return_value=prior):
            self.assertFalse(r.verified(name, SHA))
        for change, sha in [({}, SHA), ({"cksum": "wrong"}, SHA), ({"yanked": True}, SHA),
                            ({}, "b" * 40)]:
            index = prior + b"\n" + json.dumps(current | change).encode()
            with patch.object(r, "fetch", side_effect=[index, raw]):
                if change or sha != SHA:
                    with self.assertRaises(ValueError):
                        r.verified(name, sha)
                else:
                    self.assertTrue(r.verified(name, sha))

    def test_retry_only_uploads_missing_packages(self):
        with (patch.object(r, "guard"), patch.object(r, "cargo") as cargo,
              patch.object(r, "verified", side_effect=lambda n, sha: n != "use-bar"),
              patch.object(r, "wait_for_index") as wait):
            r.main(["dependent", SHA])
            self.assertEqual(cargo.call_args_list, [
                call("publish", "--dry-run", "--locked", "--all-features", "-p", "use-bar"),
                call("publish", "--locked", "--all-features", "-p", "use-bar")])
            wait.assert_called_once_with("use-bar", SHA)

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

    def test_finalization_is_idempotent(self):
        release = json.dumps(dict(prerelease=True, draft=False, body=r.NOTES.read_text()))
        with (patch.object(r, "guard", return_value=SHA), patch.object(r, "verified", return_value=True),
              patch.object(r, "output", return_value=release) as output):
            r.finalize(SHA)
            self.assertEqual(output.call_count, 1)
            self.assertIn("--paginate", output.call_args.args)
