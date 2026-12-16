#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $# -ne 2 || ! $1 =~ ^orders-v[0-9][0-9A-Za-z.+-]*$ || ! -r $2 ]]; then
    echo "Использование: bash scripts/deploy-orders.sh orders-v1.0.0 ПУТЬ_К_КЛЮЧУ" >&2
    exit 2
fi

work=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$work"' EXIT
gh release download "$1" --repo devops-praktik-2026/koroteev_plahotnyk \
    --pattern orders-release.tar.gz --dir "$work"
ansible-playbook -i "$root/infra/ansible/inventory.ini" --private-key "$2" \
    --ssh-common-args="-o StrictHostKeyChecking=yes -o UserKnownHostsFile='$root/infra/ansible/.stand-known-hosts' -o IdentitiesOnly=yes" \
    --extra-vars "release_version=$1 release_bundle=$work/orders-release.tar.gz" \
    "$root/infra/ansible/deploy.yml"
