#!/bin/bash
# Docker 설치 (Ubuntu 22.04). 한 번만 실행:  sudo bash ~/colcon_ws/.devcontainer/install_docker.sh
set -euo pipefail

apt-get update
apt-get install -y ca-certificates curl
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin

# sudo 없이 docker 쓰도록 (적용하려면 로그아웃 후 다시 로그인 또는 재부팅)
usermod -aG docker "${SUDO_USER:-$USER}"

echo
echo "=== 완료. 이제 로그아웃 후 다시 로그인(또는 재부팅)하세요. ==="
