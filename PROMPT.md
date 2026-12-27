# Setup prompt

Copy this into your coding agent on the Debian host.

> Set up cf-allowlist for my home network using this repo’s README.
> Check for an existing updater first so we don't schedule a second writer.
> Verify cron is running and run `make check`. Show me the IPv4 and IPv6 /64
> before changing anything. Help me find or create a dedicated Cloudflare IP
> list and identify the account and list IDs. Let me run `make install` in
> my terminal so I can enter the token privately. Never read or print the token.
> Verify `make status` after the first scheduled run. Ask which proxied
> hostnames to protect, then show me the proposed WAF block expression and
> wait for approval before applying it. Preserve existing routes and rules.
