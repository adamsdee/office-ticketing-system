# BuyBetter Service Desk

BuyBetter Service Desk is a standalone browser-based prototype for an internal helpdesk/service desk. It is separate from the existing AssetVault desktop project.

> Production conversion is in progress. The secure FastAPI backend lives in
> `backend/`; see `docs/production-migration.md`. Do not expose the legacy
> `server.py` service to an untrusted network.

## What is included

- Role dashboards for Super Admin, Admin, Team Lead, and User
- Login page for every user
- Remember me and forgot password controls on the login page
- Ticket creation with category, priority, impact, urgency, team, and channel
- 24-hour treatment countdown on every ticket
- Late flag for tickets not treated within 24 hours
- Ticket list, search, filters, detail view, comments, assignment, and status updates
- Downloadable ticket history; history editing is limited to Super Admin
- People and hierarchy view with Team Lead access limited to users under that Team Lead
- Front-end user creation and profile editing
- Admin can edit every user except Super Admin; Super Admin can edit all users
- Activity logs scoped by role
- Backend dashboard for Super Admin and Admin
- Knowledge base view
- Admin customization for ticket categories, priorities, statuses, channels, teams, impact, and urgency
- BuyBetter logo and purple company theme
- SQLite backend database for shared multi-user persistence
- Real-time activity updates through automatic backend sync

## Run

### Recommended backend mode

Python 3.13 or newer is recommended. No third-party packages are required for
the current prototype backend.

Run the backend server:

```powershell
cd "C:\Users\Buybetter Admin\Projects\office-ticketing-system"
python server.py
```

Then open:

```text
http://127.0.0.1:8000
```

The backend creates this SQLite database automatically:

```text
data/buybetter_service_desk.db
```

Copy `.env.example` values into your deployment configuration as needed. The
current standard-library server reads environment variables from the process;
it does not load `.env` files automatically.

### Tests

Run the backend regression tests with:

```powershell
python -m unittest discover -s tests -v
```

### Static fallback

You can still open `index.html` directly in a browser for offline testing, but shared database sync requires the backend server.

## Demo logins

| Role | Username | Password |
|------|----------|----------|
| Super Admin | `superadmin` | `admin123` |
| Admin | `admin` | `admin123` |
| Admin | `admin2` | `admin123` |
| Team Lead | `lead` | `lead123` |
| User | `tara` | `user123` |
| User | `victor` | `user123` |

## Next production steps

- Add authentication and password policies
- Add email/Teams notifications
- Add file attachments and approval workflows
- Add HTTPS/reverse proxy and production user-password hashing

## Deployment

The app is deployment-ready as a single Python service:

- `server.py` serves the frontend and API.
- `Dockerfile` is included for container hosting.
- `Procfile` is included for platforms that use `web: python server.py`.
- Set `PORT` if your hosting provider gives a port.
- Set `BUYBETTER_DATA_DIR` to control where the SQLite database is stored.
