#!/bin/sh
# Build the chat app from this checkout and replace the running copy on the VPS.
# Usage: sh deploy/push-app.sh <customer> <ssh-key.pem> <user@host>
# e.g.   sh deploy/push-app.sh tomosia-vn ~/Downloads/key.pem ec2-user@1.2.3.4
# The VPS keeps the previous build in /opt/llm-rnd/app.old (one step back). The login and model settings
# live in /etc/llm-app.env on the VPS and are not touched.
set -eu
CUSTOMER=${1:?customer folder name under customers/}; KEY=${2:?ssh key}; HOST=${3:?user@host}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT/app"
rm -rf .next-prod
NEXT_OUTPUT=standalone NEXT_DIST_DIR=.next-prod DATA_DIR="$ROOT/customers/$CUSTOMER" npx next build >/dev/null
mkdir -p .next-prod/standalone/.next-prod && cp -R .next-prod/static .next-prod/standalone/.next-prod/static
COPYFILE_DISABLE=1 tar czf /tmp/app-new.tgz -C .next-prod/standalone . 2>/dev/null
scp -i "$KEY" -o StrictHostKeyChecking=accept-new /tmp/app-new.tgz "$HOST:/tmp/"
ssh -i "$KEY" "$HOST" 'set -e; U=$(stat -c %U /opt/llm-rnd/app)
  sudo rm -rf /opt/llm-rnd/app.old; sudo mv /opt/llm-rnd/app /opt/llm-rnd/app.old
  sudo mkdir /opt/llm-rnd/app; sudo tar xzf /tmp/app-new.tgz -C /opt/llm-rnd/app 2>/dev/null
  sudo chown -R "$U" /opt/llm-rnd/app; sudo systemctl restart llm-app; sleep 5; systemctl is-active llm-app'
