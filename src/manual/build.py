"""스쿨보드 매뉴얼 빌드: src/manual 원고를 홈페이지의 manual.html 로 만든다.

사용:  python src/manual/build.py
결과:  manual.html, assets/manual/manual.css, manual.js, chalk.woff2
필요:  python -m pip install pillow fonttools brotli

원고 문법 (src/manual/content/*.md)
  # 장 제목            > 한 줄 소개
  ## 섹션 제목 [BETA] [AI] [NEW] [웹]
  ### 소제목
  :::steps  1. 단계 …  :::        따라하기 (단계 아래 줄에 3칸 들여쓴 그림이나 목록을 붙일 수 있다)
  :::tip / :::warn / :::scene / :::note  …  :::
  | 표 | 머리 |
  ![설명](assets/manual/img/파일.webp)   그림 (홈페이지 맨 위 폴더 기준 경로)
  [글자](index.html#download)  [글자](#onboarding-s2)   홈페이지와 매뉴얼 안의 링크
  **버튼 이름**  [[Ctrl+Shift+1]]  `코드`  설정 › 화면 (› 는 경로 구분)
"""
from __future__ import annotations

import colorsys
import hashlib
import html
import io
import json
import re
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[1]
ASSETS = ROOT / 'assets' / 'manual'
CONTENT = SRC / 'content'
OUT = ROOT / 'manual.html'
CHALK_FONT = SRC / 'fonts' / 'HakgyoansimBoardmarker-Regular.otf'  # 학교안심 보드마커 (OFL)

ICONS = json.loads((SRC / 'icons.json').read_text(encoding='utf-8'))
WARNINGS: list[str] = []


def icon(name: str, cls: str = 'i') -> str:
    body = ICONS.get(name)
    if body is None:
        WARNINGS.append(f'아이콘 없음: {name}')
        body = ICONS['info']
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>')


# ───────────────────────── 테마 (스쿨보드 앱 index.css 의 값 그대로) ─────────────────────────
THEMES = [
    ('default-light', '기본 라이트', '0 0% 100%', '222.2 84% 4.9%', '0 0% 100%', '221.2 83.2% 53.3%', '210 40% 96.1%', '210 40% 96.1%', '210 40% 96.1%', '214.3 31.8% 91.4%'),
    ('sakura', '벚꽃', '330 100% 97%', '330 30% 20%', '330 100% 98%', '330 80% 60%', '330 50% 90%', '330 40% 92%', '330 60% 85%', '330 50% 88%'),
    ('ocean', '오션 블루', '210 100% 97%', '210 50% 20%', '210 100% 98%', '200 80% 50%', '210 50% 90%', '210 40% 92%', '200 60% 85%', '210 50% 88%'),
    ('forest', '포레스트', '140 60% 97%', '140 30% 20%', '140 60% 98%', '140 60% 40%', '140 40% 90%', '140 40% 92%', '140 50% 85%', '140 50% 88%'),
    ('sunset', '선셋', '30 100% 97%', '30 50% 20%', '30 100% 98%', '25 90% 55%', '30 50% 90%', '30 40% 92%', '30 60% 85%', '30 50% 88%'),
    ('lavender', '라벤더', '270 100% 98%', '270 30% 20%', '270 100% 99%', '270 70% 60%', '270 40% 90%', '270 40% 94%', '270 50% 88%', '270 50% 90%'),
    ('monochrome', '모노크롬', '0 0% 98%', '0 0% 10%', '0 0% 99%', '0 0% 30%', '0 0% 92%', '0 0% 94%', '0 0% 88%', '0 0% 90%'),
    ('retro', '레트로', '45 50% 95%', '30 50% 20%', '45 50% 96%', '15 80% 50%', '45 40% 85%', '45 40% 90%', '30 60% 80%', '45 40% 80%'),
    ('neon', '네온', '270 50% 8%', '0 0% 98%', '270 50% 10%', '300 100% 60%', '270 40% 20%', '270 40% 25%', '180 100% 50%', '270 40% 30%'),
    ('mint', '민트', '166 76% 97%', '166 50% 15%', '166 76% 98%', '168 64% 43%', '166 40% 90%', '166 30% 92%', '166 50% 85%', '166 40% 88%'),
    ('rose', '로즈골드', '350 100% 98%', '350 60% 20%', '350 100% 99%', '350 80% 50%', '350 50% 92%', '350 40% 93%', '350 60% 88%', '350 50% 90%'),
    ('sky', '스카이', '200 100% 97%', '200 50% 15%', '200 100% 98%', '200 90% 38%', '200 50% 90%', '200 40% 92%', '200 60% 86%', '200 50% 88%'),
    ('peach', '피치', '25 100% 97%', '25 60% 20%', '25 100% 98%', '25 90% 60%', '25 50% 92%', '25 40% 93%', '25 60% 87%', '25 50% 89%'),
    ('slate', '슬레이트', '210 20% 98%', '215 25% 15%', '210 20% 99%', '215 25% 33%', '210 15% 92%', '210 15% 93%', '210 15% 88%', '210 15% 88%'),
    ('honey', '허니', '45 100% 97%', '35 70% 18%', '45 100% 98%', '38 90% 50%', '45 60% 90%', '45 50% 92%', '40 70% 85%', '45 50% 85%'),
    ('aqua', '아쿠아', '190 100% 97%', '190 60% 15%', '190 100% 98%', '190 80% 42%', '190 50% 90%', '190 40% 92%', '190 60% 86%', '190 50% 88%'),
    ('coral', '코랄', '0 85% 97%', '0 50% 20%', '0 85% 98%', '0 80% 60%', '0 50% 92%', '0 40% 93%', '0 60% 88%', '0 50% 90%'),
    ('olive', '올리브', '80 60% 97%', '80 50% 15%', '80 60% 98%', '85 70% 38%', '80 40% 90%', '80 30% 92%', '80 50% 86%', '80 40% 87%'),
    ('berry', '베리', '290 100% 98%', '290 50% 20%', '290 100% 99%', '290 80% 50%', '290 50% 92%', '290 40% 94%', '290 60% 88%', '290 50% 90%'),
]


def hsl(triplet: str) -> tuple[float, float, float]:
    h, s, l = (float(x.rstrip('%')) for x in triplet.split())
    return h, s, l


def hsl_rgb(h: float, s: float, l: float) -> tuple[float, float, float]:
    return colorsys.hls_to_rgb(h / 360, l / 100, s / 100)


def hexc(rgb) -> str:
    return '#' + ''.join(f'{round(max(0, min(1, c)) * 255):02x}' for c in rgb)


def lum(rgb) -> float:
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):  # t=0 → a, t=1 → b
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def theme_css() -> str:
    out = []
    for tid, _name, bg, fg, card, primary, secondary, muted, accent, border in THEMES:
        c = {k: hsl_rgb(*hsl(v)) for k, v in dict(bg=bg, fg=fg, card=card, primary=primary, secondary=secondary,
                                                    muted=muted, accent=accent, border=border).items()}
        dark = lum(c['card']) < 0.2
        white, ink = (1, 1, 1), hsl_rgb(222, 47, 11)
        on_primary = white if contrast(white, c['primary']) >= contrast(ink, c['primary']) or contrast(white, c['primary']) >= 4.2 else ink
        # 본문 위에 쓰는 강조색: 카드 배경 대비 4.5 이상이 되도록 밝기 조정
        h, s, l = hsl(primary)
        while contrast(hsl_rgb(h, s, l), c['card']) < 4.5 and 2 < l < 98:
            l += 2 if dark else -2
        primary_ink = hsl_rgb(h, s, l)
        t = 0.45
        while contrast(mix(c['card'], c['fg'], t), c['card']) < 4.6 and t < 1:
            t += 0.03
        muted_fg = mix(c['card'], c['fg'], t)
        canvas = c['bg'] if dark else mix(c['bg'], c['muted'], 0.55)
        if not dark and lum(canvas) > lum(c['card']) - 0.01:
            canvas = mix(c['card'], c['muted'], 0.8)
        sel = ':root' if tid == 'default-light' else f'html[data-theme="{tid}"]'
        vars_ = dict(bg=c['bg'], fg=c['fg'], card=c['card'], primary=c['primary'], secondary=c['secondary'],
                     muted=c['muted'], accent=c['accent'], border=c['border'], canvas=canvas,
                     **{'on-primary': on_primary, 'primary-ink': primary_ink, 'muted-fg': muted_fg})
        body = ';'.join(f'--{k}:{hexc(v)}' for k, v in vars_.items())
        out.append(f'{sel}{{{body};--is-dark:{1 if dark else 0};color-scheme:{"dark" if dark else "light"}}}')
    return '\n'.join(out)


def theme_list() -> list[dict]:
    items = []
    for tid, name, bg, _fg, _card, primary, *_ in THEMES:
        items.append({'id': tid, 'name': name, 'bg': hexc(hsl_rgb(*hsl(bg))), 'primary': hexc(hsl_rgb(*hsl(primary)))})
    return items


# ───────────────────────── 그림 ─────────────────────────
def image_info(path: Path) -> tuple[str, int, int]:
    with Image.open(path) as im:
        w, h = im.size
    return path.relative_to(ROOT).as_posix(), w, h


def resolve(src: str, base: Path) -> Path | None:
    src = src.strip().strip('<>')
    p = Path(src)
    cands = [] if p.is_absolute() else [ROOT / p]
    for c in cands:
        if c.exists():
            return c
    return None


# ───────────────────────── 원고 파서 ─────────────────────────
BADGES = {'BETA': ('beta', 'BETA'), 'AI': ('ai', 'AI'), 'NEW': ('new', 'NEW'), '웹': ('web', '인터넷'),
          'BEST': ('best', 'BEST'), '인터넷': ('web', '인터넷')}
URL_RE = re.compile(r'(https?://\S+|\b[\w-]+\.(?:hoddok\.net|schoolboard\.cc|kr|com)\b\S*)')


def kbd(m: re.Match) -> str:
    raw = m.group(1)
    parts, buf = [], ''
    for ch in raw:
        if ch == '+' and buf.strip():
            parts.append(buf.strip()); buf = ''
        else:
            buf += ch
    if buf.strip():
        parts.append(buf.strip())
    return '<span class="keys">' + '<i>+</i>'.join(f'<kbd>{p}</kbd>' for p in parts) + '</span>'


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r'\[\[(.+?)\]\]', kbd, s)
    s = re.sub(r'\[([^\]]+)\]\(((?:index\.html)?#[\w-]+)\)', r'<a class="ln" href="\2">\1</a>', s)  # 안쪽 링크만
    s = re.sub(r'\*\*(.+?)\*\*', r'<b class="ui">\1</b>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = s.replace('›', '<span class="sep">›</span>').replace('→', '<span class="arr">→</span>')
    if URL_RE.search(re.sub(r'<[^>]+>', '', s)):
        WARNINGS.append(f'주소처럼 보이는 글자: {re.sub(r"<[^>]+>", "", s)[:80]}')
    return s


class Chapter:
    def __init__(self, meta: dict, number: int, part: str):
        self.meta, self.number, self.part = meta, number, part
        self.id = meta['id']
        self.title = meta['nav']
        self.lead = ''
        self.sections: list[dict] = []
        self.fig = 0
        self.steps = 0
        self.scene_text: list[str] = []
        self.badges: set[str] = set()


def heading_badges(text: str) -> tuple[str, list[str]]:
    found = []
    while True:
        m = re.search(r'\s*\[([^\]\[]+)\]\s*$', text)
        if not m or m.group(1).strip() not in BADGES:
            break
        found.insert(0, m.group(1).strip())
        text = text[:m.start()]
    return text.strip(), found


def badge_html(names: list[str]) -> str:
    out = []
    for n in names:
        cls, label = BADGES[n]
        ic = {'ai': icon('sparkles', 'bi'), 'web': icon('cloud', 'bi')}.get(cls, '')
        out.append(f'<span class="badge b-{cls}">{ic}{label}</span>')
    return ''.join(out)


def render_figure(alt: str, src: str, ch: Chapter, base: Path) -> str:
    p = resolve(src, base)
    if p is None:
        WARNINGS.append(f'[{ch.id}] 그림 없음: {src}')
        return ''
    data, w, h = image_info(p)
    ch.fig += 1
    cap = inline(alt) if alt else ''
    small = ' fig-sm' if w < 520 else ''
    return (f'<figure class="fig{small}"><button class="fig-frame" type="button" aria-label="그림 크게 보기">'
            f'<img src="{data}" width="{w}" height="{h}" alt="{html.escape(alt)}" loading="lazy" decoding="async">'
            f'<span class="fig-zoom">{icon("zoom-in")}</span></button>'
            f'<figcaption><span class="fig-no">그림 {ch.number}-{ch.fig}</span>{cap}</figcaption></figure>')


def parse_table(lines: list[str]) -> str:
    rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines]
    rows = [r for r in rows if not all(re.fullmatch(r':?-{2,}:?', c) for c in r if c)]
    if not rows:
        return ''
    head, body = rows[0], rows[1:]
    th = ''.join(f'<th>{inline(c)}</th>' for c in head)
    trs = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body)
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'


IMG_LINE = re.compile(r'^!\[([^\]]*)\]\((.+)\)\s*$')
LIST_ITEM = re.compile(r'^(\s*)([-*]|\d+\.)\s+(.*)$')


def parse_list(lines: list[str]) -> str:
    """들여쓰기 2단까지 지원하는 목록."""
    items: list[tuple[int, bool, str]] = []
    for l in lines:
        m = LIST_ITEM.match(l)
        if m:
            items.append((len(m.group(1).expandtabs(4)), m.group(2)[0].isdigit(), m.group(3)))
        elif items:
            ind, ordered, text = items[-1]
            items[-1] = (ind, ordered, text + ' ' + l.strip())
    if not items:
        return ''
    base = items[0][0]
    out, open_sub = [], False
    tag = 'ol' if items[0][1] else 'ul'
    out.append(f'<{tag} class="list">')
    for ind, ordered, text in items:
        if ind > base + 1:
            if not open_sub:
                out[-1] = out[-1].removesuffix('</li>')
                out.append('<ul class="list sub">')
                open_sub = True
            out.append(f'<li>{inline(text)}</li>')
        else:
            if open_sub:
                out.append('</ul></li>')
                open_sub = False
            out.append(f'<li>{inline(text)}</li>')
    if open_sub:
        out.append('</ul></li>')
    out.append(f'</{tag}>')
    return ''.join(out)


def parse_steps(lines: list[str], ch: Chapter, base: Path) -> str:
    steps: list[list[str]] = []
    for l in lines:
        m = re.match(r'^\s{0,3}(\d+)\.\s+(.*)$', l)
        if m:
            steps.append([m.group(2)])
        elif steps:
            steps[-1].append(l)
        elif l.strip():
            steps.append([l.strip()])
    out = ['<ol class="steps">']
    for st in steps:
        ch.steps += 1
        sid = f'{ch.id}-st{ch.steps}'
        first, rest = st[0], [x[2:] if x.startswith('  ') else x for x in st[1:]]
        rest = [x[1:] if x.startswith(' ') and not x.startswith('  ') else x for x in rest]
        body = parse_blocks([x.lstrip() if IMG_LINE.match(x.strip()) else x for x in rest], ch, base) if any(x.strip() for x in rest) else ''
        out.append(f'<li class="step" data-step="{sid}"><button class="step-no" type="button" aria-pressed="false" '
                   f'title="눌러서 완료 표시">{icon("check", "ck")}<span></span></button>'
                   f'<div class="step-body"><p>{inline(first)}</p>{body}</div></li>')
    out.append('</ol>')
    return ''.join(out)


CALLOUTS = {
    'tip': ('lightbulb', '알아두면 편해요'),
    'warn': ('triangle-alert', '주의'),
    'note': ('info', '참고'),
    'scene': ('presentation', '이럴 때 써요'),
}


def parse_blocks(lines: list[str], ch: Chapter, base: Path) -> str:
    out: list[str] = []
    para: list[str] = []
    i = 0

    def flush():
        if para:
            out.append(f'<p>{inline(" ".join(x.strip() for x in para))}</p>')
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            flush(); i += 1; continue
        if s.startswith(':::'):
            flush()
            kind = s[3:].strip().split()[0] if s[3:].strip() else 'note'
            j, depth = i + 1, 0
            inner = []
            while j < len(lines):
                t = lines[j].strip()
                if t.startswith(':::') and t[3:].strip():
                    depth += 1
                elif t == ':::':
                    if depth == 0:
                        break
                    depth -= 1
                inner.append(lines[j]); j += 1
            if kind == 'steps':
                out.append(parse_steps(inner, ch, base))
            elif kind == 'html':
                out.append('\n'.join(inner))
            else:
                ic, label = CALLOUTS.get(kind, CALLOUTS['note'])
                if kind == 'scene':
                    ch.scene_text.append(' '.join(inner))
                body = parse_blocks(inner, ch, base)
                out.append(f'<aside class="co co-{kind}"><div class="co-h">{icon(ic)}<span>{label}</span></div>'
                           f'<div class="co-b">{body}</div></aside>')
            i = j + 1; continue
        if s.startswith('### '):
            flush()
            t3, b3 = heading_badges(s[4:])
            out.append(f'<h3>{inline(t3)}{badge_html(b3)}</h3>')
            i += 1; continue
        if s.startswith('|'):
            flush()
            tbl = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                tbl.append(lines[i]); i += 1
            out.append(parse_table(tbl)); continue
        m = IMG_LINE.match(s)
        if m:
            flush()
            out.append(render_figure(m.group(1), m.group(2), ch, base))
            i += 1; continue
        if LIST_ITEM.match(line) and not para:
            lst = []
            while i < len(lines) and lines[i].strip() and (LIST_ITEM.match(lines[i]) or lines[i].startswith((' ', '\t'))):
                lst.append(lines[i]); i += 1
            out.append(parse_list(lst)); continue
        if re.fullmatch(r'-{3,}|\*{3,}', s):
            flush(); i += 1; continue
        if s.startswith('> '):
            flush()
            out.append(f'<p class="quote">{inline(s[2:])}</p>')
            i += 1; continue
        para.append(line); i += 1
    flush()
    return ''.join(out)


def parse_chapter(ch: Chapter) -> str:
    path = CONTENT / ch.meta['file']
    if not path.exists():
        WARNINGS.append(f'원고 없음: {path.name}')
        text = f'# {ch.title}\n> 원고 준비 중이에요.\n'
    else:
        text = path.read_text(encoding='utf-8').replace('\r\n', '\n')
    lines = text.split('\n')
    # 제목·소개
    body_start = 0
    for k, l in enumerate(lines):
        if l.startswith('# '):
            ch.md_title = l[2:].strip()
            body_start = k + 1
            break
    rest = lines[body_start:]
    lead = []
    while rest and (not rest[0].strip() or rest[0].startswith('>')):
        if rest[0].startswith('>'):
            lead.append(rest[0].lstrip('> ').strip())
        rest = rest[1:]
        if lead and rest and not rest[0].startswith('>'):
            break
    ch.lead = ' '.join(lead)
    # 섹션 나누기
    chunks: list[tuple[str, list[str]]] = []
    intro: list[str] = []
    for l in rest:
        if l.startswith('## '):
            chunks.append((l[3:].strip(), []))
        elif chunks:
            chunks[-1][1].append(l)
        else:
            intro.append(l)
    html_parts = []
    if any(x.strip() for x in intro):
        html_parts.append(f'<div class="sec-intro">{parse_blocks(intro, ch, path.parent)}</div>')
    for n, (title, body) in enumerate(chunks, 1):
        title, badges = heading_badges(title)
        ch.badges.update(badges)
        sid = f'{ch.id}-s{n}'
        ch.sections.append({'id': sid, 'title': title, 'badges': badges})
        html_parts.append(
            f'<section class="sec" id="{sid}" data-title="{html.escape(title)}">'
            f'<h2><a class="sec-no" href="#{sid}" aria-label="이 섹션 주소">{ch.number}.{n}</a>'
            f'<span class="sec-t">{inline(title)}</span>{badge_html(badges)}</h2>'
            f'{parse_blocks(body, ch, path.parent)}</section>')
    return ''.join(html_parts)


# ───────────────────────── 조립 ─────────────────────────
def subset_font(path: Path, text: str) -> bytes:
    from fontTools import subset
    opts = subset.Options()
    opts.flavor = 'woff2'
    opts.layout_features = ['*']
    font = subset.load_font(str(path), opts, lazy=False)
    font.recalcTimestamp = False  # 같은 원고면 같은 파일이 나오게
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    subset.save_font(font, buf, opts)
    return buf.getvalue()


def write_asset(name: str, data: str | bytes) -> str:
    """assets/manual 에 쓰고 내용이 바뀌면 주소도 바뀌는 경로를 돌려준다."""
    raw = data.encode('utf-8') if isinstance(data, str) else data
    (ASSETS / name).write_bytes(raw)
    return f'assets/manual/{name}?v={hashlib.sha1(raw).hexdigest()[:8]}'


def check_links(page: str) -> None:
    ids = set(re.findall(r'\bid="([^"]+)"', page))
    for h in sorted(set(re.findall(r'href="#([^"]+)"', page)) - ids):
        WARNINGS.append(f'없는 곳으로 가는 링크: #{h}')


def build() -> None:
    manifest = json.loads((SRC / 'chapters.json').read_text(encoding='utf-8'))
    chapters: list[Chapter] = []
    num = 0
    for part in manifest:
        for meta in part['chapters']:
            chapters.append(Chapter(meta, num, part['part']))
            num += 1

    articles, nav = [], []
    for idx, ch in enumerate(chapters):
        body = parse_chapter(ch)
        prev_ch = chapters[idx - 1] if idx > 0 else None
        next_ch = chapters[idx + 1] if idx + 1 < len(chapters) else None
        chips = ''.join(f'<a class="chip" href="#{s["id"]}">{inline(s["title"])}</a>' for s in ch.sections)
        heads = (f'<header class="ch-head" style="--c:{ch.meta["color"]}"><div class="wrap">'
                 f'<div class="ch-kicker"><span class="ch-tile">{icon(ch.meta["icon"])}</span>'
                 f'<span class="ch-part">{html.escape(ch.part)}</span><span class="ch-num">{ch.number:02d}장</span></div>'
                 f'<h1>{inline(getattr(ch, "md_title", ch.title))}</h1>'
                 f'<p class="lead">{inline(ch.lead)}</p>'
                 f'<div class="ch-meta"><span>{icon("list-checks")}섹션 {len(ch.sections)}개</span>'
                 f'<span>{icon("mouse-pointer-click")}따라하기 {ch.steps}단계</span>'
                 + (f'<span>{icon("layers")}그림 {ch.fig}장</span>' if ch.fig else '') +
                 f'{badge_html(sorted(ch.badges, key=list(BADGES).index))}</div>'
                 f'<nav class="chips" aria-label="이 장의 섹션">{chips}</nav></div></header>')
        pager = '<nav class="pager">'
        if prev_ch:
            pager += (f'<a class="pg prev" href="#{prev_ch.id}"><small>{icon("chevron-left")}이전 장</small>'
                      f'<b>{html.escape(prev_ch.title)}</b></a>')
        else:
            pager += f'<a class="pg prev" href="#home"><small>{icon("chevron-left")}처음으로</small><b>표지</b></a>'
        if next_ch:
            pager += (f'<a class="pg next" href="#{next_ch.id}"><small>다음 장{icon("chevron-right")}</small>'
                      f'<b>{html.escape(next_ch.title)}</b></a>')
        pager += '</nav>'
        done = (f'<div class="done-card"><div class="done-mascot" data-clip="thumbs"></div>'
                f'<div class="done-text"><b>{html.escape(ch.title)}</b> 장을 다 익혔나요?'
                f'<small>완료 표시를 하면 왼쪽 차례에 체크가 생기고 진행률이 올라가요.</small></div>'
                f'<button class="btn btn-primary done-btn" type="button" data-ch="{ch.id}">{icon("circle-check-big")}<span>이 장 완료</span></button></div>')
        articles.append(f'<article class="chapter" id="{ch.id}" data-num="{ch.number}" hidden>'
                        f'{heads}<div class="wrap"><div class="ch-body">{body}</div>{done}{pager}</div></article>')

    # 사이드바
    for part in manifest:
        nav.append(f'<div class="nav-part"><div class="nav-part-t">{html.escape(part["part"])}</div>')
        for meta in part['chapters']:
            ch = next(c for c in chapters if c.id == meta['id'])
            subs = ''.join(f'<a class="nav-sub" href="#{s["id"]}" data-sec="{s["id"]}">{html.escape(s["title"])}</a>'
                           for s in ch.sections)
            nav.append(f'<div class="nav-grp" data-ch="{ch.id}">'
                       f'<a class="nav-item" href="#{ch.id}" data-ch="{ch.id}" style="--c:{meta["color"]}" title="{html.escape(ch.title)}">'
                       f'{icon(meta["icon"])}<span class="nav-t">{html.escape(ch.title)}</span>'
                       f'<span class="nav-done" aria-hidden="true">{icon("check")}</span></a>'
                       f'<div class="nav-subs">{subs}</div></div>')
        nav.append('</div>')

    # 표지용 장 카드
    part_cards = []
    for part in manifest:
        if part['part'] == '부록':
            continue
        items = ''.join(f'<a href="#{c["id"]}" style="--c:{c["color"]}">{icon(c["icon"])}<span>{html.escape(c["nav"])}</span></a>'
                        for c in part['chapters'])
        part_cards.append(f'<div class="part-card"><div class="part-t">{html.escape(part["part"])}</div><div class="part-list">{items}</div></div>')

    stats = {'chapters': len(chapters), 'sections': sum(len(c.sections) for c in chapters),
             'steps': sum(c.steps for c in chapters), 'figs': sum(c.fig for c in chapters)}

    # 똑똑이
    mascot = json.loads((SRC / 'mascot.json').read_text(encoding='utf-8'))
    for group in ('clips', 'stills'):
        for v in mascot[group].values():
            v['src'] = 'assets/manual/mascot/' + v.pop('file')

    chalk_text = ''.join(c.scene_text and ' '.join(c.scene_text) or '' for c in chapters) + '이럴 때 써요0123456789스쿨보드매뉴얼똑똑이'
    chalk = write_asset('chalk.woff2', subset_font(CHALK_FONT, chalk_text)).removeprefix('assets/manual/')

    shell = (SRC / 'shell.html').read_text(encoding='utf-8')
    css = (SRC / 'styles.css').read_text(encoding='utf-8')
    js = (SRC / 'app.js').read_text(encoding='utf-8')
    fonts_css = f"@font-face{{font-family:Chalk;src:url({chalk}) format('woff2');font-display:swap}}"
    css_url = write_asset('manual.css', '\n'.join((fonts_css, theme_css(), css)))
    js_url = write_asset('manual.js', js)
    data = {'themes': theme_list(), 'mascot': mascot, 'stats': stats,
            'icons': {k: icon(k) for k in ('check', 'search', 'corner-down-left', 'x', 'chevron-right', 'sparkles', 'party-popper')}}
    page = (shell
            .replace('{{css}}', css_url)
            .replace('{{js}}', js_url)
            .replace('<!--NAV-->', ''.join(nav))
            .replace('<!--ARTICLES-->', ''.join(articles))
            .replace('<!--PARTS-->', ''.join(part_cards))
            .replace('/*DATA*/', 'window.SB=' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + ';'))
    page = re.sub(r'\{\{icon:([\w-]+)(?::([^}]+))?\}\}', lambda m: icon(m.group(1), m.group(2) or 'i'), page)
    for k, v in stats.items():
        page = page.replace('{{' + k + '}}', f'{v:,}')
    check_links(page)
    OUT.write_text(page, encoding='utf-8', newline='\n')
    print(f'{OUT.name}  {len(page.encode()) / 1024 / 1024:.2f} MB  · 장 {stats["chapters"]} · 섹션 {stats["sections"]} · 단계 {stats["steps"]} · 그림 {stats["figs"]}')
    for w in WARNINGS:
        print('  ! ' + w)


if __name__ == '__main__':
    build()
