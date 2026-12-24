# Maintaining the GitHub profile

This repository controls the public profile README, not the applications listed in it.

## Update checklist

- Preserve the existing header, project table, technology badges and activity section unless a redesign is explicitly requested.
- Check project descriptions against the project's current README. Label prototypes and previews accurately.
- Prefer repository and published-release links over temporary Actions artifact URLs.
- Avoid private repository links, secrets, credentials, real customer data or unsupported claims about security and performance.
- Keep meaningful image alternative text and plain-text navigation available even when third-party badges are unavailable.
- Update [the project guide](docs/projects.md) when the featured project list changes.
- Preview the README on GitHub in mobile and desktop layouts; check both light and dark themes.

## Local checks

From the repository root, use Python 3.9 or later:

```sh
python scripts/check_readme.py
python -m unittest discover -s tests -v
```

These checks verify supported inline Markdown and HTML link targets, relative files and URL structure without network requests. They do not validate remote availability, fragment anchors, full Markdown grammar or visual rendering. Review external links and live cards manually.

The [profile checks workflow](.github/workflows/profile-check.yml) runs the same checks for profile changes. No dependencies, access tokens or deployment are needed.

## Feedback

Use the relevant project repository for application-specific bug reports and feature requests. For profile issues, describe the affected section and link, and avoid including sensitive information.
