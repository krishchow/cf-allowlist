# cf-allowlist

Give your home network one name you can reuse across apps. Every five minutes
the updater checks your public IPv4 and IPv6 /64. When they match your Cloudflare
IP list it makes **no writes**. When they change, one update removes stale
addresses for every app using that list.

## Install on Debian 13

1. Create a dedicated empty Cloudflare IP list such as `debian_home`. Copy
   the account ID and list ID. [Create a token](https://dash.cloudflare.com/profile/api-tokens)
   with **Account → Account Filter Lists → Edit** for that account. This
   permission covers every list in the account.
2. Save the token in OpenBao or Vault, in the KV v2 engine at `secret`, at
   `<hostname>/cloudflare` as `token`. Other jobs on the host can share it. Give the host an AppRole key that can
   read it, in two root-owned files:

```sh
# /etc/vault.env
VAULT_ADDR=https://vault.example.com
VAULT_ROLE_ID=the-role-id
VAULT_SECRET_ID=systemd://vault
```

```sh
# As root. Paste the AppRole secret id, then press Ctrl-D twice.
systemd-creds encrypt --name=vault - /etc/credstore.encrypted/vault
```

3. On an always-on host with both IPv4 and IPv6, run as your normal sudo user
   with Git, Make, Python 3 and systemd available.

```sh
git clone https://github.com/krishchow/cf-allowlist.git
cd cf-allowlist
make install
make status
```

The installer asks for sudo, installs dependencies, and checks the list
before enabling a timer. It takes the IDs from a `config.json` in this
checkout or `~/debian-home`, or asks for them, and replaces the cron job of an
older version. Keep one writer per list.

## Protect your apps

Create a **Block** WAF rule on the zone for these proxied hostnames.

```text
(http.host in {"media.example.com" "photos.example.com"} and not ip.src in $debian_home)
```

A Cloudflare Tunnel can route each hostname to a different service. The rule
decides who reaches the login. Keep origins private and app authentication on.
Test from home and mobile data. Devices sharing your IPv4 or IPv6 /64 also
get access, and a VPN may change the network you allow.

## Operations

The system timer starts 60 seconds after boot and repeats every five minutes.
Use `make check`, `make sync`, `make status` or `make logs`.
If discovery or authentication fails, the old addresses stay allowed. Check
failures promptly. Manual list entries without the exact `debian-home` comment
prevent replacement.

[Demurely](https://github.com/krishchow/demurely) resolves
`CF_API_TOKEN=vault://secret/<hostname>/cloudflare#token` at each activation,
so a new token saved in the vault is picked up by itself. The installer copies
`/etc/cf-allowlist.env` into the service directory. Rerun install after edits.
Root on this host can read the token. After verifying migration, retire old
token copies.

`make uninstall` removes the app and units. It retains IDs, the service user,
the vault key and the Cloudflare list. Revoke the token and review
dependent firewall rules when retiring the list.

For development, install `requirements.txt` in a venv and run `make test`.
[Agent setup](PROMPT.md)
