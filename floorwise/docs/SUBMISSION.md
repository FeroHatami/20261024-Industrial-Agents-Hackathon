# Submission form (hackandmore), ready to paste

Character counts are checked against the form limits.

## Project name (9/60)
Floorwise

## One-line pitch (136/140)
Talk to any building. Claude understands you, exact code computes every route, and it shows what a closed lift breaks before it happens.

## Technical Solution (772/800, Markdown)
**Neurosymbolic:** Claude handles language (parse, ask back, explain). A deterministic scene graph owns every number, so it never guesses a distance.

- **Exact:** route model 2,130/2,130 to the cm; kit evaluator 138/138 dev, 653/655 train+dev; 7,200/7,200 vs an independent router
- **Free for known questions:** rule parser answers all 145 test questions with 0 tokens; Claude Haiku only for new wording
- **What-if:** close a lift → factory step-free reach drops 29/56 rooms; verified door-width fixes with before/after counts
- **Humane routes:** no walking through furniture or outdoor shortcuts; withholds guidance when unsure
- **UX:** 2D/3D plan, eye-level route playback, voice, phone layout
- **Proof:** 8 eval layers + Benchmark Lab replaying every conversation

## Challenges (493 chars)
LLMs are bad at geometry, so we banned them from it: every fact comes from code, and Claude only words what was computed. Hard parts: matching the dataset's route model to the centimetre; routes people can really walk (around furniture, no teleporting between entrances); ambiguous names like 9 rooms called "Büro"; and proving it's right: 8 eval layers, a differential test against the kit's router (mutation-tested), and live Claude rehearsals that include dangerous and unsupported prompts.

## Links
- Repository: https://github.com/Kian738/Synery-Hackathon  (make it public, or give the judges access, before 13:00)
- Demo video: YouTube UNLISTED or Loom link, at most 2 min
- Deployment: optional; leave empty unless a public URL really works
- Artifacts (Google Drive only): upload `submissions/team_floorwise_test.csv` and `docs/JUDGING.md`, set sharing to "anyone with the link", paste the folder link

## Built with (15/15 tags)
Claude, Anthropic API, Python, FastAPI, React, TypeScript, Three.js, Tailwind CSS, Vite, Shapely, NetworkX, OpenCV, Playwright, Web Speech API, uv
