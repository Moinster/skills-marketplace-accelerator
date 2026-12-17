#!/bin/sh
# Creates (once) the Entra ID app registration the marketplace uses for sign-in and MCP tokens.
# Needs: Azure CLI signed in (az login) as someone allowed to register applications.
set -eu

get() { v=$(azd env get-value "$1" 2>/dev/null) && printf '%s' "$v" || true; }
newid() { (uuidgen 2>/dev/null || cat /proc/sys/kernel/random/uuid) | tr 'A-Z' 'a-z'; }

TENANT_ID=$(az account show --query tenantId -o tsv)
azd env set ENTRA_TENANT_ID "$TENANT_ID" >/dev/null

ME_UPN=$(az ad signed-in-user show --query userPrincipalName -o tsv 2>/dev/null || true)
if [ -z "$(get INITIAL_ADMINS)" ] && [ -n "$ME_UPN" ]; then
  azd env set INITIAL_ADMINS "$ME_UPN" >/dev/null
  echo "Global admin: $ME_UPN (change with: azd env set INITIAL_ADMINS a@x.com,b@x.com)"
fi

CLIENT_ID=$(get ENTRA_CLIENT_ID)
if [ -n "$CLIENT_ID" ] && az ad app show --id "$CLIENT_ID" >/dev/null 2>&1; then
  echo "Using existing app registration $CLIENT_ID"
  exit 0
fi

NAME="$(get PRODUCT_NAME)"; [ -n "$NAME" ] || NAME="Skills Marketplace"
NAME="$NAME ($(get AZURE_ENV_NAME))"
SCOPE_ID=$(newid); ROLE_ID=$(newid)
TMP=$(mktemp)

echo "Creating app registration '$NAME'..."
APP_ID=$(az ad app create --display-name "$NAME" --sign-in-audience AzureADMyOrg --query appId -o tsv)
OBJ_ID=$(az ad app show --id "$APP_ID" --query id -o tsv)

cat > "$TMP" <<JSON
{
  "identifierUris": ["api://$APP_ID"],
  "groupMembershipClaims": "SecurityGroup",
  "api": {
    "requestedAccessTokenVersion": 2,
    "oauth2PermissionScopes": [{
      "id": "$SCOPE_ID", "value": "access_as_user", "type": "User", "isEnabled": true,
      "adminConsentDisplayName": "Use the skills marketplace",
      "adminConsentDescription": "Lets the app and MCP clients find, install and submit skills as the signed-in user.",
      "userConsentDisplayName": "Use the skills marketplace",
      "userConsentDescription": "Find, install and submit skills as you."
    }]
  },
  "appRoles": [{
    "id": "$ROLE_ID", "value": "Marketplace.Admin", "displayName": "Marketplace admin",
    "description": "Global admin of every marketplace: manage access, review and curate.",
    "allowedMemberTypes": ["User"], "isEnabled": true
  }],
  "spa": { "redirectUris": ["http://localhost:8000/"] }
}
JSON
az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$OBJ_ID" \
  --headers "Content-Type=application/json" --body "@$TMP" >/dev/null

# The web app requests its own API scope.
cat > "$TMP" <<JSON
{ "requiredResourceAccess": [{ "resourceAppId": "$APP_ID", "resourceAccess": [{ "id": "$SCOPE_ID", "type": "Scope" }] }] }
JSON
az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$OBJ_ID" \
  --headers "Content-Type=application/json" --body "@$TMP" >/dev/null

SP_ID=$(az ad sp create --id "$APP_ID" --query id -o tsv 2>/dev/null || az ad sp show --id "$APP_ID" --query id -o tsv)
ME_ID=$(az ad signed-in-user show --query id -o tsv 2>/dev/null || true)
if [ -n "$ME_ID" ]; then
  printf '{"principalId":"%s","resourceId":"%s","appRoleId":"%s"}' "$ME_ID" "$SP_ID" "$ROLE_ID" > "$TMP"
  az rest --method POST --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignedTo" \
    --headers "Content-Type=application/json" --body "@$TMP" >/dev/null 2>&1 \
    && echo "Assigned you the Marketplace.Admin role." || echo "Could not assign Marketplace.Admin; INITIAL_ADMINS still makes you an admin."
fi
az ad app permission admin-consent --id "$APP_ID" >/dev/null 2>&1 \
  && echo "Granted tenant-wide consent for the access_as_user scope." \
  || echo "NOTE: ask an Entra admin to grant consent for '$NAME' (Entra ID > App registrations > API permissions), or users will see a consent prompt."
rm -f "$TMP"

azd env set ENTRA_CLIENT_ID "$APP_ID" >/dev/null
echo "App registration ready: $APP_ID"
