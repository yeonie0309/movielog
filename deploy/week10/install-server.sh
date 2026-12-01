#!/usr/bin/env bash
# Run with sudo after copying backend.tar.gz, this script, and movielog.service to /tmp/week10.
set -euo pipefail
cd /tmp/week10
dnf install -y tar xz
command -v curl >/dev/null
NODE_VERSION=24.15.0
curl --fail --silent --show-error --location "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-arm64.tar.xz" -o node.tar.xz
curl --fail --silent --show-error --location "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt" -o SHASUMS256.txt
grep " node-v${NODE_VERSION}-linux-arm64.tar.xz$" SHASUMS256.txt | sed 's|node-v.*-linux-arm64.tar.xz|node.tar.xz|' | sha256sum --check -
mkdir -p /opt/node /opt/movielog /etc/movielog
tar -xJf node.tar.xz -C /opt/node --strip-components=1
id movielog >/dev/null 2>&1 || useradd --system --no-create-home --shell /sbin/nologin movielog
tar -xzf backend.tar.gz -C /opt/movielog
cd /opt/movielog
export PATH=/opt/node/bin:$PATH
npm ci --omit=dev --no-audit --no-fund
curl --fail --silent --show-error --location https://truststore.pki.rds.amazonaws.com/ap-southeast-2/ap-southeast-2-bundle.pem -o /etc/movielog/rds-ca.pem
chmod 644 /etc/movielog/rds-ca.pem
chown -R root:root /opt/movielog /opt/node
cp /tmp/week10/movielog.service /etc/systemd/system/movielog.service
systemctl daemon-reload
# Install root-owned production.env separately, then enable/start the service.
