# cf-allowlist

Give your home network a name that stays current when your ISP changes your IP.
Every five minutes, cron compares your public IPv4 and IPv6 /64 with a shared
Cloudflare IP list. **If they match, it makes no writes.** When they change,
it replaces stale addresses for every app using that list.

## Use it with your apps

Say your list is named `debian_home`. In Cloudflare, create a **WAF custom
rule** with action **Block** on the zone containing your proxied hostnames.

```text
(http.host in {"media.example.com" "photos.example.com"} and not ip.src in $debian_home)
```

Home devices reach the normal app login. Other networks get a 403. Add another
hostname to the rule to protect another app. Keep app authentication enabled
because the whole network shares access.

**Using a Tunnel?** Route each hostname to its own service, for example
`media.example.com` → `http://localhost:8096`. The tunnel chooses the destination.
The rule decides who can reach it. Keep the origin private to prevent direct access.

## Install on Debian

1. Create a dedicated empty **IP list** in Cloudflare. Have its list ID and
   your account ID ready. [Create a token](https://dash.cloudflare.com/profile/api-tokens)
   with **Account → Account Filter Lists → Edit** for that account. It can edit all its lists.
2. Run these commands on an always-on machine on the network you want to allow.

```sh
sudo apt install git make python3 curl cron util-linux coreutils
git clone https://github.com/krishchow/cf-allowlist.git
cd cf-allowlist
make check
make install
```

Confirm the preview shows your home IPv4 and IPv6 /64. Both must work.
Enter the IDs and token at the prompts. The installer syncs the list and
schedules this checkout, so leave it in place. Use only one updater per list.

Run `make status` after five minutes. If discovery fails, the previous addresses
stay allowed. Test from home and mobile data. `make uninstall` removes only the
cron entry. For agent-assisted setup, see [PROMPT.md](PROMPT.md).
