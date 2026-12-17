# Registers the deployed URL as a sign-in redirect and prints where to go next.
$ErrorActionPreference = 'Stop'
$clientId = (azd env get-value ENTRA_CLIENT_ID).Trim()
$webUri = (azd env get-value WEB_URI).Trim()
$objId = (az ad app show --id $clientId --query id -o tsv)
$tmp = New-TemporaryFile
@{ spa = @{ redirectUris = @('http://localhost:8000/', "$webUri/") } } | ConvertTo-Json -Depth 5 | Set-Content -Path $tmp -Encoding utf8
az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$objId" --headers "Content-Type=application/json" --body "@$tmp" | Out-Null
Remove-Item $tmp
Write-Host ""
Write-Host "Marketplace:  $webUri"
Write-Host "MCP server:   $webUri/mcp"
Write-Host "Scope:        api://$clientId/access_as_user"
