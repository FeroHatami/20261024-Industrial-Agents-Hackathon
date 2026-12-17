# Floorwise demo video toolkit

Reusable, local-first browser capture and MP4 rendering for the hackathon demo. It is set up to record a configured browser walkthrough, synthesize narration with macOS `say`, add timed subtitles and a gentle zoom, and render/validate a 1080p 30 FPS MP4.

**The production walkthrough is deliberately blank.** No Floorwise UI has been recorded. Fill in your approved flow only when the platform is ready.

## Machine setup

Verified on Apple Silicon macOS 27.0.1 with Node.js v26.7.0, npm 11.19.0, 153 GiB free when inspected. This repository already has Playwright 1.64.1 installed at `web/node_modules`; scripts reuse that package instead of installing a second copy. Chromium was present in the Playwright cache. FFmpeg was installed with Homebrew (`brew install ffmpeg`). macOS `say` is the free offline voice engine. Kokoro was not installed: `say` already provides local speech without a model download or Python environment changes. Set `SPEECH_ENGINE` only if adding another backend later; current scripts use `say`.

If setting up on another Mac:

```sh
brew install ffmpeg
cd web && npm install
cd ../demo-video
npm run check
```

Install the Chromium build matching the repository Playwright version if it is not already available:

```sh
cd web && npx playwright install chromium
```

If Homebrew reports a permissions problem, resolve that with the Mac owner/admin; do not run `sudo chown` blindly. FFmpeg can also be supplied through `FFMPEG_PATH=/absolute/path/to/ffmpeg` (and `ffprobe` must be on PATH).

## Verify locally, without the platform UI

```sh
cd demo-video
npm run check
npm test
```

`npm test` opens only `fixtures/test-page.html` from disk, clicks its test button, asserts the interaction result, captures the actual browser interaction, synthesizes two local narration snippets, creates subtitles, renders `output/demo.mp4`, and decodes/probes the result. It overwrites generated files in `output/` and `tmp/`.

## When the platform is ready

1. Copy `storyboard.example.json` to `storyboard.json` and `narration.example.json` to `narration.json`.
2. Set `url`, `durationSeconds` (about 60), viewport and your real feature sequence in `storyboard.json`. Leave the example's empty `steps` until you design the walkthrough; production capture refuses an empty sequence.
3. Add timed narration segments to `narration.json`. `start` values are seconds from the beginning. Choose any voice from `say -v '?'`.
4. Run the single production command:

```sh
cd demo-video && npm run produce
```

The result is `demo-video/output/demo.mp4`. Production URL, selectors, action sequence, timing and narration are all configuration. Supported steps: `wait`, `click`, `fill`, `press`, `select`, `scroll`, `hover`, and `assertText`. For credentials, never write a password into JSON: set an environment variable in the shell and use `{ "env": "DEMO_PASSWORD" }` as a step value. Set `"secret": true` on the `fill` step to visually mask the field while it is recorded. Password inputs are natively masked by the browser. The variable is passed to the browser only for that run. Use a demo account and avoid entering private user data into captured pages.

## Manual commands

```sh
npm run capture -- --config storyboard.json
npm run voice -- --config narration.json
npm run render -- --storyboard storyboard.json --narration narration.json
npm run check
npm run test
```

## Two 60-second pitch videos

The current paired workflow is:

```sh
npm run produce-pair
```

It reuses the existing `output/capture.webm` for the product/features cut, creates a local animated architecture explainer from `visuals/architecture.html`, synthesizes narration with the configured local voice, and writes `output/product.mp4` and `output/architecture.mp4`. Each output is padded or trimmed to 60 seconds, then validated. It does not start the Floorwise server. To refresh the product recording after the UI changes, start the app yourself at the URL in `product.storyboard.json`, then run `npm run capture -- --config product.storyboard.json` and rename the resulting `output/capture.webm` to replace the saved source only after reviewing it. The pair command preserves the source capture by copying it to a named working file.

Capture uses a 1920×1080 Playwright viewport and records browser interactions to WebM. The output stage applies a subtle centered zoom, fades, timed SRT subtitles, narration audio, H.264/AAC encoding and fast-start metadata. The validator checks dimensions, 30 FPS, nonempty duration and a full FFmpeg decode. Capture is headless for reproducibility; no desktop notifications or other apps enter the video.

## Notes and limitations

- Browser video capture is genuine Playwright `recordVideo` output, not a screenshot slideshow. The renderer conforms it to 30 FPS; source capture cadence is controlled by Playwright.
- Narration timing is explicit: set each `start` to the intended subtitle/audio start. The tool does not infer the meaning or order of platform features.
- macOS `say` voices vary by OS and installed language packs. The default is `Ava (Premium)` at a relaxed rate; change `voice` in narration JSON to select another installed voice. Keep narration short enough to fit the selected runtime.
- Credentials are not persisted by these scripts. Use environment variables and a demo account; do not put secrets in storyboard files or commit `.env` files.
