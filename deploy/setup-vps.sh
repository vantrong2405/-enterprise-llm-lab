#!/bin/sh
# Run ON the server (Amazon Linux 2023 or any systemd Linux) as a user with sudo, after the bundle was unpacked in /opt/llm-rnd:
#   /opt/llm-rnd/app (the standalone server), /opt/llm-rnd/customers/<name>, /opt/llm-rnd/model.gguf, /opt/llm-rnd/deploy
# Usage: sh setup-vps.sh <customer-folder-name> <ollama-model-name> [login-user]
# It: adds 2 GB swap, installs Node and Ollama, keeps Ollama on localhost with one model loaded, creates the model,
# writes the login (random password, shown once) and starts the app on 127.0.0.1:3101 (not reachable from outside).
set -e
CUSTOMER=$1; MODEL=$2; LOGIN=${3:-demo}
[ -n "$CUSTOMER" ] && [ -n "$MODEL" ] || { echo "usage: sh setup-vps.sh <customer> <model-name> [login]"; exit 1; }
ME=$(id -un)

echo "== swap"
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile >/dev/null && sudo swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi
sudo sysctl -w vm.swappiness=20 >/dev/null

echo "== node"
if ! command -v node >/dev/null; then sudo dnf install -y nodejs20 >/dev/null 2>&1 || sudo dnf install -y nodejs >/dev/null; fi
node --version

echo "== ollama"
command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
sudo mkdir -p /etc/systemd/system/ollama.service.d
printf '[Service]\nEnvironment="OLLAMA_HOST=127.0.0.1:11434"\nEnvironment="OLLAMA_KEEP_ALIVE=-1"\nEnvironment="OLLAMA_NUM_PARALLEL=1"\nEnvironment="OLLAMA_MAX_LOADED_MODELS=1"\n' | sudo tee /etc/systemd/system/ollama.service.d/override.conf >/dev/null
sudo systemctl daemon-reload && sudo systemctl enable --now ollama && sudo systemctl restart ollama
for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -m 2 localhost:11434/api/version >/dev/null && break; sleep 2; done

echo "== model"
sed "s|__GGUF__|/opt/llm-rnd/model.gguf|" /opt/llm-rnd/deploy/Modelfile.template > /tmp/Modelfile
ollama create "$MODEL" -f /tmp/Modelfile

echo "== app"
PASS=$(openssl rand -base64 12 | tr -d '/+=')
sudo sh -c "umask 077; printf 'DATA_DIR=/opt/llm-rnd/customers/$CUSTOMER\nOLLAMA_URL=http://127.0.0.1:11434\nOLLAMA_MODEL=$MODEL\nBASIC_AUTH=$LOGIN:$PASS\n' > /etc/llm-app.env"
sed "s|__USER__|$ME|" /opt/llm-rnd/deploy/llm-app.service | sudo tee /etc/systemd/system/llm-app.service >/dev/null
sudo systemctl daemon-reload && sudo systemctl enable --now llm-app && sudo systemctl restart llm-app
sleep 3
echo "app on 127.0.0.1:3101: HTTP $(curl -s -o /dev/null -w '%{http_code}' localhost:3101/) (401 = the login is on)"
echo "LOGIN: $LOGIN   PASSWORD: $PASS   (also in /etc/llm-app.env, root only)"
