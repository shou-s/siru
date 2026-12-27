#!/usr/bin/env python3
"""
元の特典ページから、LINEオープンチャットのノート用の複製（oc-〇〇.html）を作る。

消すもの: 公式LINEの案内・ボタン、YouTube動画、教科書の画像と紹介、期間限定の案内など
残すもの: 手順・プロンプト・注意書き・本人の体験
足すもの: 最初と最後に、公式LINE（教科書）の画像（line_gift.py）

使い方:  python3 make_oc.py            （15ページすべて）
         python3 make_oc.py ai-ehon-guide   （指定したページだけ）
元のファイルは変更しない。
"""
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup, Comment

import line_gift

HERE = Path(__file__).resolve().parent
ASK = ""  # 末尾に足す一言。空なら何も足さない
CTA_RE = re.compile(r"utage|lin\.ee|公式LINE|教科書|textbook|youtube|youtu\.be|サポート会|shv-box|無料プレゼント")

OC_CSS = (
    ".oc-ask{max-width:560px;margin:28px auto;padding:0 16px;box-sizing:border-box;"
    "text-align:center;font-size:15px;line-height:1.9;font-weight:700;color:inherit}"
)

# 形式Aの各ページで、注意書き（成果や収益を保証しない旨）の入っている要素
DISC_A = ".disclaimer, p.legal, div.fine"

PAGES = [
    "ai-ehon-guide", "ai-logo-guide", "ai-nurie-guide", "ai-translation-guide",
    "amazon-tshirt-guide", "pinterest-yorukatsu", "stamp-niche-next",
    "animated-line-emoji-guide", "line-emoji-sales-guide", "digital-paper-3steps",
    "digital-sticker", "note-automation-guide", "rakuten-claude-guide",
    "ai-image-prompts-guide", "ai-image-prompts-guide-2",
]


def ask_tag(soup, tag="p"):
    el = soup.new_tag(tag)
    el["class"] = "oc-ask"
    el.string = ASK
    return el


def put_ask(soup, el, style=None):
    """案内の枠を、一言に置き換える（一言が空なら、枠ごと消す）。"""
    if not ASK:
        el.decompose()
        return
    tag = ask_tag(soup)
    if style:
        tag["style"] = style
    el.replace_with(tag)


def has_cta(el):
    return bool(CTA_RE.search(str(el)))


def rm_all(soup, selector):
    for el in soup.select(selector):
        el.decompose()


def rebuild_closing(soup, sec, keep_selector):
    """最後の案内の枠を、「質問はオープンチャットで」と注意書きだけにする。"""
    keep = [e.extract() for e in sec.select(keep_selector)]
    sec.clear()
    if ASK:
        sec.append(ask_tag(soup))
    for e in keep:
        sec.append(e)


def strip_comments(soup):
    """見えないHTMLコメントのうち、公式LINE等に触れているものも消す。"""
    for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
        if CTA_RE.search(c) or "LINE" in c or "動画" in c:
            c.extract()


def add_css(soup):
    if not ASK:
        return
    head = soup.head or soup
    st = soup.new_tag("style")
    st.string = OC_CSS
    head.append(st)


# ---- 形式A: main の直下に section が並ぶ（絵本・ロゴ・塗り絵・翻訳・Tシャツ・Pinterest）
def type_a(soup, disc_sel):
    main = soup.find("main")
    for sec in list(main.find_all("section", recursive=False)):
        if not has_cta(sec):
            continue
        if sec.select_one(disc_sel):
            rebuild_closing(soup, sec, disc_sel)
        else:
            sec.decompose()


# ---- 形式D: main の直下に要素が平らに並ぶ（プロンプト50選2本）
def type_d(soup):
    main = soup.find("main")
    for el in list(main.find_all(recursive=False)):
        if el.parent is None:
            continue
        cls = el.get("class", [])
        txt = el.get_text(" ", strip=True)
        if el.name == "div" and "box-card" in cls and "closing" in cls:
            if ASK:
                el.clear()
                el.append(ask_tag(soup))
                el["class"] = [c for c in cls if c != "closing"] or ["box-card"]
            else:
                el.decompose()
        elif el.name == "div" and "box-card" in cls and has_cta(el):
            el.decompose()
        elif el.name == "h2" and txt == "次のステップ":
            for _ in range(2):
                nxt = el.find_next_sibling()
                if nxt is not None and nxt.name == "p":
                    nxt.decompose()
            el.decompose()
        elif el.name == "h2" and txt.startswith("動画でも"):
            for sel in ("p", "div", "p", "div"):
                nxt = el.find_next_sibling()
                if nxt is None:
                    break
                if nxt.name == "h2":
                    break
                nxt.decompose()
            el.decompose()


# ---- 形式B: スライド形式（楽天・デジタルペーパー）
def renumber(soup):
    for i, sec in enumerate(soup.select("section.screen")):
        sec["data-i"] = str(i)


def type_rakuten(soup):
    rm_all(soup, "section.s0 .gift")
    rm_all(soup, "section.s0 .linecard")
    rm_all(soup, "section.s4 .linecard")
    rm_all(soup, "section.s11")
    # 最後の画面は注意書きだけになるので、その1つ前の画面の下に移して、最後の画面は消す
    s12 = soup.select_one("section.s12")
    fine = s12.select_one(".fine").extract()
    s12.decompose()
    soup.select_one("section.s10 .wrap").append(fine)
    for p in soup.select("section.s0 p.sm"):
        p.string = p.get_text().replace("全部で12枚", "全部で10枚")
    renumber(soup)


def type_digital_paper(soup):
    rm_all(soup, "section.s0 .gift")
    rm_all(soup, "section.s0 .lc-wrap")
    rm_all(soup, "section.s8 .lc-wrap")
    # 最後の画面は注意書きだけになるので、その1つ前の画面の下に移して、最後の画面は消す
    s11 = soup.select_one("section.s11")
    fine = s11.select_one(".fine").extract()
    s11.decompose()
    soup.select_one("section.s10 .wrap").append(fine)
    renumber(soup)


# ---- 形式C: 1枚ものの古いページ
def type_stamp_next(soup):
    rm_all(soup, "div.lc-wrap")
    cta = soup.select_one("section.cta-wrap")
    wrap = cta.select_one(".wrap")
    disc = wrap.select_one("p.cta-disc").extract()
    wrap.clear()
    if ASK:
        wrap.append(ask_tag(soup))
    wrap.append(disc)
    # 注意書きが読めるように、元のCTA枠の枠線や余白は使わず素直に並べる
    disc["style"] = "text-align:center;font-size:12px;line-height:1.8;opacity:.75;margin:12px 0 0"


def type_animated(soup):
    rm_all(soup, "div.lc-wrap")
    put_ask(soup, soup.select_one("section.cta"))


def type_line_emoji_sales(soup):
    put_ask(soup, soup.select_one("section.personal-cta"), "margin-bottom:96px")


def type_sticker(soup):
    rm_all(soup, "div.lc-wrap")
    put_ask(soup, soup.select_one("div.support-card"))


def type_note(soup):
    rm_all(soup, "div.lc-wrap")
    put_ask(soup, soup.select_one("div.support-card"))
    if not ASK:
        rm_all(soup, "section#ai-support")  # 「最後に」の見出しだけが残るので、枠ごと消す


HANDLERS = {
    "ai-ehon-guide": lambda s: type_a(s, DISC_A),
    "ai-logo-guide": lambda s: type_a(s, DISC_A),
    "ai-nurie-guide": lambda s: type_a(s, DISC_A),
    "ai-translation-guide": lambda s: type_a(s, DISC_A),
    "pinterest-yorukatsu": lambda s: type_a(s, DISC_A),
    "amazon-tshirt-guide": lambda s: type_a(s, DISC_A),
    "stamp-niche-next": type_stamp_next,
    "animated-line-emoji-guide": type_animated,
    "line-emoji-sales-guide": type_line_emoji_sales,
    "digital-paper-3steps": type_digital_paper,
    "digital-sticker": type_sticker,
    "note-automation-guide": lambda s: type_a(s, DISC_A),
    "rakuten-claude-guide": type_rakuten,
    "ai-image-prompts-guide": type_d,
    "ai-image-prompts-guide-2": type_d,
}


def make(name):
    src = HERE / f"{name}.html"
    soup = BeautifulSoup(src.read_text(encoding="utf-8"), "html.parser")
    HANDLERS[name](soup)
    strip_comments(soup)
    add_css(soup)
    out = HERE / f"oc-{name}.html"
    out.write_text(line_gift.add(str(soup), out.stem), encoding="utf-8")
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or PAGES
    for n in names:
        print("作成:", make(n).name)
