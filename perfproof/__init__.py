import socket

__version__ = "0.0.1"

# Ensure *.localhost subdomains (e.g., pp.localhost) consistently resolve to 127.0.0.1
# across all Linux/WSL environments without requiring manual /etc/hosts modification.
_orig_getaddrinfo = socket.getaddrinfo


def _perfproof_getaddrinfo(host, port, *args, **kwargs):
    if isinstance(host, str) and (host == "localhost" or host.endswith(".localhost")):
        host = "127.0.0.1"
    return _orig_getaddrinfo(host, port, *args, **kwargs)


if socket.getaddrinfo != _perfproof_getaddrinfo:
    socket.getaddrinfo = _perfproof_getaddrinfo
