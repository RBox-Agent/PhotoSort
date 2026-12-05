# PhotoSort Agent v0.2

**Edition:** OpenCLIP + local Ollama/Gemma 3 image discovery.

See the full [GitHub README](../README.md) for detailed information, requirements, troubleshooting, security notes, scripts, and publishing guidance.

## Quick start on Windows

1. Extract this version into its own writable directory.
2. Double-click `INSTALL-v0.2.cmd` to set up Python and all AI dependencies.
3. Double-click `RUN-v0.2.cmd` to open http://127.0.0.1:8502.
4. Enter an image folder, run the full scan, review the categories, and organize.

`START-v0.2.cmd` combines setup + launch. Setup downloads multiple gigabytes on first use.

## Security

Bundled files are checked against `files.sha256.json`. Python 3.11.9 has a fixed publisher SHA-256; wheels are checked against PyPI; Ollama release ZIP (v0.2) against official GitHub asset digest. Model weights are not independently pinned, and no Windows end-to-end installation test was performed in this environment. Use test copies of photos first.
