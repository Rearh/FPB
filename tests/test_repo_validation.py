import runpy
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "fml_pkg_bin"
validate_repo_data = runpy.run_path(str(SCRIPT))["validate_repo_data"]


def valid_repo():
    return {
        "fastfetch": {
            "version": "2.31.0",
            "url": "packages/amd64/fastfetch-2.31.0-amd64.tar.xz",
            "depends": [],
        },
        "jq": {
            "version": "1.7.1",
            "url": "packages/amd64/jq-1.7.1-amd64.tar.xz",
            "depends": [],
        },
        "fzf": {
            "version": "0.56.3",
            "url": "packages/amd64/fzf-0.56.3-amd64.tar.xz",
            "depends": ["jq"],
        },
        "firefox": {
            "version": "latest",
            "url": "packages/amd64/firefox-latest-amd64.tar.xz",
            "depends": [],
        },
    }


class RepositoryValidationTests(unittest.TestCase):

    def test_valid_repository(self):
        validate_repo_data(valid_repo())

    def test_empty_repository(self):
        with self.assertRaises(ValueError):
            validate_repo_data({})

    def test_invalid_package_name(self):
        data = valid_repo()
        data["../bad"] = data.pop("jq")

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_invalid_package_entry(self):
        data = valid_repo()
        data["jq"] = "not-an-object"

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_invalid_version(self):
        data = valid_repo()
        data["jq"]["version"] = ""

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_http_url_rejected(self):
        data = valid_repo()
        data["jq"]["url"] = "http://example.com/package.tar.xz"

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_path_traversal_rejected(self):
        data = valid_repo()
        data["jq"]["url"] = "../outside/package.tar.xz"

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_encoded_path_traversal_rejected(self):
        data = valid_repo()
        data["jq"]["url"] = "packages/%2e%2e/outside.tar.xz"

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_dependencies_must_be_list(self):
        data = valid_repo()
        data["fzf"]["depends"] = "jq"

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_missing_dependency(self):
        data = valid_repo()
        data["fzf"]["depends"] = ["missing-package"]

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_duplicate_dependencies(self):
        data = valid_repo()
        data["fzf"]["depends"] = ["jq", "jq"]

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_self_dependency(self):
        data = valid_repo()
        data["jq"]["depends"] = ["jq"]

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_indirect_dependency_cycle(self):
        data = {
            "alpha": {"version": "1", "url": "alpha.tar.xz", "depends": ["beta"]},
            "beta": {"version": "1", "url": "beta.tar.xz", "depends": ["gamma"]},
            "gamma": {"version": "1", "url": "gamma.tar.xz", "depends": ["alpha"]},
        }

        with self.assertRaises(ValueError):
            validate_repo_data(data)

    def test_shared_dependency_is_not_a_cycle(self):
        data = {
            "alpha": {"version": "1", "url": "alpha.tar.xz", "depends": ["common"]},
            "beta": {"version": "1", "url": "beta.tar.xz", "depends": ["common"]},
            "common": {"version": "1", "url": "common.tar.xz", "depends": []},
        }

        validate_repo_data(data)


if __name__ == "__main__":
    unittest.main()
