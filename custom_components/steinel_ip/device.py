"""Local IP sensor provisioning. Never log credentials."""
import asyncio
import hashlib
import ipaddress
import json
import re
import ssl

import aiohttp


def address(value):
    ip = ipaddress.IPv4Address(value.strip())
    if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_reserved:
        raise ValueError
    return str(ip)


def settings(form, mac):
    broker = form["broker"].strip()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}", broker):
        raise ValueError
    client = "steinel" + mac
    tls = form["tls"]
    return {
        "Enable": True, "BrokerHostname": broker, "BrokerPort": 8883 if tls else 1883,
        "Username": form["username"], "Password": form["mqtt_password"],
        "ClientId": client, "Topic": "steinel/" + mac,
        "EnableTls": tls, "Insecure": not tls, "HomeAssistant": True,
        "PublishOnValueChange": True, "PublishInterval": 60000,
        "PayloadFormat": "json",
    }


async def fingerprint(host):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    async with asyncio.timeout(10):
        _, writer = await asyncio.open_connection(host, 443, ssl=context)
        try:
            cert = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
            return hashlib.sha256(cert).digest().hex(":")
        finally:
            writer.close()


async def request(host, pin, password, path, body=None):
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=12), auto_decompress=True
    ) as session:
        async with session.request(
            "GET" if body is None else "POST",
            f"https://{host}/rest/{path}",
            auth=aiohttp.BasicAuth("", password, encoding="utf-8"),
            ssl=aiohttp.Fingerprint(bytes.fromhex(pin.replace(":", ""))),
            allow_redirects=False, json=body,
        ) as response:
            if response.status == 401:
                raise PermissionError
            if response.status != 200:
                raise ValueError
            result = json.loads(await response.read())
            if not isinstance(result, dict):
                raise ValueError
            return result
