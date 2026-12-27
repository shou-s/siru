#!/usr/bin/env python3
"""
ノート用の特典（oc-〇〇.html）の「最初」と「最後」に、公式LINE（教科書）の画像を入れる。

使い方:  python3 line_gift.py oc-xxx.html     （新しい特典1つに入れる。何度やっても二重にならない）
         python3 line_gift.py --direct        （元のページがない特典、すべて）
最初の15個は make_oc.py が自動で入れるので、このファイルを直接使わない。
画像: img/line-gift/top.webp（最初）、guide.webp と button.webp（最後）
リンクを変えるときは、下の URL だけを直して、make_oc.py と line_gift.py --direct を実行する。
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://utage-system.com/line/open/fgm8BuGtakAp?mtid=f0WFx4w17zIF"
CHAPTERS = [
    "いま一番始めやすい<wbr>AIマネタイズ手法", "ChatGPT収益化<wbr>プロンプト3選", "AIマネタイズ<wbr>神テンプレート",
    "マネタイズのための<wbr>生成AIツール3選", "AI×SNSで収益を生む<wbr>リアル事例",
]

CSS = """<style id="lg-css">
.lg{box-sizing:border-box;width:100%;max-width:560px;margin:28px auto!important;padding:0 14px;text-align:center;color:#1b2648;font-size:16px;line-height:1.8}
.lg .lg-a{display:block;margin:0;padding:0;border:0;background:none;text-decoration:none;-webkit-tap-highlight-color:transparent}
.lg .lg-a img{display:block;width:100%;max-width:100%;height:auto;margin:0;padding:0;border:0;border-radius:14px;box-shadow:0 6px 20px rgba(90,70,20,.2)}
.lg .lg-tap{margin:10px 0 0;font-size:14px;line-height:1.6;font-weight:700;color:#5d5540}
.lg .lg-list{box-sizing:border-box;margin:18px 0;padding:6px 16px;background:#fff;border:2px solid #dcc387;border-radius:14px;text-align:left}
.lg .lg-i{display:flex;gap:12px;align-items:center;margin:0;padding:11px 0;border-bottom:1px dashed #e4d6b2;font-size:15px;line-height:1.5;font-weight:700;color:#1b2648;word-break:keep-all;letter-spacing:0}
.lg .lg-i:last-child{border-bottom:0}
.lg .lg-n{flex:none;width:30px;height:30px;border-radius:50%;background:#9a6d17;color:#fff;font-size:14px;line-height:30px;text-align:center}
.lg .lg-q{display:inline-block;margin:0 0 14px;padding:4px 18px;border-radius:12px;background:#fffdf6;font-size:18px;line-height:1.6;font-weight:800;color:#1b2648}
.lg .lg-tap{display:inline-block;padding:2px 12px;border-radius:999px;background:#fffdf6}
</style>"""


def pic(name, h, alt):
    return (f'<a class="lg-a" href="{URL}" target="_blank" rel="noopener">'
            f'<img src="img/line-gift/{name}.webp" width="1200" height="{h}" alt="{alt}" decoding="async"></a>')


TOP = (f'<!--lg--><aside class="lg lg-top">'
       + pic("top", 480, "電気工事士がゼロから始めたAIマネタイズの教科書。5大特典を無料プレゼント。特典を受け取る")
       + '<p class="lg-tap">タップで受け取れます</p></aside><!--/lg-->\n')
END = ('<!--lg--><aside class="lg lg-end"><p class="lg-q">ほかの始め方も知りたい方へ</p>'
       + pic("guide", 675, "ここで特別なご案内です。公式LINEで5大特典を無料プレゼント。5大特典を受け取る")
       + '<div class="lg-list">'
       + "".join(f'<div class="lg-i"><span class="lg-n">{i}</span><span>{t}</span></div>' for i, t in enumerate(CHAPTERS, 1))
       + "</div>"
       + pic("button", 480, "気になる方は受け取ってください。ここをタップで受け取る")
       + "</aside><!--/lg-->\n")

# 決まった形に当てはまらない特典の、入れる場所（この文字列の「後ろ」/「前」）
TOP_AFTER = {
    "oc-amazon-tshirt-guide": r'<img [^>]*class="cover"[^>]*>',
    "oc-ai-image-prompts-guide": r'<p class="tk-sub">.*?</p>',
    "oc-ai-image-prompts-guide-2": r'<p class="tk-sub">.*?</p>',
    "oc-digital-paper-3steps": r'<div class="cv-body">',
    "oc-rakuten-claude-guide": r'<div class="cv-body">',
    "oc-digital-sticker": r"</section>",
    "oc-line-emoji-sales-guide": r"</section>",
}
END_BEFORE = {
    "oc-ai-image-prompts-guide": r'<p class="small fine">',
    "oc-ai-image-prompts-guide-2": r'<p class="small fine">',
    "oc-digital-paper-3steps": r'<div aria-live="polite" class="toast"',
    "oc-rakuten-claude-guide": r'<div aria-live="polite" class="toast"',
    "oc-digital-sticker": r"<footer",
    "oc-line-emoji-sales-guide": r"<footer",
    "oc-animated-line-emoji-guide": r"<footer",
    "oc-stamp-niche-next": r'<section class="cta-wrap">',
    "oc-note-automation-guide": r'<section class="card">\s*<p class="legal">',
}
END_DEFAULT = r'<div class="last">|<section class="card closing"|<section class="screen cta"'


def add(html, name):
    html = re.sub(r"<!--lg-->.*?<!--/lg-->\n?", "", html, flags=re.S)
    html = re.sub(r'<style id="lg-css">.*?</style>\n?', "", html, flags=re.S)
    b = [m.end() for m in re.finditer(r"<body[^>]*>", html)][-1]
    t = re.search(TOP_AFTER.get(name, r"</header>"), html[b:], re.S)
    ends = list(re.finditer(END_BEFORE.get(name, END_DEFAULT), html))
    if not t or not ends:
        raise SystemExit(f"{name}: 入れる場所が見つかりません")
    e, p = ends[-1].start(), b + t.end()
    assert p < e, name
    html = html[:p] + "\n" + TOP.rstrip("\n") + html[p:e] + END + html[e:]
    i = html.rfind("</head>")
    return html[:i] + CSS + "\n" + html[i:]


def add_file(path):
    path.write_text(add(path.read_text(encoding="utf-8"), path.stem), encoding="utf-8")
    print("公式LINEの画像を入れました:", path.name)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--direct"]:
        from make_oc import PAGES
        args = [p.name for p in sorted(HERE.glob("oc-*.html")) if p.stem[3:] not in PAGES]
    for a in args:
        add_file(HERE / a)
