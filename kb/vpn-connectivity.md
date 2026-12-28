# VPN Connectivity Troubleshooting

Use this article when a remote user cannot connect to the VPN or the tunnel keeps dropping. Separate internet problems from VPN client problems first.

## Symptoms

- VPN client shows a connection error code
- Tunnel connects then drops after a few minutes
- Internal drives and intranet unreachable while on VPN

## Diagnostic checklist

- Confirm normal internet browsing works with the VPN disconnected
- Note the exact VPN error code and client name/version
- Confirm password and MFA work on another service such as webmail
- Restart the VPN client and retry once
- Test on a mobile hotspot to isolate home ISP or router issues

## Resolution steps

1. Re-enter credentials carefully; check Caps Lock and MFA approval.
2. Update or reinstall the VPN client from the approved source if it is outdated or corrupt.
3. Check whether other remote users are affected before changing local settings further.
4. Record error code, network type, and what was tried on the ticket.

## Escalate when

- Multiple remote users fail at the same time (possible gateway issue) — Network L2.
- Authentication succeeds but no internal resources are reachable (routing/firewall) — Network L2.
