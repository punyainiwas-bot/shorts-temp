# One-time setup (about 25 minutes, then never again)

Everything below is free. After this, a short is made and posted every day at 18:15 IST with nobody touching anything.
You only ever do this once. A laptop browser is easiest; a phone browser works too (use "Desktop site").

You will collect **4 secret values** and paste them into GitHub:

| Secret name | What it is | Step |
|---|---|---|
| `YT_CLIENT_ID` | Google app ID | 2 |
| `YT_CLIENT_SECRET` | Google app password | 2 |
| `YT_REFRESH_TOKEN` | permanent YouTube login | 3 |
| `META_PAGE_TOKEN` | permanent Facebook + Instagram login | 5-6 |

---

## Step 1. Where secrets go (you will use this 4 times)
1. Open https://github.com/punyainiwas-bot/shorts-temp
2. **Settings** (top tab) > **Secrets and variables** > **Actions** > **New repository secret**.
3. Type the *Name* exactly as in the table, paste the *Secret*, press **Add secret**.
4. Also check **Settings > Actions > General > Workflow permissions** says **Read and write permissions**, then **Save**.

## Step 2. Google app (YouTube)
1. Open https://console.cloud.google.com and sign in with the Google account that owns the YouTube channel.
2. Top bar > project list > **New project** > name it `shorts` > **Create**.
3. Menu > **APIs & Services** > **Library** > search **YouTube Data API v3** > **Enable**.
4. Menu > **APIs & Services** > **OAuth consent screen** (or "Google Auth Platform"):
   * User type **External**, App name `shorts`, your email for support and developer contact, **Save**.
   * **Publishing status: click "Publish app" > Confirm.** (Important. If you skip this, the login stops working after 7 days.)
5. Menu > **APIs & Services** > **Credentials** > **Create credentials** > **OAuth client ID**:
   * Application type **Web application**, name `shorts`.
   * Under **Authorized redirect URIs** click **Add URI** and paste: `https://developers.google.com/oauthplayground`
   * **Create**. Copy the **Client ID** and **Client secret**. Add them as secrets `YT_CLIENT_ID` and `YT_CLIENT_SECRET` (Step 1).

## Step 3. Permanent YouTube login
1. Open https://developers.google.com/oauthplayground
2. Click the **gear icon** (top right). Tick **Use your own OAuth credentials**. Paste your Client ID and Client secret. Close.
3. In the left box (Step 1 "Select & authorize APIs") type this into the "Input your own scopes" field and press **Authorize APIs**:
   `https://www.googleapis.com/auth/youtube`
4. Choose the Google account (and the **LearnfromAnshh channel** if asked). If it says *"Google hasn't verified this app"*: **Advanced** > **Go to shorts (unsafe)** > **Continue** > **Allow**. This is your own app, it is safe.
5. Press **Exchange authorization code for tokens**. Copy the **Refresh token** (starts with `1//`).
6. Add it as secret `YT_REFRESH_TOKEN`.

## Step 4. Create the playlist once (if you do not have it)
In YouTube Studio make a playlist called **News Explained**. The bot adds every short to it automatically.

## Step 5. Meta app (Facebook + Instagram)
Your Instagram must be a Business or Creator account linked to the Facebook Page (it already is).
1. Open https://developers.facebook.com > **My Apps** > **Create App** > use case **Other** > type **Business** > name `shorts` > **Create app**.
2. Left menu > **App settings** > **Basic**. Copy **App ID** and **App secret** (press Show). You need them in Step 6.
3. Open https://developers.facebook.com/tools/explorer
   * Right side, **Meta App**: choose `shorts`.
   * **Permissions**: add `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management`.
   * Press **Generate Access Token**, log in, and tick your **Page** and your **Instagram account** when asked. Copy the token it shows (short-lived).

## Step 6. Make it permanent (never expires)
1. Paste this in a new browser tab, replacing the three CAPITAL parts, and open it:
   `https://graph.facebook.com/v21.0/oauth/access_token?grant_type=fb_exchange_token&client_id=APP_ID&client_secret=APP_SECRET&fb_exchange_token=SHORT_TOKEN`
   It shows a long `access_token`. Copy it (this one lasts 60 days, we convert it next).
2. Back in the Graph API Explorer, paste that long token into the **Access Token** box, set the request to `me/accounts` and press **Submit**.
3. In the answer, find your Page (**Learnfromanshh**). Copy **its** `access_token` value. A Page token made from a long-lived token **never expires**.
4. Add it as secret `META_PAGE_TOKEN`.

## Step 7. Check everything
GitHub repo > **Actions** tab > (if asked, press "I understand my workflows, enable them") > **Check my setup** > **Run workflow**.
After about a minute open the run: every line should say PASS. Anything that says FAIL tells you what is wrong in plain words.
(You can also just tell Claude "setup done" and Claude reads the report.)

## Step 8. First real run
**Actions** > **Daily short** > **Run workflow**. Tick **Dry run** the first time if you want to see the video before anything is posted
(it appears under the run's **Artifacts** > `short`). After that you do nothing: it runs by itself every day.

---

### What happens every day (nobody involved)
1. Reads what is trending in India and the US right now (Google Trends), skips politics, crime and tragedies.
2. Reads 2 to 3 news articles about the topic.
3. An open-source AI model (Qwen2.5, running inside the job) writes the script from those articles only, then a second pass checks every line against the articles. If a line cannot be backed up, it is rewritten; if the whole topic fails, another topic is tried. A day is skipped rather than posting something unchecked.
4. Anshhu narrates it (Kokoro voice), the video is drawn in code and rendered.
5. Posted to YouTube (public, AI-generated label on, News Explained playlist, thumbnail, translated titles), the Facebook Page, and an Instagram Reel.
6. `state/last_run.json` records what happened. If a day fails, GitHub emails you.

### Things only you can do (the platforms do not let a program do them)
* Tick the **AI label** on Instagram posts in the Instagram app (Meta gives programs no switch for it).
* If Google or Meta ever shows a "login expired" failure, redo Step 3 or Steps 5-6 (rare).
