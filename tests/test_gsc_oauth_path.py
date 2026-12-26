import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "gsc_pull.py")
SPEC = importlib.util.spec_from_file_location("anari_gsc_pull", SCRIPT)
GSC_PULL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GSC_PULL)


class GscOAuthPathTests(unittest.TestCase):
    def test_environment_override_is_expanded_and_absolute(self):
        path = GSC_PULL.gsc_secret_path({"ANARICHARGE_GSC_OAUTH_FILE": "~/secrets/gsc.json"})
        self.assertEqual(path, os.path.abspath(os.path.expanduser("~/secrets/gsc.json")))

    def test_default_is_repo_local_not_developer_home(self):
        path = GSC_PULL.gsc_secret_path({})
        expected_root = os.path.dirname(os.path.dirname(os.path.abspath(SCRIPT)))
        self.assertEqual(path, os.path.join(expected_root, ".secrets", "gsc-oauth.json"))
        self.assertNotIn("/Users/", path)


if __name__ == "__main__":
    unittest.main()
