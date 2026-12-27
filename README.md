# cf-allowlist

Keep a shared Cloudflare IP list in sync with a home network. Run it on one
always-on Debian host with the same internet connection as your clients.

Each run checks Cloudflare's trace endpoint over IPv4 and IPv6. It publishes
one public IPv4 address and the entire IPv6 /64 so devices can rotate privacy
addresses. Anyone sharing that IPv4 or prefix can reach the protected login.
Keep application authentication enabled. A VPN or exit node can change which
network gets allowed.

## Install

Use Debian with Python 3, curl, cron, coreutils and util-linux. No pip packages
or background daemon are needed.

1. Create a dedicated empty Cloudflare IP list, for example `debian_home`.
   Use one writer per list. Multiple firewall rules can share it.
2. In the checkout, run `chmod 700 .`, copy `config.example.json` to
   `config.json` and fill in the account and list IDs.
3. Run `./update check` to preview the addresses without credentials.
4. [Create a custom API token](https://dash.cloudflare.com/profile/api-tokens)
   with **Account → Account Filter Lists → Edit** for the target account.
   This grants edit access to all lists in that account. Run `./update setup`
   in a terminal. The hidden prompt accepts the token, verifies a write and
   saves it to `token` with owner-only permissions. Repeat to rotate.
5. Run `./run` and check `last.log`. Add an entry using `crontab -e`,
   replacing the example path with the absolute checkout path.

```cron
*/5 * * * * /home/you/cf-allowlist/run
```

For a Cloudflare-proxied hostname, create a WAF custom rule with action
**Block** and this expression, adjusting both names.

```text
(http.host eq "media.example.com" and not ip.src in $debian_home)
```

Test from both home and an outside network. Keep the origin inaccessible
directly, for example by using a Cloudflare Tunnel.

## Operations

The cron wrapper prevents overlapping runs, replaces `last.log` and reports
failures to syslog under `debian-home`. The updater skips unchanged lists
except during setup. It refuses to replace entries without the exact
`debian-home` comment. Avoid editing the list while the updater runs.

Both address families must work. If discovery fails, the previous list stays
active and could allow a reassigned address. Check failures promptly. If a
write times out, inspect Cloudflare because the change may still complete.
When retiring the job, remove the cron entry, revoke the token and clear
the dedicated list after reviewing all rules that reference it.

Run offline tests with `python3 -m unittest -v`.
