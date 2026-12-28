# Network Connectivity Troubleshooting

Use this article for no-internet, Wi-Fi drop, and LAN problems. Work layer by layer: scope, physical link, IP addressing, gateway, internet, then DNS. Most "the network is down" tickets turn out to be one device.

## Symptoms

- No internet on one PC or a whole room
- Wi-Fi connected but no access, or connection drops repeatedly
- IP address starting with 169.254, which means DHCP failed

## Diagnostic checklist

- Establish scope: one device, one room, or the whole floor or office
- Check the cable and link light, or confirm the correct Wi-Fi SSID
- Run ipconfig and note IP address, gateway, and DNS servers
- Ping the gateway, then a public IP, then a hostname to isolate the failing layer
- Try a known-good device on the same cable or port

## Resolution steps

1. Reseat or swap the network cable; reconnect to Wi-Fi and forget/rejoin if needed.
2. Renew the IP address (ipconfig /release and /renew) if addressing looks wrong.
3. Flush the DNS cache if IP works but names do not resolve.
4. Record scope, addresses, and ping results on the ticket before escalating.

## Escalate when

- A whole floor or office is down, or the gateway does not respond for many users — Network L2.
- DHCP or DNS server problems are suspected — Network L2.
