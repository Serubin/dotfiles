#!/usr/bin/env python3
"""Build and check an English/Chinese artifact page with a language toggle.
usage: bilingual.py assemble EN.html ZH-BODY.html OUT.html | check OUT.html | text OUT.html {en,zh}
"""
import collections
import html
import re
import sys
from html.parser import HTMLParser

TOGGLE = ('<div class="lang" role="group" aria-label="Language / 语言">'
          '<button type="button" data-l="en" aria-pressed="true">English</button>'
          '<button type="button" data-l="zh" lang="zh-Hans" aria-pressed="false">中文</button></div>\n')
CJK = '"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei"'
CSS = ('[hidden]{display:none!important}'
       '.lang{display:flex;justify-content:flex-end;gap:6px;margin:0 0 12px}'
       f'.lang button{{font:500 15px/1 Inter,{CJK},sans-serif;min-height:44px;padding:0 16px;'
       'border:1px solid currentColor;background:transparent;color:inherit;cursor:pointer}'
       '.lang button[aria-pressed=true]{font-weight:700;text-decoration:underline;'
       'text-decoration-thickness:3px;text-underline-offset:6px}'
       '.lang button:focus-visible{outline:3px solid currentColor;outline-offset:2px}'
       f'#v-zh{{font-family:Inter,{CJK},sans-serif}}'
       '#v-zh h1,#v-zh h2,#v-zh h3,#v-zh h4{font-family:inherit}\n')
SCRIPT = ('<script>{const v={en:document.getElementById("v-en"),zh:document.getElementById("v-zh")};'
          'function set(l){v.en.hidden=l==="zh";v.zh.hidden=l!=="zh";'
          'document.documentElement.lang=l==="zh"?"zh-Hans":"en";'
          'for(const b of document.querySelectorAll(".lang button"))b.setAttribute("aria-pressed",String(b.dataset.l===l));'
          'try{localStorage.setItem("page-lang",l)}catch(e){}}'
          'let l="en";try{l=localStorage.getItem("page-lang")==="zh"?"zh":"en"}catch(e){}'
          'document.addEventListener("click",e=>{const b=e.target.closest(".lang button");if(!b)return;'
          'set(b.dataset.l);v[b.dataset.l].querySelector(\'.lang button[data-l="\'+b.dataset.l+\'"]\')?.focus()});'
          'set(l);}</script>\n')
SEARCH_NOTE = 'A toggle at the top switches the page between English and Simplified Chinese.'
ID = r'(?<![\w-])id="([^"]+)"'


class Locator(HTMLParser):
    """Offsets of real tags; comments, scripts and styles are skipped by the parser."""

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.lines = [0] + [m.end() for m in re.finditer('\n', text)]
        self.start, self.end = {}, {}
        self.feed(text)
        self.close()

    def _at(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag not in self.start:
            at = self._at()
            self.start[tag] = (at, at + len(self.get_starttag_text()))

    def handle_endtag(self, tag):
        self.end[tag] = self._at()


def add_toggle(fragment):
    loc = Locator(fragment)
    if 'header' not in loc.start:
        return TOGGLE + fragment
    cut = loc.start['header'][1]
    return fragment[:cut] + '\n' + TOGGLE + fragment[cut:]


def assemble(en_path, zh_path, out_path):
    page = open(en_path, encoding='utf-8').read()
    zh = open(zh_path, encoding='utf-8').read().strip('\n')
    loc = Locator(page)
    if 'body' not in loc.start:
        sys.exit(f'{en_path}: no <body> tag')
    if re.search(r'(?<![\w-])id="v-zh"', page):
        sys.exit(f'{en_path} is already bilingual: rebuild from the English source, not a built page')
    b_open = loc.start['body'][1]
    b_close = loc.end.get('body', len(page))
    head, body, tail = page[:b_open], page[b_open:b_close], page[b_close:]
    hl = Locator(head)
    if 'style' in hl.end:
        at = hl.end['style']
        head = head[:at] + CSS + head[at:]
    elif 'head' in hl.end:
        at = hl.end['head']
        head = head[:at] + '<style>' + CSS + '</style>\n' + head[at:]
    else:
        at = hl.start['body'][0]
        head = head[:at] + '<head><style>' + CSS + '</style></head>\n' + head[at:]
    if 'html' in hl.start:
        s, e = hl.start['html']
        tag = head[s:e]
        tag = (re.sub(r'\blang="[^"]*"', 'lang="en"', tag) if re.search(r'\blang="', tag)
               else tag[:-1].rstrip('/ ') + ' lang="en">')
        head = head[:s] + tag + head[e:]
    head = re.sub(r'(<meta name="claude:search" content=")([^"]*)"',
                  lambda m: m.group(0) if SEARCH_NOTE in m.group(2)
                  else f'{m.group(1)}{m.group(2).rstrip()} {SEARCH_NOTE}"', head, count=1)
    out = (head + '\n<div id="v-en" lang="en">\n' + add_toggle(body.strip('\n'))
           + '\n</div>\n<div id="v-zh" lang="zh-Hans" hidden>\n' + add_toggle(zh)
           + '\n</div>\n' + SCRIPT + tail)
    open(out_path, 'w', encoding='utf-8').write(out)
    print(f'wrote {out_path}')


def halves(path):
    s = open(path, encoding='utf-8').read()
    en_at, zh_at = s.find('<div id="v-en"'), s.find('<div id="v-zh"')
    if en_at < 0 or zh_at < 0:
        sys.exit(f'{path} is not a built bilingual page')
    strip = lambda part: re.sub(r'<div class="lang".*?</div>', '', part, flags=re.S)
    end = s.rfind(SCRIPT[:30])
    return strip(s[en_at:zh_at]), strip(s[zh_at:end if end > zh_at else None])


def visible(part):
    part = re.sub(r'<(script|style)\b.*?</\1>', '', part, flags=re.S)
    return html.unescape(re.sub(r'<[^>]+>', ' ', part))


def refs(part):
    out = re.findall(r'href="#([^"]+)"', part) + re.findall(r'url\(#([^)]+)\)', part)
    out += re.findall(r'(?<![\w-])for="([^"]+)"', part)
    for attr in ('aria-labelledby', 'aria-controls', 'aria-describedby'):
        for v in re.findall(rf'{attr}="([^"]+)"', part):
            out += v.split()
    return set(out)


def check(path):
    en, zh = halves(path)
    bad = []
    keys = r'\b[A-Z][A-Z0-9]+-\d+\b'
    a, b = set(re.findall(keys, en)), set(re.findall(keys, zh))
    if a != b:
        bad.append(f'ticket keys: only in English {sorted(a - b)}; only in Chinese {sorted(b - a)}')
    # Links whose text is a ticket key may repeat in Chinese, so they compare as a set.
    link = r'<a\b[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>'
    split = lambda part: [(h, re.fullmatch(keys, t.strip()) is not None) for h, t in re.findall(link, part, re.S)]
    la, lb = split(en), split(zh)
    if {h for h, k in la if k} != {h for h, k in lb if k}:
        bad.append('ticket links differ between the copies')
    counted = {'external links': ([h for h, k in la if not k], [h for h, k in lb if not k]),
               'code spans': (re.findall(r'<code\b[^>]*>(.*?)</code>', en, re.S),
                              re.findall(r'<code\b[^>]*>(.*?)</code>', zh, re.S))}
    for name, (xa, xb) in counted.items():
        a, b = collections.Counter(xa), collections.Counter(xb)
        if a != b:
            bad.append(f'{name}: missing or extra in Chinese {dict(a - b)} / {dict(b - a)}')
    ids_en = set(re.findall(ID, en)) - {'v-en'}
    ids_zh = set(re.findall(ID, zh)) - {'v-zh'}
    if {'zh-' + i for i in ids_en} != ids_zh:
        bad.append(f'ids: expected zh-<id> for each English id; '
                   f'missing {sorted({"zh-" + i for i in ids_en} - ids_zh)}, extra {sorted(ids_zh - {"zh-" + i for i in ids_en})}')
    for label, part, ids in (('English', en, ids_en), ('Chinese', zh, ids_zh)):
        broken = sorted(refs(part) - ids)
        if broken:
            bad.append(f'{label} references to ids outside its own copy: {broken}')
    text = re.sub(r'\s', '', visible(zh))
    cjk = len(re.findall(r'[　-〿一-鿿＀-￯]', text))
    if not text or cjk / len(text) < 0.15:
        bad.append(f'Chinese copy looks untranslated: {cjk} of {len(text)} visible characters are Chinese')
    print('\n'.join(bad) if bad else 'parity OK')
    sys.exit(1 if bad else 0)


def text(path, lang):
    s = halves(path)[0 if lang == 'en' else 1]
    s = re.sub(r'<(script|style)\b.*?</\1>', '', s, flags=re.S)
    for n in (1, 2, 3, 4):
        s = re.sub(rf'<h{n}\b[^>]*>(.*?)</h{n}>', lambda m: f'\n{"#" * n} {m.group(1)}\n', s, flags=re.S)
    s = re.sub(r'</(b|span|i|strong|em)>\s*(?=<(b|span|i|strong|em)\b)', ' · ', s)
    s = re.sub(r'</t[dh]>\s*(?=<t[dh]\b)', ' | ', s)
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'<li\b[^>]*>', '\n- ', s)
    s = re.sub(r'<code\b[^>]*>(.*?)</code>', r'`\1`', s, flags=re.S)
    s = re.sub(r'<a\b[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', r'[\2](\1)', s, flags=re.S)
    s = re.sub(r'</(p|div|tr|ul|ol|table|section|header|nav|pre|blockquote|details|summary)>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', '', s))
    print(re.sub(r'\n\s*\n+', '\n\n', s).strip())


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['assemble'] and len(sys.argv) == 5:
        assemble(*sys.argv[2:])
    elif cmd == ['check'] and len(sys.argv) == 3:
        check(sys.argv[2])
    elif cmd == ['text'] and len(sys.argv) == 4 and sys.argv[3] in ('en', 'zh'):
        text(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
