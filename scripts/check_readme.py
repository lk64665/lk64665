"""Offline checks for the profile README and project guide.

Checks inline Markdown links/images and HTML href/src/srcset targets. This is
intentionally not a full Markdown parser or a remote URL availability check.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

INLINE_LINK = re.compile(r"\]\(([^)\s]+)\)")


class HTMLTargets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in {"href", "src"} and value is not None:
                self.targets.append(value)
            elif name == "srcset" and value:
                # "a.svg 1x, b.svg 2x" -> each URL
                self.targets.extend(part.split()[0] for part in value.split(",") if part.strip())


def extract_targets(markdown):
    html = HTMLTargets()
    html.feed(markdown)
    return INLINE_LINK.findall(markdown) + html.targets


def check_document(document, root):
    errors = []
    for target in extract_targets(document.read_text(encoding="utf-8")):
        try:
            url = urlsplit(target)
            if url.scheme in {"https", "http"}:
                if not url.hostname:
                    errors.append(f"Malformed web URL: {target}")
                continue
            if url.scheme == "mailto":
                if not url.path:
                    errors.append(f"Missing email address: {target}")
                continue
            if url.scheme or url.netloc:
                errors.append(f"Unsupported URL: {target}")
                continue
            if not url.path:
                continue  # Same-document anchor
            local = (document.parent / unquote(url.path)).resolve()
            if not local.is_relative_to(root):
                errors.append(f"Target leaves repository: {target}")
            elif not local.exists():
                errors.append(f"Missing local target: {target}")
        except ValueError:
            errors.append(f"Malformed target: {target}")
    return errors


def main():
    root = Path(__file__).resolve().parents[1]
    documents = [root / "README.md", root / "docs/projects.md"]
    failures = []
    for document in documents:
        if not document.is_file():
            failures.append(f"Missing document: {document.relative_to(root)}")
            continue
        failures.extend(
            f"{document.relative_to(root)}: {error}"
            for error in check_document(document, root)
        )
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"Checked {len(documents)} profile documents")
    return 0


if __name__ == "__main__":
    sys.exit(main())
