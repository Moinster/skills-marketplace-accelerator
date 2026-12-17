"""The no-dependency frontmatter parser must agree with PyYAML on every sample skill."""
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app import mini_yaml  # noqa: E402

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "src", "samples", "skills", "*", "SKILL.md")


def _frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        return re.split(r"^---\s*$", fh.read(), maxsplit=2, flags=re.MULTILINE)[1]


class MiniYamlTests(unittest.TestCase):
    def test_parses_every_sample(self):
        files = glob.glob(SAMPLES)
        self.assertGreater(len(files), 0)
        for path in files:
            meta = mini_yaml.safe_load(_frontmatter(path))
            self.assertIsInstance(meta, dict, path)
            self.assertTrue(meta.get("name"), path)
            self.assertIsInstance(meta["metadata"]["tags"], list, path)

    def test_matches_pyyaml_when_available(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        for path in glob.glob(SAMPLES):
            fm = _frontmatter(path)
            self.assertEqual(yaml.safe_load(fm), mini_yaml.safe_load(fm), path)

    def test_rejects_unsupported_shapes(self):
        with self.assertRaises(mini_yaml.MiniYamlError):
            mini_yaml.safe_load("a: {b: 1}")
        with self.assertRaises(mini_yaml.MiniYamlError):
            mini_yaml.safe_load("not a mapping line")


if __name__ == "__main__":
    unittest.main()
