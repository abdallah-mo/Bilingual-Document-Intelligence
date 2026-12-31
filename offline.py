"""Runtime settings for the isolated, single-user DI-001 demo."""
import ipaddress
import os
import sys


def restrict_network(attempts):
    os.environ.update(
        GRADIO_ANALYTICS_ENABLED="False",
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        NO_PROXY="localhost,127.0.0.1,::1",
    )

    def check(event, args):
        if event == "socket.getaddrinfo":
            host = args[0]
        elif event in ("socket.connect", "socket.bind", "socket.sendto"):
            address = args[1] if event != "socket.sendto" else args[-1]
            if not isinstance(address, tuple):
                return
            host = address[0]
        else:
            return
        if host in (None, "localhost"):
            return
        try:
            if ipaddress.ip_address(host).is_loopback:
                return
        except ValueError:
            pass
        attempts.append((event, str(host)))
        raise PermissionError("DI-001 permits loopback only")

    sys.addaudithook(check)
