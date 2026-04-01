# Deploy to Pi automation (auto ports)

## Files
- `deploy_to_pi_auto.py` — main deploy script
- `deploy_to_pi_auto.ps1` — PowerShell wrapper

## What changed
Ports are now auto-selected.

The script checks which ports are already in use on the Pi and picks the **lowest available full port set** starting from:

- HTTP: 81
- MySQL: 3307
- phpMyAdmin: 8081
- Mailpit UI: 8026
- Mailpit SMTP: 1026

That means if a project is removed, its port set becomes available again and the next project will reuse that lowest free slot.

## Before first use
Clean your template at `/opt/pi-webserver`:
1. Remove all `container_name:` lines from `docker-compose.yml`
2. Keep `site/`, `php/`, `nginx/`, and `docker-compose.yml` inside the template
3. Make sure `docker compose up -d --build` works in the template

## Example
```powershell
.\deploy_to_pi_auto.ps1 `
  -ProjectName troapel-barbershop `
  -LocalPath "D:\Desktop\projects\troapel_barbershop\back-end"
```

## What it automates
- copies the Pi template to `/opt/<project-name>`
- removes the old `site/`
- uploads the local Laravel project
- patches `.env`
- removes `container_name:` lines in the new copied compose file
- auto-assigns the next free port set
- starts containers
- fixes writable Laravel paths
- clears caches
- runs migrations
