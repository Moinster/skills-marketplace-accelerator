#!/bin/sh
# Registers the deployed URL as a sign-in redirect and prints where to go next.
set -eu
CLIENT_ID=$(azd env get-value ENTRA_CLIENT_ID)
WEB_URI=$(azd env get-value WEB_URI)
OBJ_ID=$(az ad app show --id "$CLIENT_ID" --query id -o tsv)
TMP=$(mktemp)
printf '{"spa":{"redirectUris":["http://localhost:8000/","%s/"]}}' "$WEB_URI" > "$TMP"
az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$OBJ_ID" \
  --headers "Content-Type=application/json" --body "@$TMP" >/dev/null
rm -f "$TMP"
echo ""
echo "Marketplace:  $WEB_URI"
echo "MCP server:   $WEB_URI/mcp"
echo "Scope:        api://$CLIENT_ID/access_as_user"
