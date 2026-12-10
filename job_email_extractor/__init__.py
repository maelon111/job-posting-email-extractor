"""Find the address to apply to in a job posting, and tell whether the posting asks for applications by e-mail.

No dependency. Works on plain text or HTML: mailto links, HTML entities, Cloudflare-protected addresses
(data-cfemail) and the usual disguises ("jobs [at] company [dot] com", "jobs(at)company.com", "jobs @ company . com").
Service addresses that never read applications (no-reply, privacy, DPO, press, sales, support…) are left out, and
HR / recruiting addresses come first.
"""
import html as _html
import re
import unicodedata

__all__ = ['extract', 'find_emails', 'rank', 'is_service_address', 'asks_for_email_application']
__version__ = '1.0.0'

EMAIL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+'-]*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}")

# Addresses that never read applications (same rules as the JobSpeeder job collectors)
_SERVICE_ANYWHERE = re.compile(
    r'(no-?reply|do-?not-?reply|donotreply|no_reply|mailer-daemon|unsubscribe|privacy|datenschutz|dataprotection|'
    r'data-protection|gdpr|rgpd|donnees-?personnelles|personal-?data|accessibility|accommodation|accomodation|whistleblow)')
_SERVICE_START = re.compile(
    r'^(dpo|postmaster|hostmaster|abuse|webmaster|legal|legalnotices?|notices?|press|presse|media|marketing|newsletter|'
    r'billing|invoices?|facturation|compliance|ethics|security|affiliates?|advertising|ads|sales|support|kundenservice|'
    r'customerservice)([._-].*)?$')
_FILE_TLD = re.compile(r'\.(png|jpe?g|gif|svg|webp|ico|css|js|php|html?|pdf)$')
_SERVICE_HOST = re.compile(r'^(pr|press|media|news|ir|investors?|shop|store|care|support|help)\.')

HR_LOCAL = re.compile(
    r'^(hr|hrd|hrm|rh|drh|career|careers|carriere|carrieres|karriere|jobs?|emploi|recrut\w*|recruit\w*|talent\w*|hiring|'
    r'people|humanresources?|personal|personeel|bewerbung\w*|sollicita\w*|vacatures?|apply|candidature\w*|cv|resumes?|'
    r'vacanc\w*|join\w*|work\w*)([._-].*)?$|(recrut|recruit|career|talent|hiring|bewerbung|hrd?([._-]|$))')
GENERIC_LOCAL = re.compile(r'^(info|contact|office|hello|hallo|bonjour|admin|mail|secretariat|sekretariat|accueil|'
                           r'reception|team|direction)([._-].*)?$')
CUSTOMER_LOCAL = re.compile(r'(customer|client|order|shop|store|booking|reservation|events?|helpdesk|help|service|'
                            r'feedback|complain|^cs([._-]|\d|$))')

# "send your CV to", "envoyez votre candidature à", "Bewerbung an", "solliciteer via", "envía tu CV a"…
_APPLY_BY_EMAIL = re.compile(
    r'(send|e-?mail|submit|forward|mail)\s+(us\s+)?(your\s+)?(cv|resume|r[eé]sum[eé]|application|cover letter)|'
    r'apply\s+(by|via)\s+e-?mail|applications?\s+(should|must|can)\s+be\s+sent|'
    r'(envoy|adress|transmet|fai(te|s)\s+parvenir)\w*\s+(nous\s+)?(votre|ton|vos|un)\s+(cv|candidature|lettre)|'
    r'candidature\s+(par|[aà])\s+(e-?mail|courriel|mail)|postuler\s+par\s+(e-?mail|courriel|mail)|'
    r'bewerbung\w*\s+(per|via|an|bitte)|(senden|schicken)\s+sie\s+(uns\s+)?ihre|per\s+e-?mail\s+an|'
    r'(stuur|mail)\s+(je|uw)\s+(cv|sollicitatie)|solliciteer\s+(via|per)|'
    r'env[ií](a|e|ar)\s+(tu|su)\s+(cv|curr[ií]culum|candidatura)', re.I)

_DISGUISES = [
    (re.compile(r'\s*[\[\(\{<]\s*(at|arobase|chez|ät|apenstaartje|arroba)\s*[\]\)\}>]\s*', re.I), '@'),
    (re.compile(r'\s*[\[\(\{<]\s*(dot|point|punkt|punt|punto)\s*[\]\)\}>]\s*', re.I), '.'),
    (re.compile(r'(?<=[A-Za-z0-9])\s+(at|AT)\s+(?=[A-Za-z0-9-]+\s+(dot|DOT)\s+[A-Za-z]{2,})'), '@'),
    (re.compile(r'(?<=[A-Za-z0-9])\s+(dot|DOT)\s+(?=[A-Za-z]{2,24}\b)'), '.'),
    (re.compile(r'(?<=[A-Za-z0-9])\s*@\s*(?=[A-Za-z0-9-]+\s*\.\s*[A-Za-z]{2,})'), '@'),
    (re.compile(r'(?<=@)([A-Za-z0-9-]+)\s*\.\s*(?=[A-Za-z]{2,24}\b)'), r'\1.'),
]


def _cloudflare(text):
    out = []
    for hexs in re.findall(r'data-cfemail="([0-9a-fA-F]+)"', text):
        try:
            k = int(hexs[:2], 16)
            out.append(''.join(chr(int(hexs[i:i + 2], 16) ^ k) for i in range(2, len(hexs), 2)))
        except ValueError:
            pass
    return out


def _clean(text):
    """HTML → text, with mailto targets and Cloudflare addresses kept."""
    if not text:
        return ''
    extra = _cloudflare(text) + re.findall(r'mailto:([^"\'?>\s]+)', text, re.I)
    if '<' in text and '>' in text:
        text = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', text)
        text = re.sub(r'(?i)<br\s*/?>|</(p|div|li|h\d|tr)>', '\n', text)
        text = re.sub(r'<[^>]+>', ' ', text)
    text = _html.unescape(_html.unescape(text))
    text = unicodedata.normalize('NFKC', text).replace('​', '')
    for pat, rep in _DISGUISES:
        text = pat.sub(rep, text)
    from urllib.parse import unquote
    return text + '\n' + ' '.join(unquote(e) for e in extra)


def is_service_address(email):
    """True for an address that does not read applications (no-reply, privacy, DPO, press, sales, support…)."""
    local, _, domain = email.lower().partition('@')
    return bool(_FILE_TLD.search(domain) or _SERVICE_ANYWHERE.search(local) or _SERVICE_START.search(local))


def rank(email):
    """0 recruiting / HR, 1 general company address, 2 a person or other, 3 customer service, shop, press."""
    local, _, domain = email.lower().partition('@')
    if _SERVICE_HOST.search(domain):
        return 3
    if HR_LOCAL.search(local):
        return 0
    if GENERIC_LOCAL.search(local):
        return 1
    return 3 if CUSTOMER_LOCAL.search(local) else 2


def find_emails(text, company_domain=None):
    """Every plausible application address in the text, best first. Service addresses are dropped."""
    seen, found = set(), []
    for pos, m in enumerate(EMAIL_RE.findall(_clean(text))):
        e = m.lower().strip('.-_\'')
        if e in seen or is_service_address(e):
            continue
        seen.add(e)
        found.append((e, pos))
    dom = (company_domain or '').lower().removeprefix('www.')

    def key(item):
        e, pos = item
        own = 0 if dom and (e.endswith('@' + dom) or e.endswith('.' + dom)) else 1
        return (rank(e), own, pos)
    return [e for e, _ in sorted(found, key=key)]


def asks_for_email_application(text):
    """True when the posting itself says to apply by e-mail (EN, FR, DE, NL, ES)."""
    return bool(_APPLY_BY_EMAIL.search(_clean(text)))


def extract(text, company_domain=None):
    """{'email': best address or None, 'all': [...], 'apply_by_email': bool, 'kind': 'recruiting'|'general'|'person'|'service'|None}"""
    emails = find_emails(text, company_domain)
    kinds = ['recruiting', 'general', 'person', 'service']
    return {'email': emails[0] if emails else None, 'all': emails,
            'apply_by_email': asks_for_email_application(text),
            'kind': kinds[rank(emails[0])] if emails else None}
