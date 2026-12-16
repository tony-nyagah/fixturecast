# Fixturecast on Oracle with k3s

The dashboard runs in one unprivileged Nginx pod. Another pod runs cloudflared and reaches Nginx through the fixturecast ClusterIP Service. Browsers get updated forecasts from the existing public GitHub feed. The server stores no prediction history.

## Before deployment

Use a dedicated single-node Linux VM with systemd, sudo, curl, two CPU cores and at least 2 GB of memory. Check [k3s requirements](https://docs.k3s.io/installation/requirements) for the host OS. Keep SSH access restricted. This setup needs outbound HTTPS and Cloudflare Tunnel connectivity on port 7844 (TCP or UDP). No new inbound rules are needed. Keep the Kubernetes API and overlay network ports private.

For a new install the script enables secret encryption and disables Traefik and ServiceLB so other sites can keep using ports 80 and 443. An existing k3s server keeps its configuration. Review it before proceeding if the server is shared. The script stops on leftover cluster state instead of uninstalling anything.

## Install

1. In [Cloudflare](https://dash.cloudflare.com/) open Networking → Tunnels. Create a remotely managed Cloudflared tunnel named fixturecast. Copy only the token from the connector command. Do not run the Cloudflare service installer. The connector will run inside Kubernetes.
2. SSH into the VM. Run these commands there and enter the token at the hidden prompt.

```sh
curl -fsSLo fixturecast-install.sh https://raw.githubusercontent.com/tony-nyagah/fixturecast/main/deploy/oracle/install.sh
less fixturecast-install.sh
bash fixturecast-install.sh
```

3. Add a published application route to the tunnel. Set the hostname to fixturecast.nyagah.me, type to HTTP and origin to fixturecast.fixturecast.svc.cluster.local:80. Cloudflare terminates HTTPS at its edge. Enable HTTPS redirection for this hostname if required.
4. Check DNS first. A wildcard can remain. If there is a separate record for this hostname, record its previous value for rollback and replace only that record with the tunnel route. Exclude this hostname from any rule redirecting it to nyagah.me. Leave the root domain and other applications alone.
5. Check the public site with the command below. Expect the Fixturecast page title.

```sh
curl -fsS https://fixturecast.nyagah.me/ | grep -i '<title>Fixturecast'
```

## Inspect the cluster

```sh
sudo k3s kubectl get nodes
sudo k3s kubectl -n fixturecast get deploy,rs,pods,svc,configmaps
sudo k3s kubectl -n fixturecast get endpointslices
sudo k3s kubectl -n fixturecast logs deploy/cloudflared --tail=30
sudo k3s kubectl -n fixturecast port-forward svc/fixturecast 8080:80
```

While port forwarding runs, try http://127.0.0.1:8080 on the VM. If that works but the public URL fails, inspect the tunnel, hostname and Cloudflare rules.

## Updates and rollback

Run the installer again after a frontend change. The [packaging workflow](https://github.com/tony-nyagah/fixturecast/actions/workflows/k3s.yml) builds a standalone dashboard and publishes the rendered manifest to k3s-manifests. Kustomize names the ConfigMap by content hash, which triggers a Deployment rollout. Use server-side apply because the HTML exceeds the client-side annotation size limit. Keep previous ConfigMaps for rollback. Regular forecast updates require no redeployment.

To rotate the token in Cloudflare, run the installer with --rotate-token after rotation. To undo a dashboard rollout, run sudo k3s kubectl -n fixturecast rollout undo deployment/fixturecast. To retire this app, remove its public route first, then remove the fixturecast namespace only if dedicated to this project. Do not uninstall the cluster to remove one app.
