#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
tofu_dir=$root/infra/terraform
inventory=$root/infra/ansible/inventory.ini
known_hosts=$root/infra/ansible/.stand-known-hosts

state_dir=${STAND_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/devops-praktikum}
prepare_state() {
    umask 077
    mkdir -p -- "$state_dir"
    state_dir=$(realpath "$state_dir")
    if [[ "$state_dir" == "$root" || "$state_dir" == "$root/"* ]]; then
        echo "Каталог состояния должен быть вне репозитория." >&2
        exit 2
    fi

    exec 9>"$state_dir/stand.lock"
    if ! flock --nonblock 9; then
        echo "Стенд занят: другая команда уже работает с этим состоянием." >&2
        exit 3
    fi

    if [[ -s "$tofu_dir/terraform.tfstate" ]] &&
        ! python3 -c 'import json, sys; sys.exit(bool(json.load(open(sys.argv[1]))["resources"]))' "$tofu_dir/terraform.tfstate"; then
        echo "Найдено прежнее локальное состояние с ресурсами. Сначала перенесите его через tofu init -migrate-state." >&2
        exit 2
    fi

    export TF_DATA_DIR="$state_dir/tofu-data"
    tofu -chdir="$tofu_dir" init -input=false -reconfigure -lockfile=readonly \
        -backend-config="path=$state_dir/terraform.tfstate"
}

case "${1:-}" in
    up)
        if [[ $# -ne 3 || ! -r $2 || ! -r "$2.pub" || ! -r $3 ]]; then
            echo "Использование: bash scripts/stand.sh up ПУТЬ_К_КЛЮЧУ ФАЙЛ_ОТКРЫТЫХ_КЛЮЧЕЙ" >&2
            exit 2
        fi
        private_key=$(realpath "$2")
        access_keys=$(realpath "$3")
        export TF_VAR_ssh_public_key_path="$private_key.pub"
        export ANSIBLE_SSH_COMMON_ARGS="-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile='$known_hosts' -o IdentitiesOnly=yes"

        prepare_state
        tofu -chdir="$tofu_dir" apply -input=false -auto-approve
        tofu -chdir="$tofu_dir" output -raw ansible_inventory > "$inventory"
        ansible -i "$inventory" app --private-key "$private_key" \
            -m ansible.builtin.wait_for_connection -a 'timeout=40'
        ansible-playbook -i "$inventory" --private-key "$private_key" \
            -e "@$access_keys" "$root/infra/ansible/site.yml"
        ;;
    down)
        if [[ $# -ne 2 || ! -r "$2.pub" ]]; then
            echo "Использование: bash scripts/stand.sh down ПУТЬ_К_КЛЮЧУ" >&2
            exit 2
        fi
        export TF_VAR_ssh_public_key_path
        TF_VAR_ssh_public_key_path=$(realpath "$2.pub")
        prepare_state
        tofu -chdir="$tofu_dir" destroy -input=false -auto-approve
        rm -- "$inventory" "$known_hosts" 2>/dev/null || true
        ;;
    *)
        echo "Команды: up ПУТЬ_К_КЛЮЧУ ФАЙЛ_ОТКРЫТЫХ_КЛЮЧЕЙ | down ПУТЬ_К_КЛЮЧУ" >&2
        exit 2
        ;;
esac
