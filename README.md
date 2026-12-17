# Skills Marketplace Accelerator

A self-hosted marketplace where an organization **finds, shares, reviews and installs agent skills**
(folders with a `SKILL.md`), with access control down to the individual person and a built-in
**MCP server**, for Microsoft apps: VS Code (GitHub Copilot), Microsoft 365 Copilot, Copilot Cowork,
Microsoft Copilot Studio and Microsoft Autopilot.

Deploys into your own Azure subscription and Entra ID tenant with one command.

| | |
|---|---|
| **Web app** | Dark, brandable catalog: home with featured skills and live activity, filters by category / marketplace / platform, certified-only toggle, skill pages with Markdown preview, likes, per-app install steps and an upload-ready .zip |
| **MCP server** | `/mcp` (Streamable HTTP). Tools: `get_my_access`, `list_skill_categories`, `list_skills`, `search_skills`, `get_skill`, `get_skill_content`, `install_skill`, `validate_skill_contribution`, `contribute_skill`, `get_contribution_status`, `list_pending_reviews`, `review_submission`, `list_marketplaces` |
| **Access control** | Public and restricted marketplaces; roles **audience / reviewer / admin** granted to a **person** (by sign-in name or object id) or an **Entra group**; any skill can be shared with **named individuals only**; grants can **expire**; global admins via an Entra app role |
| **Governance** | Every submission is checked automatically (format, size, file types, secrets, hidden characters, instruction-override phrases), then approved by a reviewer. No self-approval. Full audit log |
| **Azure** | Container Apps, Cosmos DB (serverless), Container Registry, Log Analytics + Application Insights, one managed identity. **No keys or secrets**: Cosmos DB key auth is disabled |

> This is a starting point provided as-is under the MIT license, not a supported Microsoft product.
> Review it with your security team before production use.

---

## Deploy (about 10 minutes)

**You need:** an Azure subscription where you are **Owner** (or Contributor + User Access Administrator),
permission to **register applications** in Entra ID, the [Azure Developer CLI](https://aka.ms/azd-install)
and the [Azure CLI](https://aka.ms/installazurecli). Docker is not required (the image builds in Azure).

```bash
git clone <this repo> && cd skills-marketplace-accelerator
az login
azd auth login
azd env new contoso-skills          # any name
azd env set ORG_NAME "Contoso"      # optional: your organization name in the header
azd up                              # pick subscription + region when asked
```

`azd up` will:

1. **Create an Entra ID app registration** (once) with the `access_as_user` scope, a `Marketplace.Admin`
   app role assigned to you, and group claims ([infra/hooks/preprovision.sh](infra/hooks/preprovision.sh)).
2. **Provision** the Azure resources ([infra/](infra/)).
3. **Build and deploy** the container.
4. **Register the site URL** for sign-in and print the marketplace and MCP URLs.

Open the printed URL and sign in. You are a global admin. Sample skills load on first start
(run `azd env set SEED_SAMPLE_DATA false` before the first deploy to start empty).

If your tenant requires admin consent, an Entra admin grants it once in
*Entra ID > App registrations > (your app) > API permissions*. The script tells you if this is needed.

## Live demo on GitHub Pages

The repo publishes a **read-only demo** to GitHub Pages on every push to `main`
([.github/workflows/pages.yml](.github/workflows/pages.yml)). It uses the sample data and the five demo
personas, so anyone can click through the catalog, skill pages, per-app install steps and the permission
model without an Azure subscription. Likes, contributions, reviews and access changes are turned off.

To turn it on in your copy: **Settings > Pages > Build and deployment > Source: GitHub Actions**, then
run the *Deploy demo to GitHub Pages* workflow (or push to `main`). Build it locally with
`python scripts/build_pages.py` (output in `_site/`).

The demo is a preview only. Your organization's marketplace runs in Azure (above), with Entra ID sign-in
and real data.

## Try it locally (no Azure)

The preview runs on Python 3.10+ with **no packages to install**. It serves the web app and the REST API with sample data and demo personas. The MCP endpoint needs the full app (below).

**macOS / Linux**

```bash
cd src
python3 -m app.devserver
```

**Windows (Command Prompt or PowerShell)**

```powershell
cd src
python -m app.devserver
```

Open http://localhost:8000. It runs with sample data and five **demo personas** (avatar menu, top right)
so you can see how access changes person by person: an admin, a reviewer, a Finance group member, a
seller with individual grants, and a new hire with no grants. Demo sign-in is refused when running in Azure.

If you see `ModuleNotFoundError`, you are on an older copy of this repo. Pull the latest version.

**Full app with MCP (optional, closer to production)**

```bash
cd src
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set AUTH_MODE=dev   # PowerShell: $env:AUTH_MODE="dev"   macOS/Linux: export AUTH_MODE=dev
uvicorn app.main:app --port 8000
```

Tests: `python -m unittest discover -s tests` from the repo root (MCP tests run when the full requirements are installed).

## Who can see what

| | Find & install | Approve submissions | Manage access & settings |
|---|---|---|---|
| Everyone signed in (public marketplaces) | Yes | | |
| `audience` on a restricted marketplace | Yes | | |
| `reviewer` | Yes | Yes | |
| `admin` | Yes | Yes | Yes |
| Named on one skill (skill set to "Only people I choose") | That skill | | |
| Global admin (`Marketplace.Admin` app role or `INITIAL_ADMINS`) | Everything | Everything | Everything |

Authors always see their own skills and submissions. Hidden items return *not found*, exactly like
items that do not exist. Details: [docs/permissions.md](docs/permissions.md).

## Where skills can be used

Skills install in five Microsoft experiences: **VS Code (GitHub Copilot)**, **Microsoft 365 Copilot**,
**Copilot Cowork**, **Microsoft Copilot Studio** and **Microsoft Autopilot**. Every skill page has a
**Get skill** button with steps for each one and an upload-ready `.zip`.

VS Code and Copilot Studio can also connect to the marketplace's MCP server at `https://<your-app>/mcp`
to search and install skills from chat. Each person signs in with their own work account and sees only
what they are allowed to. Steps for every app: [docs/connect-agents.md](docs/connect-agents.md).

## Make it yours

| Setting | How |
|---|---|
| Organization name, product name, accent colour, logo | `azd env set ORG_NAME …`, `PRODUCT_NAME`, `BRAND_COLOR` (#rrggbb), `LOGO_URL`, then `azd provision` |
| Supported Microsoft apps and their install steps | [src/app/agents.json](src/app/agents.json) |
| Starter skills and marketplaces | [src/samples/](src/samples/) |
| Look and feel | CSS variables at the top of [src/web/styles.css](src/web/styles.css) |

All settings: [docs/configuration.md](docs/configuration.md). Branding guide: [docs/customizing.md](docs/customizing.md).

## What gets deployed

| Resource | Purpose | Notes |
|---|---|---|
| Container App (+ environment) | Web app, REST API, MCP server | 0.5 vCPU / 1 GiB, 1–5 replicas. `azd env set MIN_REPLICAS 0` for lowest cost (adds cold starts) |
| Cosmos DB for NoSQL, serverless | Catalog, grants, submissions, audit | Entra-only auth (keys disabled) |
| Container Registry, Basic | App image | Pulled with the managed identity |
| Log Analytics + Application Insights | Logs and telemetry | 30-day retention |
| User-assigned managed identity | The app's only credential | AcrPull + Cosmos DB Data Contributor |

Estimate costs for your region with the [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/).

## Repository layout

```
azure.yaml                 azd project (service "web" + hooks)
infra/                     Bicep (main.bicep, resources.bicep) and Entra setup hooks
src/app/                   Python service: permissions, catalog, validation, REST API, MCP server
src/web/                   Web app (vanilla JS + CSS, no build step)
src/samples/               Starter skills, marketplaces and demo personas
tests/                     Unit, API and MCP tests
docs/                      Architecture, permissions, agents, configuration, security
.github/workflows/         CI (tests, Bicep, container build) and azd deployment via OIDC
```

## Roadmap ideas

Semantic search with Azure AI Search · plugins, MCP servers and agents as asset types · the MCP Skills
extension (`skills/list`) once it stabilizes · a Teams app · private networking (VNet + private endpoints).
