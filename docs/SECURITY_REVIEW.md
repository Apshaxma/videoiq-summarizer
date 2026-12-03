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

## Release scope and resource controls

| Control | Enforcement and residual risk |
|---|---|
| Upload and metadata | The upload path counts streamed bytes with a 256 MiB default and has a 120 s receive deadline. FFprobe verifies duration up to 1,800 s, stream count, permitted codecs, declared frame rate up to 120 fps, and dimensions. FFprobe parsing precedes full validation. |
| Frames and audio | Decoded frames are checked again before RGB conversion, with a default pixel budget of 3,840 × 2,160 and an edge limit of 4,096. The 96-frame cap limits saved evidence, while decoding can continue to read later shots. Audio extraction caps emitted duration at 1,800 s and is time-limited. |
| Time, memory and CPU | The single worker supervises jobs with a 900 s default deadline and terminates process groups. The CLI allocation guard limits one allocation to 256 MiB. It is not aggregate RSS enforcement. The documented Docker command applies container-wide memory, swap, CPU and PID limits. |
| Disk and lifecycle | Admission checks estimate artifact reservations against a 2 GiB application budget and available disk. This is not a filesystem quota. The writable data volume has no hard quota by default. Worker cleanup and restart/deletion reconciliation are tested. |
| Protocol and network | The application passes only the file protocol to its media tools and explicitly disables MOV external references. The normal loopback Docker setup does not block container egress. The offline smoke container has networking disabled, with its own loopback inside the namespace. |
| Range serving and scope | Reports, indexes and frame/media lookup are scoped by video ID and tested across selection changes. Media serving uses Starlette's range handling and rejects unknown asset identifiers. IDs and host/origin checks are not authentication. |
| Process identity and bind | UID 10001 runs in the container. Local host launch binds to 127.0.0.1, and Docker forwards only a host loopback port in the documented run. The image's internal listener enables that forwarding. |

The patched Debian packages and unresolved native advisories are recorded in
[NATIVE_DEPENDENCY_SECURITY.md](NATIVE_DEPENDENCY_SECURITY.md). The Python-package
audit cannot clear native library advisories or replace an OS threat review.
