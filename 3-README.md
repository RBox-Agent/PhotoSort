# PhotoSort

A Windows app that sorts your photos into folders using AI. It runs on your own computer. Your photos are not uploaded anywhere.

There are two versions. Pick one.

| | v0.1 | v0.2 |
|---|---|---|
| Download | `PhotoSort-v0.1.zip` | `PhotoSort-v0.2.zip` |
| AI | OpenCLIP | OpenCLIP + Ollama |
| Categories | Picks from a built-in list, plus any you add | Also invents new category names from your photos |
| Speed and size | Lighter and faster | Heavier and slower (needs the extra Ollama model) |
| Opens at | http://127.0.0.1:8501 | http://127.0.0.1:8502 |

New to this? Start with v0.1.

## Before you start

- Windows 10 or 11, 64-bit, with an internet connection.
- Several GB of free disk space. The first install downloads a lot (Python, AI libraries, AI models).
- **Make a backup of your photos.** First test on a copy of 10 to 20 pictures in a separate folder.
- You do not need to install Python or Ollama yourself. The installer does it.

## Install and run (step by step)

### 1. Download the ZIP

1. On this page, click the ZIP you want (`PhotoSort-v0.1.zip` or `PhotoSort-v0.2.zip`) in the file list above.
2. Click the download button (the down-arrow icon on the right).

### 2. Extract it

1. Right-click the downloaded ZIP and choose **Extract All...**
2. Pick a simple folder such as `C:\PhotoSort-v0.1` (or `C:\PhotoSort-v0.2`).
3. Do not extract into the folder that holds the photos you want to sort. Do not run it from inside the ZIP preview.

### 3. Install (first time only)

1. Open the extracted folder.
2. Double-click `INSTALL-v0.1.cmd` (or `INSTALL-v0.2.cmd`).
3. If Windows shows a blue "Windows protected your PC" box, click **More info**, then **Run anyway**.
4. A black window opens. Leave it open. This can take a long time because of the big downloads.
5. When it says `SETUP COMPLETE`, press any key to close it.

If it fails, see Troubleshooting below. Running the installer again is safe.

### 4. Run

1. Double-click `RUN-v0.1.cmd` (or `RUN-v0.2.cmd`).
2. Your browser should open the app. If it doesn't, type this in the address bar:
   - v0.1: http://127.0.0.1:8501
   - v0.2: http://127.0.0.1:8502
3. Next time, you only need this step. No reinstall.

Shortcut: `START-v0.1.cmd` / `START-v0.2.cmd` installs anything missing and then runs the app in one double-click. `RUN` is faster for everyday use.

### 5. Sort photos

1. Paste the full path of the folder with your (copied) photos, for example `C:\Users\YourName\Pictures\ToSort`.
2. v0.2 only: type any categories you want, like `Cars, Planets, Dogs`, and leave "Let the AI invent new category names" ticked if you want new ones.
3. Click **Analyze** (v0.1: "Analyze all images", v0.2: "Analyze entire photo collection"). The app looks at every photo before it plans any folders.
4. Look over the plan and fix any wrong categories.
5. Click **Move images**. Photos go into an `_Organized` folder inside your photo folder, one subfolder per category. Photos the AI is unsure about go to `Needs_Review`.
6. Changed your mind? Use **Undo** in the app.

Keep each version in its own folder, and don't run both at once on the same photos.

## Troubleshooting

**"Network timeout" or PyPI error during install.** These ZIPs already retry automatically (up to 6 times, with longer waits). Just double-click the `INSTALL` file again. Files that downloaded fine are reused.

**Install fails with a SHA-256 message.** Safety check on the downloads. Delete the file it names inside `.install-state\installers`, run `INSTALL` again, and tell me if it keeps happening.

**The app won't start.** Run the `INSTALL` file again, then `RUN`.

**Python problems (`python` or `py` not found).** The installer finds Python by file path, so this is usually fine. See `PYTHON_PATH_RECOVERY.md` and `PYTHON_INSTALL_FIX.md` inside the ZIP.

**PowerShell errors.** See `POWERSHELL_5_1_HOTFIX.md` inside the ZIP. Or run `DIAGNOSE-PYTHON.cmd` and read what it prints.

**It's slow.** With no NVIDIA graphics card it runs on the CPU. Thousands of photos can take a long time, and v0.2 is slower than v0.1.

**Browser page doesn't load.** Check the black window is still open. Closing it stops the app.

## Good to know

- The installers check downloaded Python files against published SHA-256 hashes. Nothing is skipped.
- Everything stays on `127.0.0.1` (your own computer). Do not expose the app to the internet.
- Moves never overwrite photos. Duplicate names become `photo (2).jpg`.
- Undo compares file size and modified time. Keep a real backup anyway.
- The one-click installer has not been tested end to end by the person who wrote this README. Test on copies first.

## What's inside each ZIP

- `INSTALL-vX.cmd`, `RUN-vX.cmd`, `START-vX.cmd`: the three buttons you double-click.
- `app.py`, `engine.py`, `classifier.py`: the app (v0.2 also has `discovery.py`).
- `README.md` and several `*.md` notes: the original docs and fixes from the author.
- `files.sha256.json`: checksums the installer uses to verify the code.
