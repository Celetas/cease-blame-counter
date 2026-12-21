# Proxmox Homelab Deployment

## 1. Create the container

In Proxmox:
- Create a new LXC container (or a full VM if you prefer).
- Template: Ubuntu 22.04 or 24.04 (or Debian 12).
- Resources: 1–2 cores, 1 GB RAM, 8 GB disk is plenty.
- Network: bridge to your LAN (or a dedicated bridge). Give it a static IP or reserve one via DHCP.
- Start the container and SSH in (or use the Proxmox console).

## 2. Networking / DNS

- Make sure the container can reach the internet (for apt and Let’s Encrypt).
- If you want the public internet to reach it:
  - Either give the container a public IP, or
  - Port-forward 80 and 443 on your router to the container’s LAN IP, or
  - Put it behind an existing reverse proxy (Nginx Proxy Manager, Traefik, Caddy, etc.).
- Create an **A record** for `blame.cease.tv` pointing at your public IP.

## 3. Deploy the app

Copy the project folder into the container (scp, git clone, etc.), then:

```bash
cd twitch-counter
chmod +x deploy-proxmox.sh
./deploy-proxmox.sh
```

The script installs Python, nginx, certbot, sets up the systemd service, and tries to get an SSL certificate.

## 4. If you already have a reverse proxy

You can skip the nginx + certbot parts of the script and just run the app on port 8000, then point your existing proxy at `http://container-ip:8000`.

## 5. Useful commands

```bash
sudo systemctl status cease-counter
sudo journalctl -u cease-counter -f
sudo systemctl restart cease-counter
```

Admin password is still `Flabbergastic42!` (change it in `/etc/systemd/system/cease-counter.service` if you want).
