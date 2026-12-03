# Hosting and GitHub publication

The website is a static React application: the analyses run in Python and export verified aggregate JSON. Hosting does not run Python, retrain models, store credentials, or accept personal information. Explorer controls operate on aggregate chart data, not live predictions.

## Temporary preview

The previous Vercel claimable/no-login endpoint was tested on 28 October 2026 and now returns instructions to use authenticated Vercel CLI, not a deployment. `scripts/deploy_preview.py` retains that legacy protocol for reference and fails explicitly when no preview URL is returned. No successful Vercel deployment or ownership-claim link is claimed.

The available no-account preview route is a **Cloudflare Quick Tunnel**. It publishes only the local static `dist/` server. It is ephemeral: the computer, static server and tunnel process must remain running; the random URL changes on restart. This is a live temporary preview, not independent permanent hosting or an uptime guarantee.

1. Run `npm ci` and `npm run build`.
2. Obtain the official `cloudflared` binary from https://github.com/cloudflare/cloudflared/releases and verify its published checksum.
3. Run `python scripts/serve_preview.py --cloudflared /path/to/cloudflared`.
4. Open the random `https://….trycloudflare.com` URL printed by the tunnel. Stop the command to stop public access.

Original datasets, private CVs, notebooks, local caches and credentials are outside the served directory and not exposed. The delivered run used official Windows release `2026.10.5`, with its SHA-256 checked against the GitHub release digest before execution. No cloud account was created and no paid service was purchased.

For a durable Vercel preview, authenticate the Vercel CLI or import the public repository in the Vercel dashboard. The retired service protocol is documented at https://github.com/vercel-labs/agent-skills/blob/main/skills/deploy-to-vercel/resources/deploy.sh.

## GitHub Pages

Suggested repository: `lovendeer/lovender-data-science-portfolio`. The supplied `github.com/lovendeer` is a user profile, not an existing repository name. All three independent analysis projects live in one repository to keep the portfolio and its evidence synchronized.

The local machine is currently authenticated to a different GitHub account. Publication to that other account is deliberately not attempted. Authenticate GitHub CLI as `lovendeer`, review the source, initialize a `main` branch if needed, commit the public-safe files, and run `powershell -File scripts/publish_github.ps1` from the repository root. The script checks the account before creating anything and does not overwrite an existing repository.

In the new repository select **Settings → Pages → Source → GitHub Actions**. The workflow tests the projects, builds the website and deploys `dist/`. Vite relative asset URLs support both a repository subpath and a domain root.

## Netlify (primary host)

`netlify.toml` holds the build settings (`npm ci && npm run build`, publish `dist`, Node.js 22). The Netlify site is connected to `lovendeer/lovender-data-science-portfolio`, so every push to `main` redeploys automatically. No environment variables are required.

## Other static hosts

Upload `dist/` to Netlify, Cloudflare Pages or Vercel. For git-integrated hosting: build command `npm run build`; output directory `dist`; Node.js 22. No environment variables or paid database are required.

## Privacy

Only the public CV in `public/cv/` is served by the website. Private application documents may contain the candidate's phone number; keep them out of public repositories. Referee names, emails and phone numbers must not be published. Verify every artifact in `public/` before deploying. The supplied portrait and professional email are intentionally public, as authorized by the user.
