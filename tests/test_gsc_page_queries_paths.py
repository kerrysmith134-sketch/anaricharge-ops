import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "knowledge", "gsc_page_queries.py")
SPEC = importlib.util.spec_from_file_location("gsc_page_queries", SCRIPT)
GSC_PAGES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GSC_PAGES)


class GscPageQueryPathTests(unittest.TestCase):
    def test_cache_defaults_to_explicit_site_workspace(self):
        path = GSC_PAGES.cache_path(environ={"ANARICHARGE_SITE_WORKSPACE": "~/anari-workspace"})
        self.assertTrue(path.startswith(os.path.expanduser("~/anari-workspace")))
        self.assertTrue(path.endswith(os.path.join("08-execution", "daily", "gsc-page-queries.json")))

    def test_output_override_is_normalized(self):
        path = GSC_PAGES.cache_path("~/exports/page-query.json")
        self.assertEqual(path, os.path.abspath(os.path.expanduser("~/exports/page-query.json")))


if __name__ == "__main__":
    unittest.main()
