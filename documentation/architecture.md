# Architecture and network design

## Overview

The project has two independently hosted Flask services. The web portal runs on
Azure App Service and renders the student dashboard on the server. The private
API runs on an Azure Linux Virtual Machine in a backend subnet. The portal calls
the API using its private IP address, supplied at runtime through
`BACKEND_PRIVATE_URL`. The VM has no public IP address, and the API is not
published through a public endpoint.

## Architecture diagram

```mermaid
flowchart LR
    User[Student browser] -->|HTTPS| Portal[Azure App Service<br/>Flask web portal]
    subgraph VNet[Azure Virtual Network]
        subgraph Integration[App Service integration subnet<br/>delegated to Microsoft.Web/serverFarms]
            Portal
        end
        subgraph Backend[Backend subnet]
            NSG[Network Security Group]
            VM[Azure Linux VM<br/>Flask API :5000]
            NSG --> VM
        end
    end
    Portal -->|Private IP HTTP :5000<br/>/api/health and /api/student| NSG
    NSG -->|Allow only integration subnet| VM
    GitHub[GitHub Actions] -->|Deploy portal| Portal
```

## VNet and subnet configuration

1. Create a regional Azure Virtual Network with non-overlapping address space.
   For a teaching deployment, an example is `10.20.0.0/16`; choose ranges that
   do not overlap with connected networks.
2. Create a dedicated App Service integration subnet, for example
   `10.20.1.0/26`. Delegate it to `Microsoft.Web/serverFarms`. It must be in the
   same region as the App Service and have the size required by the selected
   App Service plan and integration features (at least `/28`; `/26` provides
   additional room). Do not place VMs or private endpoints in this delegated
   subnet.
3. Create a separate backend subnet, for example `10.20.2.0/24`, for the Linux
   VM. Assign a static private IP within this subnet if you want the API URL to
   remain stable.
4. Configure **regional VNet Integration** on the App Service to use the
   integration subnet. Creating a VNet alone does not connect an App Service
   to it. VNet Integration provides private outbound connectivity from the
   app; it is not an inbound private endpoint for the web portal.
5. Keep the VM and App Service integration subnet in the same VNet, or configure
   and validate routing and peering if they are in separate VNets. Check
   effective routes and any user-defined routes/firewall policies.

## Private VM communication and NSG

Run the API on port `5000`, bound to the VM interfaces, and set
`BACKEND_PRIVATE_URL` in the App Service configuration to
`http://<VM-private-IP>:5000`. The angle-bracket value is a deployment setting,
not an address to put in source control. The App Service calls the API from its
server process; browser code never connects to the VM.

Attach a Network Security Group to the backend subnet or VM NIC and apply
least-privilege rules:

| Direction | Source | Destination | Port | Action |
|---|---|---|---:|---|
| Inbound | App Service integration subnet CIDR only | Backend VM | TCP 5000 | Allow |
| Inbound | Any other source | Backend VM | TCP 5000 | Deny |
| Inbound | Approved administration path only (for example Azure Bastion) | VM management port | As required | Allow |

Place the specific allow rule ahead of the deny rule by priority. Preserve
required Azure platform and outbound connectivity rules for VM management and
updates. Do not assign a public IP to the VM or allow port 5000 from the
internet. Use Azure Bastion, VPN, or another approved private administration
path rather than opening SSH to the world.

## Request flow

1. The student opens the public HTTPS address of the App Service.
2. The Flask portal server checks `/api/health` on the configured private API
   and renders the connection indicator into the HTML response.
3. The student submits **Get Student Details**. The browser sends a form POST
   only to the portal; it does not call the VM.
4. The portal reads `BACKEND_PRIVATE_URL` and sends a timed server-side request
   to `/api/student` using the App Service regional VNet Integration route.
5. VNet routing delivers the request to the VM private IP. The backend subnet
   NSG allows TCP 5000 only from the integration subnet.
6. The API returns JSON. The portal renders the values into the dashboard HTML
   and returns that page to the browser. If the API cannot be reached or returns
   invalid data, the portal displays a clear error without exposing credentials.

## App Service configuration checklist

- Use an App Service plan and Python runtime supported for Linux deployments;
  regional VNet Integration availability depends on the plan and region.
- Configure regional VNet Integration to the delegated subnet.
- Set `BACKEND_PRIVATE_URL` to the VM's private address and API port.
- Set the startup command to
  `gunicorn --bind=0.0.0.0:8000 web_portal:app` with the app's working directory
  set to the deployed web-portal root if the platform does not set it
  automatically.
- Enable App Service build automation (`SCM_DO_BUILD_DURING_DEPLOYMENT=true`) so
  the deployed `requirements.txt` is installed. Confirm the runtime startup
  configuration and health in App Service logs after deployment.
- Store the GitHub publish profile in the repository's Actions secrets, not in
  source control. Rotate the profile if it is ever exposed.
