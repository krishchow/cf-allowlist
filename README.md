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
2. On an always-on host with both IPv4 and IPv6, run as your normal sudo user
   with Git, Make, Python 3 and systemd available.

```sh
git clone https://github.com/krishchow/cf-allowlist.git
cd cf-allowlist
make install
make status
```

The installer asks for sudo, installs dependencies, and checks the list
before enabling a timer. It migrates an existing `token.cred` and
`config.json` from this checkout or `~/debian-home`. Otherwise it prompts for
IDs and a token. Keep one writer per list.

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
Use `make check`, `make sync`, `make status`, `make logs` or `make rotate`.
If discovery or authentication fails, the old addresses stay allowed. Check
failures promptly. Manual list entries without the exact `debian-home` comment
prevent replacement.

[Demurely](https://github.com/krishchow/demurely) resolves
`CF_API_TOKEN=systemd://cloudflare` at each activation. The installer copies
`/etc/cf-allowlist.env` into the service directory. Rerun install after edits.
The encrypted token is host-bound in `/etc/credstore.encrypted/cf-allowlist`.
Root can recover it. After verifying migration, retire old token copies.

`make uninstall` removes the app and units. It retains IDs, the service user,
encrypted credentials and the Cloudflare list. Revoke the token and review
dependent firewall rules when retiring the list.

For development, install `requirements.txt` in a venv and run `make test`.
[Agent setup](PROMPT.md)
