# One-time setup (about 15 minutes, then never again)

Everything here is free. After this, a short is made and posted every day at 18:15 IST with nobody touching anything.
A laptop browser is easiest; a phone browser works too (use "Desktop site").

You add **2 secrets** to GitHub:

| Secret name | What it is | Step |
|---|---|---|
| `ZAPIER_HOOK_URL` | the link that lets the daily job post to YouTube (through your Zapier account) | 2 |
| `META_PAGE_TOKEN` | permanent Facebook + Instagram login | 3-4 |

Why YouTube goes through Zapier: if a personal Google app uploads to YouTube, Google locks every video as *private* until
Google audits that app (takes weeks, cannot be appealed). Zapier's YouTube app is already audited, so videos go out public.
The Zapier workflow "Shorts to YouTube (from GitHub daily job)" is already built and switched on in your account.
It uses about 3 Zapier tasks per day (about 93 a month of the 100 free ones), so do not add other Zaps on the free plan.

---

## Step 1. How to add a secret (you do this 2 times)
1. Open https://github.com/punyainiwas-bot/shorts-temp
2. **Settings** (top tab) > **Secrets and variables** > **Actions** > **New repository secret**.
3. Type the *Name* exactly as in the table, paste the *Secret*, press **Add secret**.
4. Also check **Settings > Actions > General > Workflow permissions** says **Read and write permissions**, then **Save**.

## Step 2. YouTube secret
Add the secret named `ZAPIER_HOOK_URL`. Its value is the link Claude sent you in the chat (it starts with `https://hooks.zapier.com/hooks/catch/`).
Keep it private: anyone who has it can post videos to your channel.

## Step 3. Meta app (Facebook + Instagram)
Your Instagram must be a Business or Creator account linked to the Facebook Page (it already is).
1. Open https://developers.facebook.com > **My Apps** > **Create App** > use case **Other** > type **Business** > name `shorts` > **Create app**.
2. Left menu > **App settings** > **Basic**. Copy **App ID** and **App secret** (press Show). You need them in Step 4.
3. Open https://developers.facebook.com/tools/explorer
   * Right side, **Meta App**: choose `shorts`.
   * **Permissions**: add `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management`.
   * Press **Generate Access Token**, log in, and tick your **Page** and your **Instagram account** when asked. Copy the token it shows (short-lived).

## Step 4. Make the Facebook token permanent (never expires)
1. Paste this in a new browser tab, replacing the three CAPITAL parts, and open it:
   `https://graph.facebook.com/v21.0/oauth/access_token?grant_type=fb_exchange_token&client_id=APP_ID&client_secret=APP_SECRET&fb_exchange_token=SHORT_TOKEN`
   It shows a long `access_token`. Copy it (this one lasts 60 days, we convert it next).
2. Back in the Graph API Explorer, paste that long token into the **Access Token** box, set the request to `me/accounts` and press **Submit**.
3. In the answer, find your Page (**Learnfromanshh**). Copy **its** `access_token` value. A Page token made from a long-lived token **never expires**.
4. Add it as secret `META_PAGE_TOKEN` (Step 1).

## Step 5. Check everything
GitHub repo > **Actions** tab > (if asked, press "I understand my workflows, enable them") > **Check my setup** > **Run workflow**.
After about a minute open the run: every line should say PASS. Anything that says FAIL tells you what is wrong in plain words.
(You can also just tell Claude "setup done" and Claude reads the report.)

## Step 6. First real run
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
* Tick the **AI label** on Instagram posts in the Instagram app (Meta gives programs no switch for it).
* If Meta ever shows a "login expired" failure, redo Steps 3-4 (rare).
* The daily job needs this repository to stay **public** (Instagram fetches the video from a temporary public link, and public repos get unlimited free run time).
