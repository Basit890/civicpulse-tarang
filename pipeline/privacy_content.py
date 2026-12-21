
"""Audit repository text for embedded raw personal identifiers."""

import re
import subprocess
from pathlib import Path

from pipeline.privacy_values import read_personal_values


TEXT_EXTENSIONS = {
    ".py",
    ".sql",
    ".md",
    ".txt",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".html",
    ".css",
    ".js",
    ".sh",
    ".ps1",
}

TEXT_FILENAMES = {
    "Makefile",
    "Dockerfile",
    ".gitignore",
    ".dockerignore",
}


def repository_files():
    """Return tracked and non-ignored untracked files."""

    result = subprocess.run(
        [
            "git",
            "ls-files",
            "--cached",
            "--others",
            "--exclude-standard",
            "-z",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )

    return sorted({
        name
        for name in result.stdout.split("\0")
        if name
    })


def build_pattern(values, minimum_length):
    """Build a boundary-aware identifier search pattern."""

    candidates = sorted(
        {
            value
            for value in values
            if len(value) >= minimum_length
        },
        key=lambda value: (-len(value), value),
    )

    if not candidates:
        return None

    alternatives = "|".join(
        re.escape(value)
        for value in candidates
    )

    return re.compile(
        r"(?<!\w)(?:" + alternatives + r")(?!\w)"
    )


def audit_repository_content(raw_dir="data/raw"):
    """Inspect repository text without printing personal values."""

    personal_values = read_personal_values(raw_dir)

    minimum_lengths = {
        "CUST_NAME": 5,
        "PHONE": 7,
        "CUST_ID": 5,
    }

    patterns = {
        field: build_pattern(
            values,
            minimum_lengths[field],
        )
        for field, values in personal_values.items()
    }

    inspected = 0
    violations = []

    for filename in repository_files():

        path = Path(filename)

        if not path.is_file():
            continue

        if (
            path.suffix.lower() not in TEXT_EXTENSIONS
            and path.name not in TEXT_FILENAMES
        ):
            continue

        content = path.read_text(
            encoding="utf-8-sig"
        ).casefold()

        inspected += 1

        for field, pattern in patterns.items():

            if pattern is None:
                continue

            matches = {
                match.group(0)
                for match in pattern.finditer(content)
            }

            if matches:

                violations.append(
                    (filename, field, len(matches))
                )

    print(f"Repository text files inspected: {inspected}")

    if violations:

        print("\nPotential personal data matches:")

        for filename, field, count in violations:

            print(
                f"{filename}: "
                f"{field}, {count} distinct matches"
            )

        raise ValueError(
            "Repository content requires privacy review."
        )

    print("Customer name matches: NONE")
    print("Phone number matches: NONE")
    print("Original customer ID matches: NONE")
    print("REPOSITORY CONTENT AUDIT: PASSED")

    return {
        "files_inspected": inspected,
        "violations": 0,
    }


if __name__ == "__main__":
    audit_repository_content()
