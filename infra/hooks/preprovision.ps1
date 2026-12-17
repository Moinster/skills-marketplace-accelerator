# Creates (once) the Entra ID app registration the marketplace uses for sign-in and MCP tokens.
# Needs: Azure CLI signed in (az login) as someone allowed to register applications.
$ErrorActionPreference = 'Stop'
function Get-AzdValue($name) { $v = azd env get-value $name 2>$null; if ($LASTEXITCODE -ne 0) { return '' }; return "$v".Trim() }
function Invoke-Graph($method, $uri, $obj) {
  $tmp = New-TemporaryFile
  $obj | ConvertTo-Json -Depth 10 | Set-Content -Path $tmp -Encoding utf8
  az rest --method $method --uri $uri --headers "Content-Type=application/json" --body "@$tmp" | Out-Null
  $ok = $LASTEXITCODE -eq 0
  Remove-Item $tmp
  return $ok
}

$tenantId = (az account show --query tenantId -o tsv)
azd env set ENTRA_TENANT_ID $tenantId | Out-Null

$meUpn = (az ad signed-in-user show --query userPrincipalName -o tsv 2>$null)
if (-not (Get-AzdValue 'INITIAL_ADMINS') -and $meUpn) {
  azd env set INITIAL_ADMINS $meUpn | Out-Null
  Write-Host "Global admin: $meUpn (change with: azd env set INITIAL_ADMINS a@x.com,b@x.com)"
}

$clientId = Get-AzdValue 'ENTRA_CLIENT_ID'
if ($clientId) {
  az ad app show --id $clientId 2>$null | Out-Null
  if ($LASTEXITCODE -eq 0) { Write-Host "Using existing app registration $clientId"; exit 0 }
}

$product = Get-AzdValue 'PRODUCT_NAME'; if (-not $product) { $product = 'Skills Marketplace' }
$name = "$product ($(Get-AzdValue 'AZURE_ENV_NAME'))"
$scopeId = [guid]::NewGuid().ToString(); $roleId = [guid]::NewGuid().ToString()

Write-Host "Creating app registration '$name'..."
$appId = (az ad app create --display-name $name --sign-in-audience AzureADMyOrg --query appId -o tsv)
$objId = (az ad app show --id $appId --query id -o tsv)

Invoke-Graph PATCH "https://graph.microsoft.com/v1.0/applications/$objId" @{
  identifierUris = @("api://$appId")
  groupMembershipClaims = 'SecurityGroup'
  api = @{
    requestedAccessTokenVersion = 2
    oauth2PermissionScopes = @(@{
      id = $scopeId; value = 'access_as_user'; type = 'User'; isEnabled = $true
      adminConsentDisplayName = 'Use the skills marketplace'
      adminConsentDescription = 'Lets the app and MCP clients find, install and submit skills as the signed-in user.'
      userConsentDisplayName = 'Use the skills marketplace'
      userConsentDescription = 'Find, install and submit skills as you.'
    })
  }
  appRoles = @(@{
    id = $roleId; value = 'Marketplace.Admin'; displayName = 'Marketplace admin'
    description = 'Global admin of every marketplace: manage access, review and curate.'
    allowedMemberTypes = @('User'); isEnabled = $true
  })
  spa = @{ redirectUris = @('http://localhost:8000/') }
} | Out-Null

Invoke-Graph PATCH "https://graph.microsoft.com/v1.0/applications/$objId" @{
  requiredResourceAccess = @(@{ resourceAppId = $appId; resourceAccess = @(@{ id = $scopeId; type = 'Scope' }) })
} | Out-Null

$spId = (az ad sp create --id $appId --query id -o tsv 2>$null)
if (-not $spId) { $spId = (az ad sp show --id $appId --query id -o tsv) }
$meId = (az ad signed-in-user show --query id -o tsv 2>$null)
if ($meId) {
  if (Invoke-Graph POST "https://graph.microsoft.com/v1.0/servicePrincipals/$spId/appRoleAssignedTo" @{ principalId = $meId; resourceId = $spId; appRoleId = $roleId }) {
    Write-Host 'Assigned you the Marketplace.Admin role.'
  } else { Write-Host 'Could not assign Marketplace.Admin; INITIAL_ADMINS still makes you an admin.' }
}
az ad app permission admin-consent --id $appId 2>$null | Out-Null
if ($LASTEXITCODE -eq 0) { Write-Host 'Granted tenant-wide consent for the access_as_user scope.' }
else { Write-Host "NOTE: ask an Entra admin to grant consent for '$name' (Entra ID > App registrations > API permissions), or users will see a consent prompt." }

azd env set ENTRA_CLIENT_ID $appId | Out-Null
Write-Host "App registration ready: $appId"
