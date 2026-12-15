"""Build self-contained printable HTML manuscript from paper/MANUSCRIPT.md and embedded SVG figures."""
from __future__ import annotations

import html
import re
from pathlib import Path

MATH_REPLACEMENTS = [
    (
        r"$$\mathbb{E}[\text{Score} \mid \text{Submit}] = w\,p - l(1-p) = (w+l)\,p - l$$",
        '<div class="eq">E[Score | Submit] = <i>w</i>&thinsp;<i>p</i> &minus; <i>l</i>(1 &minus; <i>p</i>) = (<i>w</i> + <i>l</i>)&thinsp;<i>p</i> &minus; <i>l</i></div>',
    ),
    (
        r"$$p > p^* = \frac{l}{w+l} \quad \Longrightarrow \quad p^* \in \{0.2000 \text{ for } (+4,-1),\; 0.2500 \text{ for } (+3,-1),\; 0.3333 \text{ for } (+4,-2)\}$$",
        '<div class="eq"><i>p</i> &gt; <i>p</i>* = <i>l</i> / (<i>w</i> + <i>l</i>) &nbsp;&rArr;&nbsp; <i>p</i>* &isin; {0.2000 for (+4,&minus;1), 0.2500 for (+3,&minus;1), 0.3333 for (+4,&minus;2)}</div>',
    ),
    (r"$\operatorname{logit}(p_k(c)) = \operatorname{logit}(\hat{\mu}_{-k}(c)) + \delta_k$", "logit(<i>p<sub>k</sub></i>(<i>c</i>)) = logit(&mu;&#770;<sub>&minus;<i>k</i></sub>(<i>c</i>)) + &delta;<sub><i>k</i></sub>"),
    (r"$\delta_k \sim \mathcal{N}(0, \tau_{-k}^2)$", "&delta;<sub><i>k</i></sub> ~ <i>N</i>(0, &tau;<sub>&minus;<i>k</i></sub><sup>2</sup>)"),
    (r"$\tau_{-k}^2$", "&tau;<sub>&minus;<i>k</i></sub><sup>2</sup>"),
    (r"$\mathcal{P}_{-k}$", "<i>P</i><sub>&minus;<i>k</i></sub>"),
    (r"$\hat{\delta}_k$", "&delta;&#770;<sub><i>k</i></sub>"),
    (r"$\hat{\delta}_2 = -0.6345$", "&delta;&#770;<sub>2</sub> = &minus;0.6345"),
    (r"$\hat{\delta}_3 = +0.3993$", "&delta;&#770;<sub>3</sub> = +0.3993"),
    (r"$\hat{\delta}_6 = +0.5328$", "&delta;&#770;<sub>6</sub> = +0.5328"),
    (r"$\hat{\beta}_{\log(\text{gap})}$", "&beta;&#770;<sub>log(gap)</sub>"),
    (r"$\widehat{\Delta P}_{60}$", "&Delta;P&#770;<sub>60</sub>"),
    (r"$\Delta Y = Y_1 - Y_0$", "&Delta;<i>Y</i> = <i>Y</i><sub>1</sub> &minus; <i>Y</i><sub>0</sub>"),
    (r"$\Delta$ vs All", "&Delta; vs All"),
    (r"$p^* = l/(w+l)$", "<i>p</i>* = <i>l</i> / (<i>w</i> + <i>l</i>)"),
    (r"$p^* \le 0.333$", "<i>p</i>* &le; 0.333"),
    (r"$p^*$", "<i>p</i>*"),
    (r"$p > p^* = l/(w+l)$", "<i>p</i> &gt; <i>p</i>* = <i>l</i> / (<i>w</i> + <i>l</i>)"),
    (r"$p > 0.20$", "<i>p</i> &gt; 0.20"),
    (r"$p(20\%) = 0.2529 > 0.20$", "<i>p</i>(20%) = 0.2529 &gt; 0.20"),
    (r"$p(20\%)$", "<i>p</i>(20%)"),
    (r"$p = 0\%$", "<i>p</i> = 0%"),
    (r"$p = 15\%$", "<i>p</i> = 15%"),
    (r"$p \ge 0.05$", "<i>p</i> &ge; 0.05"),
    (r"$C_{\text{now}}$", "<i>C</i><sub>now</sub>"),
    (r"$P_{60}$", "<i>P</i><sub>60</sub>"),
    (r"$A_0$", "<i>A</i><sub>0</sub>"),
    (r"$Y_0$", "<i>Y</i><sub>0</sub>"),
    (r"$C < 75\%$", "<i>C</i> &lt; 75%"),
    (r"$0.2000$", "0.2000"),
    (r"$0.2500$", "0.2500"),
    (r"$0.3333$", "0.3333"),
    (r"$k \in \{\text{p01}, \dots, \text{p08}\}$", "<i>k</i> &isin; {p01, ..., p08}"),
    (r"$(+w, -l, 0)$", "(+<i>w</i>, &minus;<i>l</i>, 0)"),
    (r"$k$", "<i>k</i>"),
    (r"$c/100$", "<i>c</i>/100"),
    (r"$[0.005, 0.995]$", "[0.005, 0.995]"),
    (r"$< 10$", "&lt; 10"),
    (r"$(a_k, b_k)$", "(<i>a<sub>k</sub></i>, <i>b<sub>k</sub></i>)"),
    (r"$75\text{ s/item} \approx 48$", "75 s/item &asymp; 48"),
    (r"$\approx 48$", "&asymp; 48"),
    (r"$< +5\text{ pp}$", "&lt; +5 pp"),
    (r"$> 0.002$", "&gt; 0.002"),
    (r"$p^* = 0.20$", "<i>p</i>* = 0.20"),
    (r"$w\,p - l(1-p)$", "<i>w</i>&thinsp;<i>p</i> &minus; <i>l</i>(1 &minus; <i>p</i>)"),
    (r"$p$", "<i>p</i>"),
    (r"$\delta_k$", "&delta;<sub><i>k</i></sub>"),
]


def _inline_fmt(text: str, base_dir: Path, public_repo_base: str | None = None) -> str:
    # Apply exact LaTeX-to-HTML substitutions first before escaping remaining HTML chars
    tokens: dict[str, str] = {}
    for i, (src, rep) in enumerate(MATH_REPLACEMENTS):
        if src in text:
            tok = f"@@MATH_{i}@@"
            text = text.replace(src, tok)
            tokens[tok] = rep

    # Extract markdown links [label](href) cleanly
    link_tokens: dict[str, str] = {}

    def _sub_link(m: re.Match[str]) -> str:
        idx = len(link_tokens)
        tok = f"@@LINK_{idx}@@"
        lbl = html.escape(m.group(1).strip(chr(96)))
        raw_href = m.group(2)
        if public_repo_base and not raw_href.startswith(("http://", "https://", "#")):
            norm = raw_href.lstrip("./")
            if norm.startswith("../"):
                norm = norm[3:]
            raw_href = f"{public_repo_base.rstrip('/')}/blob/main/{norm}"
        href = html.escape(raw_href)
        link_tokens[tok] = f'<a href="{href}">{lbl}</a>'
        return tok

    text = re.sub(r"(?<!\!)\[([^\]]+)\]\(([^)]+)\)", _sub_link, text)

    # Extract inline code `...`
    code_tokens: dict[str, str] = {}

    def _sub_code(m: re.Match[str]) -> str:
        idx = len(code_tokens)
        tok = f"@@CODE_{idx}@@"
        code_tokens[tok] = f"<code>{html.escape(m.group(1))}</code>"
        return tok

    text = re.sub(r"`([^`]+)`", _sub_code, text)
    out = html.escape(text)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", out)

    for tok, rep in code_tokens.items():
        out = out.replace(tok, rep)
    for tok, rep in link_tokens.items():
        out = out.replace(tok, rep)
    for tok, rep in tokens.items():
        out = out.replace(tok, rep)
    return out


def markdown_to_html(md_path: Path, out_html: Path, public_repo_base: str | None = None) -> Path:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    body: list[str] = []
    i = 0
    in_ul = False
    in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            body.append("</ul>")
            in_ul = False
        if in_ol:
            body.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            close_lists()
            i += 1
            continue

        if stripped == "---":
            close_lists()
            body.append("<hr/>")
            i += 1
            continue

        # Image embed (inline SVG cleanly when .svg exists)
        img_m = re.match(r"^\!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if img_m:
            close_lists()
            alt, rel = img_m.group(1), img_m.group(2)
            svg_file = md_path.parent / rel
            if svg_file.exists() and svg_file.suffix.lower() == ".svg":
                svg_content = svg_file.read_text(encoding="utf-8")
                # Strip XML declaration if any
                svg_content = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg_content)
                body.append(f'<figure class="svg-fig">{svg_content}<figcaption>{html.escape(alt)}</figcaption></figure>')
            else:
                body.append(f'<figure><img src="{html.escape(rel)}" alt="{html.escape(alt)}"/><figcaption>{html.escape(alt)}</figcaption></figure>')
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            close_lists()
            lvl = len(hm.group(1))
            body.append(f"<h{lvl}>{_inline_fmt(hm.group(2), md_path.parent, public_repo_base)}</h{lvl}>")
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            close_lists()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            aligns = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            body.append("<table><thead><tr>")
            for hcell in headers:
                body.append(f"<th>{_inline_fmt(hcell, md_path.parent, public_repo_base)}</th>")
            body.append("</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(cells) != len(headers):
                    raise ValueError(f"Table width mismatch on line {i+1}")
                body.append("<tr>")
                for idx, cell in enumerate(cells):
                    cls = ' class="num"' if idx < len(aligns) and aligns[idx].endswith(":") else ""
                    body.append(f"<td{cls}>{_inline_fmt(cell, md_path.parent, public_repo_base)}</td>")
                body.append("</tr>")
                i += 1
            body.append("</tbody></table>")
            continue

        # Unordered list
        um = re.match(r"^[-*]\s+(.*)$", stripped)
        if um:
            if in_ol:
                body.append("</ol>")
                in_ol = False
            if not in_ul:
                body.append("<ul>")
                in_ul = True
            body.append(f"<li>{_inline_fmt(um.group(1), md_path.parent, public_repo_base)}</li>")
            i += 1
            continue

        # Ordered list
        om = re.match(r"^\d+\.\s+(.*)$", stripped)
        if om:
            if in_ul:
                body.append("</ul>")
                in_ul = False
            if not in_ol:
                body.append("<ol>")
                in_ol = True
            body.append(f"<li>{_inline_fmt(om.group(1), md_path.parent, public_repo_base)}</li>")
            i += 1
            continue

        # Standalone display math block
        if stripped.startswith("$$") and stripped.endswith("$$"):
            close_lists()
            body.append(_inline_fmt(stripped, md_path.parent, public_repo_base))
            i += 1
            continue

        # Paragraph
        close_lists()
        para = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,4}\s+|[-*]\s+|\d+\.\s+|\||---|\!\[|\$\$)", lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        body.append(f"<p>{_inline_fmt(' '.join(para), md_path.parent, public_repo_base)}</p>")

    close_lists()

    template = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>The Value of Another Minute — Confidence, Scoring Rules, and a Proposed Test of Extra Time</title>
<meta name="description" content="Empirical study of 76,550 practice decisions across eight profiles examining personalized confidence calibration under negative marking, timing sensitivity, Manski skip bounds, and a proposed fixed-budget experiment."/>
<link rel="canonical" href="https://rrai037225-art.github.io/the-value-of-another-minute/paper/"/>
<meta name="citation_title" content="The Value of Another Minute: Confidence Calibration, Scoring Rules, and a Proposed Test of Extra Time"/>
<meta name="citation_author" content="Rai, Utkarsh"/>
<meta name="citation_publication_date" content="2026/12/14"/>
<meta name="citation_pdf_url" content="https://rrai037225-art.github.io/the-value-of-another-minute/paper/MANUSCRIPT.pdf"/>
<meta name="citation_doi" content="10.5281/zenodo.25225767"/>
<meta name="citation_language" content="en"/>
<meta name="citation_keywords" content="decision-making under uncertainty; probability calibration; empirical Bayes; isotonic regression; metacognition; optimal stopping"/>
<meta property="og:type" content="article"/>
<meta property="og:title" content="The Value of Another Minute — Confidence, Scoring Rules, and a Proposed Test of Extra Time"/>
<meta property="og:description" content="Empirical study of 76,550 practice decisions showing when empirical-Bayes calibration helps under asymmetric negative marking, why unpooled rules fail early, and why retrospective timestamps cannot identify the return to another minute."/>
<meta property="og:url" content="https://rrai037225-art.github.io/the-value-of-another-minute/paper/"/>
<meta property="og:image" content="https://rrai037225-art.github.io/the-value-of-another-minute/assets/social-preview.png"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="628"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="The Value of Another Minute — Confidence, Scoring Rules, and a Proposed Test of Extra Time"/>
<meta name="twitter:description" content="Empirical study of 76,550 practice decisions across eight profiles on confidence calibration, threshold asymmetry, and fixed-budget time allocation."/>
<meta name="twitter:image" content="https://rrai037225-art.github.io/the-value-of-another-minute/assets/social-preview.png"/>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.58;
    color: #102a43;
    max-width: 960px;
    margin: 2.5rem auto;
    padding: 0 1.4rem;
    background: #ffffff;
  }}
  h1 {{ font-size: 1.75rem; line-height: 1.25; color: #102a43; border-bottom: 2px solid #d9e2ec; padding-bottom: 0.5rem; }}
  h2 {{ font-size: 1.32rem; margin-top: 2rem; color: #1f4e78; border-bottom: 1px solid #e6edf3; padding-bottom: 0.25rem; }}
  h3 {{ font-size: 1.08rem; margin-top: 1.4rem; color: #243b53; }}
  p, li {{ font-size: 0.98rem; }}
  hr {{ border: none; border-top: 1px solid #d9e2ec; margin: 1.5rem 0; }}
  code {{ background: #f0f4f8; padding: 0.1rem 0.35rem; border-radius: 3px; font-size: 0.9em; }}
  .eq {{ background: #f8fafc; border-left: 3px solid #1f4e78; padding: 0.65rem 1rem; margin: 1rem 0; font-family: Georgia, serif; font-size: 1.02rem; }}
  table {{ width: 100%; border-collapse: collapse; margin: 1.0rem 0; font-size: 0.78rem; }}
  th, td {{ border: 1px solid #d9e2ec; padding: 0.34rem 0.45rem; text-align: left; vertical-align: top; }}
  th {{ background: #f0f4f8; font-weight: 600; color: #102a43; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  figure.svg-fig {{ margin: 1.4rem 0; padding: 0.65rem; border: 1px solid #d9e2ec; border-radius: 6px; background: #ffffff; }}
  figure.svg-fig svg {{ width: 100%; height: auto; display: block; }}
  figcaption {{ margin-top: 0.5rem; font-size: 0.86rem; color: #486581; text-align: center; }}
  a {{ color: #1f4e78; text-decoration: none; border-bottom: 1px dotted #829ab1; }}
  @page {{ size: letter; margin: 0.55in 0.6in; }}
  @media print {{
    body {{ margin: 0; max-width: none; font-size: 0.92rem; }}
    h1, h2, h3 {{ break-after: avoid; }}
    table, tr, figure.svg-fig {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>
{chr(10).join(body)}
</body>
</html>
"""
    if chr(96) in template or "$" in template or "@@" in template or template.count("<svg ") != 4:
        raise ValueError("Unrendered formula, placeholder or missing figure")
    out_html.write_text(template, encoding="utf-8")
    return out_html


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf-html", default=None, help="Optional output HTML path with absolute GitHub URLs for clean PDF export.")
    parser.add_argument("--repo-url", default="https://github.com/rrai037225-art/the-value-of-another-minute")
    args = parser.parse_args()

    base = Path(__file__).resolve().parent
    paper_dir = base.parent / "paper"
    res = markdown_to_html(paper_dir / "MANUSCRIPT.md", paper_dir / "index.html")
    print("Wrote HTML manuscript:", res)
    if args.pdf_html:
        pdf_res = markdown_to_html(paper_dir / "MANUSCRIPT.md", Path(args.pdf_html), public_repo_base=args.repo_url)
        print("Wrote PDF-ready HTML:", pdf_res)
