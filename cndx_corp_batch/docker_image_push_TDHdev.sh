#!/bin/bash
set -euo pipefail

export DEV_USER="cndx-corp-dev-user01"
export DEV_PASS="aNHaAE\$4Zg"

# 引数チェック
if [ -z "$1" ]; then
  echo "$0 引数不足"
  exit 1
fi

VERSION=$1
IMAGE_NAME="cndx-corp-batch"
REGISTRY="registry-dev01.gitlab.local/cndx-corp-dev"
TARGETPJ="tdv-test"
LOCAL_IMAGE="${IMAGE_NAME}:${VERSION}"
REMOTE_IMAGE="${REGISTRY}/${TARGETPJ}/${IMAGE_NAME}:${VERSION}"

# Docker イメージのビルド
echo "バッチDocker イメージのビルド: $VERSION"
docker build --no-cache -f Dockerfile -t "$LOCAL_IMAGE" .

# Dockerイメージのタグ付け
echo "Dockerイメージのタグ付け: $REMOTE_IMAGE"
docker tag "$LOCAL_IMAGE" "$REMOTE_IMAGE"

# Dockerレジストリへのログイン
echo "Dockerレジストリへのログイン"
echo "$DEV_PASS" | docker login "https://registry-dev01.gitlab.local/cndx-corp-dev" -u "$DEV_USER" --password-stdin
 
# Dockerイメージをリモートレジストリにプッシュ
echo "Dockerイメージをリモートレジストリにプッシュ"
docker push "$REMOTE_IMAGE"

echo "Docker image has been pushed successfully: $REMOTE_IMAGE"



