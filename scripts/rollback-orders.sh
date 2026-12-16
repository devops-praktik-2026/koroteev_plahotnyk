#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $# -ne 2 || ! $1 =~ ^orders-v[0-9][0-9A-Za-z.+-]*$ || ! -r $2 ]]; then
    echo "Использование: bash scripts/rollback-orders.sh orders-v1.0.0 ПУТЬ_К_КЛЮЧУ" >&2
    exit 2
fi

ansible-playbook -i "$root/infra/ansible/inventory.ini" --private-key "$2" \
    --ssh-common-args="-o StrictHostKeyChecking=yes -o UserKnownHostsFile='$root/infra/ansible/.stand-known-hosts' -o IdentitiesOnly=yes" \
    --extra-vars "release_version=$1" \
    "$root/infra/ansible/rollback.yml"
