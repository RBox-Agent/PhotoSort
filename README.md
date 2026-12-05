# PhotoSort Agent

A local AI-powered photo organizer for Windows.

PhotoSort Agent analyzes hundreds or thousands of images, organizes them by subject, and moves them into automatically created folders. You can suggest your own categories or, in version 0.2, let AI discover new categories based on the contents of your image collection.

The application runs locally, without requiring a paid AI subscription or sending your photos to a cloud AI service.

There are two versions. Pick one.

| | v0.1 | v0.2 |
|---|---|---|
| Download | `PhotoSort-v0.1.zip` | `PhotoSort-v0.2.zip` |
| AI | OpenCLIP | OpenCLIP + Ollama |
| Categories | Picks from a built-in list, plus any you add | Also invents new category names from your photos |
| Speed and size | Lighter and faster | Heavier and slower (needs the extra Ollama model) |
| Opens at | http://127.0.0.1:8501 | http://127.0.0.1:8502 |

New to this? Start with v0.1.

## Before You Start

### Requirements

- Windows 10 or 11 (64-bit)
- Internet connection for first-time installation
- At least 8 GB RAM recommended for v0.1; 16 GB recommended for v0.2
- Several gigabytes of available storage for Python libraries and AI models
- A backup of your photos, especially before using automatic sorting

Python 3.11 and the necessary libraries are installed automatically if needed.

Version 0.2 additionally uses Ollama and the Gemma 3 4B vision model.

## Install & Run

### Step 1: Download

Download the ZIP for your preferred version from this repository:

- [PhotoSort-v0.1.zip](PhotoSort-v0.1.zip)
- [PhotoSort-v0.2.zip](PhotoSort-v0.2.zip)

Click the file name, then click the download button on the file page.

### Step 2: Extract

Extract the ZIP into a dedicated folder, such as `C:\Apps\PhotoSort`.

### Step 3: Install

Double-click `INSTALL-v0.1.cmd` or `INSTALL-v0.2.cmd`.

The installer will check existing software, install missing requirements, download the necessary models, and perform dependency integrity checks.

### Step 4: Launch

Double-click `RUN-v0.1.cmd` or `RUN-v0.2.cmd`.

The application opens in your browser:

- v0.1: `http://127.0.0.1:8501`
- v0.2: `http://127.0.0.1:8502`

Alternatively, use `START-v0.1.cmd` or `START-v0.2.cmd` to install missing components and launch the agent in one operation.

### Step 5: First Run

Enter the path to your image folder. Suggest categories such as Women, Cars, Planets, Anime, or Nature.

Choose your analysis settings and start the scan. By default, you can preview the complete organization plan before moving pictures. Optional automatic sorting moves the files after the scan.

## How It Works

1. **Inventory:** PhotoSort searches the selected folder and subfolders for supported images.
2. **Analysis:** OpenCLIP recognizes visual subjects and compares them with candidate categories.
3. **Discovery (v0.2):** Ollama examines pictures to suggest additional category names based on recurring subjects.
4. **Planning:** The application determines each image's primary category and saves a complete organization plan.
5. **Sorting:** PhotoSort creates the necessary folders and moves pictures into them.
6. **Review:** Uncertain classifications go to `Needs_Review`.
7. **Undo:** A journal records file moves so eligible changes can be reversed.

## What It Does

PhotoSort supports JPG, JPEG, PNG, WebP, BMP, GIF, TIFF, TIF, HEIC, HEIF, and AVIF images (HEIC/HEIF/AVIF depend on the decoding libraries the installer sets up).

It provides automatic image classification, customizable categories, full-collection analysis, filename collision handling, reversible moves, and local AI processing.

Version 0.2 adds automatic category discovery, a persistent analysis cache, and a visual Needs Review gallery with bulk corrections.

It does not currently organize videos or RAW camera files, or identify specific individuals.

## Troubleshooting

**Python is not recognized**
The installer can find Python 3.11 directly, even when the `python` and `py` commands are unavailable. Run `DIAGNOSE-PYTHON.cmd` to inspect installed Python locations.

**Package download timed out**
Run the installer again. It retries failed downloads and can reuse previously downloaded packages and metadata.

**SHA-256 verification failed**
Do not disable integrity checks. Remove the affected downloaded package and rerun installation.

**Ollama is unavailable (v0.2)**
Check that its local server is running at `127.0.0.1:11434`. The v0.2 installer sets up Ollama and tries to start it automatically.

**Pictures went into Needs Review**
The agent could not confidently distinguish the subject, or the top categories were too similar. Adjust the classification thresholds or use the v0.2 review gallery.

**Need to undo a sorting operation**
Open the Undo section, choose a move journal, and restore eligible pictures. PhotoSort will not overwrite a file already occupying the original location.

## Good to Know

- Images are analyzed locally.
- The first installation requires downloading AI models and dependencies.
- Classification is imperfect; always test with a copy of your photos.
- Each image is assigned one primary category.
- Automatic sorting is optional.
- Installation scripts do not require permanently changing PowerShell execution policies.
- Downloaded installers and application files are checked against SHA-256 hashes.
- Model weights are not yet covered by a completely independent checksum audit.
- Move history is not a substitute for a full backup.

## What's Inside

Each ZIP contains:

**Windows installation scripts**

- `INSTALL-v0.x.cmd` and `Install-v0.x.ps1`: install dependencies and prepare the application.
- `RUN-v0.x.cmd`: launches an existing installation.
- `START-v0.x.cmd`: installs missing components and launches PhotoSort.
- `DIAGNOSE-PYTHON.cmd` and `Diagnose-Python.ps1`: diagnose Python installation problems.

**Application and support files**

- `app.py`: Streamlit user interface.
- `engine.py`: file inventory, planning, move handling, and undo.
- `classifier.py`: OpenCLIP recognition and optional Ollama vision integration.
- `discovery.py` (v0.2 only): automatic category discovery.
- `install_support.py`, `python_probe.py`, `preflight_openclip.py`: installer helpers and model preparation.
- `requirements.txt`: Python dependencies.
- `files.sha256.json`: application-file checksums.
- `tests/`: automated tests.
- Extra Windows setup and fix notes (`ONE_CLICK_WINDOWS.md`, `SETUP_WINDOWS.md`, and others).

## Python Requirements

The core dependencies are Streamlit, OpenCLIP, PyTorch, torchvision, and Pillow.

Version 0.2 additionally requires Ollama with `gemma3:4b`.

The one-click installers download and prepare these automatically.

---

**Release status:** Windows beta. Automated core tests passed, but installation and real AI inference still require validation on additional Windows PCs.


## License

MIT. See [LICENSE](LICENSE).

## Reconstructed versions

The `reconstructed/` folder holds improved rebuilds of both versions (`PhotoSortAgent_v0.1` and `PhotoSortAgent_v0.2`) as plain source folders. The zips in the repo root remain the main versions.
