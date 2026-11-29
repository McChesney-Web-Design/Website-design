# Infrastructure discovery and migration

Only ordinary public lookups for the specific client-authorized domain. No vulnerability scans, hidden origin discovery, guessed DKIM selectors or unrelated subdomain enumeration.

Use `python3 operations/inspect_infrastructure.py --domain example.com` to preview, and `--execute` on the exact authorized apex domain for bounded [public DNS JSON](https://developers.cloudflare.com/1.1.1.1/encryption/dns-over-https/make-api-requests/dns-json/) queries and one ordinary HTTPS homepage request. Report unavailable queries distinctly. It infers CMS markers without asserting origin host, masks unrelated TXT values, and requires [ICANN RDAP lookup](https://lookup.icann.org/) and provider corroboration for registrar/ownership. Never use public answers as the full zone export.

| Evidence | Read-only method | Interpretation |
|---|---|---|
| Registrar/expiry | ICANN Lookup or registrar RDAP for domain | Public privacy redaction; confirm ownership/expiry in authorized registrar |
| DNS | Normal resolver queries for apex A/AAAA, NS, MX, TXT, CAA, www CNAME, _dmarc TXT | Resolver answers incomplete; authoritative full export is required |
| DKIM | Owner-provided known sending selector/vendor records | Absence of a guessed selector is meaningless |
| TLS/HTTP | Browser certificate details, regular HTTPS GET and redirect on known pages | A proxy/CDN is not necessarily the origin host |
| CMS/stack | Public generator tags/assets, footer, visible integrations; client dashboard corroboration | Report observed indicators vs confirmed platform |
| Site inventory | Sitemap, approved URLs, visible links/forms, approved analytics/Search Console | Map valuable URLs; no real form submissions without approval |

Record source URL/provider, date, fact, confidence (confirmed/inferred/unknown), reason and owner verification needed. Do not transfer original content or data unless authorized.

## Platform compatibility

| Existing platform | Migration route and constraints |
|---|---|
| WordPress | Authorized export files, database, media, plugins and redirect list; rebuild static content if no dynamic requirement. Preserve original host for rollback; dynamic WordPress stays on compatible managed hosting unless separately scoped. |
| Wix | Hosted platform, no arbitrary replacement static upload. Rebuild authorized content and copy confirmed URLs; retain Wix business email/domain dependencies until verified. |
| Squarespace | Export supported content or approved manual reconstruction; verify commerce/blog/memberships/forms separately. Domain registration can stay where it is. |
| GoDaddy Website Builder | Hosted builder; reconstruct approved content, retain registrar and email, plan DNS cutover. cPanel hosting differs. |
| Webflow | Export only where account/plan supports it; hosted CMS/form/ecommerce may require replacement; verify redirects and assets. |
| cPanel/traditional host | May support static upload under approved access; back up files, database, DNS and mail separately; prefer isolated Git release workflow. |
| Custom static/Astro | Prefer existing healthy compatible deployment if justified; otherwise build/test and migrate. |
| Custom dynamic/ecommerce | Scope separately; inventory API, jobs, storage, authentication, payments and privacy; never assume static migration preserves functionality. |

## Before applying anything

- Obtain explicit website/domain authorization, delegated registrar/DNS/hosting access and owner contacts. Confirm no domain transfer needed.
- Export **full** zone from provider, including IDs/proxy mode/TTL, MX, SPF, all DKIM selectors, DMARC, verification records, SRV, CAA, service subdomains and nameservers. Record DNSSEC/DS status separately. Encrypt/store private raw export and normalize to records format in example. Missing records must block.
- Review dependencies: mail host may resolve through apex or www; SPF a/mx can refer to old web address; verify autodiscover, mail and vendor records. Confirm mail provider will remain active after website host cancellation. Never assume unchanged MX alone guarantees mail.
- Prepare backup of old site, source, dynamic data, redirection map, DNS and restore instructions. Check DNS TTL/window; use approved staged cutover. Validate root and www ownership/attachment before CNAME. No automatic nameserver replacement. If nameservers must change, separately recreate and verify **entire** zone and coordinate DNSSEC DS change with registrar using vendor documentation before cutover.
- Create proposed complete normalized zone retaining all unaffected records. Run:

```sh
python3 operations/ops.py --registry private/client-registry.json dns-plan CLIENT private/zone-before.json private/zone-after.json
```

The planner permits only apex/www A/AAAA/CNAME diffs, blocks unrelated or protected record edits and flags address-based mail dependencies. It is intentionally read-only and cannot establish zone completeness. Cloudflare flattening/proxy configuration, DNSSEC, provider-generated records and mail chains require operator verification. Review complete authoritative export, cutover window, approval and rollback.

## After approval

Authorized operator attaches domain and applies reviewed web records at actual provider; compare actual export with expected before proceeding. Verify authoritative and recursive answers, HTTPS root/www, redirects, site pages and SEO; monitor propagation and certificate. Verify client mailbox send AND receive using expressly approved synthetic messages; confirm SPF/DKIM/DMARC passes in received headers, existing app/subdomain access. Do not send unsolicited messages. If any failure restore prior approved web records/provider release and recheck mail and web. Keep previous host until stability and owner agrees cancellation. Record all outcomes and unresolved issues.
