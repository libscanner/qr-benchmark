"""How codes are written in this repository.

A plain link (without a query string) is written as it is. Everything else (contact cards, Wi-Fi passwords, tickets, certificates, plain text)
is written as sha256:<hex> of its UTF-8 text: anyone who has the image can check an answer, but the repository does not
collect personal data from people's photos. Control characters are replaced by spaces before that.
"""
import hashlib
import re

CTRL = ['NUL', 'SOH', 'STX', 'ETX', 'EOT', 'ENQ', 'ACK', 'BEL', 'BS', 'HT', 'LF', 'VT', 'FF', 'CR', 'SO', 'SI',
        'DLE', 'DC1', 'DC2', 'DC3', 'DC4', 'NAK', 'SYN', 'ETB', 'CAN', 'EM', 'SUB', 'ESC', 'FS', 'GS', 'RS', 'US']
LINK = re.compile(r'(https?://|www\.)[^\s?]+$', re.I)   # without a query: queries carry logins, visits, orders
PRIVATE = re.compile(r'@|%40|passw|token|secret|sign(ature)?=|sig=|wa\.me|whatsapp|phone|tel=|mail|weixin|wechat|qq\.com|'
                     r'line\.me|vcard|t\.me|ticket|pay', re.I)


def norm(code):
    for n in CTRL:
        code = code.replace(f'<{n}>', ' ')
    return ''.join(' ' if ord(ch) < 32 else ch for ch in code)


def public(code):
    """The form a code has in truth/ and results/."""
    c = norm(code)
    if LINK.match(c) and not PRIVATE.search(c):
        return c
    return 'sha256:' + hashlib.sha256(c.encode('utf-8', 'surrogatepass')).hexdigest()
