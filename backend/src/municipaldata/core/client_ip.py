"""Resolve a client address without trusting arbitrary forwarding headers."""

from ipaddress import ip_address, ip_network

from fastapi import Request


def resolve_client_ip(request: Request, trusted_proxy_networks: list[str]) -> str:
    peer = request.client.host if request.client else "unknown"
    try:
        peer_address = ip_address(peer)
        trusted = [ip_network(value, strict=False) for value in trusted_proxy_networks]
    except ValueError:
        return peer

    if not any(peer_address in network for network in trusted):
        return peer

    forwarded = request.headers.get("x-forwarded-for", "")
    chain = [part.strip() for part in forwarded.split(",") if part.strip()]
    chain.append(peer)
    for candidate in reversed(chain):
        try:
            candidate_address = ip_address(candidate)
        except ValueError:
            continue
        if not any(candidate_address in network for network in trusted):
            return str(candidate_address)
    return peer
