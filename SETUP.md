# One-time setup (about 15 minutes, then never again)

Everything here is free. After this, a short is made and posted every day at 18:15 IST with nobody touching anything.
A phone browser works (Chrome is best).

You add **2 secrets** to GitHub:

| Secret name | What it is | Step |
|---|---|---|
| `ZAPIER_HOOK_URL` | the link that lets the daily job post to YouTube (through your Zapier account) | 2 |
| `BUFFER_API_KEY` | lets the daily job post to your Facebook Page and Instagram (through the free Buffer app) | 3 |

Why YouTube goes through Zapier: if a personal Google app uploads to YouTube, Google locks every video as *private* until
Google audits that app (takes weeks, cannot be appealed). Zapier's YouTube app is already audited, so videos go out public.
The Zapier workflow "Shorts to YouTube (from GitHub daily job)" is already built and switched on in your account.
It uses about 3 Zapier tasks per day (about 93 a month of the 100 free ones), so do not add other Zaps on the free plan.

Why Facebook and Instagram go through Buffer: Buffer is a free scheduling app that already has Meta's approval, so you do not
need to make a Meta developer app. You just log in to Facebook once inside Buffer.

---

## Step 1. How to add a secret (you do this 2 times)
1. Open https://github.com/punyainiwas-bot/shorts-temp
2. **Settings** (top tab) > **Secrets and variables** > **Actions** > **New repository secret**.
3. Type the *Name* exactly as in the table, paste the *Secret*, press **Add secret**.
4. Also check **Settings > Actions > General > Workflow permissions** says **Read and write permissions**, then **Save**.

## Step 2. YouTube secret (already done if the Zapier check passed)
Add the secret named `ZAPIER_HOOK_URL`. Its value is the link Claude sent you in the chat (it starts with `https://hooks.zapier.com/hooks/catch/`).
Keep it private: anyone who has it can post videos to your channel.

## Step 3. Buffer (Facebook + Instagram)
Your Instagram must be a Business or Creator account linked to the Facebook Page (it already is).
1. Open https://buffer.com and press **Get started for free**. Sign up with your email (or Google).
2. Choose the **Free** plan (3 channels, no card needed).
3. Press **Connect a channel** and connect **Facebook** (choose your Page **Learnfromanshh**) and **Instagram** (choose **LearnfromAnshh**).
   If Buffer asks, tick every box on the Facebook permission screen and choose your Page and your Instagram account.
4. Open https://publish.buffer.com/settings/api and press **Create API key** (name it `shorts`). Copy the key.
5. Add it to GitHub as the secret `BUFFER_API_KEY` (Step 1). Keep it private.

## Step 4. Check everything
Tell Claude "buffer key added". Claude runs the check and reads the report. (Or: GitHub repo > **Actions** tab > **Check my setup** > **Run workflow**, then open the run: every line should say PASS.)
The check also saves one harmless *draft* in Buffer; you can delete it there.

## Step 5. First real run
**Actions** > **Daily short** > **Run workflow**. Tick **Dry run** the first time if you want to see the video before anything is posted
(it appears under the run's **Artifacts** > `short`). After that you do nothing: it runs by itself every day.

---

### What happens every day (nobody involved)
1. Reads today's fresh stories from BBC, NPR, TechCrunch, WIRED, Space.com, Phys.org, The Hindu, Mint and Google Trends; skips sports, politics, crime and tragedies, and anything already covered.
2. Reads the full articles.
3. An open-source AI model (Qwen2.5 14B, running inside the job) writes the script from those articles only. Then every number and name is checked against the articles, a second pass judges each line, and anything doubtful is rewritten. If a topic cannot be backed up, another topic is tried. A day is skipped rather than posting something unchecked.
4. Anshhu narrates it (Kokoro voice), the video is drawn in code and rendered.
5. Posted to YouTube (public, AI-generated label, News Explained playlist, translated titles), the Facebook Page, and an Instagram Reel.
6. `state/last_run.json` records what happened. If a day fails, GitHub emails you.

### Things only you can do (the platforms do not let a program do them)
* Tick the **AI label** on Instagram posts in the Instagram app (no program can set it).
* The daily job needs this repository to stay **public** (Buffer and Zapier fetch the video from a temporary public link, and public repos get unlimited free run time).
* Buffer's free plan allows 3 channels and 10 waiting posts per channel: do not add more channels or queue posts by hand.

### Optional: skip Buffer and use a Meta token instead
If you ever make a Meta developer app, a permanent Facebook Page token saved as the secret `META_PAGE_TOKEN` is used instead of Buffer (the job prefers it when present).
