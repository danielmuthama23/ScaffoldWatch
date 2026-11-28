"""The 18 scene designs. data-s="n" marks an element that appears at reveal step n."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:#0c171c;color:#eaf3f5;font-family:Inter,sans-serif;position:relative}
header{position:absolute;left:110px;top:62px;right:110px}
.tag{font:600 24px Inter;color:#5cc8c0;display:flex;justify-content:space-between}
.tag span:last-child{color:#7f979f;font-weight:500}
h1{font:600 62px/1.15 'Inter Display',Inter;letter-spacing:-.012em;margin-top:14px}
main{position:absolute;left:110px;right:110px;top:240px;height:640px;display:flex;flex-direction:column;justify-content:center}
footer{position:absolute;left:0;right:0;bottom:0;height:160px;background:#071014;display:flex;align-items:center;justify-content:center;text-align:center;padding:0 180px;font:500 34px/1.4 Inter}
.bar{position:absolute;left:0;bottom:160px;height:5px;background:#5cc8c0}
.row{display:flex;gap:36px;align-items:stretch}
.col{display:flex;flex-direction:column;gap:28px;min-width:0}
.card{flex:1;background:#15252b;border:1px solid #2a424b;border-radius:14px;padding:38px 40px;min-width:0}
.card h2{font:600 36px/1.25 Inter;margin-bottom:16px}
.card p,.note{font:400 29px/1.5 Inter;color:#aec3ca}
.big{white-space:nowrap;font:600 92px/1.05 'Inter Display',Inter;color:#5cc8c0;font-variant-numeric:tabular-nums;margin-bottom:18px}
.amber{color:#ffd270}
.hi{border-color:#5cc8c0;background:#12302f}
.white{background:#fff;border-radius:14px;padding:18px}
.white img{display:block;margin:auto;max-width:100%}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:26px 20px;border-bottom:1px solid #2a424b;font-size:36px}
th{font-size:26px;color:#7f979f;font-weight:600}
.arrow{align-self:center;font-size:52px;color:#5cc8c0}
.stage{position:relative;height:640px}
.over{position:absolute;inset:0;background:#0c171c;display:flex;flex-direction:column;align-items:center;justify-content:center}
.node{background:#15252b;border:1px solid #2a424b;border-radius:14px;padding:30px 30px;display:flex;flex-direction:column;justify-content:center}
.node h2{font:600 34px/1.25 Inter;margin-bottom:12px}
.node p{font:400 27px/1.45 Inter;color:#aec3ca}
.labels{display:flex;width:1500px;margin-top:16px;font:600 34px Inter;text-align:center}
.labels span{flex:1}
.pipe .card{padding:30px 28px;display:flex;flex-direction:column;justify-content:center}
.pipe .card h2{font-size:34px}
.col .node{padding:16px 30px}
.col .node h2{margin-bottom:4px}
.fail .card h2{margin-bottom:6px}
.crop{background:#fff;border-radius:12px;overflow:hidden;padding:6px;margin-top:12px}
.crop div{overflow:hidden}
.crop img{display:block;width:194%;max-width:none}
.badge{align-self:flex-start;border:1px solid #ffd270;color:#ffd270;border-radius:8px;padding:8px 18px;font:500 24px Inter}
"""


def img(path, style=""):
    return f'<img src="{pathlib.Path(path).resolve().as_uri()}" style="{style}">'


def card(step, title, text, extra="", cls=""):
    return f'<div class="card {cls}" data-s="{step}">{extra}<h2>{title}</h2><p>{text}</p></div>'


def big(step, number, text, cls=""):
    return f'<div class="card" data-s="{step}"><div class="big {cls}">{number}</div><p>{text}</p></div>'


def slides(work):
    shot = lambda n, style="": img(work / "shots" / f"{n}.png", style)

    def crop(name):
        """The left half of a wide app screenshot, large enough to read."""
        return '<div class="crop"><div>' + shot(name, "") + '</div></div>'

    fig = ROOT / "results" / "figures"
    return {
 "title": ("", "", '<div style="text-align:center"><div style="font:700 150px \'Inter Display\';letter-spacing:-.02em" data-s="1">Scaffold<span style="color:#5cc8c0">Watch</span></div>'
    '<div style="font:500 52px Inter;margin-top:26px" data-s="1">Early warning for new synthetic opioids</div>'
    '<div class="note" style="margin-top:54px" data-s="1">A research prototype: spectrum screening, an AI analyst, safety alerts and a 3D sample kit</div></div>'),
 "story": ("The human cost", "One delivery", '<div class="row">'
    + big(1, "$30", "Roughly what he paid for three pills sold as painkillers")
    + big(2, "3 pills", "Dropped at the door by courier. They contained a nitazene.", "amber")
    + big(3, "2 doses", "Naloxone given by his mother, as she describes it. He did not survive.") + '</div>'
    '<div class="note" style="margin-top:34px" data-s="1">Account from the news report this project is based on</div>'),
 "problem": ("The problem", "The drugs change faster than the warnings", '<div class="row" style="height:360px">'
    + big(1, "250,000+", "US deaths from synthetic opioids in the last five years, as reported")
    + card(2, "One molecule at a time", "Clandestine chemists make small edits and a new product appears. The report names more than 50 new drugs expected in one year at a single forensic centre.")
    + card(2, "The gap", "A strange sample reaches a lab. Naming it takes time. Meanwhile people keep using it.", cls="hi") + '</div>'
    '<div class="note" style="margin-top:34px" data-s="1">Figures from the supplied news report; not all independently checked</div>'),
 "idea": ("The idea", "Edges change. The family core often stays.", '<div style="display:flex;flex-direction:column;align-items:center"><div class="white" data-s="1">' + img(fig / "class_cores.png", "width:1500px") + '</div>'
    '<div class="labels" data-s="2"><span>Fentanyls</span><span>Nitazenes</span><span>Orphines</span></div></div>'
    '<div class="row" style="margin-top:26px">'
    '<div class="card" data-s="1" style="padding:26px 36px"><p>A mass spectrometer breaks molecules into pieces. Related drugs can share pieces.</p></div>'
    '<div class="card hi" data-s="2" style="padding:26px 36px"><p>Highlighted atoms show the core of each of the three families screened.</p></div></div>'),
 "how": ("How it works", "From an unknown sample to a reviewed result", '<div class="row pipe" style="height:500px;gap:16px">'
    + card(1, "Lab spectrum", "Weights of a molecule and its fragments")
    + '<div class="arrow" data-s="2">&#8594;</div><div class="col" style="flex:1.7;gap:20px">'
    + card(2, "Check 1: diagnostic ions", "Published fragment weights")
    + card(3, "Check 2: similarity", "Compared with public reference spectra (fentanyl family so far)")
    + '</div><div class="arrow" data-s="4">&#8594;</div>'
    + card(4, "AI analyst", "Tables, charts, answers and further analysis")
    + '<div class="arrow" data-s="4">&#8594;</div>'
    + card(4, "Human review", "A qualified person decides and approves any warning", cls="hi") + '</div>'),
 "app_screen": ("Working app &#183; offline mode", "A real carfentanil spectrum, treated as never seen",
    '<div class="stage"><div data-s="1" style="display:flex;justify-content:center;align-items:center;height:640px">'
    '<div class="white">' + shot("carfentanil_spectrum", "height:590px") + '</div></div>'
    '<div class="over" data-s="2" style="gap:30px"><div class="white" style="padding:6px;width:100%">' + shot("carfentanil_banner", "width:100%") + '</div>'
    '<div class="white" style="padding:8px;width:100%">' + shot("carfentanil_table", "width:100%") + '</div></div></div>'),
 "app_analysis": ("Working app &#183; offline mode, no AI model used", "Further analysis of the result",
    '<div class="stage"><div data-s="1" class="row" style="height:640px;gap:34px;align-items:center">'
    '<div class="white" style="flex:none;padding:14px 18px">' + shot("analysis_text", "width:1015px") + '</div>'
    '<div class="col" style="flex:1;gap:20px">'
    + card(1, "Found", "Fentanyl family: two methods agree", extra="")
    + card(1, "Not shown", "Which compound it is, or how much")
    + card(1, "Next step", "Confirm against a reference standard", cls="hi") + '</div></div>'
    '<div class="over" data-s="2"><div class="white" style="padding:18px 24px">' + shot("analysis_chart", "max-height:600px;max-width:1650px") + '</div></div></div>'),
 "app_ask": ("Working app &#183; offline mode, no AI model used", "Ask a question, get tables and charts",
    '<div class="stage"><div class="col" data-s="1" style="height:640px;justify-content:center;align-items:center;gap:34px">'
    '<div class="white" style="padding:8px">' + shot("ask_question", "width:1500px") + '</div>'
    '<div class="white" style="padding:10px">' + shot("ask_table", "width:1660px") + '</div></div>'
    '<div class="over" data-s="2"><div class="white" style="padding:16px 22px">' + shot("ask_chart", "height:590px") + '</div></div></div>'),
 "rag": ("AI analyst &#183; how it works with a key", "Retrieval first, then an explanation",
    '<div class="row" style="height:430px;gap:20px">'
    '<div class="node" data-s="1" style="flex:1"><h2>Your question</h2><p>Checked by a safety filter before anything is sent</p></div>'
    '<div class="arrow" data-s="1">&#8594;</div>'
    '<div class="node" data-s="1" style="flex:1;border-color:#5cc8c0;background:#12302f"><h2>OpenAI model</h2><p>Chooses which tools to use, then writes a plain-language explanation</p></div>'
    '<div class="arrow" data-s="1">&#8644;</div>'
    '<div class="col" style="flex:1.35;gap:18px">'
    '<div class="node" data-s="1" style="flex:1"><h2>Search documents (RAG)</h2><p>Keyword and embedding search</p></div>'
    '<div class="node" data-s="2" style="flex:1"><h2>Build tables</h2><p>Values computed by code</p></div>'
    '<div class="node" data-s="2" style="flex:1"><h2>Draw charts</h2><p>Drawn from those tables</p></div></div></div>'
    '<div class="card hi" data-s="3" style="flex:none;margin-top:32px;padding:30px 40px"><h2 style="margin:0;text-align:center">The verdict comes from the screening code. The AI explains it.</h2></div>'),
 "safeguards": ("AI analyst &#183; safeguards", "Built to be checked",
    '<div class="row" style="height:330px">'
    + card(1, "Number check", "Figures in the AI's text that are not in the data it read are listed as a warning. It does not prove other figures are used correctly.")
    + card(2, "Refusals", "A keyword filter and the model's instructions block drug-making, detection-evasion and dosing questions. Not foolproof.")
    + card(3, "Offline mode", "Without a key: tables, charts, keyword search and a fixed-form analysis. Nothing leaves the computer.") + '</div>'
    '<div class="card" data-s="3" style="flex:none;margin-top:34px;border-color:#ffd270;padding:30px 40px"><p><b class="amber">Status:</b> the OpenAI connection is tested against a local stand-in, not yet the live service. With a key, questions and sample tables are sent to OpenAI.</p></div>'),
 "fails": ("Working app &#183; offline mode", "Where screening fails", '<div class="row fail" style="height:536px">'
    '<div class="card" data-s="1" style="padding:22px 34px"><h2>A miss: alfentanil</h2><p style="margin-bottom:0">A fentanyl-family drug, hidden from the library</p>'
    + crop("alfentanil_banner") + crop("alfentanil_table") + '</div>'
    '<div class="card" data-s="2" style="padding:22px 34px"><h2>A false alarm: prallethrin</h2><p style="margin-bottom:0">An insecticide linked to fentanyl by one check</p>'
    + crop("prallethrin_banner") + crop("prallethrin_table") + '</div></div>'
    '<div class="card hi" data-s="3" style="flex:none;margin-top:18px;padding:22px 40px"><h2 class="amber" style="margin:0;text-align:center">No signal never means safe. Every flag needs laboratory confirmation.</h2></div>'),
 "results": ("Test results", "Measured on spectra held back from rule design", '<div data-s="1"><table><tr><th style="width:36%">Method</th><th>Fentanyl-family spectra found (of 136)</th><th>Other spectra wrongly flagged (of 33,062)</th></tr>'
    '<tr data-s="2"><td>Either check</td><td>96 &nbsp;(71%)</td><td>354 &nbsp;(1.07%)</td></tr>'
    '<tr data-s="3" style="color:#5cc8c0;font-weight:600"><td>Both checks agree</td><td>54 &nbsp;(40%)</td><td>0</td></tr></table></div>'
    '<div class="note" style="margin-top:34px" data-s="1">Public MassBank spectra. Each opioid was searched with its own reference spectra removed.</div>'
    '<div class="card" data-s="4" style="flex:none;margin-top:34px;border-color:#ffd270"><p><b class="amber">Limits:</b> 8 fentanyl-family test compounds. Nitazene and orphine detection is untested on measured spectra.</p></div>'),
 "tech": ("Technology", "Only the tools that earn their place", '<div class="row" style="height:410px;gap:28px">'
    + card(1, "Python + RDKit", "Two screening checks. RDKit labels and draws known structures. A browser demo runs offline.")
    + card(1, "AI analyst", "Streamlit app and command line. OpenAI Responses API with document search.")
    + card(1, "MCP server", "Four tools for assistants such as Claude. Tested with a Python MCP client.")
    + card(2, "Left out on purpose", "No YOLO or photo detection: a picture cannot show what is in a pill. No molecule design.", cls="hi") + '</div>'
    '<div class="note" style="margin-top:36px;text-align:center" data-s="1">76 automated tests pass &#183; browser and Python screening results agreed on 3,189 spectra</div>'),
 "people": ("Helping people", "A warning comes with something to do", '<div class="row" style="height:300px">'
    + card(1, "1. Call and give naloxone", "Call emergency services. Give naloxone, and rescue breaths or CPR if trained.")
    + card(2, "2. Repeat and stay", "No response after 3 minutes: give another dose. Stay, because naloxone can wear off.") + '</div>'
    '<div class="row" data-s="3" style="margin-top:34px"><div class="card hi"><div class="big" style="font-size:78px">1192</div><p>Kenya: NACADA helpline, free, 24 hours</p></div>'
    '<div class="card hi"><div class="big" style="font-size:78px;font-family:Inter">1-800-662-4357</div><p>United States: SAMHSA helpline</p></div></div>'),
 "agencies": ("Helping enforcement", "Useful to agencies, safe for participants", '<div class="row" style="height:380px">'
    + card(1, "For the DEA and others", "Confirmed, aggregated lab results can show which drug families are appearing, where and when. That could inform scheduling reviews.")
    + card(2, "Protecting trust", "Planned rule: collect no names, phone numbers or exact addresses. A ScaffoldWatch flag is never legal evidence.", cls="hi") + '</div>'),
 "kit": ("3D model", "A printable holder for sample vial and swab", '<div class="white" data-s="1">' + img(ROOT / "kit_model" / "kit_preview.png", "height:430px") + '</div>'
    '<div class="row" style="margin-top:26px"><div class="card" data-s="1" style="padding:24px 36px"><p>Base 100 &#215; 60 &#215; 24 mm with friction-fit lid. Meshes pass a watertight check.</p></div>'
    '<div class="card" data-s="1" style="padding:24px 36px;border-color:#ffd270"><p>Not yet printed. Not certified packaging. For authorised programmes only.</p></div></div>'),
 "plan": ("The plan", "A one-year pilot", '<div class="row" style="height:300px">'
    + card(1, "Months 1&#8211;4", "Partner with an accredited lab and a harm-reduction group. Legal review. Add measured spectra and test blind.")
    + card(1, "Months 5&#8211;8", "Run silently beside normal lab work and compare every flag with confirmed results.")
    + card(1, "Months 9&#8211;12", "Alerts only if targets are met: at least 80% found per family, under 1% false flags, analyst approval.") + '</div>'
    '<div class="card hi" data-s="2" style="flex:none;margin-top:34px;display:flex;gap:48px;align-items:center"><div class="big" style="margin:0">US$75,000</div><p>One-year planning estimate, not a quote</p></div>'),
 "close": ("", "", '<div style="text-align:center"><div style="font:700 110px \'Inter Display\'" data-s="1">Scaffold<span style="color:#5cc8c0">Watch</span></div>'
    '<div style="font:500 44px Inter;margin-top:30px" data-s="1">It does not replace a lab. It helps decide what to check first.</div>'
    '<div style="font:600 50px Inter;margin-top:52px;color:#5cc8c0" data-s="2">Partner with us, so the next warning arrives in time.</div>'
    '<div class="note" style="margin-top:56px" data-s="2">Help with drug use: Kenya 1192 &#183; United States 1-800-662-4357</div></div>'),
    }


def page_html(name, step, caption, index, count, progress, work):
    tag, title, body = slides(work)[name]
    head = (f'<header><div class="tag"><span>{tag}</span><span>ScaffoldWatch</span></div><h1>{title}</h1></header>'
            if title else "")
    hide = ",".join(f'[data-s="{s}"]' for s in range(step + 1, 6))
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS}{hide}{{visibility:hidden}}</style>{head}'
            f'<main>{body}</main><div class="bar" style="width:{progress * 1920:.0f}px"></div><footer>{caption}</footer>')


SLIDES = slides
