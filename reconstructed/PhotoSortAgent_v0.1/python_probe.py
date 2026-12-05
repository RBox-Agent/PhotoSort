"""Dedicated on-disk probe avoids Windows PowerShell 5.1 native argument quoting bugs."""
import platform
import sys
if sys.version_info[:2] == (3, 11) and platform.architecture()[0] == '64bit':
    print('PHOTOSORT_PY311_OK', sys.executable)
else:
    print('PHOTOSORT_PY311_INVALID', sys.version, platform.architecture()[0])
    raise SystemExit(2)
