import json
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "fml_pkg_bin"
MODULE = runpy.run_path(str(SCRIPT))

save_json = MODULE["save_json"]
save_text = MODULE["save_text"]


class AtomicHelperTests(unittest.TestCase):

    def test_save_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "installed.json"
            data = {"fastfetch": {"version": "2.31.0"}}

            save_json(path, data)

            self.assertEqual(json.loads(path.read_text()), data)

    def test_save_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fastfetch.list"

            save_text(path, "/usr/bin/fastfetch\n")

            self.assertEqual(path.read_text(), "/usr/bin/fastfetch\n")

    def test_save_json_failure_preserves_old_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "installed.json"
            path.write_text('{"old": true}')

            with mock.patch.object(
                MODULE["os"],
                "replace",
                side_effect=OSError("simulated failure"),
            ):
                with self.assertRaises(OSError):
                    save_json(path, {"new": True})

            self.assertEqual(path.read_text(), '{"old": true}')
            self.assertEqual(list(Path(tmp).glob(".installed.json.*.tmp")), [])

    def test_save_text_failure_preserves_old_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.list"
            path.write_text("old\n")

            with mock.patch.object(
                MODULE["os"],
                "replace",
                side_effect=OSError("simulated failure"),
            ):
                with self.assertRaises(OSError):
                    save_text(path, "new\n")

            self.assertEqual(path.read_text(), "old\n")
            self.assertEqual(list(Path(tmp).glob(".manifest.list.*.tmp")), [])

    def test_package_manager_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_dir = Path(tmp) / "db"

            replacements = {
                "DB_DIR": db_dir,
                "MANIFESTS_DIR": db_dir / "manifests",
                "INSTALLED_DB": db_dir / "installed.json",
                "LOCK_FILE": db_dir / "lock",
            }

            namespace = MODULE["acquire_lock"].__globals__

            with mock.patch.dict(namespace, replacements):
                lock_file = namespace["acquire_lock"]()
                second_file = namespace["LOCK_FILE"].open("a")

                try:
                    with self.assertRaises(BlockingIOError):
                        namespace["fcntl"].flock(
                            second_file.fileno(),
                            namespace["fcntl"].LOCK_EX
                            | namespace["fcntl"].LOCK_NB,
                        )
                finally:
                    lock_file.close()

                try:
                    namespace["fcntl"].flock(
                        second_file.fileno(),
                        namespace["fcntl"].LOCK_EX
                        | namespace["fcntl"].LOCK_NB,
                    )
                    namespace["fcntl"].flock(
                        second_file.fileno(),
                        namespace["fcntl"].LOCK_UN,
                    )
                finally:
                    second_file.close()

if __name__ == "__main__":
    unittest.main()
