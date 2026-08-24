# j-renamer

`j-renamer` is a small macOS-friendly Python script that helps clean movie filenames into a consistent format:

```text
Title (Year).extension
```

Example:

```text
Tokugawa Sex Ban.1972.576p.BDRip-AVC.ZONE.mkv
```

becomes:

```text
Tokugawa Sex Ban (1972).mkv
```

The script is designed to be conservative. It does not rename files during the first scan. Instead, it creates a CSV file that you can review before any filenames are changed.

Author: j

## Before you start

For a large movie collection, do not run `apply` immediately on the full library the first time.

First, copy a small group of representative files into a temporary folder and test the complete workflow there. Keep a backup of anything important before performing bulk filesystem changes.

## What you need

You need:

- a Mac
- Python 3
- `j-renamer.py`
- the movie files you want to process

No additional Python packages are required.

## Check whether Python 3 is installed

Open **Terminal** on your Mac and run:

```bash
python3 --version
```

If you see a Python version, you are ready.

If Terminal says that `python3` cannot be found, install Python 3 before continuing.

## Where to put the script

`j-renamer.py` always works in the folder where the script itself is located.

For example:

```text
Movies/
├── j-renamer.py
├── Tokugawa Sex Ban.1972.576p.BDRip-AVC.ZONE.mkv
├── Mister Lonely 2007 1080p BluRay x264-OFT.mkv
├── Another.Movie.1985.1080p.BluRay.mkv
└── ...
```

You do not need to configure a folder path inside the script.

The script processes supported files only in that folder. It does not scan subfolders.

## How to open the correct folder in Terminal

One easy method on macOS is:

1. Open **Terminal**.
2. Type `cd `, including the space after `cd`.
3. Drag your Movies folder from Finder into the Terminal window.
4. Press **Return**.

You are now working inside that folder.

## Show help

If you forget how to use the script, run it without a command:

```bash
python3 j-renamer.py
```

You can also use:

```bash
python3 j-renamer.py help
python3 j-renamer.py -h
python3 j-renamer.py --help
```

## Step 1: Scan the files

Run:

```bash
python3 j-renamer.py scan
```

The `scan` command:

- examines supported movie and subtitle files
- looks for a single year in the supported range
- treats the text before that year as the movie title
- converts dots and underscores in the title to spaces
- removes technical release information after the year
- creates or updates `j-renamer.csv`
- does **not** rename any files

Example:

```text
Metello.1970.1080p.BluRay.FLAC.x264-HANDJOB.mkv
```

will normally produce this proposal:

```text
Metello (1970).mkv
```

## Step 2: Open the CSV

After scanning, you will see:

```text
j-renamer.csv
```

You can open it with Numbers, Excel, LibreOffice Calc, or another spreadsheet application.

The CSV contains four columns:

```text
original_name
proposed_name
status
reason
```

Example:

```text
original_name: Tokugawa Sex Ban.1972.576p.BDRip-AVC.ZONE.mkv
proposed_name: Tokugawa Sex Ban (1972).mkv
status: pending
reason: Year 1972 found; content after the year will be removed.
```

## Step 3: Review the proposals

The CSV is the source of truth for the `apply` command.

The important columns are:

### `original_name`

The current filename.

Do not modify this unless you specifically know why you are doing so.

### `proposed_name`

The filename that will be used by `apply`.

You may manually edit this value before applying the changes.

For example, if the script proposes something incorrect, simply replace it with the filename you want.

### `status`

The current state of that file.

Possible values are:

- `pending` - approved for renaming by `apply`
- `renamed` - already renamed successfully
- `review` - needs manual or AI-assisted review
- `skipped` - no rename is needed
- `error` - a problem occurred and the row needs attention

### `reason`

Explains why the script selected that status or what happened during processing.

## Files that need review

If the script cannot make a safe decision, it uses:

```text
status=review
```

For example, a filename without a recognized year may look like this:

```text
[North Korean cartoon] Greedy Hog - Mr Esperato (480p, h264, youtube).mp4
```

The script will not guess the movie year and will not automatically rename that file.

A filename containing more than one plausible movie year is also sent to review rather than guessed automatically.

## Optional: use ChatGPT or another AI to review difficult rows

AI is optional. `j-renamer` itself does not require AI and does not send anything to the internet.

If you have many rows with `status=review`, you can upload a copy of `j-renamer.csv` to ChatGPT and ask it to help with those rows.

A suggested prompt is:

```text
Review only rows with status=review.

When you can identify the movie safely, fill proposed_name using this format:

Title (Year).extension

Do not modify original_name.
Do not change rows that do not have status=review.
If you are not confident about a movie, leave proposed_name unchanged and keep it for manual review.
Do not invent a year.
Return the updated CSV without removing any rows or columns.
```

After receiving the reviewed CSV:

1. inspect the AI suggestions yourself
2. correct anything that is wrong
3. change a reviewed row to `pending` only when you are satisfied with `proposed_name`
4. save the file again as `j-renamer.csv`

AI suggestions should be treated as suggestions, not as automatically trusted metadata.

## Step 4: Apply the approved renames

Once you have reviewed the CSV, run:

```bash
python3 j-renamer.py apply
```

The `apply` command:

- reads `j-renamer.csv`
- processes only rows with `status=pending`
- uses `proposed_name` exactly as written in the CSV
- does not recalculate the movie title
- does not overwrite an existing destination file
- updates successfully processed rows to `status=renamed`
- records errors in the CSV when something cannot be processed safely

This separation between `scan` and `apply` is intentional: you can inspect and edit the complete rename plan before changing filenames.

## Step 5: Add new movies later

Keep `j-renamer.csv` next to the script.

When you add new movies to the same folder, run:

```bash
python3 j-renamer.py scan
```

again.

The existing CSV history is preserved. Files already known to the CSV are not added again, while newly discovered files are appended.

Then repeat the normal workflow:

```text
scan
  -> review j-renamer.csv
  -> optionally review difficult rows with AI
  -> mark approved rows as pending
  -> apply
```

## Supported files

The current script scans these extensions:

```text
.mkv
.mp4
.m4v
.avi
.mov
.webm
.srt
.ass
.ssa
.sub
.vtt
```

This allows a movie file and its matching subtitle file to receive the same normalized base name when both filenames contain the title and year.

## Important safety behavior

`j-renamer` intentionally avoids guessing when it cannot interpret a filename safely.

It also follows these rules:

- `scan` never renames files
- only `pending` rows are processed by `apply`
- `apply` follows the CSV instead of generating a new filename
- files without a recognized year are not renamed automatically
- multiple plausible years cause a review instead of an automatic guess
- existing destination files are not overwritten
- paths cannot be inserted into `proposed_name`
- previous CSV history is kept when you scan again

## Recommended first test

Before processing a large collection, create a temporary folder such as:

```text
j-renamer-test/
```

Copy 20 to 50 representative movie files into it, including:

- simple filenames
- filenames separated by dots
- filenames separated by spaces
- subtitle files
- unusual titles
- files with no year
- files containing more than one four-digit number

Copy `j-renamer.py` into that test folder and run the complete `scan` -> review -> `apply` workflow there first.

Only move to the full collection after you have inspected the results and are satisfied with the behavior.

## Unit tests for development

The automated unit tests should live in a separate `tests` folder rather than inside the main script.

Recommended project layout:

```text
j-renamer/
├── j-renamer.py
├── README.md
└── tests/
    └── test_j_renamer.py
```

Keeping tests separate makes the main script easier to read, keeps test data away from normal use, and lets future changes be checked against known filename examples before a new version is used on a real movie library.

The user does not need to run the unit tests during normal use. They are primarily for development and regression testing.

## Normal command summary

Scan without changing files:

```bash
python3 j-renamer.py scan
```

Review:

```text
j-renamer.csv
```

Apply approved changes:

```bash
python3 j-renamer.py apply
```

Show help:

```bash
python3 j-renamer.py
```
