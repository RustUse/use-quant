import copy
import json
import subprocess
import tomllib
import unittest
from unittest.mock import patch

import check
import provenance as p
import release as r

SHA = "a" * 40


class ProvenanceTests(unittest.TestCase):
    def test_plan_and_version_policy(self):
        data = tomllib.loads(p.PLAN.read_text())
        for name, version in (("use-risk", "0.3.0"), ("use-risk", "0.2.1-beta.1"),
                              (p.FACADE, "0.2.0"), (p.FACADE, "0.2.0-beta.0")):
            with self.assertRaises(ValueError):
                p.load_plan(data | {"targets": p.VERSIONS | {name: version}})
        for key in ("targets", "published"):
            broken = copy.deepcopy(data)
            del broken[key]["use-risk"]
            with self.assertRaises(ValueError):
                p.load_plan(broken)

    def test_immutable_history(self):
        for field in ("sha256", "commit", None):
            changed = copy.deepcopy(p.PUBLISHED)
            records = changed["use-risk"]
            version = next(iter(records))
            if field:
                records[version][field] = "b" * len(records[version][field])
            else:
                del records[version]
            with self.assertRaises(ValueError):
                p.additions(p.PUBLISHED, changed)
        with self.assertRaises(ValueError):
            r.check_history("main")

    def test_history_against_base(self):
        plan = p.PLAN.read_text()
        with patch.object(r, "output", side_effect=[str(p.PLAN), plan]), patch.object(r, "verified") as check:
            r.check_history(SHA)
            check.assert_not_called()
        with patch.object(r, "output", side_effect=["", SHA]):
            with self.assertRaisesRegex(ValueError, "beta.1 tag"):
                r.check_history(SHA)

    def test_dependency_minimum_and_feature_closure(self):
        for name in (p.FACADE, "use-price-series"):
            packages = r.metadata()["packages"]
            package = next(pkg for pkg in packages if pkg["name"] == name)
            dep = next(d for d in package["dependencies"] if d["name"] == "use-return")
            dep["req"] = "^0.2.0"
            with self.assertRaises(ValueError):
                r.validate(packages)
        packages = r.metadata()["packages"]
        next(pkg for pkg in packages if pkg["name"] == p.FACADE)["features"]["price-series"].remove("return")
        with self.assertRaises(ValueError):
            r.validate(packages)

    def test_notes_match_all_versions(self):
        packages = r.metadata()["packages"]
        with patch.object(r, "NOTES") as notes:
            for body in ("", f"# {p.FACADE} {r.VERSION}\n", "# wrong\n"):
                notes.read_text.return_value = body
                with self.assertRaises(ValueError):
                    r.validate(packages)
            notes.read_text.side_effect = FileNotFoundError()
            with self.assertRaises(FileNotFoundError):
                r.validate(packages)

    def test_missing_or_conflicting_pin_is_fatal(self):
        name = "use-risk"
        prior = {"name": name, "vers": "0.1.0"}
        current = dict(name=name, vers=p.VERSIONS[name], cksum="wrong", yanked=False)
        for records in ([prior], [prior, current], [prior, current, current]):
            with patch.object(r, "fetch", return_value=b"\n".join(json.dumps(x).encode() for x in records)):
                with self.assertRaises(ValueError):
                    r.verified(name, SHA)

    def test_changed_payload_requires_new_version(self):
        with (patch.object(r, "cargo"), patch.object(r.tarfile, "open"),
              patch.object(r, "payload", side_effect=[{"src": b"a"}, {"src": b"b"}])):
            with self.assertRaisesRegex(ValueError, "Changed child"):
                r.check_reuse("use-risk", "use-risk-0.2.0", None)

    @patch.object(r, "pin_for", new=lambda n: None if n in {
        "use-return", "use-price-series", p.FACADE} else p.pin_for(n))
    def test_preflight_and_recovery(self):
        missing = {"use-return", "use-price-series", p.FACADE}
        self.assertEqual(r.preflight("verify", missing), "defer")
        for wave in ("independent", "dependent", "facade"):
            self.assertEqual(r.preflight(wave, missing), "after")
            with self.assertRaises(ValueError):
                r.preflight("finalize", missing)
            missing.difference_update(r.WAVES[wave])
            self.assertEqual(r.pending_for_wave(wave, missing), [])
        self.assertEqual(r.preflight("finalize", missing), "before")
        with self.assertRaises(ValueError):
            r.preflight("dependent", {"use-return"})
        with patch.object(r, "verified", return_value=None), self.assertRaises(ValueError):
            r.plan("verify", SHA, tagged=True)
        with self.assertRaises(ValueError):
            r.guard("bad")

    @patch.object(r, "pin_for", new=lambda n: None if n in {
        "use-return", "use-price-series", p.FACADE} else p.pin_for(n))
    def test_tag_appearing_during_dry_run_stops_upload(self):
        with (patch.object(r, "guard", side_effect=[None, SHA]), patch.object(r, "cargo") as cargo,
              patch.object(r, "output", return_value="[]"),
              patch.object(r, "verified", side_effect=lambda n, *a, **kw: r.pin_for(n))):
            with self.assertRaisesRegex(ValueError, "Tag appeared"):
                r.main(["independent", SHA])
            self.assertEqual(cargo.call_count, 1)
            self.assertIn("--dry-run", cargo.call_args.args)

    def test_registry_graph_and_consumer_failure(self):
        name = "use-return"
        digest = "a" * 64
        package = dict(name=name, version=p.VERSIONS[name], checksum=digest,
                       source="registry+https://github.com/rust-lang/crates.io-index")
        for change in ({"source": None}, {"checksum": "wrong"}, {"version": "0.1.0"}):
            with self.assertRaises(ValueError):
                check.check_registry_lock([{"name": "consumer"}, package | change],
                                          {name}, p.VERSIONS, {name: digest})
        with (patch.object(r, "output", return_value=SHA), patch.object(r, "verified", return_value=digest),
              patch.object(r, "published_consumers", side_effect=subprocess.CalledProcessError(1, "cargo"))):
            with self.assertRaises(subprocess.CalledProcessError):
                r.main(["consumers"])
        with (patch.object(r, "output", return_value=SHA), patch.object(r, "verified", return_value=None),
              patch.object(r, "published_consumers") as run):
            with self.assertRaises(ValueError):
                r.main(["consumers"])
            run.assert_not_called()

    def test_closed_inventory_is_read_only(self):
        with patch.object(r, "pin_for", return_value={"commit": SHA}):
            self.assertEqual(r.preflight("verify", []), "before")
            for wave in (*r.WAVES, "finalize"):
                with self.subTest(wave=wave), self.assertRaises(ValueError):
                    r.preflight(wave, [])
            with patch.object(r, "output", return_value="[]"), self.assertRaises(ValueError):
                r.matching_release(SHA)

    def test_initial_history_checks_all_archives_and_only_compares_reused_children(self):
        origin = "b57a841a520dee5d83916a90512be8338c1c3f1f"
        history = {name: {"0.2.0-beta.1" if name == p.FACADE else "0.2.0": {"commit": origin}}
                   for name in p.VERSIONS}
        with (patch.object(r, "output", side_effect=["", origin]),
              patch.dict(p.PUBLISHED, history), patch.object(r, "verified") as verify):
            r.check_history(SHA)
            self.assertEqual(len(verify.call_args_list), 12)
            for call in verify.call_args_list:
                name, commit = call.args
                self.assertEqual(commit, origin)
                self.assertIn(call.kwargs["version"], history[name])
                self.assertEqual(call.kwargs["compare"], name != p.FACADE and bool(p.pin_for(name)))

    def test_registry_consumers_are_scoped_to_completed_waves(self):
        for wave, count in (("independent", 8), ("dependent", 11), ("facade", 12)):
            with (patch.object(r, "output", return_value=SHA),
                  patch.object(r, "verified", return_value="a" * 64),
                  patch.object(r, "published_consumers") as run):
                r.main(["consumers", wave])
                versions, digests = run.call_args.args
                self.assertEqual(versions, p.VERSIONS)
                self.assertEqual(len(digests), count)
                self.assertIn("use-return", digests)
                self.assertEqual("use-price-series" in digests, wave != "independent")
                self.assertEqual(p.FACADE in digests, wave == "facade")

    def test_record_new_upload_only_after_archive_verification(self):
        name = "use-return"
        version = p.VERSIONS[name]
        previous = copy.deepcopy(p.PUBLISHED)
        previous[name].pop(version, None)
        record = {"commit": SHA, "sha256": "b" * 64}
        with (patch.dict(p.PUBLISHED[name], {version: record}),
              patch.object(r, "output", side_effect=[str(p.PLAN), ""]),
              patch.object(r, "load_plan", return_value=(p.VERSIONS, previous)),
              patch.object(r, "verified", side_effect=ValueError("wrong archive")) as verify):
            with self.assertRaisesRegex(ValueError, "wrong archive"):
                r.check_history(SHA[:39] + "b")
            verify.assert_called_once_with(name, SHA, version=version)
