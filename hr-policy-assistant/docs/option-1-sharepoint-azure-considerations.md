# Option 1 — SharePoint SPFx + Azure API + On-Prem Retrieval

## Summary
Option 1 is the tighter enterprise pattern. The chat experience lives inside a SharePoint page as an SPFx web part, while the application logic runs in an Azure-hosted API. Sensitive policy documents stay on the NAS and are reached through an internal retrieval service on the organization network.

This option is the best architectural fit when the build is happening from inside the organization and the project can use existing Microsoft 365, Entra ID, SharePoint, and Azure controls.

## Recommended system boundary
- **Frontend shell:** SharePoint Online page with an SPFx chat web part
- **Application/API layer:** Azure App Service, Container Apps, or a VM-hosted FastAPI service
- **Identity:** Microsoft Entra ID
- **Document access:** on-prem retrieval service or document gateway near the NAS
- **Source documents:** policy files on the NAS
- **Optional model/runtime:** approved internal model endpoint, Azure-hosted model, or on-prem inference service behind the same boundary

## Request flow
1. Employee opens the SharePoint page.
2. The SPFx web part sends the question to the Azure API.
3. The Azure API applies authentication and policy logic.
4. The API calls the on-prem retrieval service.
5. The retrieval service reads policy files or an index stored near the NAS.
6. The backend assembles the prompt, calls the approved model/runtime, and returns the answer.
7. The SharePoint web part renders the answer, citations, and any escalation guidance.

## Why this option is attractive
### Native fit with the organization workspace
Employees already use SharePoint, so the assistant appears in a familiar place rather than as a separate tool.

### Stronger identity alignment
Entra ID can be used for user identity, access control, and later RBAC for HR/admin functions.

### Cleaner enterprise governance
This design fits better with audit, logging, document ownership, environment separation, and future support by internal IT.

### Better long-term maintainability
The UI, API, and retrieval boundary are separated. The model runtime can be changed later without redesigning the SharePoint experience.

## Key considerations
### SharePoint integration
- Building an SPFx web part is more involved than embedding an external page.
- The organization will usually need tenant admin support for deployment, permission grants, and testing.
- Styling and authentication are cleaner, but the delivery process is more formal.

### Backend hosting
- Azure is the natural match if SharePoint and Entra are already in scope.
- The actual app code should live in the Azure-hosted API layer, not in SharePoint itself.
- SharePoint should be treated as the presentation shell.

### NAS access
- The frontend should never access the NAS directly.
- The preferred design is to place a retrieval service close to the NAS and let the Azure API call it over a controlled network connection.
- This is usually cleaner than trying to mount the NAS directly inside the cloud app.

### Security boundary
- Documents should remain on approved infrastructure.
- The retrieval service should return only the chunks or metadata needed for answer generation.
- Logging should be reviewed so sensitive content is not copied into unnecessary cloud logs.

### Operational dependencies
- Requires organization access for SharePoint deployment, Entra app registration, and Azure configuration.
- Usually requires more coordination with IT/security than Option 2.
- Best suited for an internal deployment track rather than an external prototype.

## Risks and friction points
- Longer approval cycle
- Dependency on tenant-level configuration and internal administrators
- More moving parts to get working the first time
- Harder to prototype quickly if the builder is outside the organization

## When to choose Option 1
Choose this option if:
- the organization wants the assistant directly in SharePoint,
- internal identity and governance matter from day one,
- tenant and Azure access are available,
- and the system is intended to move toward a supported internal product.

## Bottom line
Option 1 is the better **enterprise** architecture, but it assumes organizational access and support. It is the right target state if the solution will ultimately live inside the company environment.
