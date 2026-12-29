import tempfile
import unittest
from pathlib import Path

from scripts.check_readme import check_document, extract_targets


class ProfileChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.doc = self.root / "docs" / "projects.md"
        self.doc.parent.mkdir()

    def check(self, text):
        self.doc.write_text(text, encoding="utf-8")
        return check_document(self.doc, self.root)

    def test_nested_markdown_image(self):
        targets = extract_targets("[![Badge](https://example.org/img)](https://example.org)")
        self.assertIn("https://example.org/img", targets)
        self.assertIn("https://example.org", targets)

    def test_html_targets(self):
        self.assertEqual(
            extract_targets('<a href="https://example.org"><img src="logo.png"></a>'),
            ["https://example.org", "logo.png"],
        )

    def test_picture_srcset_targets(self):
        self.assertEqual(
            extract_targets('<source srcset="dark.svg, dark@2x.svg 2x"><img src="light.svg">'),
            ["dark.svg", "dark@2x.svg", "light.svg"],
        )

    def test_missing_srcset_file(self):
        self.assertEqual(self.check('<source srcset="gone.svg">'), ["Missing local target: gone.svg"])

    def test_valid_relative_paths_and_encoded_names(self):
        (self.root / "README.md").touch()
        (self.doc.parent / "a b.png").touch()
        self.assertEqual(self.check("[Home](../README.md) ![Image](a%20b.png)"), [])

    def test_missing_local_file(self):
        self.assertEqual(self.check("[Missing](gone.md)"), ["Missing local target: gone.md"])

    def test_target_outside_repo(self):
        self.assertEqual(
            self.check("[Outside](../../outside.md)"),
            ["Target leaves repository: ../../outside.md"],
        )

    def test_remote_links_do_not_require_network(self):
        self.assertEqual(self.check("[Web](https://example.org) [Mail](mailto:a@example.org)"), [])

    def test_malformed_web_address(self):
        self.assertEqual(self.check("[Web](https:///broken)"), ["Malformed web URL: https:///broken"])

    def test_unsupported_scheme(self):
        self.assertEqual(self.check("[Bad](file:///etc/passwd)"), ["Unsupported URL: file:///etc/passwd"])

    def test_same_document_anchor(self):
        self.assertEqual(self.check("[Heading](#section)"), [])


if __name__ == "__main__":
    unittest.main()
