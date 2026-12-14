#!/bin/sh
# Run ON the server after setup-vps.sh. Puts HTTPS in front of the app with Caddy (it gets and renews a free certificate by itself).
#   sh setup-https.sh <domain>        e.g. sh setup-https.sh demo.example.com
#   INSTALL_ONLY=1 sh setup-https.sh  only installs Caddy (no domain needed yet)
# Before the real run: (1) the domain's DNS A record points to this server's public IP,
# (2) the cloud firewall (AWS Security Group) lets TCP 80 and 443 in. Caddy needs port 80 once to prove the domain is yours.
set -e
DOMAIN=$1
if ! command -v caddy >/dev/null; then
  curl -fsSL -o /tmp/caddy "https://caddyserver.com/api/download?os=linux&arch=amd64"
  sudo install -m 755 /tmp/caddy /usr/local/bin/caddy
  sudo setcap cap_net_bind_service=+ep /usr/local/bin/caddy
fi
caddy version
[ -n "$INSTALL_ONLY" ] && exit 0
[ -n "$DOMAIN" ] || { echo "usage: sh setup-https.sh <domain>"; exit 1; }
id caddy >/dev/null 2>&1 || sudo useradd --system --home /var/lib/caddy --create-home --shell /usr/sbin/nologin caddy
sudo mkdir -p /etc/caddy
# flush_interval -1: send every piece at once (progress events must not be held back)
printf '%s {\n\tencode zstd gzip\n\treverse_proxy 127.0.0.1:3101 {\n\t\tflush_interval -1\n\t}\n}\n' "$DOMAIN" | sudo tee /etc/caddy/Caddyfile >/dev/null
sudo tee /etc/systemd/system/caddy.service >/dev/null <<'U'
[Unit]
Description=Caddy (HTTPS in front of the chat app)
After=network-online.target llm-app.service
Wants=network-online.target

[Service]
User=caddy
Group=caddy
ExecStart=/usr/local/bin/caddy run --environ --config /etc/caddy/Caddyfile
ExecReload=/usr/local/bin/caddy reload --config /etc/caddy/Caddyfile
AmbientCapabilities=CAP_NET_BIND_SERVICE
Restart=on-failure
LimitNOFILE=1048576

[Install]
WantedBy=multi-user.target
U
sudo systemctl daemon-reload && sudo systemctl enable --now caddy
sleep 8
echo "caddy: $(systemctl is-active caddy)"
sudo journalctl -u caddy --no-pager -n 12 | cut -c1-200
echo "open https://$DOMAIN"
