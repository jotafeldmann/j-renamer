# Running the Tests

This folder contains the automated tests for `j-renamer.py`.

You do not need to run these tests to use `j-renamer` normally. They are mainly useful when changing the script, so we can confirm that existing filename rules still work.

## Requirements

You only need Python 3.

To check that Python is installed, open Terminal and run:

```bash
python3 --version
```

## Project structure

The repository should look like this:

```text
j-renamer/
├── .github/
│   └── workflows/
│       └── tests.yml
├── j-renamer.py
├── README.md
└── tests/
    ├── README.md
    └── test_j_renamer.py
```

## Run all tests locally

Open Terminal and go to the main `j-renamer` folder:

```bash
cd /path/to/j-renamer
```

Then run:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## Successful result

If everything is working correctly, every test should be marked as:

```text
ok
```

and the command should finish with:

```text
OK
```

## Automatic tests with GitHub Actions

The repository includes:

```text
.github/workflows/tests.yml
```

GitHub Actions automatically runs the same unit tests:

- on every push to GitHub;
- on every pull request.

No manual setup is required after the files are committed to a GitHub repository with Actions enabled.

To see the result:

1. Open the repository on GitHub.
2. Open the **Actions** tab.
3. Select the latest **Tests** workflow run.
4. Open the **Unit tests** job to see the complete output.

A green check means all tests passed.

A red X means at least one test failed and the script should be reviewed before distributing the change.

## Why these tests exist

Every real filename that exposes a bug or unusual case can be added as a regression test.

The rule is simple:

> Fix new cases without breaking old cases.

Before releasing a new version of `j-renamer.py`, confirm that both the local tests and the GitHub Actions workflow pass.
