# Daily shorts factory (LearnfromAnshh)

Makes and posts one short a day with no human involved. Everything here is free and open source.

| Part | What it does | Open-source tool |
|---|---|---|
| `.github/workflows/daily.yml` | the scheduler: runs every day at 18:15 IST | GitHub Actions (cron) |
| `pipeline/topic.py` | picks a calm, explainable story from BBC, NPR, TechCrunch, WIRED, Space.com, Phys.org, The Hindu, Google Trends | RSS + trafilatura |
| `pipeline/write.py` | writes the script from the articles only, then fact-checks every line | Ollama + Qwen2.5 14B |
| `pipeline/render.py` + `engine/` | Anshhu scenes drawn in code, voice, captions, sound, MP4 | Kokoro, Whisper, headless Chrome, ffmpeg |
| `pipeline/publish.py` | YouTube + Facebook + Instagram, with titles, tags, playlist, AI label | official APIs |
| `.github/workflows/check.yml` | "Check my setup": tests every secret and says PASS/FAIL | |

Start with **SETUP.md** (one time, about 25 minutes).

Run one by hand: GitHub > Actions > Daily short > Run workflow (tick *Dry run* to make the video without posting).

| `pipeline/learn.py` | the daily self-learning loop: scores genre, hook, comment prompt, subscribe line, voice speed and music level against results, reads viewer comments, writes `state/learning.json`, `state/audience.json` and the diary `state/learning_log.md` | YouTube Data API (free), local model |

## Credits

Character body motion (walks, runs, gestures) is retargeted from the CMU Graphics Lab Motion Capture Database. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
