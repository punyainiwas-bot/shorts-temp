# LearnfromAnshh — channel memory

This file is the durable record of how this channel's automation works and why. Read this file in full at the
start of any session that touches the channel, before changing anything — it replaces re-deriving decisions from
chat history. Keep it current: when a decision changes, edit the matching section here in the same commit/session
that makes the change, instead of only noting it in chat memory.

## Accounts
- YouTube: @TrendingUpdates-h2h, channel display name "LearnfromAnshh"
- Instagram: `learnfromanshh`
- Facebook Page: "Learnfromanshh"
- Owner is on free tiers everywhere (GitHub public repo, Zapier free plan, Buffer free plan, Speechify free plan,
  edge-tts, Kokoro). Nothing here may ever need a paid plan — if a free limit is hit, fall back automatically
  (see Upload below) rather than stall or ask to pay.

## Repo
`punyainiwas-bot/shorts-temp` (public). Claude GitHub App is installed on it.
- `pipeline/` — the whole daily job: `run.py` is the entry point (topic → script → render → publish → record).
- `.github/workflows/daily.yml` — the scheduled job (see Schedule below).
- `tools/animation-skills/zach-daily/` — the shared three.js kit (world, props, characters) for the current daily
  render engine.
- `third_party/claude-animation-skills/` — cloned skill engines (zach-d-films, sims, etc.), not committed
  (git-ignored, re-cloned by `tools/animation-skills/install.py` / `tools/motion-stack/install.py`).
- `cartoon3d/` — a SEPARATE, newer Remotion + three.js project ("2D bean-head cartoon cards in a painted, ink-outlined
  3D world"), built 2026-12-23/24 for one video ("The Great Molasses Flood of 1919") using the installed skill
  `cartoon-3d-short` (`~/.claude/skills/cartoon-3d-short/`, MIT). **This is a different engine from the daily
  pipeline below, not yet wired into `run.py`.** It is hand-authored per video (story.ts/world.ts/cast.ts were
  written specifically for the molasses topic), not yet a generic per-topic generator. Treat any future "use
  that look for the daily videos" request as a real engineering task: either (a) build a generic per-topic
  director for this engine (LLM-authored shot list + staging, like `zdirector.py` does for Zach), or (b) port
  specific techniques (ink outline post-pass, colour grade, palette) into the existing `zach-daily` kit. Do (b)
  first — it's safer and faster — and only take on (a) if the user asks for the full engine swap.
- `audio/build_audio.py` (under `cartoon3d/`) — synthesized SFX + march-style score for the molasses video, built
  from the `cartoon-3d-short` skill's `templates/audio/*.py` modules. Reusable for future cartoon3d-style videos.

## Daily render engine (current production path, `pipeline/render_zach.py`)
"Zach D. Films" style: full 3D rigged cartoon humans (capsule-geometry limbs, skin/hair/cloth materials — see
`tools/animation-skills/zach-daily/src/actors.js`, `human.js`), procedural prop library (`world.js`, ~90 props,
alias-matched by keyword), blue studio sky, EffectComposer post chain (bokeh DOF, UnrealBloom, a vignette+grain
ShaderPass). A fresh scene design is written **per video** by `pipeline/zdirector.py`, which calls the local Ollama
LLM (`qwen2.5:14b-instruct`, falls back to 7b) to pick cast/props/camera for that day's article, then the
`zach-daily` kit renders it. Render path: voice → word timings → `zdirector.build()` → three.js render in
10-second segments (`render.mjs`) → mux → MP4. Falls back to `render_sims.py` (Sims-style) and then the oldest
renderer if Zach fails, so a video always goes out (see `render_any()` in `run.py`).

**2026-12-24/25: visual upgrade in progress** — grafting an ink-outline post-process pass and a deeper-contrast,
richer-saturation colour grade (split-tone shadows/highlights, deeper blacks) into this kit, to close the gap
with the reference channel `@RicksClips3000` (flat 2D cartoon-in-3D-world style, very saturated, high contrast,
hand-painted textures, strong depth blur — see `~/.claude/skills/cartoon-3d-short/references/` for the measured
study of 20 of its shorts: `STYLE_BIBLE.md` + `reports/{characters,outlines,lighting,grade,depth,textures,motion}.md`).
Character shape/proportions and environment texture richness were NOT changed in this pass (bigger, riskier
rewrites — character rig and prop materials — deferred; see "Open work" below).

## Schedule
`daily.yml`: one cron at 04:00 IST (22:30 UTC) makes and publishes video 1. Video 2 is chained in the same
workflow run: once video 1's publish (incl. playlist/translations follow-up) finishes, wait 5 minutes, then make
and publish video 2 (same genre/engine). There is no separate 08:00 IST cron — if you see one, it's stale, remove
it. Manual single-video runs still work via `workflow_dispatch` with `slot: 1` or `2` (skips the auto-chain to the
other slot).

## Genre / format (current, replaces every earlier genre scheme)
One genre for both daily videos: **"Viral Cinematic Human Stories"** — unbelievable mysteries, psychological
experiments, extreme survival, mind-blowing "what if" scenarios, extraordinary human experiences. Every video:
powerful 1-3s hook, curiosity gap, emotional triggers, escalating tension, unpredictable twist, satisfying payoff,
no slow intros/filler/predictable beats. ~90 seconds. English only (Hindi was dropped 2026-12-10). Every upload
goes into the YouTube playlist "Viral Cinematic Human Stories" (create it if missing — the uploader already does
this). Closing line is always a yes/no prediction question that explicitly asks viewers to comment their answer.

## Visual/content rules that apply to EVERY video, whatever the engine
- Animate the article's exact details: correct number of people, setting, props, findings, numbers checked
  against the primary source. Never a generic/simplified scene.
- A fresh creative design every time (scenes, characters, camera, props) — never reuse a fixed template.
- Genuine continuous 3D motion (walk/run/gesture/blink/interact), never a slideshow; camera movement alone isn't
  animation. The article decides WHAT happens; Claude's imagination decides HOW it looks. Never claim a capability
  the pipeline doesn't actually have. Always inspect rendered stills before calling a video done.
- No pop-up sounds/beeps. Real photos/brand logos only when they genuinely match the topic (never a mismatched
  stock photo). All numbers shown on screen, not just spoken. Never repeat a sentence within a short.
- Every YouTube upload is marked AI-generated/synthetic. Instagram's AI label is NOT settable from the API — the
  owner must tick it by hand in the app each time; always remind them.

## Upload path (`pipeline/publish.py`)
YouTube goes through Buffer (`BUFFER_API_KEY`) when a YouTube channel is connected there — this uses zero Zapier
tasks. Zapier (`ZAPIER_HOOK_URL`) is the fallback/bridge if Buffer's YouTube post doesn't appear (checked by
`pipeline/yt_followup.py`, which also adds the playlist + the 6 translated localizations once the video is live
on YouTube — this can take several minutes after the Buffer post is created, which is normal). Facebook + Instagram
always go through Buffer. Never use a paid Zapier tier or upgrade Buffer — stay inside free-tier task/post limits.

## Self-learning loop (`pipeline/stats.py`, `learn.py`, `report.py`, `comments.py`)
Runs at the top of every daily job: reads view counts / comments from the previous videos, adjusts today's plan,
replies to new YouTube comments (warm, specific, ends with a question, never a repeated template), and refreshes
the growth dashboard (GitHub Pages). Facebook/Instagram comments stay manual (no free reply API for those).

## Secrets (names only — never write values here or in chat)
`ZAPIER_HOOK_URL`, `BUFFER_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `YT_PLAYLIST_ID`,
`GCP_CLIENT_ID`, `GCP_CLIENT_SECRET`, `YT_COMMENT_TOKEN`, `META_PAGE_TOKEN`, `FB_PAGE_ID`, `IG_USER_ID`,
`SPEECHIFY_API_KEY`, `PEXELS_API_KEY` (optional). All live only as GitHub Actions secrets.

## Standing rules (apply to every task on this channel)
- Free tier everywhere, always — verify new tools/services stay free before using them.
- Never ask permission for routine channel work (making/uploading videos, titles/tags/playlists, comment replies):
  decide, do it, report after.
- Keep the owner's own Claude usage lean (they're on the free plan with a 5-hour rolling limit): short replies,
  don't over-spawn parallel agents, don't re-check things that already succeeded.
- Only priority: 100,000 YouTube subscribers by December 2027. Full strategic free hand to change genre,
  language, style, length, engine — find a free alternative instead of saying "not possible."

## Open work (as of 2026-12-25)
1. **Visual polish pass** (character shape/proportions, richer hand-painted prop textures, full lighting/DOF rig,
   set dressing) for the daily `zach-daily` engine — paused after a batch of specialist sub-agents hit the user's
   5-hour usage limit before finishing (no usable patches were produced; nothing to merge from that attempt).
   Redo this properly, in smaller/cheaper batches, next time it's picked up.
2. **Generic per-topic version of the `cartoon3d` (molasses) engine**, if the user ever wants that exact look as
   the daily standard instead of grafting pieces into `zach-daily`. Needs an LLM-driven per-topic director
   (shot list, staging, props) analogous to `zdirector.py`, written for the new engine's primitives. Not started.
