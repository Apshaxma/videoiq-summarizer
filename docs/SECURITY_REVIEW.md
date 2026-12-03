# Security review

Uploads require a known signature and matching MIME when provided, and bounded
size, duration, dimensions, stream count, frame rate and codec names.
Generated storage paths use content-derived IDs. Lookup requires a corresponding
database row. Media tools receive fixed argv, direct files and a local-only FFmpeg
protocol allowlist. The app has no remote media downloader or model service call.
Worker jobs are subject to time limits and killable process groups. Browser rendering
uses text nodes, a same-origin policy and content security policy. Export uses JSON
with a fixed download filename. No spreadsheet-style expression processing occurs.

The system parses native media before all trust questions can be resolved. FFprobe
metadata checks are admission controls and the configured storage reservation is
an estimate. There is no OS-enforced per-job RSS or disk quota in the default
host command. Use the non-root container with OS resource limits for sensitive
inputs. The application has no production authentication or multi-tenant isolation.
The localhost Host/Origin checks complement loopback exposure. Run an environment
specific dependency and OS package vulnerability audit before public distribution.

An advisory check of the locked Python runtime packages, including the optional
extras, reported 42 advisories against Pillow 12.3.0. The upgrade moved to the
advisory-listed fixed version, 13.0.0. A second pip-audit advisory query reported
no known vulnerabilities in the checked Python packages. The scan excluded
system libraries, FFmpeg's native dependency tree, the browser and model files.

The audited Docker run used UID 10001, disabled networking, dropped all
capabilities and enabled no-new-privileges. It exercised controlled media,
not untrusted-input containment. MOV external data references are now
explicitly disabled and decoded frame dimensions are rechecked before RGB
conversion. Native parsers still run before post-decode checks. There is no
hard memory ceiling or hard per-job scratch quota imposed by the app itself.

The Docker packages reported FFmpeg 5.1.9-0+deb12u1 and Tesseract 5.3.0.
The PyAV 17.1.0 wheel reports separate libavcodec 62.28.101 and libavformat
62.12.101. Debian marks open issues in its Bookworm packages. The Debian
package status cannot certify the separate PyAV wheel binaries, nor does
the successful Python advisory scan cover them. No crafted vulnerability
inputs were used. A targeted historical credential-shape scan reported zero
matches and did not print values. [Debian FFmpeg tracker](https://security-tracker.debian.org/tracker/source-package/ffmpeg).
[Debian Tesseract tracker](https://security-tracker.debian.org/tracker/source-package/tesseract).
