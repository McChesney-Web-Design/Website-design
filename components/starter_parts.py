"""Original HTML used by the evidence-led one-page Starter assembler."""
from components.site_parts import e



def starter_proof(text, visual=""):
    """Compact verified job context for a one-page site, not a dedicated gallery."""
    return ('<section class="assembly-section starter-proof" id="work" aria-labelledby="starter-proof-title">'
            '<div><p class="eyebrow">Selected work</p><h2 id="starter-proof-title">From the field</h2>'
            f'<p>{e(text)}</p></div>{visual}</section>')


def starter_call_panel(phone, *, href=""):
    """Show verified contact in demos without triggering or simulating a real call."""
    if href:
        action = f'<a class="primary" href="{e(href)}">Call the team <span>{e(phone)}</span></a>'
    else:
        action = (f'<p class="starter-phone">{e(phone)}</p>'
                  '<p>Contact example only. This demo does not place calls.</p>')
    return ('<section class="assembly-section starter-contact" id="estimate">'
            '<p class="eyebrow">Next step</p><h2>Call the team</h2>'
            f'{action}</section>')
