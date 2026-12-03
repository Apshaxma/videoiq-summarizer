# Native dependency security

Review date 4 December 2026. Versions below were measured in the release
Docker image. The full installed package and native-wheel inventory accompanies
the release review. Debian package status comes from the Debian Security Tracker,
with upstream release information checked separately for wheel-bundled libraries.
Advisory mapping is based on affected components, installed versions and call
paths. No vulnerability reproduction or arbitrary-input safety certification was
performed.

## Patches applied in the existing Debian suite

| Advisory | Installed package after refresh | Affected component and exposure |
|---|---|---|
| CVE-2026-124851 | libzstd1 1.5.4+dfsg2-5+deb12u1 | Zstandard decompression. The native image contains the shared library. The workflow exercises media, and no standalone archive intake was identified. The package was updated to Debian's fixed build. |
| CVE-2026-27171, CVE-2026-85091 | zlib1g 1:1.2.13.dfsg-1+deb12u1 | zlib CRC helper and gz-writer error handling. System compression libraries can be loaded transitively by media/image tools. The compatible Debian backports are installed. |
| CVE-2024-22365, CVE-2025-6020 | libpam0g and PAM packages 1.5.2-6+deb12u3 | Local PAM namespace/session facilities. The HTTP service does not use PAM for authentication. The base packages were updated to Debian's fixed build. |
| CVE-2026-40962 | FFmpeg CLI/libavformat 7:5.1.9-0+deb12u1 and PyAV wheel FFmpeg 8.1.1 | MOV/CENC input handling is relevant to probe/decode. The install already contains the documented Debian backport and the wheel is above the affected pre-8.1 range. |
| CVE-2026-46675 and earlier libpng backports | libpng16-16 1.6.39-2+deb12u6 | Native PNG library used through image dependencies. Tesseract reads application-generated PNGs. The current package contains the Debian fixes. |

## Remaining native exposure

| Advisory or scope | Installed version and path | Patch availability and residual risk |
|---|---|---|
| CVE-2026-107678 | Debian FFmpeg 7:5.1.9-0+deb12u1 and PyAV 17.1.0 with FFmpeg 8.1.1. MOV encryption metadata handling can run during probe/demux. | Debian lists the Bookworm build open. The upstream affected range includes the verified wheel. No compatible remediation was verified for this image and wheel configuration. This is material to untrusted MP4 processing. |
| CVE-2026-65703 | Same FFmpeg and PyAV versions. TDSC decoder in AVI is outside the accepted video codec list after probing. | The upstream affected range includes both versions and Debian lists the Bookworm issue open. Initial probing precedes codec validation, so reachability was not ruled out. No compatible patched Bookworm package or tested wheel was identified. |
| CVE-2026-137907 | Same FFmpeg and PyAV versions. The affected component is the boxblur video filter. VideoIQ extracts PCM and converts or resizes frames without invoking this filter. | Fixed upstream in 8.1.3 and open in Bookworm. A compatible locked wheel carrying that fix was not available within the reviewed PyAV release line. Installed exposure is distinct from normal call-path reachability. |
| CVE-2026-119340, CVE-2026-119341, CVE-2026-88054 | Tesseract 5.3.0-2. Matrix and model/template deserialisation. The app feeds generated PNGs and loads Debian English data 1:4.1.0-2. Model and template upload are absent. | 5.5.4 fixes these upstream and Debian Bookworm marks them open or postponed. Trusted language data reduces exposure to these paths. The native PNG/OCR call chain is still an attack surface. |
| CVE-2026-3713 and CVE-2026-52492 | System libpng 1.6.39-2+deb12u6 and libtiff 4.5.0-6+deb12u4. These two reports concern standalone conversion tools. Pillow 13.0.0 also loads distinct wheel image libraries. | Open in Bookworm. VideoIQ does not invoke the reported utilities or provide standalone TIFF/PNM file upload. A native decoding inventory is not a vulnerability clearance for these libraries or the separate Pillow wheel. |
| CVE-2026-95818 | glibc 2.36-9+deb12u14, local dynamic loader path. | Debian marks Bookworm open. The reported privileged execution scenario differs from the non-root and no-new-privileges demo. Container-level risk is not eliminated by the application. |

Untrusted media remains outside the operating envelope. File signature checks,
MOV external-reference disablement, codec allowlists and post-decode dimensions
reduce reachable paths without proving background parser safety. FFmpeg and
FFprobe now cap an individual libav allocation at 256 MiB. Aggregate
allocations, FFmpeg copies embedded in wheels, and native parsing before
metadata checks fall outside that cap. Keep separate external-network,
memory, CPU, PID, and storage constraints for any future service.

Sources and available versions:
[Debian FFmpeg](https://security-tracker.debian.org/tracker/source-package/ffmpeg) ·
[FFmpeg upstream](https://ffmpeg.org/security.html) ·
[PyAV releases](https://github.com/PyAV-Org/PyAV/releases) ·
[Debian Tesseract](https://security-tracker.debian.org/tracker/source-package/tesseract) ·
[Debian Leptonica](https://security-tracker.debian.org/tracker/source-package/leptonlib) ·
[Debian libpng](https://security-tracker.debian.org/tracker/source-package/libpng1.6) ·
[Debian libtiff](https://security-tracker.debian.org/tracker/source-package/tiff) ·
[Debian glibc](https://security-tracker.debian.org/tracker/source-package/glibc) ·
[Debian PAM](https://security-tracker.debian.org/tracker/source-package/pam) ·
[Debian zlib](https://security-tracker.debian.org/tracker/source-package/zlib) ·
[Debian libzstd](https://security-tracker.debian.org/tracker/source-package/libzstd).
