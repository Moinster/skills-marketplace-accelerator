# Security notes

* **No secrets.** The app uses a managed identity; Cosmos DB has key auth disabled; the browser uses
  PKCE with no client secret.
* **Tokens.** RS256 signature from your tenant's keys, issuer, audience (`api://<client-id>`), expiry
  and the `access_as_user` delegated scope are all checked. App-only tokens are rejected.
* **Demo sign-in** (`AUTH_MODE=dev`) trusts a header and is refused when the app detects Azure.
* **No probing.** Hidden and missing items return the same `not_found`.
* **Skill content is untrusted.** Submissions are checked for unsafe paths, binaries, size, credentials
  (private keys, common token formats), invisible/bidirectional characters, and phrases that try to
  override an agent's rules (flagged for the reviewer). A person must approve before anyone else can
  see a skill, and nobody approves their own work. The web app renders Markdown after escaping all HTML
  and sets a strict Content-Security-Policy.
* **MCP.** Tool descriptions tell agents to treat skill content as data and to confirm with the user
  before submitting or reviewing. Access changes are web-only.
* **Audit.** Grants, reviews, curation, submissions and installs are logged with who and when.
* **Hardening for production:** private endpoints for Cosmos DB and the registry, Container Apps in a
  VNet, a WAF in front (Front Door or Application Gateway), Conditional Access on the app registration,
  and Defender for Cloud.
