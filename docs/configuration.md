# Configuration

Set with `azd env set NAME value`, then `azd provision` (or `azd up`). Locally, use environment variables.

| Variable | Default | Purpose |
|---|---|---|
| `ORG_NAME` | `Contoso` | Organization name in the header and hero |
| `PRODUCT_NAME` | `Skills Marketplace` | Product name in the title bar and app registration |
| `BRAND_COLOR` | `#8a3ffc` | Accent colour (#rrggbb); a lighter tint is derived automatically |
| `LOGO_URL` | built-in mark | https URL of a square logo |
| `INITIAL_ADMINS` | the deploying user | Comma-separated sign-in names that are global admins |
| `SEED_SAMPLE_DATA` | `true` | Load sample marketplaces and skills when the database is empty |
| `GRAPH_GROUP_LOOKUP` | `false` | Resolve group overage through Microsoft Graph (see permissions.md) |
| `MIN_REPLICAS` | `1` | `0` scales to zero when idle |
| `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID` | set by the hook | Reuse an existing app registration by setting these before `azd up` |

App settings you can add to the container app: `ALLOW_ADMIN_SELF_APPROVAL` (default `true`),
`MAX_PACKAGE_BYTES` (default `1000000`), `LOG_LEVEL`.

Local-only: `AUTH_MODE=dev` (demo personas; refused on Azure), `STORE=memory|file|cosmos`,
`DATA_FILE` (for `file`), `COSMOS_ENDPOINT`, `PUBLIC_BASE_URL`, `AGENTS_FILE`, `SAMPLES_DIR`.
