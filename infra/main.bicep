targetScope = 'subscription'

@minLength(1)
@maxLength(40)
@description('azd environment name; used to name the resource group and resources.')
param environmentName string

@minLength(1)
@description('Azure region for all resources.')
param location string

@description('Object id of the person deploying (set by azd). Gets data access to Cosmos DB for local development.')
param principalId string = ''

@description('Entra ID tenant that signs users in. Set by the preprovision hook.')
param entraTenantId string

@description('Client id of the marketplace app registration. Set by the preprovision hook.')
param entraClientId string

@description('Organization name shown in the header and hero.')
param orgName string = 'Contoso'

@description('Product name shown in the browser title and top bar.')
param productName string = 'Skills Marketplace'

@description('Brand accent colour (#rrggbb).')
param brandColor string = '#8a3ffc'

@description('Optional logo URL (https).')
param logoUrl string = ''

@description('Comma-separated sign-in names that are global admins in addition to the Marketplace.Admin app role.')
param initialAdmins string = ''

@description('Load sample marketplaces and skills on first start.')
param seedSampleData bool = true

@description('Look up group membership in Microsoft Graph when a token has too many groups (needs an admin grant; see docs/permissions.md).')
param graphGroupLookup bool = false

@description('Set by azd: whether the container app already exists (keeps the deployed image on re-provision).')
param webAppExists bool = false

@description('Minimum replicas. 1 avoids cold starts for MCP clients; 0 is cheapest.')
@minValue(0)
@maxValue(10)
param minReplicas int = 1

var tags = { 'azd-env-name': environmentName }

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${environmentName}'
  location: location
  tags: tags
}

module resources 'resources.bicep' = {
  name: 'marketplace-resources'
  scope: rg
  params: {
    location: location
    tags: tags
    resourceToken: toLower(uniqueString(subscription().id, environmentName, location))
    principalId: principalId
    entraTenantId: entraTenantId
    entraClientId: entraClientId
    orgName: orgName
    productName: productName
    brandColor: brandColor
    logoUrl: logoUrl
    initialAdmins: initialAdmins
    seedSampleData: seedSampleData
    graphGroupLookup: graphGroupLookup
    webAppExists: webAppExists
    minReplicas: minReplicas
  }
}

output AZURE_LOCATION string = location
output AZURE_TENANT_ID string = tenant().tenantId
output AZURE_RESOURCE_GROUP string = rg.name
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = resources.outputs.registryLoginServer
output SERVICE_WEB_NAME string = resources.outputs.webAppName
output WEB_URI string = resources.outputs.webUri
output MCP_URI string = '${resources.outputs.webUri}/mcp'
output COSMOS_ENDPOINT string = resources.outputs.cosmosEndpoint
output MANAGED_IDENTITY_PRINCIPAL_ID string = resources.outputs.identityPrincipalId
