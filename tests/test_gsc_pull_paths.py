import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "gsc_pull.py")
SPEC = importlib.util.spec_from_file_location("anari_gsc_pull", SCRIPT)
GSC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GSC)


class GscSecretPathTests(unittest.TestCase):
    def test_explicit_environment_path_is_expanded_and_absolute(self):
        path = GSC.gsc_secret_path({"ANARICHARGE_GSC_OAUTH_FILE": "~/secrets/gsc.json"})
        self.assertTrue(os.path.isabs(path))
        self.assertTrue(path.endswith(os.path.join("secrets", "gsc.json")))

    def test_default_path_is_inside_ops_repository(self):
        path = GSC.gsc_secret_path({})
        self.assertEqual(path, os.path.join(os.path.dirname(os.path.dirname(SCRIPT)),
                                            ".secrets", "gsc-oauth.json"))


if __name__ == "__main__":
    unittest.main()
