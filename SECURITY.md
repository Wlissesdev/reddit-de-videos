# Reddit DE Videos — Security and content-use notes

## Input and resource boundaries
- JSON batch file is limited to 2 MiB and 100 stories.
- Each title is limited to 300 characters and each body to 8,000 characters.
- Output resolution is bounded; maximum frame pixel count is 8,294,400.
- FFmpeg is invoked using argument arrays, not a shell command string.
- Output files are written to the configured output directory. Keep user-provided inputs and generated videos out of public Git commits.

## External processing and privacy
- Story text is sent to gTTS to synthesize audio. Do not submit personal, private, confidential or third-party restricted material without permission.
- The current implementation does not scrape Reddit and does not upload or publish videos automatically.
- Use stories you wrote, public-domain material or content you have explicit permission to adapt and redistribute. Respect platform terms, attribution and licensing.
- Fake upvote/comment counts in the visual bubble are decorative sample values, not real engagement metrics.

## Accuracy of implementation
- The actual TTS backend is gTTS. The voice field is kept for compatibility but does not select Microsoft Edge voices.
- Subtitle timings are sentence-level estimates based on generated audio segments, not word-by-word forced alignment.
- There is no claim that this pipeline has perfect word-level synchronization.

## Verification
Run python -m unittest discover -s tests -v. The GitHub Actions workflow repeats syntax and unit tests; do not report it as passing until the GitHub runner completes.
