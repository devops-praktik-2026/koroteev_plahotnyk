#!/usr/bin/env bash
set -euo pipefail
export ANSIBLE_NOCOLOR=1

work=$(mktemp -d)
cleanup() {
    if test -s "$work/container-id"; then
        docker rm -f "$(cat "$work/container-id")" >/dev/null || true
    fi
    python -c 'import shutil, sys; shutil.rmtree(sys.argv[1])' "$work"
}
trap cleanup EXIT
ssh-keygen -q -t ed25519 -N '' -f "$work/first"
ssh-keygen -q -t ed25519 -N '' -f "$work/second"
docker build --build-arg "SSH_PUBLIC_KEY=$(cat "$work/first.pub")" \
    -t devops-ansible-ci:local infra/server-image
docker run -d --cidfile "$work/container-id" -p 127.0.0.1::22 devops-ansible-ci:local
port=$(docker port "$(cat "$work/container-id")" 22/tcp)
port=${port##*:}

cat > "$work/inventory.ini" <<CONFIG
[app]
stand ansible_host=127.0.0.1 ansible_port=$port ansible_user=deploy
[app:vars]
ansible_ssh_common_args='-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=$work/known_hosts -o IdentitiesOnly=yes'
CONFIG
python - "$work" <<'PY'
import json
import sys
from pathlib import Path

work = Path(sys.argv[1])
keys = [(work / f"{name}.pub").read_text().strip() for name in ("first", "second")]
(work / "keys.json").write_text(json.dumps({"stand_access_keys": keys}))
PY
ansible -i "$work/inventory.ini" app --private-key "$work/first" \
    -m ansible.builtin.wait_for_connection -a 'timeout=30'
run_playbook() {
    ansible-playbook -i "$work/inventory.ini" --private-key "$work/first" \
        -e "@$work/keys.json" infra/ansible/site.yml
}
run_playbook
ssh -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$work/known_hosts" \
    -o BatchMode=yes -o IdentitiesOnly=yes -i "$work/second" \
    -p "$port" deploy@127.0.0.1 'test -w /opt/orders/releases && test -w /var/log/orders'
run_playbook | tee "$work/repeat.log"
grep -E '^stand +:.*changed=0.*unreachable=0.*failed=0' "$work/repeat.log"
