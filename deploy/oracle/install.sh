#!/usr/bin/env bash
# Run on the target Oracle VM using bash, with an interactive terminal.
set -euo pipefail
set +x
umask 077
repo=https://raw.githubusercontent.com/tony-nyagah/fixturecast
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fetch() { curl --proto '=https' -fsSL --retry 2 --max-time 120 "$1" -o "$2"; }
k() { sudo k3s kubectl "$@"; }
sudo -v
fetch "$repo/k3s-manifests/fixturecast.yaml" "$work/dashboard.yaml"
fetch "$repo/main/deploy/oracle/tunnel.yaml" "$work/tunnel.yaml"
if ! sudo systemctl is-active --quiet k3s; then
  if sudo test -f /etc/systemd/system/k3s.service; then
    echo 'Starting the existing k3s server.'
    sudo systemctl start k3s
  elif command -v k3s >/dev/null || sudo test -d /var/lib/rancher/k3s || sudo test -f /etc/rancher/k3s/config.yaml || sudo test -f /etc/kubernetes/kubelet.conf || sudo systemctl is-active --quiet k3s-agent; then
    echo 'Found an existing cluster or leftover configuration. Inspect it before installing a new server.' >&2
    exit 1
  else
    echo 'Installing single-node k3s without Traefik or ServiceLB.'
    fetch https://get.k3s.io "$work/install-k3s.sh"
    sudo sh "$work/install-k3s.sh" server --disable=traefik --disable=servicelb --secrets-encryption
  fi
fi
for attempt in {1..60}; do
  if k get nodes -o name 2>/dev/null | grep -q '^node/'; then break; fi
  sleep 2
done
k wait --for=condition=Ready nodes --all --timeout=180s
k apply --server-side -f "$work/dashboard.yaml"
k -n fixturecast rollout status deployment/fixturecast --timeout=180s
if [[ ${1:-} == --rotate-token ]] || ! k -n fixturecast get secret fixturecast-tunnel >/dev/null 2>&1; then
  read -r -s -p 'Paste only the Cloudflare tunnel token here: ' token </dev/tty
  echo
  [[ -n $token && $token != *[[:space:]]* ]] || { echo 'Expected one token.' >&2; exit 1; }
  printf '%s' "$token" | k -n fixturecast create secret generic fixturecast-tunnel --from-file=token=/dev/stdin --dry-run=client -o yaml | k apply --server-side -f -
  unset token
  if k -n fixturecast get deployment cloudflared >/dev/null 2>&1; then
    k -n fixturecast rollout restart deployment/cloudflared
  fi
fi
k apply --server-side -f "$work/tunnel.yaml"
k -n fixturecast rollout status deployment/cloudflared --timeout=180s
k -n fixturecast get pods,services
echo 'Cloudflare published application route: fixturecast.nyagah.me -> http://fixturecast.fixturecast.svc.cluster.local:80'
if curl -fsS --max-time 20 https://fixturecast.nyagah.me/ -o "$work/check" && grep -qi '<title>Fixturecast' "$work/check"; then
  echo 'Verified https://fixturecast.nyagah.me/'
else
  echo 'The pods are ready. Configure or verify the Cloudflare route and any redirect rules.'
fi
