# Use skills in Microsoft apps

The marketplace targets five Microsoft experiences. Which path a person uses depends on the app:

| App | How a skill gets there | MCP connection |
|---|---|---|
| VS Code (GitHub Copilot) | Copy the skill folder to `.github/skills/<name>/` (project) or `~/.copilot/skills/<name>/` (personal), or ask Copilot to run `install_skill` | Yes |
| Microsoft 365 Copilot | Upload the skill `.zip`: personal skill (Plugins > Add) or agent skill (Agent Builder > Configure > Skills > Add) | Admin-registered |
| Copilot Cowork | Upload the skill `.zip` as a personal skill (Cowork > Plugins > Add); admins publish tenant-wide as a Cowork plugin | No |
| Microsoft Copilot Studio | Upload the skill `.zip` to an agent (Build > Skills > Add skill), or add the MCP server as a tool | Yes |
| Microsoft Autopilot | Upload the skill `.zip` (Plugins > Add > Upload skill) | No |

**Get skill > Download .zip** in the web app produces an upload-ready package: `SKILL.md` and its
files at the root, named `<skill-name>.zip` so it also extracts to a correctly named folder for VS Code.

Several of these experiences are in preview, and menus change. Check the current Microsoft docs before
you hand steps to users:

* VS Code: [Use Agent Skills in VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills)
* Microsoft 365 Copilot: [Build skills for Microsoft 365 Copilot Chat](https://learn.microsoft.com/en-us/plugins/build-copilot-chat-skills) and [Add skills in Agent Builder](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder-add-skills)
* Copilot Cowork: [Build or reuse skills](https://learn.microsoft.com/en-us/plugins/build-reuse-skills)
* Copilot Studio: [Create a skill for an agent](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/skills-create)
* Autopilot (Frontier preview): [Customize and extend what Autopilot can do](https://learn.microsoft.com/en-us/copilot/autopilot/plugins)

The list of apps and their install text lives in [src/app/agents.json](../src/app/agents.json).

## The MCP server

Server URL: `https://<your-app>/mcp` (Streamable HTTP). Shown in the app under **Connect your apps**.

Every request needs an Entra ID access token for scope `api://<ENTRA_CLIENT_ID>/access_as_user`.
Without one the server answers `401` with a `WWW-Authenticate` header pointing at
`/.well-known/oauth-protected-resource` (RFC 9728), which tells MCP clients where to sign in.

### VS Code (GitHub Copilot)

`.vscode/mcp.json`:

```json
{ "servers": { "skills-marketplace": { "type": "http", "url": "https://<your-app>/mcp" } } }
```

Run **MCP: List Servers**, start the server and sign in with your work account. In Copilot Chat, enable
the server's tools. If sign-in fails with a "not pre-authorized" or consent error, an admin adds VS
Code's client application as a pre-authorized client for `access_as_user` (*App registration > Expose
an API > Add a client application*), using the client id from current VS Code documentation.

### Copilot Studio

1. An admin creates a second app registration for Copilot Studio (a client): add a client secret, add
   the API permission *(your marketplace app) > access_as_user*, grant consent.
2. In Copilot Studio: agent > **Tools** > **Add tool** > **Model Context Protocol**.
3. Server URL `https://<your-app>/mcp`; Authentication **OAuth 2.0 (manual)**:
   * Client ID / secret: from step 1
   * Authorization URL: `https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/authorize`
   * Token URL: `https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/token`
   * Scope: `api://<ENTRA_CLIENT_ID>/access_as_user offline_access`
4. Copy the redirect URL Copilot Studio shows and add it to the client app registration (Web platform).

### Microsoft 365 Copilot experiences

A Microsoft 365 admin can register the server as a bring-your-own MCP server and scope it to users or
groups in the Microsoft 365 admin center (*Agents > Tools*). See
[Manage plugins, skills, and MCP servers](https://learn.microsoft.com/en-us/microsoft-agent-365/admin/manage-plugins-skills-mcp-servers).

## Tools

| Tool | Read-only | Purpose |
|---|---|---|
| `get_my_access` | Yes | Identity, global admin flag, restricted marketplaces with roles, individual grants, group check source |
| `list_skill_categories` | Yes | Catalog overview with counts |
| `list_skills` | Yes | Browse with filters and sort |
| `search_skills` | Yes | Keyword search; `agent` filter |
| `get_skill`, `get_skill_content` | Yes | Review a skill and read its files |
| `list_marketplaces` | Yes | Marketplaces with your roles |
| `install_skill` | No (counts an install) | All files + install steps for an app id (`vscode`, `m365-copilot`, `copilot-cowork`, `copilot-studio`, `autopilot`) |
| `validate_skill_contribution` | Yes | Check a package; saves nothing |
| `contribute_skill` | No | Submit for review |
| `get_contribution_status` | Yes | Your submissions and reviewer comments |
| `list_pending_reviews`, `review_submission` | Read / write | Reviewers only |

Access changes are made in the web app (not over MCP) so they always have a person in the loop.
