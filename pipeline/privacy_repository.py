
"""Check Git-tracked files for confidential data artifacts."""

import subprocess
from pathlib import Path


FORBIDDEN_EXTENSIONS = {
    ".csv",
    ".tsv",
    ".xlsx",
    ".xls",
    ".parquet",
    ".duckdb",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".zip",
    ".wal",
    ".bak",
}

FORBIDDEN_DIRECTORIES = {
    "raw",
    "data",
    "backups",
}


def git_command(*args):
    """Execute a Git command."""

    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )

    return result.stdout


def verify_repository():
    """Check tracked files and raw-data ignore rules."""

    tracked = [
        name
        for name in git_command(
            "ls-files", "-z"
        ).split("\0")
        if name
    ]

    if not tracked:
        raise ValueError("No tracked files found.")

    violations = []

    for filename in tracked:

        path = Path(filename)

        if path.suffix.lower() in FORBIDDEN_EXTENSIONS:

            violations.append(
                f"Restricted file type: {filename}"
            )

        elif any(
            part.lower() in FORBIDDEN_DIRECTORIES
            for part in path.parts[:-1]
        ):

            if path.name not in {
                ".gitkeep",
                ".gitignore",
                "README.md",
            }:

                violations.append(
                    f"Restricted directory: {filename}"
                )

    protected_paths = [
        "data/raw/TB_tickets_2026_03.csv",
        "data/warehouse.duckdb",
        "data/rebuild_test.duckdb",
        "data/rebuild_test_second.duckdb",
        "data/warehouse.duckdb.wal",
    ]

    for filename in protected_paths:

        result = subprocess.run(
            [
                "git",
                "check-ignore",
                "-q",
                "--no-index",
                filename,
            ],
            capture_output=True,
        )

        if result.returncode != 0:

            violations.append(
                f"Missing ignore protection: {filename}"
            )

    print(f"Git-tracked files inspected: {len(tracked)}")
    print(f"Ignore rules checked: {len(protected_paths)}")

    if violations:

        for violation in violations:
            print(f"FAIL: {violation}")

        raise ValueError(
            "Repository privacy file check failed."
        )

    print("Restricted tracked files: NONE")
    print("Raw data ignore protection: PASSED")
    print("Database ignore protection: PASSED")
    print("REPOSITORY PRIVACY FILE CHECK: PASSED")

    return {
        "files_inspected": len(tracked),
        "violations": 0,
    }


if __name__ == "__main__":
    verify_repository()
