# Deploying Brand Guide Generator — Beginner's Guide

This walks through putting your Brand Guide Generator online with a permanent web address, using nothing but your Chrome browser — no coding, no terminal/command-line. It's split into 6 parts. Do them in order; each one builds on the last.

**Time**: about 45–60 minutes the first time.

**Cost**: The frontend (Vercel) is free. The backend needs somewhere to permanently store your clients' data (their answers, uploaded photos, generated PowerPoints) — that requires a small paid plan, currently about **$7/month** on Render. There's a free option too, but anything saved on it can be wiped out unexpectedly, which defeats the purpose of "save and reopen later." I explain both in Part 3 so you can choose.

**The three services you'll sign up for** (all free to create an account):
- **GitHub** — just holds your project's files so the other two services can read them. Think of it as a folder in the cloud.
- **Render** — runs your backend (the part that generates PowerPoints and stores your data).
- **Vercel** — runs your frontend (the website you'll actually click around in).

---

## Part 1 — Unzip the project

1. Find the file you downloaded from this conversation: **`brand-guide-webapp.zip`**.
2. Double-click it (Mac) or right-click → **Extract All** (Windows) to unzip it.
3. You should now have a folder called `brand-guide-webapp` containing two folders inside it: `backend` and `frontend`. Keep this folder somewhere you'll remember, like your Desktop.

---

## Part 2 — Put your code on GitHub

GitHub is where Render and Vercel will pull your code from. You won't type any git commands — everything below is dragging and clicking in the browser.

### 2.1 Create a GitHub account

1. Go to **https://github.com** in Chrome.
2. Click **Sign up** (top right).
3. Enter your email, create a password, choose a username, and follow the on-screen steps (you'll verify your email).
4. Once signed in, you'll land on your GitHub homepage.

*Already have a GitHub account? Just sign in and skip to 2.2.*

### 2.2 Create a new repository

A "repository" (or "repo") is just a project folder on GitHub.

1. Click the **+** icon in the top-right corner → **New repository**.
2. **Repository name**: type `brand-guide-webapp`.
3. Leave it set to **Public** (or choose **Private** if you'd rather — both work fine with Render and Vercel's free tiers).
4. Do **not** check "Add a README file" — leave everything else unchecked.
5. Click the green **Create repository** button.

You'll land on an empty repository page with instructions. Ignore those — we're uploading through the browser instead.

### 2.3 Upload your files

1. On your new empty repository's page, look for a link that says **uploading an existing file** (it's in the middle of the page, in the sentence "...or **uploading an existing file**."). Click it.
   - If you don't see that link, click **Add file** (top right) → **Upload files**.
2. Open the `brand-guide-webapp` folder you unzipped in Part 1, in a separate Finder/Explorer window.
3. Select **both** the `backend` folder and the `frontend` folder (click `backend`, then Cmd/Ctrl-click `frontend` to select both), and also select `README.md` and `DEPLOYMENT.md` if present.
4. **Drag all of it** into the browser window, onto the area that says "Drag files here to add them to your repository."
5. Wait for the upload bar to finish — with ~75 files this can take a minute or two. Don't close the tab.
6. Scroll down to **Commit changes**, leave the default message, and click the green **Commit changes** button.

When it's done, refresh the page — you should see `backend` and `frontend` folders listed in your repository.

> **If the drag-and-drop upload fails or times out**: try uploading the `backend` folder first, commit, then go to **Add file → Upload files** again and upload the `frontend` folder separately.

---

## Part 3 — Deploy the backend (Render)

The backend is the part that stores your clients and generates PowerPoints. It needs to keep running permanently and remember your data, so this is the part with a cost decision to make.

### Free vs. paid — which to choose

| | Free | Starter ($7/mo) |
|---|---|---|
| Backend runs | Yes, but falls asleep after 15 min idle (first request after that takes ~30s to wake up) | Yes, always on |
| Your saved clients/images/decks | **Not guaranteed to survive** — Render's free tier has no permanent disk, so this data can vanish | **Persists permanently** on an attached disk |

If you're just testing this out, free is fine. If you're actually going to use this for real client work, go with Starter + a disk — otherwise you'll eventually lose saved brand guides without warning. I'll note where the choice matters below.

### 3.1 Create a Render account

1. Go to **https://render.com** in Chrome.
2. Click **Get Started**.
3. Choose **Sign up with GitHub** — this is the easiest option since it links your GitHub account automatically. Click **Authorize Render** if prompted.

### 3.2 Create the web service

1. From the Render dashboard, click **New +** (top right) → **Web Service**.
2. Under "Build and deploy from a Git repository," find **brand-guide-webapp** in the list and click **Connect**. (If you don't see it, click **Configure account** and grant Render access to that repository.)

### 3.3 Configure the service

Fill in these fields exactly:

- **Name**: `brand-guide-backend` (or anything you like — this becomes part of your URL)
- **Root Directory**: `backend`
- **Region**: pick whichever is closest to you
- **Branch**: `main`
- **Runtime**: `Python 3`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Instance Type**: choose **Free** or **Starter** based on the table above

Leave everything else as default for now — don't click Create yet.

### 3.4 Add a persistent disk (skip this if you chose Free)

If you chose the **Starter** plan:

1. Scroll down to the **Disks** section and click **Add Disk**.
2. **Name**: `brand-guide-storage`
3. **Mount Path**: `/var/data`
4. **Size**: `1 GB` is plenty to start (you can grow it later).

### 3.5 Add environment variables

Still on the same page, scroll to **Environment Variables** and add these one at a time (click **Add Environment Variable** for each):

| Key | Value |
|---|---|
| `FRONTEND_ORIGIN` | `http://localhost:3000` *(placeholder — we'll fix this in Part 5)* |
| `STORAGE_DIR` | `/var/data` *(only add this one if you attached a disk in 3.4 — skip it on the Free plan)* |
| `ANTHROPIC_API_KEY` | *(optional — only needed for the "AI Assist" button; see box below)* |

<details>
<summary><strong>Optional: getting an Anthropic API key for AI Assist</strong></summary>

1. Go to **https://console.anthropic.com** and sign up or log in.
2. Click **Settings → API Keys → Create Key**.
3. Copy the key (starts with `sk-ant-...`) and paste it as the value for `ANTHROPIC_API_KEY` above.
4. Anthropic API usage is billed separately (pay-as-you-go, quite cheap per request) — add a payment method in the Anthropic console if you want this feature. You can always add this later; without it, everything except the AI Assist button works normally.
</details>

### 3.6 Deploy

1. Click the green **Create Web Service** button at the bottom.
2. Render will start building — you'll see a log stream. This takes 2–5 minutes the first time.
3. Once you see `Uvicorn running on http://0.0.0.0:...` in the logs and a green **Live** badge at the top, it's deployed.
4. At the top of the page, copy your service's URL — it looks like `https://brand-guide-backend.onrender.com`. **Save this somewhere**, you need it in Part 4.

**Quick check**: paste your URL followed by `/api/health` into a new Chrome tab (e.g. `https://brand-guide-backend.onrender.com/api/health`). You should see `{"status":"ok"}`. If you see an error instead, jump to Troubleshooting at the bottom.

---

## Part 4 — Deploy the frontend (Vercel)

### 4.1 Create a Vercel account

1. Go to **https://vercel.com** in Chrome.
2. Click **Sign Up** → **Continue with GitHub** → **Authorize Vercel**.

### 4.2 Import your project

1. From the Vercel dashboard, click **Add New...** → **Project**.
2. Find **brand-guide-webapp** in the list and click **Import**.

### 4.3 Configure the project

1. Under **Root Directory**, click **Edit** and select `frontend`.
2. Vercel should auto-detect **Framework Preset: Next.js** — leave that as-is.
3. Expand **Environment Variables** and add:

   | Name | Value |
   |---|---|
   | `NEXT_PUBLIC_API_URL` | the Render URL you copied in step 3.6, e.g. `https://brand-guide-backend.onrender.com` |

### 4.4 Deploy

1. Click the black **Deploy** button.
2. Wait 1–3 minutes while Vercel builds your site — you'll see a build log.
3. When it finishes, click **Continue to Dashboard**, then click **Visit** (or copy the URL shown, something like `https://brand-guide-webapp.vercel.app`). **Save this URL too.**

Don't worry if the dashboard looks like it loads but clients/search don't work yet — that's expected until Part 5.

---

## Part 5 — Connect the two (fix CORS)

Your backend is currently only allowing requests from `http://localhost:3000` (the placeholder from step 3.5). Now that you have your real Vercel URL, update it:

1. Go back to your **Render** dashboard → click on your `brand-guide-backend` service.
2. Click **Environment** in the left sidebar.
3. Find `FRONTEND_ORIGIN` and click the pencil/edit icon.
4. Replace the value with your Vercel URL from step 4.4 — exactly as shown, including `https://`, no trailing slash. Example: `https://brand-guide-webapp.vercel.app`
5. Click **Save Changes**. Render will automatically redeploy (takes ~1 minute) — watch the logs until it says **Live** again.

---

## Part 6 — Test it

1. Open your Vercel URL in Chrome (e.g. `https://brand-guide-webapp.vercel.app`).
2. You should see the **Brand Guide Generator** dashboard.
3. Click **New Brand Guide**, give it a name, and click through a couple of wizard steps to confirm typing saves ("All changes saved" badge in the top right).
4. Try the **Mood Board Upload** step with a couple of test images, then **Generate Brand Guide** and confirm the download works.

If all of that works, you're done — bookmark the Vercel URL and you're set.

---

## Keeping it updated later

If I (or you) make changes to the code in the future, updating your live site means: re-upload the changed files to your GitHub repository the same way you did in Part 2.3 (GitHub will ask if you want to replace the existing files — say yes). Render and Vercel both watch your GitHub repo automatically and will redeploy within a minute or two of any upload, with no extra steps on your end.

---

## Troubleshooting

**Chrome shows a blank page / "Failed to fetch" on the dashboard**
Open Chrome's DevTools (right-click the page → Inspect → Console tab) and look for a red CORS error. This almost always means `FRONTEND_ORIGIN` on Render doesn't exactly match your Vercel URL — redo Part 5, double-checking for typos, `https://`, and no trailing slash.

**Render shows "Deploy failed"**
Click into the deploy logs. The most common cause is a typo in the Build or Start Command from step 3.3 — re-check them exactly as written.

**The site works, but every so often data or images disappear**
You're on Render's Free plan without a disk (see the table in Part 3). Upgrade to Starter and add a persistent disk (3.4) to fix this permanently.

**"AI Assist isn't configured" message**
You skipped or mistyped `ANTHROPIC_API_KEY`. See the optional box in step 3.5.

**Render free-tier site feels slow to load the first time**
Expected — free instances sleep after 15 minutes of no traffic and take ~30 seconds to wake up on the next request. Starter plan doesn't have this issue.

**Something else is broken**
Copy the exact error message (from Chrome's Console tab, or Render's/Vercel's deploy logs) and send it back to me — I can usually tell exactly what's wrong from that.
