# VNet-Integrated Cloud Application

A college engineering project demonstrating secure communication from an
Azure-hosted Flask web portal to a Flask API on a private Azure Linux VM. The
backend is reached using its private IP over Azure Virtual Network (VNet)
Integration; it is not exposed through a public endpoint.

## Technologies

- Python 3.10+ and Flask
- `requests` for server-to-server API calls
- Gunicorn for the Linux App Service web process
- Azure App Service, Azure Virtual Network, Network Security Groups, and Linux
  Virtual Machine
- GitHub Actions and the official `Azure/webapps-deploy` action

## Project structure

```text
VNet-Integrated-Cloud-App/
├── .github/
│   └── workflows/
│       └── azure-deployment.yml
├── application/
│   ├── web-portal/
│   │   ├── web_portal.py
│   │   ├── requirements.txt
│   │   ├── templates/
│   │   │   └── student_dashboard.html
│   │   └── static/
│   │       └── portal_style.css
│   └── private-api/
│       ├── private_api.py
│       └── requirements.txt
├── documentation/
│   └── architecture.md
├── .gitignore
└── README.md
```

## Local setup

Use Python 3.10 or later. Open two PowerShell terminals at the project root.
Create a separate virtual environment for each service:

```powershell
py -m venv application\private-api\.venv
.\application\private-api\.venv\Scripts\Activate.ps1
python -m pip install -r application\private-api\requirements.txt
```

In the second terminal:

```powershell
py -m venv application\web-portal\.venv
.\application\web-portal\.venv\Scripts\Activate.ps1
python -m pip install -r application\web-portal\requirements.txt
```

### Run the backend

In the backend terminal, from the project root:

```powershell
python application\private-api\private_api.py
```

The API listens on port `5000`. Verify it in a browser or with:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
Invoke-RestMethod http://127.0.0.1:5000/api/student
```

### Run the frontend

In the frontend terminal, from the project root, configure the local backend
URL and start the portal:

```powershell
$env:BACKEND_PRIVATE_URL = "http://127.0.0.1:5000"
python application\web-portal\web_portal.py
```

Open `http://127.0.0.1:8000`. The dashboard checks backend health when rendered;
the **Get Student Details** button submits to Flask, which calls the API
server-side. For production, set a strong `FLASK_SECRET_KEY` environment value.
The development fallback key must not be used as a production secret.

## Environment variables

| Variable | Service | Purpose |
|---|---|---|
| `BACKEND_PRIVATE_URL` | Web portal | Backend base URL, such as `http://10.20.2.4:5000` in Azure or `http://127.0.0.1:5000` locally. Set it in the runtime environment; never put the VM address into application code. |
| `PORT` | Either service | Optional listen port. Defaults to `8000` for the portal and `5000` for the API. |
| `FLASK_SECRET_KEY` | Web portal | Secret used by Flask; set a unique, strong value for production. |

The VM address in the Azure example is illustrative only. Use the actual
private IP from your own VNet and do not use a public VM IP.

## Azure deployment

Complete the network setup described in
[documentation/architecture.md](documentation/architecture.md) before deploying:

1. Create an Azure Linux App Service and a Linux VM in the intended region.
2. Create a VNet with separate delegated App Service integration and backend
   subnets. Configure regional VNet Integration on the App Service; a VNet by
   itself does not connect App Service to the VNet.
3. Do not assign a public IP to the backend VM. Configure its NSG to allow TCP
   `5000` only from the App Service integration subnet. Permit VM administration
   only through an approved private management path.
4. Install the backend API requirements on the VM and run it as a managed
   service bound to the VM interfaces on port `5000`. Confirm its private
   `/api/health` route is reachable from an allowed source.
5. In App Service **Configuration**, set `BACKEND_PRIVATE_URL` to
   `http://<VM-private-IP>:5000`. Also set `FLASK_SECRET_KEY` to a secure value.
   Configure the Gunicorn startup command
   `gunicorn --bind=0.0.0.0:8000 web_portal:app` and enable
   `SCM_DO_BUILD_DURING_DEPLOYMENT=true` so App Service installs the portal's
   `requirements.txt`.
6. Deploy only the web portal using the workflow below. The private API is
   deployed and managed separately on the VM.
7. Check App Service logs and test the dashboard. Review the VM and NSG effective
   routes if the private backend status is unavailable.

### GitHub Actions CI/CD setup

The workflow at `.github/workflows/azure-deployment.yml` runs on pushes to
`main`. It installs both services' dependencies, validates Python syntax, then
deploys `application/web-portal` with the official Azure Web Apps deployment
action.

In the GitHub repository, add these **Settings → Secrets and variables →
Actions** repository secrets:

- `AZURE_WEBAPP_NAME`: the target App Service name.
- `AZURE_WEBAPP_PUBLISH_PROFILE`: the publish profile XML downloaded from the
  target App Service's deployment settings.

The workflow does not contain Azure credentials. Keep the publish profile and
runtime secrets private; rotate them if exposed. Configure the application
settings (`BACKEND_PRIVATE_URL`, `FLASK_SECRET_KEY`, and
`SCM_DO_BUILD_DURING_DEPLOYMENT`) in Azure App Service Configuration separately.

## Testing

Check backend responses while it is running:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
Invoke-RestMethod http://127.0.0.1:5000/api/student
```

Validate the Python syntax from the project root:

```powershell
python -m compileall -q application\web-portal application\private-api
```

Then open `http://127.0.0.1:8000`, confirm the backend status is online, and
retrieve the student details. Stop the backend and reload the portal to verify
that it reports an unavailable backend with a clear message.
