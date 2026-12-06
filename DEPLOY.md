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

## Optional: see who visits (free, GoatCounter)

GoatCounter is a free, cookie-free visitor counter. It shows how many visits,
which pages, countries, phone/computer type, browser and where visitors came from.
It cannot show names or who exactly visited (that would need a login).

1. Go to <https://www.goatcounter.com>, click **Sign up**.
2. For **Code** type `sunshine-kundli` (or any free name), fill in email and password,
   and click **Sign up**. Your stats page is `https://sunshine-kundli.goatcounter.com`.
3. In Render, open the service, then **Environment** > **Add Environment Variable**:
   key `SUNSHINE_GOATCOUNTER`, value `sunshine-kundli` (the code from step 2).
   Click **Save Changes**.

## Licence (AGPL-3.0)

Sunshine is free software under the GNU AGPL-3.0, the same licence as the Swiss
Ephemeris it uses. Every page links to the source code in the footer. For that link
to work for visitors, the GitHub repository must be **public**
(GitHub > sunshine > Settings > General > Danger Zone > Change visibility > Public).
The "Created by Adwait Deshpande" credit must be kept by anyone who copies it (NOTICE).

## Going private later

If you later want the code private again (for example to sell the app):

1. Buy the **Swiss Ephemeris Professional Licence** from Astrodienst
   (<https://www.astro.com/swisseph/>). This replaces the AGPL for the ephemeris.
2. Change Sunshine's own licence: replace `LICENSE` and `NOTICE` with your new terms
   and remove the "Source code" link from the footer (`frontend/src/lib/brand.ts`,
   `frontend/src/app/layout.tsx`). Ask Claude to do this step.
3. Make the repository private: GitHub > sunshine > **Settings** > **General** >
   **Danger Zone** > **Change visibility** > **Private**. Render keeps deploying.

Versions already published under the AGPL stay AGPL: anyone who downloaded them
may keep using and sharing those copies. Only new versions are covered by the new licence.

## Run the same container locally

```bash
docker build -t sunshine .
docker run -p 10000:10000 sunshine      # open http://localhost:10000
```
