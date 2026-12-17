# Permissions

The rules live in one file, [src/app/permissions.py](../src/app/permissions.py), and are covered by
[tests/test_permissions.py](../tests/test_permissions.py).

## Building blocks

**Marketplaces.** Each skill belongs to one marketplace.

| Setting | Values |
|---|---|
| Visibility | `public`: everyone signed in to your tenant · `restricted`: only people with a grant |
| Who can contribute | `open`: anyone who can see it · `members`: anyone with a role on it · `admins` |

**Grants.** A grant gives one principal one role on one scope.

| Field | Meaning |
|---|---|
| `principalType` | `user` (one person) or `group` (Entra security group) |
| `principalName` / `principalId` | A person by sign-in name (UPN/email) **or** object id; a group by object id |
| `scope` | `marketplace` or `skill` |
| `role` | Marketplace: `audience`, `reviewer`, `admin`. Skill: `audience` |
| `expiresAt` | Optional date; the grant stops matching after it |

Granting by sign-in name works before the person has ever signed in.

**Skill visibility.** `inherit` (default: whoever can see the marketplace) or `restricted`
("Only people I choose"): only the people and groups granted on that skill, plus the marketplace's
reviewers and admins, plus the author.

**Global admins.** Holders of the `Marketplace.Admin` app role on the app registration, or anyone in
`INITIAL_ADMINS`. Assign the role in *Entra ID > Enterprise applications > (app) > Users and groups*.

## Who can do what

| Action | Allowed for |
|---|---|
| See / install a published skill | Anyone who can see the marketplace (and, for restricted skills, is named on it) |
| See an unpublished or archived skill | Its author, reviewers and admins of its marketplace |
| Submit | Per the marketplace's contribution setting |
| Approve / reject | Reviewers and admins of that marketplace, **never on their own submission** (global admins can when `ALLOW_ADMIN_SELF_APPROVAL=true`) |
| Feature, certify, archive | Reviewers and admins of that marketplace |
| Share a skill with named people | Its author and admins of its marketplace |
| Manage marketplace grants and settings | Admins of that marketplace |
| Create or archive marketplaces | Global admins |

## Fail closed

* Anything the caller cannot see returns `not_found`, the same as something that does not exist.
* An expired or unreadable `expiresAt` does not match.
* If group membership cannot be read, group grants simply do not match (`groupMembership: unavailable`
  in `get_my_access`); individual grants still work.

## Groups and "group overage"

The app registration emits security-group ids in the token (`groupMembershipClaims: SecurityGroup`).
If a person is in too many groups, Entra omits the list ("overage"). To handle that, let the app look
membership up in Microsoft Graph with its managed identity:

```bash
MI=$(azd env get-value MANAGED_IDENTITY_PRINCIPAL_ID)
GRAPH_SP=$(az ad sp show --id 00000003-0000-0000-c000-000000000000 --query id -o tsv)
ROLE=$(az ad sp show --id 00000003-0000-0000-c000-000000000000 --query "appRoles[?value=='GroupMember.Read.All'].id" -o tsv)
az rest --method POST --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$MI/appRoleAssignments" \
  --headers "Content-Type=application/json" \
  --body "{\"principalId\":\"$MI\",\"resourceId\":\"$GRAPH_SP\",\"appRoleId\":\"$ROLE\"}"
azd env set GRAPH_GROUP_LOOKUP true && azd provision
```

This needs a Privileged Role Administrator or Global Administrator. The app only calls
`checkMemberGroups` for the group ids that actually appear in grants.

## Audit

Every grant change, review decision, curation change, submission and install is written to the
`events` container. Global admins see it under *Marketplaces & access > Audit log*.
