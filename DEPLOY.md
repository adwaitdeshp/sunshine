# Putting Sunshine online (Render, free)

Created by Adwait Deshpande.

Sunshine runs as **one** Docker service: the website (Next.js) and the calculation
engine (FastAPI + Swiss Ephemeris) live in the same container, so there is one web
address, no CORS setup and nothing else to wire together. `render.yaml` tells Render
how to build it from `Dockerfile`.

## One-time setup (about 10 minutes, all clicks)

1. Go to <https://render.com> and click **Get Started**. Choose **GitHub** and sign in
   as `adwaitdeshp`. Approve the access Render asks for.
2. In the Render dashboard click **New +** (top right) and choose **Blueprint**.
3. Under *Connect a repository*, click **Configure GitHub** (or *Connect account*).
   On the GitHub page, choose **Only select repositories**, pick **sunshine**, and
   click **Install / Save**. You land back in Render.
4. Click **Connect** next to `adwaitdeshp/sunshine`.
5. Give the Blueprint any name (e.g. `sunshine`), leave the branch as **main**, and
   click **Deploy Blueprint** (or **Apply**). Render shows one service,
   `sunshine-kundli`, on the **Free** plan.
6. Wait for the build (first one takes 5 to 10 minutes). When the status says
   **Live**, the address is shown at the top of the service page, like
   `https://sunshine-kundli.onrender.com`. Open it on any phone.

Every later merge to `main` redeploys automatically.

## Good to know about the free plan

- After 15 minutes with no visitors the service goes to sleep. The next visitor waits
  about a minute while it wakes up, then it is fast again.
- 750 free hours a month, which is enough for one always-on service.
- 512 MB memory; Sunshine uses about 190 MB.

## Optional: password protect the site

In Render, open the service, then **Environment** > **Add Environment Variable**:

| Key | Value |
|---|---|
| `SUNSHINE_PASSWORD` | the password you want |
| `SUNSHINE_USERNAME` | optional, defaults to `sunshine` |

Click **Save Changes**; Render redeploys. Phones then show a login box once.
Delete the variable to open the site again.

## Optional: AI narrative

Set `SUNSHINE_LLM_PROVIDER` (`anthropic` or `gemini`) plus that provider's API key
variable the same way. Without it the offline Parashari rules are used.

## Licence reminder

Swiss Ephemeris is AGPL or commercial. A public website using it must either offer
its complete source code to visitors (AGPL) or hold the Swiss Ephemeris Professional
Licence from Astrodienst. See `NOTICE`.

## Run the same container locally

```bash
docker build -t sunshine .
docker run -p 10000:10000 sunshine      # open http://localhost:10000
```
