# PhotoSort

A Windows app that sorts your photos with AI. Built with ChatGPT.

## Versions

| Version | Engine | What it does |
| ------- | ------ | ------------ |
| v0.1 | OpenCLIP | Sorts photos into categories |
| v0.2 | OpenCLIP + Ollama | Sorts photos with AI-generated categories |

## Install

1. Extract the ZIP into a fresh folder, for example `C:\PhotoSort`.
2. Optional: if you installed an earlier version, copy the `wheels` folder from the old install's `.install-state` directory into `C:\PhotoSort\.install-state\wheels`. This saves downloading the large packages again.
3. Double-click `INSTALL-v0.1.cmd` (or `INSTALL-v0.2.cmd` for v0.2).
4. Watch for `[NETWORK-RETRY FIX]` in the console.
5. When setup finishes, double-click `RUN-v0.1.cmd` (or `RUN-v0.2.cmd`).

## Troubleshooting

### Network timeout during install

If the installer times out contacting PyPI (you may see one package, such as `altair`, pass verification and then a timeout on the next), use the network-retry installer. This is a network issue, not a failed SHA-256 check, and you do not need to reinstall Python or upgrade pip.

The updated installer:

| Feature | Previous | Updated |
| ------- | -------- | ------- |
| PyPI network timeout | 45 seconds | 90 seconds |
| Metadata retries | None | Up to 6 attempts |
| Retry delays | None | Increasing delays |
| Saves successful hash checks | No | Yes |
| Reuses downloaded wheels | Limited | Yes, after validation |
| Verifies SHA-256 before install | Yes | Yes |

The installer checks whether existing wheels form a complete usable set before reusing them. If not, it downloads what it needs. It recovers from interruptions instead of making you start over.

### Security

No security verification is disabled. If a downloaded wheel's hash disagrees with PyPI's published SHA-256, installation stops.

## Status

Installers and source files are being added. Check back soon.
