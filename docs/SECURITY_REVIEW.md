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
