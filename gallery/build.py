"""Run every example and (re)build the published gallery page.

    python gallery/build.py

Each example is one script in ``examples/<section>/``. Its docstring gives the title (first line)
and the caption (the rest); the code shown on the page is the script itself, minus the docstring, so
the page shows exactly what drew the figure. The script runs in a scratch folder holding the files
of ``data/``, saves one figure there, and that figure goes to ``web/figures/<id>.png``.

The page goes to ``web/gallery.html``, the landing page (from ``index.template.html``, with the
version filled in) to ``web/index.html``, and the data files to ``web/data/``, so a reader can download
a file and run an example as printed. Sections and examples run in the order of their file names;
the reference numbers (``Tr1``, ``Ge2``...) are derived from that order at build time.
"""

from __future__ import annotations

import ast
import html
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

import phylustrator as ph

HERE = pathlib.Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
DATA = HERE / "data"
WEB = HERE.parent / "web"
WEBFIG = WEB / "figures"
WEBDATA = WEB / "data"

#: The widest a figure is stored at. The card, the detail view and the zoom all read this one file.
MAXW = 1400

#: (folder, slug, reference prefix, title, blurb). The slug is the section's anchor on the page.
SECTIONS = [
    ("1_trees", "trees", "Tr", "Trees",
     "Draw the same tree from one file in four layouts: rectangular, radial, unrooted and "
     "diagonal. Each layer adds one element to the figure."),
    ("2_marks", "marks", "Mk", "Marking a tree",
     "Shade a clade, show a node's age interval or add data beside the tips. Annotate a gene tree "
     "with group names, support values and arrows."),
    ("3_panels", "panels", "Pa", "Panels and pages",
     "Plot a panel below a tree on the same time axis or place a matrix beside the tips. Arrange "
     "several figures on one page."),
    ("4_genomes", "genomes", "Ge", "Genomes",
     "Read gene positions from a GFF file and draw a circular or linear chromosome map. Compare "
     "several genomes to show synteny."),
]

#: Calls that do not name a layer, left out of an example's list of the functions it shows.
PLAIN = {"read", "loads", "plot", "Style", "Matrix", "Alignment", "read_gff", "save", "tikz"}


class Example:
    """One script: its id, title, caption, code, the data files it reads, and its functions."""

    def __init__(self, path: pathlib.Path):
        self.path = path
        self.id = path.stem.split("_", 1)[1]
        source = path.read_text()
        tree = ast.parse(source)
        doc = ast.get_docstring(tree) or path.stem
        self.title, _, caption = doc.partition("\n")
        self.caption = " ".join(caption.split())
        body = tree.body[1] if isinstance(tree.body[0], ast.Expr) else tree.body[0]
        self.code = "\n".join(source.splitlines()[body.lineno - 1:]).strip() + "\n"
        self.data = sorted({n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                            and isinstance(n.value, str) and (DATA / n.value).is_file()})
        seen = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                chain, f = [n.func.attr], n.func.value
                while isinstance(f, ast.Attribute):
                    chain.append(f.attr)
                    f = f.value
                if isinstance(f, ast.Name) and f.id == "ph" and chain[0] not in PLAIN:
                    seen.append((n.lineno, n.col_offset, chain[0]))
        self.functions = list(dict.fromkeys(name for _, _, name in sorted(seen)))


def sections():
    out = []
    for folder, slug, prefix, title, blurb in SECTIONS:
        examples = [Example(p) for p in sorted((EXAMPLES / folder).glob("*.py"))]
        out.append((slug, prefix, title, blurb, examples))
    return out


def render(ex: Example) -> None:
    """Run ``ex`` in a scratch folder with the data files, and keep the figure it saves."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for f in DATA.iterdir():
            os.symlink(f, tmp / f.name)
        run = subprocess.run([sys.executable, str(ex.path)], cwd=tmp, capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(f"{ex.path.relative_to(HERE)} failed:\n{run.stderr}")
        if run.stderr.strip():
            print(f"  {ex.id} says: {run.stderr.strip()}")
        made = [p for p in tmp.iterdir() if p.suffix == ".png" and not p.is_symlink()]
        if len(made) != 1:
            raise SystemExit(f"{ex.path.relative_to(HERE)} should save one .png; it saved {made}")
        im = Image.open(made[0]).convert("RGB")
        if im.width > MAXW:
            im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
        im.save(WEBFIG / f"{ex.id}.png", format="PNG", optimize=True)


def card(ex: Example, num: str) -> str:
    title = html.escape(ex.title)
    return f"""      <figure class="card" tabindex="0" role="button" data-id="{ex.id}" aria-label="Open: {title}">
        <div class="thumb"><img loading="lazy" src="figures/{ex.id}.png" alt="{title}"></div>
        <figcaption><h3><span class="num">{num}</span>{title}</h3><p>{html.escape(ex.caption)}</p><span class="tag">{" · ".join(ex.functions)}</span></figcaption>
      </figure>"""


def build(render_figures: bool = True) -> None:
    WEBFIG.mkdir(parents=True, exist_ok=True)
    WEBDATA.mkdir(parents=True, exist_ok=True)
    for f in DATA.iterdir():
        shutil.copyfile(f, WEBDATA / f.name)
    body, detail = [], {}
    for i, (slug, prefix, title, blurb, examples) in enumerate(sections()):
        cards = []
        for k, ex in enumerate(examples, start=1):
            num = f"{prefix}{k}"
            if render_figures:
                render(ex)
                print("rendered", num, ex.id)
            cards.append(card(ex, num))
            detail[ex.id] = {"num": num, "title": ex.title, "caption": ex.caption,
                             "tag": " · ".join(ex.functions), "code": ex.code, "data": ex.data,
                             "file": f"{ex.path.parent.name}/{ex.path.name}"}
        body.append(f"""  <details class="level" id="{slug}" open>
    <summary class="level-head"><h2>{title}</h2><span class="count">{len(examples)}</span><span class="blurb">{blurb}</span></summary>
    <div class="grid">
{chr(10).join(cards)}
    </div>
  </details>""")
    head = ('<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
            '<title>Phylustrator — Examples gallery</title>\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<link rel="icon" type="image/svg+xml" href="favicon.svg">\n')
    page = (head + _CSS + _PAGE_OPEN.replace("@VERSION@", ph.__version__.split("+")[0])
            + "\n".join(body) + _PAGE_CLOSE
            + "<script>window.EX = " + json.dumps(detail) + ";</script>" + _JS)
    (WEB / "gallery.html").write_text(page)
    version = ph.__version__.split("+")[0]
    (WEB / "index.html").write_text((HERE / "index.template.html").read_text().replace("@VERSION@", version))
    print(f"wrote web/gallery.html ({len(page) // 1024} KB)")


_PAGE_OPEN = """
<div class="wrap">
  <div class="top">
    <div class="eyebrow"><a href="./">Phylustrator</a> · examples</div>
    <button class="toggle" id="toggle" aria-label="Toggle colour theme">◑ <span>Dark</span></button>
  </div>
  <header class="masthead">
    <h1>Examples gallery <span class="version">Phylustrator @VERSION@</span></h1>
    <p class="lede gallery-note">Open any figure to see the Python code and download the data file. Each example reads a small data file and saves one figure.</p>
    <pre class="gallery-install">pip install phylustrator cairosvg</pre>
  </header>
"""

_PAGE_CLOSE = """
  <footer>
    <span><a href="./">Phylustrator</a> · <a href="https://github.com/AADavin/Phylustrator">GitHub</a> · <a href="https://pypi.org/project/phylustrator/">PyPI</a></span>
  </footer>
</div>
<div class="detail" id="detail" aria-hidden="true">
  <div class="sheet" role="dialog" aria-modal="true" aria-labelledby="det-title">
    <button class="det-close" id="det-close" aria-label="Close">✕</button>
    <div class="det-fig"><img id="det-img" alt=""><span class="det-zoomhint">click to zoom</span></div>
    <div class="det-meta">
      <span class="tag" id="det-tag"></span>
      <h2 id="det-title"></h2>
      <p id="det-cap"></p>
      <p class="det-data" id="det-data"></p>
    </div>
    <div class="det-codewrap">
      <div class="det-codehead"><span id="det-file">example code</span><button id="det-copy">copy</button></div>
      <pre class="det-code"><code id="det-code"></code></pre>
    </div>
  </div>
</div>
<div class="lightbox" id="lightbox" aria-hidden="true">
  <button class="lb-close" id="lb-close" aria-label="Close zoom">✕</button>
  <img id="lb-img" alt="">
</div>
"""

_CSS = """<style>
:root{--bg:#f4f8f7;--surface:#fff;--ink:#16211f;--muted:#57655f;--faint:#7c8a85;--line:#e2ebe8;
 --accent:#0d7d74;--accent-ink:#0a625b;--mat:#fff;--code-bg:#eef4f2;--code-ink:#1d2a27;--shadow:0 1px 2px rgba(18,40,36,.05),0 10px 28px -14px rgba(18,40,36,.16);--radius:13px}
@media (prefers-color-scheme:dark){:root{--bg:#0d1513;--surface:#141e1b;--ink:#e9f0ee;--muted:#8ea09b;--faint:#748681;
 --line:#243330;--accent:#45bcae;--accent-ink:#63cec2;--mat:#f8fbfa;--code-bg:#0b120f;--code-ink:#cfe0db;--shadow:0 1px 2px rgba(0,0,0,.45),0 12px 32px -16px rgba(0,0,0,.7)}}
:root[data-theme="light"]{--bg:#f4f8f7;--surface:#fff;--ink:#16211f;--muted:#57655f;--faint:#7c8a85;--line:#e2ebe8;
 --accent:#0d7d74;--accent-ink:#0a625b;--mat:#fff;--code-bg:#eef4f2;--code-ink:#1d2a27;--shadow:0 1px 2px rgba(18,40,36,.05),0 10px 28px -14px rgba(18,40,36,.16)}
:root[data-theme="dark"]{--bg:#0d1513;--surface:#141e1b;--ink:#e9f0ee;--muted:#8ea09b;--faint:#748681;--line:#243330;
 --accent:#45bcae;--accent-ink:#63cec2;--mat:#f8fbfa;--code-bg:#0b120f;--code-ink:#cfe0db;--shadow:0 1px 2px rgba(0,0,0,.45),0 12px 32px -16px rgba(0,0,0,.7)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased;transition:background .25s,color .25s}
.wrap{max-width:1160px;margin:0 auto;padding:36px 24px 88px}
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:34px}
.eyebrow{font:600 12px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--accent-ink);display:flex;align-items:center;gap:9px}
.eyebrow::before{content:"";width:22px;height:2px;background:var(--accent);border-radius:2px}
.toggle{appearance:none;border:1px solid var(--line);background:var(--surface);color:var(--muted);font:600 12px/1 system-ui;padding:9px 13px;border-radius:9px;cursor:pointer;display:flex;align-items:center;gap:7px;transition:.18s}
.toggle:hover{color:var(--ink);border-color:var(--accent)}
.toggle:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.masthead h1{font-size:clamp(2rem,4.4vw,2.7rem);line-height:1.06;letter-spacing:-.02em;margin:0 0 12px;text-wrap:balance;font-weight:700}
.masthead .lede{margin:0;max-width:60ch;color:var(--muted);font-size:1.05rem}
.masthead .lede b{color:var(--ink);font-weight:600}
.masthead .gallery-note{margin-top:14px}
.masthead .gallery-install{display:inline-block;margin:10px 0 0;padding:8px 14px;border:1px solid var(--line);border-radius:8px;background:var(--code-bg);font-family:var(--mono,ui-monospace,monospace);font-size:.92rem;color:var(--code-ink)}
.note{margin:18px 0 0;display:inline-flex;gap:9px;align-items:center;font-size:.82rem;color:var(--faint);border:1px dashed var(--line);border-radius:8px;padding:7px 12px}
.note b{color:var(--accent-ink);font-weight:600}
.level{margin-top:52px}
.group-band{margin:44px 0 6px;padding-top:18px;border-top:2px solid var(--line);font:600 12px/1 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--faint);letter-spacing:.22em;text-transform:uppercase}
.group-band:first-of-type{margin-top:10px;border-top:none;padding-top:0}
summary.level-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;padding-bottom:14px;border-bottom:1px solid var(--line);cursor:pointer;list-style:none;-webkit-tap-highlight-color:transparent;transition:border-color .18s}
summary.level-head::-webkit-details-marker{display:none}
summary.level-head::marker{content:""}
summary.level-head:hover{border-color:var(--accent)}
summary.level-head:focus-visible{outline:2px solid var(--accent);outline-offset:4px;border-radius:4px}
.level-head h2{margin:0;font-size:1.4rem;letter-spacing:-.01em;font-weight:650}
.level-head .count{font:600 12px/1 ui-monospace,monospace;color:var(--faint);padding:4px 9px;border:1px solid var(--line);border-radius:20px}
.level-head .blurb{margin:0;color:var(--muted);font-size:.95rem;flex:1;min-width:200px}
summary.level-head::after{content:"";flex:none;align-self:center;width:9px;height:9px;margin-left:4px;border-right:2px solid var(--faint);border-bottom:2px solid var(--faint);transform:rotate(45deg) translate(-2px,-2px);transition:transform .2s}
.level[open]>summary.level-head::after{transform:rotate(-135deg) translate(-2px,-2px)}
.level>.grid{margin-top:24px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(315px,1fr));gap:22px}
.card{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;cursor:pointer;transition:transform .2s,box-shadow .2s,border-color .2s;display:flex;flex-direction:column}
.card:hover,.card:focus-visible{transform:translateY(-3px);box-shadow:var(--shadow);border-color:var(--accent);outline:none}
.card:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.thumb{background:var(--mat);aspect-ratio:16/11;display:flex;align-items:center;justify-content:center;overflow:hidden;border-bottom:1px solid var(--line)}
.thumb img{width:100%;height:100%;object-fit:contain;display:block}
figcaption{padding:16px 17px 17px;display:flex;flex-direction:column;gap:6px}
figcaption h3{margin:0;font-size:1.03rem;font-weight:640;letter-spacing:-.01em}
figcaption p{margin:0;color:var(--muted);font-size:.88rem;line-height:1.5}
.num{color:var(--accent);font:600 .78rem/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.02em;vertical-align:.08em}
.num::after{content:'·';margin:0 .5em;color:var(--faint);font-weight:400}
.version{font:500 .5em/1 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--faint);vertical-align:.5em;letter-spacing:.02em}
.tag{margin-top:4px;font:600 11px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.04em;color:var(--accent-ink)}
footer{margin-top:64px;padding-top:22px;border-top:1px solid var(--line);color:var(--faint);font-size:.85rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
footer code{font:600 .82rem ui-monospace,monospace;color:var(--muted)}
.detail{position:fixed;inset:0;background:rgba(8,16,14,.86);backdrop-filter:blur(3px);display:none;align-items:flex-start;justify-content:center;padding:4vmin;z-index:50;overflow:auto}
.detail.open{display:flex}
.sheet{position:relative;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);max-width:1000px;width:100%;box-shadow:0 24px 70px -20px rgba(0,0,0,.7);overflow:hidden;margin:auto}
.det-close{position:absolute;top:12px;right:12px;z-index:2;appearance:none;border:1px solid var(--line);background:var(--surface);color:var(--muted);width:34px;height:34px;border-radius:9px;cursor:pointer;font-size:15px;line-height:1;transition:.15s}
.det-close:hover{color:var(--ink);border-color:var(--accent)}
.det-fig{background:var(--mat);display:flex;align-items:center;justify-content:center;padding:22px;border-bottom:1px solid var(--line)}
.det-fig img{max-width:100%;max-height:58vh;object-fit:contain;display:block;cursor:zoom-in}
.det-fig{position:relative}
.det-zoomhint{position:absolute;bottom:10px;right:12px;font:600 10px/1 ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:5px 8px;pointer-events:none;opacity:.85}
.det-meta{padding:20px 26px 4px}
.det-meta .tag{margin:0}
.det-meta h2{margin:.4rem 0 .5rem;font-size:1.4rem;letter-spacing:-.01em;font-weight:650}
.det-meta p{margin:0;color:var(--muted);font-size:.96rem;line-height:1.55;max-width:72ch}
.det-codewrap{padding:16px 26px 26px}
.det-codehead{display:flex;justify-content:space-between;align-items:center;font:600 11px/1 ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--faint);margin-bottom:9px}
.det-codehead button{appearance:none;border:1px solid var(--line);background:var(--surface);color:var(--muted);font:600 11px/1 ui-monospace,monospace;padding:6px 11px;border-radius:7px;cursor:pointer;text-transform:none;letter-spacing:0;transition:.15s}
.det-codehead button:hover{color:var(--ink);border-color:var(--accent)}
.det-code{margin:0;background:#0f1714;border:1px solid #20302c;border-radius:10px;padding:16px 18px;overflow-x:auto;font:12.5px/1.7 ui-monospace,SFMono-Regular,Menlo,monospace;color:#cdd9d4;white-space:pre;tab-size:4}
.hl-sec{color:#59d3c3;font-weight:700}
.hl-c{color:#6c8079;font-style:italic}
.hl-s{color:#93d2a1}
.hl-n{color:#e3ab60}
.hl-k{color:#6cb7d7}
.lightbox{position:fixed;inset:0;background:rgba(6,12,10,.95);display:none;z-index:80;overflow:auto;cursor:zoom-out}
.lightbox.open{display:block}
.lightbox img{display:block;margin:auto;max-width:100%;max-height:100vh;object-fit:contain}
.lightbox.actual{cursor:grab}
.lightbox.actual img{max-width:none;max-height:none;margin:24px auto;cursor:zoom-out}
.lb-close{position:fixed;top:14px;right:16px;z-index:81;appearance:none;border:1px solid rgba(255,255,255,.25);background:rgba(0,0,0,.35);color:#fff;width:38px;height:38px;border-radius:9px;cursor:pointer;font-size:16px;line-height:1}
.lb-close:hover{background:rgba(0,0,0,.6)}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
a{color:var(--accent)}
.det-data{margin-top:10px!important;font-size:.88rem!important}
.det-data a{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;margin-right:10px}
</style>"""

_JS = """<script>
(function(){
  var root=document.documentElement, KEY="phylustrator-gallery-theme";
  var saved=localStorage.getItem(KEY); if(saved) root.setAttribute("data-theme",saved);
  function cur(){return root.getAttribute("data-theme")||(matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light");}
  var btn=document.getElementById("toggle");
  function label(){btn.querySelector("span").textContent=cur()==="dark"?"Light":"Dark";}
  label();
  btn.addEventListener("click",function(){var n=cur()==="dark"?"light":"dark";root.setAttribute("data-theme",n);localStorage.setItem(KEY,n);label();});
  var EX=window.EX||{};
  function esc(s){return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
  var HLRE=/(###[^\\n]*)|(#[^\\n]*)|("[^"]*"|'[^']*')|\\b(\\d+(?:\\.\\d+)?)\\b|\\b(import|from|as|for|in|if|else|elif|def|return|and|or|not|None|True|False|lambda|with|print)\\b/g;
  function hl(code){
    var out="",last=0,m;
    while((m=HLRE.exec(code))){
      out+=esc(code.slice(last,m.index));
      var cls=m[1]?"sec":m[2]?"c":m[3]?"s":m[4]?"n":"k";
      out+='<span class="hl-'+cls+'">'+esc(m[0])+"</span>";
      last=m.index+m[0].length;
    }
    return out+esc(code.slice(last));
  }
  var det=document.getElementById("detail"),
      dImg=document.getElementById("det-img"), dTag=document.getElementById("det-tag"),
      dTitle=document.getElementById("det-title"), dCap=document.getElementById("det-cap"),
      dCode=document.getElementById("det-code"), dCopy=document.getElementById("det-copy"),
      dData=document.getElementById("det-data"), dFile=document.getElementById("det-file");
  function open(c){
    var id=c.getAttribute("data-id"), meta=EX[id]||{}, img=c.querySelector("img");
    dImg.src=img.src; dImg.alt=img.alt;
    dTag.innerHTML=meta.tag||""; dTitle.textContent=(meta.num?meta.num+" · ":"")+(meta.title||img.alt);
    dCap.innerHTML=meta.caption||""; dCode.innerHTML=hl(meta.code||"");
    dData.innerHTML=(meta.data&&meta.data.length)?"Data: "+meta.data.map(function(f){return '<a href="data/'+f+'" download>'+f+"</a>";}).join(""):"";
    dFile.textContent=meta.file||"example code";
    dCopy.textContent="copy";
    det.classList.add("open"); det.setAttribute("aria-hidden","false"); det.scrollTop=0;
  }
  function close(){det.classList.remove("open");det.setAttribute("aria-hidden","true");dImg.src="";}
  document.querySelectorAll(".card").forEach(function(c){
    c.addEventListener("click",function(){open(c);});
    c.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();open(c);}});
  });
  document.getElementById("det-close").addEventListener("click",close);
  det.addEventListener("click",function(e){if(e.target===det)close();});
  dCopy.addEventListener("click",function(){
    navigator.clipboard&&navigator.clipboard.writeText(dCode.textContent).then(function(){
      dCopy.textContent="copied";setTimeout(function(){dCopy.textContent="copy";},1400);});
  });

  // --- click-to-zoom lightbox: fit-to-screen, click again for actual size (scrollable) ---
  var lb=document.getElementById("lightbox"), lbImg=document.getElementById("lb-img");
  function openLB(){lbImg.src=dImg.src;lbImg.alt=dImg.alt;lb.classList.remove("actual");
    lb.classList.add("open");lb.setAttribute("aria-hidden","false");lb.scrollTop=0;}
  function closeLB(){lb.classList.remove("open","actual");lb.setAttribute("aria-hidden","true");lbImg.src="";}
  dImg.addEventListener("click",openLB);
  lbImg.addEventListener("click",function(e){e.stopPropagation();  // toggle fit <-> actual size
    lb.classList.toggle("actual");lb.scrollTop=0;lb.scrollLeft=0;});
  lb.addEventListener("click",closeLB);   // click the backdrop closes
  document.getElementById("lb-close").addEventListener("click",function(e){e.stopPropagation();closeLB();});
  document.addEventListener("keydown",function(e){
    if(e.key!=="Escape")return;
    if(lb.classList.contains("open"))closeLB(); else close();   // zoom first, then the detail sheet
  });

  // --- deep links: gallery.html#genomes must unfold a section that starts closed ---
  function openHash(){
    var id=(location.hash||"").slice(1); if(!id)return;
    var el=document.getElementById(id); if(!el)return;
    var d=el.closest("details"); if(d)d.open=true;              // the section itself, or one above it
    el.scrollIntoView();
  }
  openHash();
  window.addEventListener("hashchange",openHash);
})();
</script>"""


if __name__ == "__main__":
    build(render_figures="--no-render" not in sys.argv)
