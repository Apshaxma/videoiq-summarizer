# Publication rights inventory

The existing GitHub repository is public and its API reports no license. The
tracked history contains no repository license grant. The owner must confirm
authority to publish the inherited and new material before approving a push.
This inventory records provenance and terms, and grants no license.

| Material | Provenance and terms | Release handling |
|---|---|---|
| Original source and inherited README | Original repository commits 59afbf7 and 791437a. Git author metadata is provenance and cannot establish ownership. The current README incorporates project facts and owner attribution. Earlier text remains in Git history. | Owner confirms authority for inherited source and documentation, including their appearance in history. No history rewrite or license assignment. |
| New source and docs | AI-assisted work produced for this repository. See AI_ASSISTANCE.md. | Owner approves public distribution and confirms any contributor or employer restrictions. |
| VideoIQ SVG banner and icon | Project-authored SVG assets in docs/media and videoiq/static. | Owner confirms intended use of the VideoIQ name and assets. Trademark clearance was outside this review. |
| Demonstration and challenge video | Original drawings, authored dialogue and fixture code. Generated recordings are untracked. DejaVu Sans Bold comes from the local system and is used as rendered text. | Distribute generator and attribution after owner approval. Font files stay external. If bundled, retain the upstream font notices and follow its naming and distribution terms. [DejaVu license](https://dejavu-fonts.github.io/License.html) |
| Synthetic voice | eSpeak NG's en-us voice renders authored text. The synthesis software is GPL-3.0-or-later with component notices. No synthesizer, voice files, or generated WAV is checked in. | Keep local generation instructions and cite the upstream tool. Review any distinct voice terms before shipping voice data or packaged media. [eSpeak NG COPYING](https://github.com/espeak-ng/espeak-ng/blob/master/COPYING) |
| Benchmark annotations | Original authored questions, fictional facts, expected quotes, time intervals, and reproducibility output. | Owner approves distribution alongside source. |
| Desktop and mobile screenshots | Genuine Chromium captures of project UI with the authored Orbital fixture. No external video, credentials, account pages, or human footage were used. | Owner approves the captures with the SVG/UI and rendered-font attribution above. |
| Third-party media and datasets | No externally acquired footage, image assets, natural recordings, or evaluation datasets were found. | Keep user uploads and private media outside Git and public artifacts. |
| Whisper checkpoint and tokenizer | Systran conversion of OpenAI Whisper base.en, revision 3d3d5dee26484f91867d81cb899cfcf72b96be6c, listed as MIT. OpenAI also publishes Whisper under MIT. | Document separate downloads and checksum verification. Keep files outside Git. Preserve copyright and MIT notice if a future distribution includes covered copies. [Pinned conversion](https://huggingface.co/Systran/faster-whisper-base.en/tree/3d3d5dee26484f91867d81cb899cfcf72b96be6c) · [Whisper license](https://github.com/openai/whisper/blob/main/LICENSE) |
| CLIP checkpoint and tokenizer | Xenova ONNX conversion of OpenAI CLIP ViT-B/32, revision 07f731b0c5a8788359c7d34d35f248f341159dbb. The upstream CLIP project uses MIT. The pinned conversion links to the upstream checkpoint. | Keep all conversion files outside Git. Review the exact conversion/tokenizer notices and retain applicable copyright and MIT notices if redistribution is ever proposed. [Pinned conversion](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/07f731b0c5a8788359c7d34d35f248f341159dbb) · [CLIP license](https://github.com/openai/CLIP/blob/main/LICENSE) |
| Tesseract English language data | Installed via Debian package tesseract-ocr-eng, upstream tessdata under Apache-2.0. | No traineddata file in Git. If redistributing a package or image, retain the Apache license, applicable attribution/NOTICE, and modification notices where required. Refer to the package copyright file for precise origin. [tessdata license](https://github.com/tesseract-ocr/tessdata/blob/main/LICENSE) |
| Other models, libraries and Docker binaries | No additional acquired evaluation weights or datasets were found. The Docker build separately installs Debian packages and Python wheels. | This review covers publishing source. Distributing a prebuilt image requires a separate inventory of third-party notices and corresponding-source obligations for the exact binaries, including FFmpeg's build configuration. |

## Owner approval

Confirm authority for the inherited files and history, new source and docs,
branding, screenshots, and generated fixture/annotation material. Separately
confirm any connected deployment service settings and explicitly approve the
specific push. A license selection or publication of a container image, model
file, or generated media bundle requires its own review.
