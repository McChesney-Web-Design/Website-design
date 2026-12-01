#!/usr/bin/env python3
"""Bounded, ordinary public DNS and homepage evidence for one authorized domain."""
import argparse
import http.client
import json
import re
import ssl
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError
from ops import domain, now, need, OpsError


def queries(host):
    need(domain(host), "supply exact registered apex domain, not a URL")
    return [(host, kind) for kind in ("A", "AAAA", "NS", "MX", "TXT", "CAA", "DS")] + [
        ("www." + host, "CNAME"), ("_dmarc." + host, "TXT")]


def dns_answer(name, kind):
    url = "https://cloudflare-dns.com/dns-query?" + urlencode({"name":name,"type":kind})
    try:
        with urlopen(Request(url, headers={"Accept":"application/dns-json"}), timeout=10) as response:
            data = json.loads(response.read(128_000))
        code = data["Status"]
        result = []
        for row in data.get("Answer", []):
            content = row["data"]
            # TXT verification values are not required for public discovery.
            if row["type"] == 16 and not re.search(r"v=(SPF1|DMARC1)", content, re.I):
                content = "[other TXT record present; obtain authorized export]"
            result.append({"name":row["name"],"type":row["type"],"ttl":row["TTL"],"data":content})
        return {"name":name,"query":kind,"rcode":code,"answers":result,"evidence":"observed recursive resolver"}
    except (OSError, URLError, ValueError, KeyError, TypeError):
        return {"name":name,"query":kind,"evidence":"unavailable"}


def homepage(host):
    conn = http.client.HTTPSConnection(host, timeout=10, context=ssl.create_default_context())
    try:
        conn.connect()
        cert = conn.sock.getpeercert()
        conn.request("GET", "/", headers={"User-Agent":"ManagedWebsiteIntake/1"})
        response = conn.getresponse()
        body = response.read(100_000).decode("utf-8", errors="replace").lower()
        candidates = [label for marker, label in [
            ("/wp-content/","WordPress"),("wixstatic.com","Wix"),
            ("static1.squarespace.com","Squarespace"),("webflow.com","Webflow"),
            ("websitebuilder.godaddy.com","GoDaddy Website Builder")] if marker in body]
        return {"status":response.status,"tls_expires":cert.get("notAfter"),
                "redirect_present":bool(response.getheader("Location")),
                "cloudflare_indicator":bool(response.getheader("CF-Ray")),
                "possible_cms":candidates,"cms_confidence":"inferred from public page markers, not confirmed",
                "origin_host":"unknown; do not equate CDN with origin"}
    except (OSError, ValueError, http.client.HTTPException):
        return {"evidence":"HTTPS unavailable","origin_host":"unknown"}
    finally:
        conn.close()


def inspect(host, execute=False):
    requested = queries(host)
    result = {"domain":host,"at":now().isoformat(),"mode":"public-read-only" if execute else "dry-run",
              "registrar":"unverified; confirm using https://lookup.icann.org/ and owner dashboard",
              "limitations":"No complete zone export; no DKIM guessing, subdomain enumeration or intrusive checks.",
              "requested_queries":[{"name":name,"type":kind} for name,kind in requested]}
    if execute:
        result["dns"] = [dns_answer(name,kind) for name,kind in requested]
        result["homepage"] = homepage(host)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--domain",required=True)
    p.add_argument("--execute",action="store_true")
    args = p.parse_args()
    try:
        print(json.dumps(inspect(args.domain,args.execute),indent=2))
    except OpsError as exc:
        p.error(str(exc))
