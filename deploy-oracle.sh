#!/usr/bin/env bash
# Deploy script for Oracle Cloud Always Free (or any Ubuntu/Debian VM)
# Run as a user with sudo privileges (usually ubuntu or opc)

set -euo pipefail

APP_DIR="/opt/cease-counter"
SERVICE_NAME="cease-counter"
USER="${SUDO_USER:-ubuntu}"

DOMAIN="blame.cease.tv"
EMAIL="admin@cease.tv"   # change if you want a different renewal email

echo "=== Cease Blame Counter – Oracle Cloud deploy ==="
echo "Domain: $DOMAIN"

# 1. System packages
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx

# 2. App directory
sudo mkdir -p "$APP_DIR"
sudo chown "$USER:$USER" "$APP_DIR"

# 3. Copy files (assumes you uploaded the project to ~/twitch-counter or run from the folder)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -r "$SCRIPT_DIR"/* "$APP_DIR"/
cd "$APP_DIR"

# 4. Virtualenv + dependencies
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 5. Generate a random SECRET_KEY if not already set
if ! grep -q "SECRET_KEY=" /etc/systemd/system/${SERVICE_NAME}.service 2>/dev/null; then
  SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(48))")
  echo "Generated SECRET_KEY (save this if you need it later): $SECRET"
fi

# 6. Install systemd service
sudo cp cease-counter.service /etc/systemd/system/${SERVICE_NAME}.service
# Optional: inject a generated secret (uncomment and adjust if you want)
# sudo sed -i "s|change-me-to-a-long-random-string|$SECRET|" /etc/systemd/system/${SERVICE_NAME}.service

sudo systemctl daemon-reload
sudo systemctl enable ${SERVICE_NAME}
sudo systemctl restart ${SERVICE_NAME}

# 7. Nginx reverse proxy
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

# 8. Obtain & auto-renew SSL certificate
echo ""
echo "=== Requesting Let's Encrypt certificate for ${DOMAIN} ==="
echo "Make sure DNS for ${DOMAIN} already points to this server's public IP."
echo ""

sudo certbot --nginx -d "${DOMAIN}" --non-interactive --agree-tos -m "${EMAIL}" --redirect

# Certbot installs a systemd timer that renews automatically
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer

echo ""
echo "=== Done ==="
echo "Service status:"
sudo systemctl status ${SERVICE_NAME} --no-pager -l
echo ""
echo "Public page:  https://${DOMAIN}"
echo "Admin:        https://${DOMAIN}/admin"
echo "Password:     Flabbergastic42! (change in the systemd file if desired)"
echo ""
echo "SSL certificate will auto-renew via certbot.timer."
echo ""
echo "Useful commands:"
echo "  sudo systemctl status ${SERVICE_NAME}"
echo "  sudo journalctl -u ${SERVICE_NAME} -f"
echo "  sudo systemctl restart ${SERVICE_NAME}"
echo "  sudo certbot renew --dry-run"
