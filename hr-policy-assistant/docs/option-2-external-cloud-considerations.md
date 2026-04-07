# Option 2 — External Web App + Cloud API + Hybrid Access to NAS

## Summary
Option 2 is the more practical delivery path when the build is being done outside the organization. The chat interface is hosted as a normal web app, and the backend API is hosted in a cloud platform such as AWS or Google Cloud. The backend reaches the NAS through a controlled hybrid connection or, preferably, through an on-prem retrieval service that sits next to the NAS.

This is the option to build first if organizational SharePoint/Azure access is not currently available.

## Recommended system boundary
- **Frontend shell:** externally hosted web app (React/Next, or equivalent)
- **Application/API layer:** cloud-hosted FastAPI service on AWS, Google Cloud, Render, or Railway
- **Identity:** lightweight app auth now; enterprise SSO later if available
- **Document access:** on-prem retrieval gateway or internal API near the NAS
- **Connectivity:** VPN, private tunnel, or reverse-initiated connector between cloud backend and on-prem network
- **Source documents:** policy files remain on the NAS
- **Optional SharePoint use later:** embed the hosted app into a SharePoint page when the organization is ready

## Request flow
1. User opens the hosted chat web app.
2. The browser sends the question to the cloud API.
3. The cloud API calls the retrieval gateway over the private connection.
4. The retrieval gateway reads the NAS or a local vector index.
5. The backend assembles context and calls the selected model/runtime.
6. The API returns the answer, citations, and escalation guidance.
7. The frontend renders the answer.

## Why this option is attractive
### It can be built immediately
This path does not depend on SharePoint tenant access or internal SPFx deployment rights.

### Faster iteration
The frontend and API can be deployed from Git-based workflows with fewer enterprise dependencies.

### Easier separation of concerns
The cloud app hosts the experience and orchestration logic; the on-prem side stays focused on retrieval and document access.

### Future SharePoint compatibility
If the organization later wants the assistant in SharePoint, the externally hosted app can usually be embedded or rebuilt into a more native SharePoint experience.

## Key considerations
### Frontend hosting
- The frontend should call only the application API.
- It should never call the NAS directly.
- This keeps browser code simple and avoids exposing internal file paths or shares.

### Backend hosting
- The actual app code should live in the cloud-hosted API layer.
- Good initial targets are AWS, Google Cloud, Render, or Railway.
- AWS and Google Cloud make sense if hybrid networking to on-prem resources is expected.

### NAS access
- Avoid direct NAS mounting from a public-facing app if possible.
- Prefer a retrieval gateway on the internal network that handles document reads and returns only the needed chunks.
- If direct hybrid access is required, it should be over a controlled tunnel with network restrictions.

### Security boundary
- Keep raw documents on the NAS.
- Move only minimal retrieval results across the private connection.
- Review logs carefully so retrieved sensitive text is not copied more broadly than intended.

### Authentication
- If the organization cannot provide SSO yet, start with restricted app access suitable for the prototype.
- Design the API so enterprise SSO can be layered in later without rewriting the retrieval logic.

### SharePoint compatibility
- This option can still work with SharePoint later.
- The quickest pattern is often to host the app externally and embed it in a SharePoint page when policy allows.
- If the organization later wants deeper integration, the same backend can support a future SPFx front end.

## Risks and friction points
- Hybrid networking still has to be designed carefully
- Security review is still required because the backend touches sensitive document systems
- The user experience is less native to the employee portal at the start
- Authentication may be less polished until enterprise identity is available

## When to choose Option 2
Choose this option if:
- the builder is outside the organization right now,
- a working prototype is needed sooner than tenant integration can be arranged,
- the system needs to prove the chat flow and backend behavior first,
- and SharePoint can be treated as a later packaging step rather than a day-one requirement.

## Recommended build path now
### Phase 1
- Build the hosted chat UI.
- Deploy the API.
- Stand up the retrieval gateway next to the NAS.
- Prove citation, refusal, and escalation behavior.

### Phase 2
- Add private connectivity and tighter auth.
- Improve logging, monitoring, and admin controls.

### Phase 3
- If needed, embed the hosted app into SharePoint or replace the frontend with an SPFx shell.

## Bottom line
Option 2 is the right **current** build path because it is feasible without direct organizational access. It still preserves the important rule: the frontend calls the API, and the API—not the browser—reaches the retrieval side that sits near the NAS.
