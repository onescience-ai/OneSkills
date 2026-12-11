import json
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from hpc_package import PRIMITIVES, resolve_package


class HpcPackageTests(unittest.TestCase):
    def test_standalone_and_handoff_resolve_the_same_vasp_package(self):
        metadata = json.loads((PRIMITIVES / "vasp" / "metadata.json").read_text())
        resource = {
            "name": "vasp",
            "type": "hpc_software_primitive",
            "content": {"installation": metadata["installation"]},
        }
        standalone = resolve_package("vasp")
        self.assertEqual(standalone, resolve_package("vasp", resource=resource))
        self.assertEqual(standalone["archive_name"], "dcu-vasp642-25Aug2026-dtk2604-all.tar.gz")
        self.assertTrue(standalone["package_url"].startswith("https://"))

    def test_defaults_and_overrides_preserve_selected_variant(self):
        serial = resolve_package("gromacs")
        mpi = resolve_package("gromacs", variant="mpi")
        self.assertEqual(serial["variant"], "serial")
        self.assertNotEqual(serial["package_url"], mpi["package_url"])
        site_url = "https://site.example/gromacs.tar.gz"
        user_url = "https://user.example/gromacs.tar.gz"
        site = resolve_package("gromacs", build=mpi["build"], site_package_url=site_url)
        user = resolve_package("gromacs", build=mpi["build"], site_package_url=site_url, package_url=user_url)
        self.assertEqual((site["package_url"], site["source"], site["archive_name"]),
                         (site_url, "site", mpi["archive_name"]))
        self.assertEqual((user["package_url"], user["source"], user["archive_name"]),
                         (user_url, "user", mpi["archive_name"]))
        with self.assertRaisesRegex(ValueError, "select one matching build"):
            resolve_package("gromacs", variant="unsupported", package_url=user_url)

    def test_legacy_profile_still_resolves_lammps(self):
        package = resolve_package("lammps")
        self.assertEqual(package["source"], "profile")
        self.assertTrue(package["archive_name"].startswith("LAMMPS-stable2Aug2023.dtk2604"))

    def test_wrong_software_in_handoff_is_rejected(self):
        resource = {"name": "gromacs", "type": "hpc_software_primitive"}
        with self.assertRaisesRegex(ValueError, "does not match"):
            resolve_package("vasp", resource=resource)


if __name__ == "__main__":
    unittest.main()
