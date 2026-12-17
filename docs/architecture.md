# Architecture

```mermaid
flowchart LR
  U[People in a browser] -- PKCE sign-in --> E[(Entra ID)]
  A[MCP clients: VS Code, Copilot Studio, Microsoft 365 Copilot] -- OAuth --> E
  U -- Bearer token --> CA
  A -- Bearer token /mcp --> CA
  subgraph Azure[Your subscription]
    CA[Container App: web + REST + MCP] -- managed identity --> C[(Cosmos DB serverless)]
    CA -- managed identity, optional --> G[Microsoft Graph checkMemberGroups]
    CA --> AI[Application Insights]
    R[Container Registry] -- AcrPull --> CA
  end
```

* **One container** serves the static web app, the REST API (`/api`) and the MCP server (`/mcp`,
  Streamable HTTP, stateless so it scales out).
* **One token type.** Browser and MCP clients both present an Entra ID v2 access token for
  `api://<client-id>/access_as_user`; the server checks signature, issuer, audience, expiry and scope.
* **One rules engine.** REST and MCP call the same service (`catalog.py`), which asks
  `permissions.py` for every decision.
* **Storage.** Six Cosmos DB containers (`marketplaces`, `skills`, `grants`, `submissions`, `events`,
  `likes`), partition key `/id`. Skill files are stored with the skill (packages are capped at 1 MB).
  A 10-second read cache keeps catalog pages fast.
* **Search** is keyword ranking in-process (name > tags > description/category > author). Replace
  `search.rank` with Azure AI Search for semantic ranking at larger scale.
