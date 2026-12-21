#!/usr/bin/env bash
# Deploy script for Proxmox LXC / VM (Ubuntu or Debian)
# Run inside the container as a user with sudo

set -euo pipefail

APP_DIR="/opt/cease-counter"
SERVICE_NAME="cease-counter"
DOMAIN="blame.cease.tv"
EMAIL="admin@cease.tv"   # change if you want a different renewal email

echo "=== Cease Blame Counter – Proxmox deploy ==="
echo "Domain: $DOMAIN"

# 1. System packages
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx

# 2. App directory
sudo mkdir -p "$APP_DIR"
sudo chown "$USER:$USER" "$APP_DIR"

# 3. Copy files
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -r "$SCRIPT_DIR"/* "$APP_DIR"/
cd "$APP_DIR"

# 4. Virtualenv + dependencies
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 5. Install systemd service
sudo cp cease-counter.service /etc/systemd/system/${SERVICE_NAME}.service
sudo systemctl daemon-reload
sudo systemctl enable ${SERVICE_NAME}
sudo systemctl restart ${SERVICE_NAME}

# 6. Nginx reverse proxy
sudo tee /etc/nginx/sites-available/cease-counter > /dev/null << EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN};

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/cease-counter /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx

# 7. SSL (only if the domain already points at this machine’s public IP)
echo ""
echo "=== SSL setup for ${DOMAIN} ==="
echo "If DNS for ${DOMAIN} already points to this host’s public IP, press Enter to continue."
echo "Otherwise, set DNS first, then re-run just the certbot command later."
read -r

sudo certbot --nginx -d "${DOMAIN}" --non-interactive --agree-tos -m "${EMAIL}" --redirect || {
  echo "Certbot failed (usually DNS not ready). You can re-run later with:"
  echo "  sudo certbot --nginx -d ${DOMAIN} --agree-tos -m ${EMAIL} --redirect"
}

sudo systemctl enable certbot.timer || true
sudo systemctl start certbot.timer || true

echo ""
echo "=== Done ==="
sudo systemctl status ${SERVICE_NAME} --no-pager -l || true
echo ""
echo "Local test:  http://localhost"
echo "Once DNS + SSL are good:  https://${DOMAIN}"
echo "Admin:        https://${DOMAIN}/admin"
echo ""
echo "Useful commands:"
echo "  sudo systemctl status ${SERVICE_NAME}"
echo "  sudo journalctl -u ${SERVICE_NAME} -f"
echo "  sudo systemctl restart ${SERVICE_NAME}"
echo "  sudo certbot renew --dry-run"
