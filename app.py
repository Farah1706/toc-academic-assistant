"""

This file only handles PRESENTATION. All Theory of Computation logic
(tokenizer, regex, DFA, NFA, CFG parser, PDA, shift-reduce, SLR(1) LR parser,
tests, Turing machine, and complexity) lives in toc_engine.py -
this server just calls it and shows the results.

"""

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import toc_engine as engine


# ---------------------------------------------------------------------------
# Data the UI needs for the "Formal machines" and "Design & theory" tabs
# ---------------------------------------------------------------------------

def machines_info():
    return {
        "language": engine.LANGUAGE,
        "sigma": engine.SIGMA,
        "regex": engine.REGEX_PATTERN,
        "dfa": {
            "states": engine.DFA_STATES,
            "start": engine.DFA_START,
            "accept": sorted(engine.DFA_ACCEPT),
            "trap": engine.DFA_TRAP,
            "meanings": engine.DFA_STATE_MEANING,
            "alphabet": engine.SIGMA,
            "table": engine.dfa_table(),
        },
        "nfa": {
            "states": engine.NFA_STATES,
            "start": engine.NFA_START,
            "accept": sorted(engine.NFA_ACCEPT),
            "symbols": [engine.EPS] + engine.SIGMA,
            "table": engine.nfa_table(),
        },
        "grammar": engine.GRAMMAR_TEXT,
        "pda": engine.pda_transitions_text(),
        "lr": {
            "table": engine.lr_table(),
            "item_sets": engine.lr_item_sets(),
        },
        "tm_catalog": engine.tm_catalog(),
        "complexity": [list(row) for row in engine.COMPLEXITY_ROWS],
    }


# ---------------------------------------------------------------------------
# The user interface (single page, no external files, works offline)
# ---------------------------------------------------------------------------

HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSC 304 - Rule-Based Academic Assistant</title>
<style>
  :root{
    --board:#101316; --panel:#171d20; --panel2:#20272b;
    --line:rgba(235,238,232,.14); --line2:rgba(235,238,232,.28);
    --chalk:#f3f1e8; --dim:#a8b0aa;
    --yellow:#f5c95e; --green:#72d39f; --red:#ff8f82; --blue:#8fc7ff;
    --violet:#b8a2ff; --ink:#0d1113;
    --mono:"SF Mono","Cascadia Code",Consolas,"Liberation Mono",Menlo,monospace;
    --serif:Charter,"Iowan Old Style","Palatino Linotype",Georgia,serif;
    --sans:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  }
  *{box-sizing:border-box}
  html,body{margin:0}
  body{
    background:var(--board);
    color:var(--chalk); font-family:var(--serif); line-height:1.5;
    padding:26px 18px 60px;
  }
  .wrap{max-width:1060px;margin:0 auto}
  .eyebrow{font-family:var(--sans);font-size:11px;letter-spacing:.22em;
    text-transform:uppercase;color:var(--dim)}
  h1{font-size:clamp(26px,4vw,38px);font-weight:600;margin:.25em 0 .1em;
    letter-spacing:.01em}
  .sub{color:var(--dim);margin:0 0 8px;font-size:15px}
  .sub b{color:var(--yellow);font-weight:600}
  .badges{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 4px}
  .badge{font-family:var(--sans);font-size:11.5px;color:var(--dim);
    border:1px solid var(--line);border-radius:999px;padding:4px 11px}
  .badge b{color:var(--chalk);font-weight:600}

  /* tabs */
  nav{display:flex;gap:4px;margin:22px 0 18px;border-bottom:1px solid var(--line);
    flex-wrap:wrap}
  nav button{appearance:none;background:none;border:0;color:var(--dim);
    font-family:var(--serif);font-size:15.5px;padding:9px 14px;cursor:pointer;
    border-bottom:2px solid transparent;margin-bottom:-1px}
  nav button.on{color:var(--yellow);border-bottom-color:var(--yellow)}
  nav button:focus-visible{outline:2px solid var(--yellow);outline-offset:2px;border-radius:4px}

  .tab{display:none}
  .tab.on{display:block}

  /* cards */
  .card{background:var(--panel);border:1px solid var(--line);border-radius:8px;
    padding:16px 18px;margin:0 0 14px}
  details.card summary{cursor:pointer;font-size:15px;color:var(--chalk);
    font-weight:600;letter-spacing:.01em}
  details.card summary .hint{color:var(--dim);font-weight:400;font-size:13px}
  details.card[open] summary{margin-bottom:10px}
  h3.cardtitle{margin:0 0 10px;font-size:15px;font-weight:600}
  h3.cardtitle .tag{font-family:var(--sans);font-size:10.5px;letter-spacing:.1em;
    text-transform:uppercase;color:var(--dim);border:1px solid var(--line);
    border-radius:999px;padding:2px 8px;margin-left:8px;font-weight:500}

  /* input row */
  .inrow{display:flex;gap:10px;flex-wrap:wrap}
  input[type=text]{flex:1;min-width:230px;background:var(--panel2);
    border:1px solid var(--line2);border-radius:8px;color:var(--chalk);
    font-family:var(--mono);font-size:15px;padding:11px 13px}
  input[type=text]:focus-visible{outline:2px solid var(--yellow);outline-offset:1px}
  button.go{background:var(--yellow);color:#20200f;border:0;border-radius:8px;
    font-family:var(--sans);font-weight:650;font-size:14px;padding:11px 20px;
    cursor:pointer}
  button.go:focus-visible{outline:2px solid var(--chalk);outline-offset:2px}
  button.ghost{background:none;border:1px solid var(--line2);color:var(--chalk);
    border-radius:8px;font-family:var(--sans);font-size:13px;padding:8px 14px;
    cursor:pointer}
  .chips{display:flex;gap:7px;flex-wrap:wrap;margin-top:12px}
  .chip{font-family:var(--mono);font-size:12.5px;border:1px solid var(--line);
    background:none;color:var(--dim);border-radius:999px;padding:5px 11px;cursor:pointer}
  .chip:hover{color:var(--chalk);border-color:var(--line2)}
  .chip.badx{color:var(--red)}
  .chiplabel{font-family:var(--sans);font-size:11px;color:var(--dim);
    align-self:center;letter-spacing:.14em;text-transform:uppercase;margin-right:2px}

  /* pipeline */
  .pipe{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr));
    gap:8px;margin:4px 0 14px}
  .stage{background:var(--panel);border:1px solid var(--line);border-radius:8px;
    padding:10px 11px;opacity:0;transform:translateY(6px);
    transition:opacity .3s ease,transform .3s ease,border-color .3s ease}
  .stage.shown{opacity:1;transform:none}
  .stage .st-name{font-family:var(--sans);font-size:11px;letter-spacing:.1em;
    text-transform:uppercase;color:var(--dim)}
  .stage .st-mark{font-family:var(--mono);font-size:19px;margin:2px 0 1px}
  .stage .st-note{font-family:var(--mono);font-size:11px;color:var(--dim);
    overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .stage.ok{border-color:rgba(143,220,171,.5)} .stage.ok .st-mark{color:var(--green)}
  .stage.bad{border-color:rgba(255,157,144,.5)} .stage.bad .st-mark{color:var(--red)}
  @media (prefers-reduced-motion:reduce){.stage{transition:none;transform:none}}

  /* verdict */
  .verdict{border-radius:8px;padding:16px 18px;margin:0 0 14px;border:1px solid;
    display:none}
  .verdict.shown{display:block}
  .verdict.acc{border-color:rgba(143,220,171,.55);background:rgba(143,220,171,.07)}
  .verdict.rej{border-color:rgba(255,157,144,.55);background:rgba(255,157,144,.06)}
  .verdict .vword{font-size:22px;font-weight:700;letter-spacing:.03em}
  .verdict.acc .vword{color:var(--green)} .verdict.rej .vword{color:var(--red)}
  .verdict .vmsg{margin-top:4px;font-size:15px}
  .verdict .vmsg code{font-family:var(--mono);font-size:13.5px}
  .votes{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
  .vote{font-family:var(--mono);font-size:11.5px;border-radius:6px;padding:3px 8px;
    border:1px solid var(--line)}
  .vote.y{color:var(--green);border-color:rgba(143,220,171,.4)}
  .vote.n{color:var(--red);border-color:rgba(255,157,144,.4)}
  .answerbox{
    margin:0 0 14px;padding:15px 17px;border-radius:8px;
    border:1px solid rgba(245,201,94,.62);
    background:linear-gradient(180deg,rgba(245,201,94,.15),rgba(245,201,94,.075));
    box-shadow:inset 3px 0 0 var(--yellow);
  }
  .answerlabel{
    font-family:var(--sans);font-size:11px;letter-spacing:.12em;
    text-transform:uppercase;color:var(--yellow);margin-bottom:6px;
  }
  .answerhead{font-size:19px;line-height:1.35;color:var(--chalk);font-weight:700}
  .answersummary{font-family:var(--sans);font-size:13px;color:var(--dim);margin:3px 0 10px}
  .answerbox table{margin-top:8px;background:rgba(13,17,19,.22)}
  .answerbox th,.answerbox td{padding:6px 10px}
  .answeritems{margin:8px 0 0;padding-left:18px;font-family:var(--sans);font-size:13.5px;color:var(--chalk)}

  /* generic content */
  .tok{display:inline-block;font-family:var(--mono);font-size:13px;
    border:1px solid var(--line2);border-radius:6px;padding:3px 9px;margin:2px 3px}
  .tok.unk{color:var(--red);border-color:rgba(255,157,144,.5)}
  .arrow{color:var(--dim);padding:0 6px}
  .kv{font-family:var(--mono);font-size:13.5px;color:var(--dim)}
  .kv b{color:var(--chalk);font-weight:500}
  .okword{color:var(--green)} .badword{color:var(--red)} .yel{color:var(--yellow)}
  .note{font-family:var(--sans);font-size:12px;color:var(--dim);margin-top:8px}
  .lead{font-size:15px;margin:0 0 12px}
  .lead b{color:var(--yellow);font-weight:600}

  .scroll{overflow-x:auto}
  table{border-collapse:collapse;font-family:var(--mono);font-size:12.5px;
    min-width:100%}
  th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;
    white-space:nowrap}
  th{font-family:var(--sans);font-size:10.5px;letter-spacing:.12em;
    text-transform:uppercase;color:var(--dim);font-weight:600}
  td.acc{color:var(--green)} td.rej{color:var(--red)}
  td.sh{color:var(--blue)} td.re{color:var(--yellow)} td.go{color:var(--green)}
  tr.hl td{background:rgba(255,217,119,.06)}
  th.grp{text-align:center;color:var(--chalk);letter-spacing:.14em}

  /* DFA svg */
  .dfabox{background:var(--panel2);border:1px solid var(--line);border-radius:8px;
    padding:6px}
  svg text{font-family:var(--mono)}
  .n circle{fill:var(--panel);stroke:var(--line2);stroke-width:1.6}
  .n text{fill:var(--chalk);font-size:16px}
  .n.trap circle{stroke-dasharray:4 4;stroke:rgba(255,157,144,.5)}
  .n.visited circle{stroke:var(--yellow);stroke-width:2.2}
  .n.accepted circle{stroke:var(--green);stroke-width:2.4}
  .n.dead circle{stroke:var(--red);stroke-width:2.4;stroke-dasharray:none}
  .e{stroke:var(--line2);stroke-width:1.5;fill:none}
  .e.on{stroke:var(--yellow);stroke-width:2.6}
  .e.trapedge.on{stroke:var(--red);stroke-width:2.4;stroke-dasharray:5 4}
  .elab{fill:var(--dim);font-size:11.5px}
  .elab.on{fill:var(--yellow)}
  .elab.traplabel.on{fill:var(--red)}
  .svgcap{fill:var(--dim);font-size:11px;font-family:var(--sans)}

  /* NFA sets */
  .nfastep{display:flex;gap:8px;align-items:center;flex-wrap:wrap;
    padding:5px 0;border-bottom:1px dashed var(--line)}
  .nfastep:last-child{border-bottom:0}
  .nfatok{font-family:var(--mono);font-size:12.5px;color:var(--yellow);min-width:86px}
  .nset{font-family:var(--mono);font-size:12.5px;color:var(--blue)}
  .nset.acc{color:var(--green)} .nset.empty{color:var(--red)}
  .nfadiag{background:var(--panel2);border:1px solid var(--line);border-radius:8px;
    padding:8px;margin:0 auto 10px;max-width:780px}
  .nfadiag svg{display:block;width:100%;height:auto;margin:0 auto}
  .nfa-node circle{fill:var(--panel);stroke:var(--line2);stroke-width:1.5}
  .nfa-node text{fill:var(--chalk);font-family:var(--mono);font-size:13px}
  .nfa-node.active circle{stroke:var(--yellow);stroke-width:2.4}
  .nfa-node.final-active circle{stroke:var(--green);stroke-width:2.7}
  .nfa-node.blocked circle{stroke:var(--red);stroke-width:2.5}
  .nfa-edge{stroke:var(--line2);stroke-width:1.4;fill:none}
  .nfa-edge.on{stroke:var(--yellow);stroke-width:2.4}
  .nfa-lab{fill:var(--dim);font-family:var(--mono);font-size:10.5px}
  .nfa-lab.on{fill:var(--yellow)}

  /* parse tree */
  .ptree{overflow-x:auto;padding:8px 2px 2px;text-align:center}
  .ptree ul{position:relative;padding:16px 0 0;margin:0;white-space:nowrap}
  .ptree li{display:inline-block;vertical-align:top;text-align:center;
    position:relative;padding:16px 5px 0;list-style:none}
  .ptree li::before,.ptree li::after{content:"";position:absolute;top:0;
    right:50%;border-top:1px solid var(--line2);width:50%;height:16px}
  .ptree li::after{right:auto;left:50%;border-left:1px solid var(--line2)}
  .ptree li:only-child::after,.ptree li:only-child::before{display:none}
  .ptree li:only-child{padding-top:0}
  .ptree li:first-child::before,.ptree li:last-child::after{border:0 none}
  .ptree li:last-child::before{border-right:1px solid var(--line2)}
  .ptree ul ul::before{content:"";position:absolute;top:0;left:50%;
    border-left:1px solid var(--line2);width:0;height:16px}
  .ptree>ul{padding-top:0}
  .ptree>ul>li{padding-top:0}
  .tn{display:inline-block;font-family:var(--mono);font-size:12.5px;
    border:1px solid var(--line2);border-radius:7px;padding:4px 10px;
    color:var(--chalk);background:var(--panel2)}
  .tn.term{color:var(--yellow);border-color:rgba(255,217,119,.45)}

  .deriv{font-family:var(--mono);font-size:13px;line-height:1.9}
  .deriv .da{color:var(--dim);padding:0 7px}

  /* LR item sets */
  .isets{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));
    gap:10px;margin-top:6px}
  .iset{border:1px solid var(--line);border-radius:8px;background:var(--panel2);
    padding:9px 11px}
  .iset .ishead{font-family:var(--sans);font-size:11px;letter-spacing:.1em;
    text-transform:uppercase;color:var(--yellow);margin-bottom:5px}
  .iset .isitem{font-family:var(--mono);font-size:12px;color:var(--chalk);
    white-space:nowrap;overflow-x:auto}
  .iset .isitem .dot{color:var(--red);font-weight:700}

  /* TM */
  .tmhero{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:18px;
    align-items:start;margin-bottom:14px}
  .tmkicker{font-family:var(--sans);font-size:11px;letter-spacing:.16em;
    text-transform:uppercase;color:var(--blue);margin-bottom:4px}
  .tmhero h2{font-family:var(--serif);font-size:24px;line-height:1.15;
    margin:0 0 6px;font-weight:650;letter-spacing:0}
  .tmhero p{margin:0;color:var(--dim);font-size:14.5px}
  .tmfacts{display:grid;gap:7px;min-width:158px}
  .tmfact{font-family:var(--sans);font-size:12px;color:var(--chalk);
    border:1px solid var(--line);border-radius:8px;padding:7px 10px;
    background:rgba(255,255,255,.025)}
  .tmfact b{color:var(--yellow);font-weight:700}
  .tmreadout{display:flex;gap:8px;flex-wrap:wrap;align-items:center;
    margin-top:10px;font-family:var(--mono);font-size:12px;color:var(--dim)}
  .tmreadout .proj{color:var(--yellow);border:1px solid var(--line2);
    border-radius:6px;padding:3px 8px;word-break:break-all}
  .tmreadout .count{color:var(--blue)}
  .tape{display:flex;gap:4px;flex-wrap:wrap;margin:14px 0 6px}
  .cell{width:34px;height:40px;border:1px solid var(--line2);border-radius:6px;
    display:flex;align-items:center;justify-content:center;
    font-family:var(--mono);font-size:15px;position:relative;background:var(--panel2)}
  .cell.head{border-color:var(--yellow);box-shadow:0 0 0 1px var(--yellow)}
  .cell.head::after{content:"";position:absolute;top:-9px;left:50%;
    transform:translateX(-50%);border:5px solid transparent;
    border-top-color:var(--yellow)}
  .tmstate{font-family:var(--mono);font-size:14px}
  .tmstate b{color:var(--yellow);font-weight:600}
  .tmctl{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
  .tmpick{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
  .tmpick button{appearance:none;background:var(--panel2);border:1px solid var(--line2);
    color:var(--dim);font-family:var(--sans);font-size:13px;padding:8px 14px;
    border-radius:999px;cursor:pointer}
  .tmpick button.on{border-color:var(--yellow);color:var(--yellow);
    background:rgba(255,217,119,.08)}
  .tmpick button:focus-visible{outline:2px solid var(--yellow);outline-offset:2px}
  .tmdesc{font-size:14px;color:var(--dim);border-left:2px solid var(--line2);
    padding:2px 0 2px 12px;margin:2px 0}
  .tmdesc .abc{font-family:var(--mono);color:var(--chalk)}
  .tmtestlabel{font-family:var(--sans);font-size:12px;color:var(--dim);
    margin:12px 0 7px}
  @media (max-width:720px){
    .tmhero{grid-template-columns:1fr}
    .tmfacts{grid-template-columns:repeat(3,minmax(0,1fr));min-width:0}
    .tmfact{font-size:11px;padding:6px 8px}
  }

  /* flowchart + architecture svg */
  .diagbox{background:var(--panel2);border:1px solid var(--line);border-radius:8px;
    padding:8px;max-width:680px;margin:0 auto}
  .diagbox svg{display:block;width:100%;height:auto;margin:0 auto}
  .fc-proc{fill:var(--panel);stroke:var(--line2);stroke-width:1.5}
  .fc-dec{fill:var(--panel);stroke:var(--yellow);stroke-width:1.6}
  .fc-term{fill:rgba(150,201,244,.10);stroke:var(--blue);stroke-width:1.6}
  .fc-acc{fill:rgba(143,220,171,.10);stroke:var(--green);stroke-width:1.8}
  .fc-rej{fill:rgba(255,157,144,.08);stroke:var(--red);stroke-width:1.6}
  .fc-t{fill:var(--chalk);font-size:13px;font-family:var(--sans)}
  .fc-t.sm{font-size:11.5px;font-family:var(--mono);fill:var(--dim)}
  .fc-t.hd{fill:var(--yellow);font-family:var(--sans);font-size:12px}
  .fc-edge{stroke:var(--line2);stroke-width:1.6;fill:none}
  .fc-lab{fill:var(--dim);font-size:11px;font-family:var(--sans)}
  .fc-lab.yes{fill:var(--green)} .fc-lab.no{fill:var(--red)}
  .arch-layer{fill:var(--panel);stroke:var(--line2);stroke-width:1.5}
  .arch-title{fill:var(--yellow);font-family:var(--sans);font-size:13px;font-weight:600}
  .arch-sub{fill:var(--dim);font-family:var(--mono);font-size:11px}
  .arch-edge{stroke:var(--blue);stroke-width:1.6;fill:none;stroke-dasharray:5 4}

  .grid2{display:grid;grid-template-columns:1fr;gap:14px}
  .qa{border-bottom:1px dashed var(--line);padding:10px 0}
  .qa:last-child{border-bottom:0}
  .qa .q{font-family:var(--sans);font-size:14px;color:var(--chalk);font-weight:600}
  .qa .a{font-size:14px;color:var(--dim);margin-top:4px}
  .empty{color:var(--dim);font-size:14px}
  footer{margin-top:34px;color:var(--dim);font-family:var(--sans);font-size:12px;
    border-top:1px solid var(--line);padding-top:14px}
</style>
</head>
<body>
<div class="wrap">

  <div class="eyebrow">CSC 304 &middot; Theory of Computation &middot; Final Project</div>
  <h1>Rule-Based Academic Assistant</h1>
  <p class="sub">No AI inside - every verdict below is produced by <b>formal machines</b>:
     a regular expression, a DFA, an NFA, a context-free grammar, a PDA, a
     shift-reduce parser and a table-driven <b>SLR(1)</b> parser, all recognizing the
     <b>same language</b> of 8 commands.</p>
  <div class="badges">
    <span class="badge"><b>7</b> recognizers &middot; <b>1</b> language</span>
    <span class="badge"><b>|L|</b> = 8 commands</span>
    <span class="badge"><b>&Sigma;</b> = 12 command tokens</span>
    <span class="badge">runs offline &middot; Python stdlib only</span>
  </div>

  <nav>
    <button class="on" data-tab="t-rec">Recognizer</button>
    <button data-tab="t-mach">Formal machines</button>
    <button data-tab="t-design">Design &amp; theory</button>
    <button data-tab="t-test">Test suite</button>
    <button data-tab="t-tm">Turing machine</button>
  </nav>

  <!-- ============================ RECOGNIZER ============================ -->
  <section id="t-rec" class="tab on">
    <div class="card">
      <div class="inrow">
        <input id="cmd" type="text" placeholder="type a command, e.g.  show my grades"
               autocomplete="off" spellcheck="false">
        <button class="go" id="checkbtn">Check command</button>
      </div>
      <div class="chips" id="chips-good"><span class="chiplabel">valid</span></div>
      <div class="chips" id="chips-bad"><span class="chiplabel">invalid</span></div>
    </div>

    <div class="pipe" id="pipe" hidden></div>
    <div class="verdict" id="verdict"></div>

    <div id="details" hidden>
      <div class="grid2">
        <details class="card" open>
          <summary>Normalization &amp; lexical analysis <span class="hint">- characters to tokens</span></summary>
          <div id="d-lex"></div>
        </details>
        <details class="card" open>
          <summary>Regular expression <span class="hint">- one pattern for L</span></summary>
          <div id="d-rx"></div>
        </details>
      </div>

      <details class="card" open>
        <summary>DFA <span class="hint">- the path lights up as tokens are consumed</span></summary>
        <div class="dfabox">
        <svg viewBox="0 0 880 480" width="100%" role="img" aria-label="DFA state diagram">
          <defs>
            <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7"
              markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="rgba(232,240,233,.4)"/>
            </marker>
            <marker id="arY" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7"
              markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#ffd977"/>
            </marker>
            <marker id="arR" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7"
              markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#ff8f82"/>
            </marker>
          </defs>
          <line id="e-A-B" class="e" x1="102" y1="215" x2="278" y2="95"  marker-end="url(#ar)"/>
          <line id="e-B-C" class="e" x1="327" y1="80"  x2="513" y2="80"  marker-end="url(#ar)"/>
          <line id="e-C-F" class="e" x1="562" y1="95"  x2="738" y2="215" marker-end="url(#ar)"/>
          <line id="e-A-D" class="e" x1="107" y1="230" x2="273" y2="230" marker-end="url(#ar)"/>
          <line id="e-D-F" class="e" x1="327" y1="230" x2="733" y2="230" marker-end="url(#ar)"/>
          <line id="e-A-E" class="e" x1="105" y1="241" x2="275" y2="319" marker-end="url(#ar)"/>
          <line id="e-E-F" class="e" x1="326" y1="324" x2="734" y2="236" marker-end="url(#ar)"/>
          <path id="e-A-F" class="e" d="M 95 253 Q 420 520 741 249" marker-end="url(#ar)"/>
          <path id="e-trap" class="e trapedge" d="" marker-end="url(#arR)" style="display:none"/>

          <text class="elab" id="l-A-B" x="150" y="140">show</text>
          <text class="elab" id="l-B-C" x="405" y="68">my</text>
          <text class="elab" id="l-C-F" x="612" y="136">grades, gpa</text>
          <text class="elab" id="l-A-D" x="128" y="216">register, drop, search</text>
          <text class="elab" id="l-D-F" x="505" y="218">course</text>
          <text class="elab" id="l-A-E" x="138" y="300">open</text>
          <text class="elab" id="l-E-F" x="430" y="296">timetable, blackboard</text>
          <text class="elab" id="l-A-F" x="398" y="412">logout</text>
          <text class="elab traplabel" id="l-trap" x="0" y="0" style="display:none">trap</text>

          <g class="n" id="n-A"><circle cx="80"  cy="230" r="26"/><text x="80"  y="235" text-anchor="middle">A</text></g>
          <g class="n" id="n-B"><circle cx="300" cy="80"  r="26"/><text x="300" y="85"  text-anchor="middle">B</text></g>
          <g class="n" id="n-C"><circle cx="540" cy="80"  r="26"/><text x="540" y="85"  text-anchor="middle">C</text></g>
          <g class="n" id="n-D"><circle cx="300" cy="230" r="26"/><text x="300" y="235" text-anchor="middle">D</text></g>
          <g class="n" id="n-E"><circle cx="300" cy="330" r="26"/><text x="300" y="335" text-anchor="middle">E</text></g>
          <g class="n" id="n-F"><circle cx="760" cy="230" r="26"/><circle cx="760" cy="230" r="20"/><text x="760" y="235" text-anchor="middle">F</text></g>
          <g class="n trap" id="n-X"><circle cx="80" cy="430" r="22"/><text x="80" y="435" text-anchor="middle">X</text></g>
          <text class="svgcap" x="112" y="434">= trap state (every move not drawn goes here and stays)</text>
          <text class="svgcap" x="676" y="284">double circle = accept</text>
        </svg>
        </div>
        <div id="d-dfa"></div>
      </details>

      <div class="grid2">
        <details class="card" open>
          <summary>NFA <span class="hint">- diagram + active-state trace</span></summary>
          <div class="nfadiag">
            <svg viewBox="0 0 760 320" role="img" aria-label="NFA state diagram with epsilon branches">
              <defs>
                <marker id="nfaArrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7"
                  markerHeight="7" orient="auto-start-reverse">
                  <path d="M0,0 L10,5 L0,10 z" fill="rgba(232,240,233,.45)"/>
                </marker>
              </defs>
              <path id="nfa-e-q0-q1" class="nfa-edge" d="M77,160 L128,54" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q0-q4" class="nfa-edge" d="M79,160 L128,126" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q0-q6" class="nfa-edge" d="M79,160 L128,198" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q0-q8" class="nfa-edge" d="M77,160 L128,270" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q1-q2" class="nfa-edge" d="M172,48 L248,48" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q2-q3" class="nfa-edge" d="M292,48 L368,48" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q3-q9" class="nfa-edge" d="M412,53 C510,64 612,104 681,148" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q4-q5" class="nfa-edge" d="M172,124 L368,124" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q5-q9" class="nfa-edge" d="M412,124 C515,127 612,143 681,157" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q6-q7" class="nfa-edge" d="M172,200 L368,200" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q7-q9" class="nfa-edge" d="M412,200 C515,193 612,177 681,166" marker-end="url(#nfaArrow)"/>
              <path id="nfa-e-q8-q9" class="nfa-edge" d="M172,272 C345,306 572,252 681,176" marker-end="url(#nfaArrow)"/>

              <text class="nfa-lab" id="nfa-l-q0-q1" x="96" y="101">ε</text>
              <text class="nfa-lab" id="nfa-l-q0-q4" x="102" y="137">ε</text>
              <text class="nfa-lab" id="nfa-l-q0-q6" x="102" y="193">ε</text>
              <text class="nfa-lab" id="nfa-l-q0-q8" x="96" y="235">ε</text>
              <text class="nfa-lab" id="nfa-l-q1-q2" x="202" y="36">show</text>
              <text class="nfa-lab" id="nfa-l-q2-q3" x="326" y="36">my</text>
              <text class="nfa-lab" id="nfa-l-q3-q9" x="520" y="92">grades, gpa</text>
              <text class="nfa-lab" id="nfa-l-q4-q5" x="225" y="112">register, drop, search</text>
              <text class="nfa-lab" id="nfa-l-q5-q9" x="534" y="141">course</text>
              <text class="nfa-lab" id="nfa-l-q6-q7" x="259" y="188">open</text>
              <text class="nfa-lab" id="nfa-l-q7-q9" x="500" y="191">timetable, blackboard</text>
              <text class="nfa-lab" id="nfa-l-q8-q9" x="372" y="284">logout</text>

              <g class="nfa-node" id="nfa-q0"><circle cx="55" cy="160" r="23"/><text x="55" y="165" text-anchor="middle">q0</text></g>
              <g class="nfa-node" id="nfa-q1"><circle cx="150" cy="48" r="22"/><text x="150" y="53" text-anchor="middle">q1</text></g>
              <g class="nfa-node" id="nfa-q2"><circle cx="270" cy="48" r="22"/><text x="270" y="53" text-anchor="middle">q2</text></g>
              <g class="nfa-node" id="nfa-q3"><circle cx="390" cy="48" r="22"/><text x="390" y="53" text-anchor="middle">q3</text></g>
              <g class="nfa-node" id="nfa-q4"><circle cx="150" cy="124" r="22"/><text x="150" y="129" text-anchor="middle">q4</text></g>
              <g class="nfa-node" id="nfa-q5"><circle cx="390" cy="124" r="22"/><text x="390" y="129" text-anchor="middle">q5</text></g>
              <g class="nfa-node" id="nfa-q6"><circle cx="150" cy="200" r="22"/><text x="150" y="205" text-anchor="middle">q6</text></g>
              <g class="nfa-node" id="nfa-q7"><circle cx="390" cy="200" r="22"/><text x="390" y="205" text-anchor="middle">q7</text></g>
              <g class="nfa-node" id="nfa-q8"><circle cx="150" cy="272" r="22"/><text x="150" y="277" text-anchor="middle">q8</text></g>
              <g class="nfa-node" id="nfa-q9"><circle cx="705" cy="160" r="24"/><circle cx="705" cy="160" r="18"/><text x="705" y="165" text-anchor="middle">q9</text></g>
            </svg>
          </div>
          <div id="d-nfa"></div>
        </details>
        <details class="card" open>
          <summary>CFG parser <span class="hint">- top-down: leftmost derivation &amp; parse tree</span></summary>
          <div id="d-cfg"></div>
        </details>
      </div>

      <div class="grid2">
        <details class="card" open>
          <summary>PDA <span class="hint">- top-down: expand &amp; match on a stack</span></summary>
          <div id="d-pda"></div>
        </details>
        <details class="card" open>
          <summary>Shift-reduce <span class="hint">- bottom-up parsing of the same input</span></summary>
          <div id="d-sr"></div>
        </details>
      </div>

      <details class="card" open>
        <summary>LR parser (SLR(1), table-driven) <span class="hint">- shift / reduce driven by the ACTION &amp; GOTO tables</span></summary>
        <div id="d-lr"></div>
      </details>
    </div>

    <div class="card empty" id="hintcard">
      Type a command above or click one of the examples -
      the whole pipeline (lexical analysis, regex, DFA, NFA, CFG, PDA,
      shift-reduce and the table-driven LR parser) runs and every machine shows its work.
    </div>
  </section>

  <!-- ========================== FORMAL MACHINES ========================= -->
  <section id="t-mach" class="tab">
    <div id="machwrap" class="empty">Loading formal definitions...</div>
  </section>

  <!-- ========================= DESIGN & THEORY ========================= -->
  <section id="t-design" class="tab">
    <div class="card">
      <p class="lead">This tab answers the <b>design questions</b> directly: how the
        recognizer pipeline is organized, how commands move through the system,
        and how the browser, server, and engine work together.</p>
    </div>

    <div class="card">
      <h3 class="cardtitle">Recognition flowchart <span class="tag">required diagram</span></h3>
      <div class="diagbox">
      <svg viewBox="0 0 600 476" width="100%" role="img" aria-label="Recognition pipeline flowchart">
        <defs>
          <marker id="fca" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7"
            markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill="rgba(232,240,233,.5)"/>
          </marker>
        </defs>

        <path class="fc-edge" d="M300,42 L300,58" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M300,104 L300,120" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M300,166 L300,186" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M300,242 L300,264" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M300,324 L300,346" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M300,402 L300,424" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M392,214 L475,214" marker-end="url(#fca)"/>
        <path class="fc-edge" d="M392,374 L475,374" marker-end="url(#fca)"/>

        <text class="fc-lab no" x="424" y="205">no</text>
        <text class="fc-lab yes" x="312" y="258">yes</text>
        <text class="fc-lab no" x="424" y="365">no</text>
        <text class="fc-lab yes" x="312" y="418">yes</text>

        <rect class="fc-term" x="210" y="10" width="180" height="32" rx="16"/>
        <text class="fc-t" x="300" y="31" text-anchor="middle">Input command</text>

        <rect class="fc-proc" x="170" y="58" width="260" height="46" rx="8"/>
        <text class="fc-t" x="300" y="78" text-anchor="middle">Normalize</text>
        <text class="fc-t sm" x="300" y="95" text-anchor="middle">lowercase + collapse spaces</text>

        <rect class="fc-proc" x="170" y="120" width="260" height="46" rx="8"/>
        <text class="fc-t" x="300" y="140" text-anchor="middle">Tokenize over Σ</text>
        <text class="fc-t sm" x="300" y="157" text-anchor="middle">split into valid word tokens</text>

        <polygon class="fc-dec" points="300,186 392,214 300,242 208,214"/>
        <text class="fc-t" x="300" y="218" text-anchor="middle">Lexical OK?</text>

        <rect class="fc-rej" x="475" y="190" width="96" height="48" rx="8"/>
        <text class="fc-t" x="523" y="210" text-anchor="middle">REJECT</text>
        <text class="fc-t sm" x="523" y="227" text-anchor="middle">unknown word</text>

        <rect class="fc-proc" x="150" y="264" width="300" height="60" rx="8"/>
        <text class="fc-t hd" x="300" y="284" text-anchor="middle">Run the 7 recognizers</text>
        <text class="fc-t sm" x="300" y="304" text-anchor="middle">regex · DFA · NFA · CFG</text>
        <text class="fc-t sm" x="300" y="319" text-anchor="middle">PDA · shift-reduce · SLR(1) LR</text>

        <polygon class="fc-dec" points="300,346 392,374 300,402 208,374"/>
        <text class="fc-t" x="300" y="378" text-anchor="middle">All 7 accept?</text>

        <rect class="fc-rej" x="475" y="350" width="96" height="48" rx="8"/>
        <text class="fc-t" x="523" y="370" text-anchor="middle">REJECT</text>
        <text class="fc-t sm" x="523" y="387" text-anchor="middle">syntax error</text>

        <rect class="fc-acc" x="180" y="424" width="240" height="38" rx="9"/>
        <text class="fc-t" x="300" y="448" text-anchor="middle">ACCEPT → generate response</text>
      </svg>
      </div>
      <p class="note">A command is accepted only if it passes lexical analysis
        <i>and</i> all seven recognizers agree - the equivalence is enforced at runtime.</p>
    </div>

    <div class="card">
      <h3 class="cardtitle">System architecture <span class="tag">required diagram</span></h3>
      <div class="diagbox">
      <svg viewBox="0 0 600 260" width="100%" role="img" aria-label="System architecture diagram">
        <defs>
          <marker id="aca" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8"
            markerHeight="8" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill="#96c9f4"/>
          </marker>
        </defs>

        <rect class="arch-layer" x="70" y="14" width="460" height="62" rx="9"/>
        <text class="arch-title" x="88" y="39">Presentation — browser</text>
        <text class="arch-sub" x="88" y="59">HTML, CSS, JavaScript, traces, diagrams, results</text>

        <path class="arch-edge" d="M300,76 L300,104" marker-end="url(#aca)"/>
        <text class="fc-lab" x="318" y="94">HTTP JSON</text>

        <rect class="arch-layer" x="70" y="104" width="460" height="62" rx="9"/>
        <text class="arch-title" x="88" y="129">Web server — app.py</text>
        <text class="arch-sub" x="88" y="149">Routes: /, /api/machines, /api/tests, /api/check, /api/tm</text>

        <path class="arch-edge" d="M300,166 L300,194" marker-end="url(#aca)"/>
        <text class="fc-lab" x="318" y="184">function calls</text>

        <rect class="arch-layer" x="70" y="194" width="460" height="62" rx="9"/>
        <text class="arch-title" x="88" y="219">Recognition engine — toc_engine.py</text>
        <text class="arch-sub" x="88" y="239">tokenizer · regex · DFA · NFA · CFG · PDA · LR · TM · tests</text>
      </svg>
      </div>
      <p class="note">Clean separation of concerns: the engine has zero UI code and
        can be run on its own with <span class="mono">python toc_engine.py</span>;
        the server is a thin adapter; the browser is pure presentation.</p>
    </div>

  </section>

  <!-- ============================ TEST SUITE ============================ -->
  <section id="t-test" class="tab">
    <div class="card">
      <div class="inrow" style="align-items:center">
        <button class="go" id="runtests">Run full test suite</button>
        <span class="kv" id="testsum"></span>
      </div>
      <p class="note">Every test is checked against all seven recognizers.
        A test passes only if the verdict matches the expected result
        <i>and</i> all seven machines agree with each other. The test suite
        also checks all three Turing-machine options.</p>
    </div>
    <div class="card scroll" id="testtable" hidden></div>
    <div class="card scroll" id="tmtesttable" hidden></div>
  </section>

  <!-- =========================== TURING MACHINE ========================= -->
  <section id="t-tm" class="tab">
    <div class="card">
      <div class="tmhero">
        <div>
          <div class="tmkicker">Part 7</div>
          <h2>Turing machine simulator</h2>
          <p>The assignment asks for one simple TM. This version implements all
            three offered cases: balanced parentheses, equal number of
            <code>a</code> and <code>b</code>, and palindrome over the
            <code>a/b</code> pattern.</p>
        </div>
        <div class="tmfacts">
          <div class="tmfact"><b>3</b> cases</div>
          <div class="tmfact"><b>live</b> tape</div>
          <div class="tmfact"><b>full</b> table</div>
        </div>
      </div>
      <div class="tmpick" id="tmpick"></div>
      <div id="tmdesc" class="tmdesc"></div>
      <div class="inrow" style="margin-top:12px">
        <input id="tmin" type="text" value="open(timetable)" autocomplete="off" spellcheck="false">
        <button class="go" id="tmrun">Run machine</button>
      </div>
      <div class="chips" id="tmchips"><span class="chiplabel">try</span></div>
      <div class="tmreadout" id="tmreadout"></div>

      <div class="tape" id="tape"></div>
      <div class="tmstate" id="tmstate"></div>
      <div class="tmctl" id="tmctl" hidden>
        <button class="ghost" id="tmplay">Pause</button>
        <button class="ghost" id="tmstep">Step</button>
        <button class="ghost" id="tmreset">Restart</button>
      </div>
      <div class="verdict" id="tmverdict" style="margin-top:14px"></div>
    </div>
    <details class="card" open>
      <summary>Transition table <span class="hint">- (state, read) &rarr; (write, move, next)</span></summary>
      <p class="note" style="margin:8px 0 0">Legend: <span class="mono">_</span> = blank,
        <span class="mono">X</span> = crossed-off / matched cell,
        <span class="mono">.</span> = ignored character. Move: L / R / S (stay).</p>
      <div class="scroll" id="tmtable" style="margin-top:8px"></div>
    </details>
  </section>

  <footer>CSC 304 &middot; Rule-Based Academic Assistant</footer>
</div>

<script>
"use strict";
var $ = function(id){ return document.getElementById(id); };
var esc = function(s){
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
};
var REDUCED = window.matchMedia &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ------------------------------ tabs ------------------------------ */
var tabs = document.querySelectorAll("nav button");
tabs.forEach(function(b){
  b.addEventListener("click", function(){
    tabs.forEach(function(x){ x.classList.remove("on"); });
    document.querySelectorAll(".tab").forEach(function(t){ t.classList.remove("on"); });
    b.classList.add("on");
    $(b.dataset.tab).classList.add("on");
    if (b.dataset.tab === "t-mach") loadMachines();
    if (b.dataset.tab === "t-design") loadMachines();
    if (b.dataset.tab === "t-tm") loadTM();
    if (b.dataset.tab === "t-test" && !testsRan) runTests();
  });
});

/* --------------------------- example chips ------------------------- */
var GOOD = ["show my grades","show my gpa","register course","drop course",
            "search course","open timetable","open blackboard","logout",
            "SHOW   MY   GRADES"];
var BAD  = ["show grades","register my course","open course","show my gpa grades","logout now"];
GOOD.forEach(function(c){ addChip("chips-good", c, false); });
BAD.forEach(function(c){ addChip("chips-bad", c, true); });
function addChip(where, text, isBad){
  var b = document.createElement("button");
  b.className = "chip" + (isBad ? " badx" : "");
  b.textContent = text;
  b.addEventListener("click", function(){ $("cmd").value = text; check(); });
  $(where).appendChild(b);
}

/* ------------------------------ check ------------------------------ */
$("checkbtn").addEventListener("click", check);
$("cmd").addEventListener("keydown", function(e){ if (e.key === "Enter") check(); });

function post(url, body){
  return fetch(url, {method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify(body)}).then(function(r){ return r.json(); });
}

function check(){
  var text = $("cmd").value;
  post("/api/check", {command: text}).then(render);
}

var STAGES = [
  {name:"Normalize", ok:function(r){ return !r.empty; },
   note:function(r){ return r.empty ? "empty input" : '"' + r.normalized + '"'; }},
  {name:"Lexical", ok:function(r){ return r.lexical_ok; },
   note:function(r){ return r.unknown.length ? "unknown: " + r.unknown[0]
                          : r.tokens.length + " token" + (r.tokens.length===1?"":"s"); }},
  {name:"Regex", ok:function(r){ return r.regex.ok; },
   note:function(r){ return r.regex.ok ? "full match" : "no match"; }},
  {name:"DFA", ok:function(r){ return r.dfa.ok; },
   note:function(r){ return "ends in " + r.dfa.final; }},
  {name:"NFA", ok:function(r){ return r.nfa.ok; },
   note:function(r){ var last = r.nfa.steps[r.nfa.steps.length-1].states;
                     return last.length ? "{" + last.join(",") + "}" : "no states left"; }},
  {name:"CFG (top-down)", ok:function(r){ return r.cfg.ok; },
   note:function(r){ return r.cfg.ok ? "tree built" : "syntax error"; }},
  {name:"PDA", ok:function(r){ return r.pda.ok; },
   note:function(r){ return (r.pda.steps.length-1) + " stack steps"; }},
  {name:"LR (SLR1)", ok:function(r){ return r.lr.ok; },
   note:function(r){ return (r.lr.steps.length-1) + " table moves"; }},
  {name:"Verdict", ok:function(r){ return r.accepted; },
   note:function(r){ return r.agreement.unanimous ? "7/7 machines agree" : "disagreement!"; }},
];

function renderSystemResponse(resp){
  if (!resp) return "";
  if (typeof resp === "string"){
    return '<div class="answerbox"><div class="answerlabel">System response</div>' +
      '<div class="answerhead">' + esc(resp) + "</div></div>";
  }
  var html = '<div class="answerbox"><div class="answerlabel">System response</div>' +
    '<div class="answerhead">' + esc(resp.title || "Response ready") + "</div>";
  if (resp.summary){
    html += '<div class="answersummary">' + esc(resp.summary) + "</div>";
  }
  if (resp.headers && resp.rows){
    html += '<div class="scroll"><table><tr>' +
      resp.headers.map(function(h){ return "<th>" + esc(h) + "</th>"; }).join("") +
      "</tr>" + resp.rows.map(function(row){
        return "<tr>" + row.map(function(cell){
          return "<td>" + esc(cell) + "</td>";
        }).join("") + "</tr>";
      }).join("") + "</table></div>";
  }
  if (resp.items){
    html += '<ul class="answeritems">' + resp.items.map(function(item){
      return "<li>" + esc(item) + "</li>";
    }).join("") + "</ul>";
  }
  return html + "</div>";
}

function render(r){
  $("hintcard").hidden = true;
  $("details").hidden = false;
  var pipe = $("pipe");
  pipe.hidden = false;
  pipe.innerHTML = "";
  var vd = $("verdict");
  vd.className = "verdict";
  var delay = REDUCED ? 0 : 150;

  STAGES.forEach(function(st, i){
    var ok = st.ok(r);
    var d = document.createElement("div");
    d.className = "stage " + (ok ? "ok" : "bad");
    d.innerHTML = '<div class="st-name">' + st.name + '</div>' +
      '<div class="st-mark">' + (ok ? "&#10003;" : "&#10007;") + '</div>' +
      '<div class="st-note">' + esc(st.note(r)) + '</div>';
    pipe.appendChild(d);
    setTimeout(function(){ d.classList.add("shown"); }, delay * i);
  });

  setTimeout(function(){
    vd.className = "verdict shown " + (r.accepted ? "acc" : "rej");
    var votes = ["regex","dfa","nfa","cfg","pda","shift_reduce","lr"].map(function(k){
      var y = r.agreement.votes[k];
      var label = k === "shift_reduce" ? "shift-reduce" : (k === "lr" ? "LR" : k);
      return '<span class="vote ' + (y?"y":"n") + '">' + label +
             " " + (y ? "accept" : "reject") + "</span>";
    }).join("");
    if (r.accepted){
      vd.innerHTML = renderSystemResponse(r.response) +
        '<div class="vword">ACCEPTED</div>' +
        '<div class="vmsg">The command was recognized successfully by all 7 machines.</div>' +
        '<div class="votes">' + votes + '</div>';
    } else {
      vd.innerHTML = '<div class="vword">REJECTED</div>' +
        '<div class="vmsg">Reason: <code>' + esc(r.reason) + '</code></div>' +
        '<div class="votes">' + votes + '</div>';
    }
  }, delay * STAGES.length);

  renderLex(r); renderRegex(r); renderDFA(r); renderNFA(r);
  renderCFG(r); renderSteps("d-pda", r.pda.steps); renderSteps("d-sr", r.sr.steps);
  renderLR(r);
}

function renderLex(r){
  var toks = r.tokens.length
    ? r.tokens.map(function(t){
        return '<span class="tok' + (r.unknown.indexOf(t) >= 0 ? " unk" : "") +
               '">' + esc(t) + "</span>"; }).join("")
    : '<span class="kv">(no tokens)</span>';
  $("d-lex").innerHTML =
    '<div class="kv">raw <b>"' + esc(r.raw) + '"</b>' +
    '<span class="arrow">&rarr;</span>normalized <b>"' + esc(r.normalized) + '"</b></div>' +
    '<div style="margin-top:9px">' + toks + "</div>" +
    (r.unknown.length
      ? '<p class="note badword">Lexical error: "' + esc(r.unknown[0]) +
        '" is not in the alphabet &Sigma;, so every machine rejects.</p>'
      : '<p class="note">Every word is a valid token of &Sigma; - ' +
        "the token string is passed to all machines.</p>");
}

function renderRegex(r){
  $("d-rx").innerHTML =
    '<div class="mono" style="font-size:13px;word-break:break-all;color:var(--blue)">' +
    esc(r.regex.pattern) + "</div>" +
    '<p class="note">fullmatch on the normalized string: ' +
    (r.regex.ok ? '<span class="okword">match &#10003;</span>'
                : '<span class="badword">no match &#10007;</span>') + "</p>";
}

var DFA_POS = {
  A:{x:80,y:230}, B:{x:300,y:80}, C:{x:540,y:80},
  D:{x:300,y:230}, E:{x:300,y:330}, F:{x:760,y:230}, X:{x:80,y:430}
};

function showDFATrapTransition(step){
  var e = $("e-trap"), l = $("l-trap");
  if (!e || !l) return;
  var from = DFA_POS[step.from] || DFA_POS.A;
  var trap = DFA_POS.X;
  var d, lx, ly;
  if (step.from === "X"){
    d = "M 80 407 C 28 382 28 478 80 453";
    lx = 18; ly = 432;
  } else if (step.from === "F"){
    d = "M 736 246 C 570 350 280 420 104 430";
    lx = 430; ly = 362;
  } else {
    var midx = (from.x + trap.x) / 2;
    var midy = Math.max(from.y, trap.y) + 44;
    d = "M " + from.x + " " + from.y +
      " C " + midx + " " + midy + " " + midx + " " + midy +
      " " + (trap.x + 24) + " " + trap.y;
    lx = Math.max(36, midx + 8);
    ly = Math.min(454, midy - 8);
  }
  e.setAttribute("d", d);
  e.style.display = "";
  e.classList.add("on");
  e.setAttribute("marker-end","url(#arR)");
  l.textContent = esc(step.token) + " -> X";
  l.setAttribute("x", lx);
  l.setAttribute("y", ly);
  l.style.display = "";
  l.classList.add("on");
}

function renderDFA(r){
  document.querySelectorAll(".n").forEach(function(n){
    n.classList.remove("visited","accepted","dead"); });
  document.querySelectorAll(".e").forEach(function(e){
    e.classList.remove("on"); e.setAttribute("marker-end","url(#ar)"); });
  document.querySelectorAll(".elab").forEach(function(l){ l.classList.remove("on"); });
  if ($("e-trap")) $("e-trap").style.display = "none";
  if ($("l-trap")) $("l-trap").style.display = "none";

  var delay = REDUCED ? 0 : 240;
  $("n-A").classList.add("visited");
  r.dfa.trace.forEach(function(step, i){
    setTimeout(function(){
      var e = $("e-" + step.from + "-" + step.to);
      var l = $("l-" + step.from + "-" + step.to);
      if (e){ e.classList.add("on"); e.setAttribute("marker-end","url(#arY)"); }
      if (l){ l.classList.add("on"); }
      if (!e && step.to === "X"){ showDFATrapTransition(step); }
      var n = $("n-" + step.to);
      if (n){ n.classList.add(step.to === "X" ? "dead" : "visited"); }
      if (i === r.dfa.trace.length - 1 && r.dfa.ok){
        $("n-F").classList.add("accepted");
      }
    }, delay * (i + 1));
  });

  var rows = r.dfa.trace.map(function(s, i){
    var finalAcceptCell = i === r.dfa.trace.length - 1 && r.dfa.ok && s.to === "F";
    var cls = s.to === "X" ? "rej" : (finalAcceptCell ? "acc" : "");
    return "<tr><td>" + (i+1) + "</td><td>" + s.from + "</td><td>" +
      esc(s.token) + '</td><td class="' + cls + '">' + s.to + "</td></tr>";
  }).join("");
  $("d-dfa").innerHTML = r.dfa.trace.length
    ? '<div class="scroll" style="margin-top:10px"><table><tr><th>step</th>' +
      "<th>state</th><th>token</th><th>next</th></tr>" + rows + "</table></div>" +
      '<p class="note">final state <b class="mono">' + r.dfa.final + "</b> " +
      (r.dfa.ok ? '&isin; accept set {F} <span class="okword">&#10003;</span>'
                : '&notin; accept set {F} <span class="badword">&#10007;</span>') + "</p>"
    : '<p class="note">no tokens - the DFA stays in start state A, which is not accepting.</p>';
}

var NFA_EDGE_RULES = [
  {from:"q0", to:"q1", tokens:[null], id:"nfa-e-q0-q1"},
  {from:"q0", to:"q4", tokens:[null], id:"nfa-e-q0-q4"},
  {from:"q0", to:"q6", tokens:[null], id:"nfa-e-q0-q6"},
  {from:"q0", to:"q8", tokens:[null], id:"nfa-e-q0-q8"},
  {from:"q1", to:"q2", tokens:["show"], id:"nfa-e-q1-q2"},
  {from:"q2", to:"q3", tokens:["my"], id:"nfa-e-q2-q3"},
  {from:"q3", to:"q9", tokens:["grades","gpa"], id:"nfa-e-q3-q9"},
  {from:"q4", to:"q5", tokens:["register","drop","search"], id:"nfa-e-q4-q5"},
  {from:"q5", to:"q9", tokens:["course"], id:"nfa-e-q5-q9"},
  {from:"q6", to:"q7", tokens:["open"], id:"nfa-e-q6-q7"},
  {from:"q7", to:"q9", tokens:["timetable","blackboard"], id:"nfa-e-q7-q9"},
  {from:"q8", to:"q9", tokens:["logout"], id:"nfa-e-q8-q9"},
];

function markNFAEdge(id){
  var e = $(id), l = $(id.replace("nfa-e-", "nfa-l-"));
  if (e) e.classList.add("on");
  if (l) l.classList.add("on");
}

function renderNFA(r){
  document.querySelectorAll(".nfa-node").forEach(function(n){
    n.classList.remove("active", "final-active", "blocked");
  });
  document.querySelectorAll(".nfa-edge").forEach(function(e){ e.classList.remove("on"); });
  document.querySelectorAll(".nfa-lab").forEach(function(l){ l.classList.remove("on"); });

  NFA_EDGE_RULES.forEach(function(rule){
    if (rule.tokens[0] === null) markNFAEdge(rule.id);
  });

  for (var i = 1; i < r.nfa.steps.length; i++){
    var prev = r.nfa.steps[i - 1].states || [];
    var curr = r.nfa.steps[i].states || [];
    var tok = r.nfa.steps[i].token;
    NFA_EDGE_RULES.forEach(function(rule){
      if (rule.tokens.indexOf(tok) >= 0 &&
          prev.indexOf(rule.from) >= 0 &&
          curr.indexOf(rule.to) >= 0){
        markNFAEdge(rule.id);
      }
    });
  }

  var last = r.nfa.steps[r.nfa.steps.length - 1].states || [];
  var blocked = !last.length && r.nfa.steps.length > 1;
  var shownStates = blocked ? r.nfa.steps[r.nfa.steps.length - 2].states : last;
  shownStates.forEach(function(s){
    var node = $("nfa-" + s);
    if (node){
      if (blocked) node.classList.add("blocked");
      else node.classList.add(s === "q9" ? "final-active" : "active");
    }
  });
  var html = r.nfa.steps.map(function(s){
    var set = s.states.length
      ? "{" + s.states.join(", ") + "}" : "&empty; (all branches died)";
    var cls = !s.states.length ? "empty"
            : (s.states.indexOf("q9") >= 0 ? "acc" : "");
    return '<div class="nfastep"><span class="nfatok">' +
      (s.token === null ? "&epsilon;-closure" : "read " + esc(s.token)) +
      '</span><span class="nset ' + cls + '">' + set + "</span></div>";
  }).join("");
  var failNote = "";
  if (blocked){
    var badStep = r.nfa.steps[r.nfa.steps.length - 1];
    var prevStep = r.nfa.steps[r.nfa.steps.length - 2];
    failNote = ' No transition for <span class="badword">' + esc(badStep.token) +
      '</span> from {' + esc(prevStep.states.join(", ")) + '}.';
  }
  $("d-nfa").innerHTML = html +
    '<p class="note">The NFA starts at q0, splits by &epsilon;-moves into four branches, ' +
    'and accepts only if one branch reaches q9. ' +
    (r.nfa.ok ? '<span class="okword">q9 reached &#10003;</span>'
              : '<span class="badword">q9 not reached at the end &#10007;</span>') +
    failNote + "</p>";
}

function treeHTML(node){
  var box = '<span class="tn' + (node.terminal ? " term" : "") + '">' +
            esc(node.label) + "</span>";
  if (!node.children || !node.children.length) return "<li>" + box + "</li>";
  return "<li>" + box + "<ul>" +
    node.children.map(treeHTML).join("") + "</ul></li>";
}

function renderCFG(r){
  var html = "";
  if (r.cfg.derivation && r.cfg.derivation.length > 1){
    html += '<div class="deriv">' +
      r.cfg.derivation.map(esc).join('<span class="da">&rArr;</span>') + "</div>";
  }
  if (r.cfg.ok){
    html += '<div class="ptree"><ul>' + treeHTML(r.cfg.tree) + "</ul></div>";
  } else {
    html += '<p class="note badword">Syntax error: ' + esc(r.cfg.error) + "</p>";
  }
  $("d-cfg").innerHTML = html;
}

function renderSteps(where, steps){
  var rows = steps.map(function(s, i){
    var act = esc(s.action);
    var cls = s.action.indexOf("accept") === 0 ? "acc"
            : s.action.indexOf("reject") === 0 ? "rej" : "";
    return "<tr><td>" + i + "</td><td>" +
      (s.stack.length ? esc(s.stack.join(" ")) : "&empty;") + "</td><td>" +
      (s.input.length ? esc(s.input.join(" ")) : "&empty;") +
      '</td><td class="' + cls + '">' + act + "</td></tr>";
  }).join("");
  $(where).innerHTML =
    '<div class="scroll"><table><tr><th>#</th><th>stack (top first)</th>' +
    "<th>remaining input</th><th>action</th></tr>" + rows + "</table></div>";
}

function renderLR(r){
  var rows = r.lr.steps.map(function(s, i){
    var act = esc(s.action);
    var cls = s.action.indexOf("accept") === 0 ? "acc"
            : s.action.indexOf("reject") === 0 ? "rej"
            : s.action.indexOf("shift") === 0 ? "sh"
            : s.action.indexOf("reduce") === 0 ? "re" : "";
    return "<tr><td>" + i + "</td><td>" +
      esc(s.states.join(" ")) + "</td><td>" +
      (s.symbols.length ? esc(s.symbols.join(" ")) : "&empty;") + "</td><td>" +
      esc(s.input.join(" ")) +
      '</td><td class="' + cls + '">' + act + "</td></tr>";
  }).join("");
  $("d-lr").innerHTML =
    '<p class="note" style="margin:0 0 8px">The parser is driven purely by table lookups: ' +
    '<span class="sh mono">shift</span> pushes a state, ' +
    '<span class="re mono">reduce</span> pops a rule&rsquo;s right-hand side and follows GOTO, ' +
    '<span class="okword mono">accept</span> on $ at the augmented start. ' +
    'The full ACTION/GOTO table and item sets are in the Formal machines tab.</p>' +
    '<div class="scroll"><table><tr><th>#</th><th>state stack</th>' +
    "<th>symbol stack</th><th>remaining input</th><th>action (ACTION/GOTO)</th></tr>" +
    rows + "</table></div>";
}

/* ------------------------------ tests ------------------------------ */
var testsRan = false;
$("runtests").addEventListener("click", runTests);
function runTests(){
  testsRan = true;
  $("testsum").textContent = "running...";
  fetch("/api/tests").then(function(r){ return r.json(); }).then(function(d){
    $("testsum").innerHTML = "<b>" + d.passed + "/" + d.total +
      " passed</b> &middot; " + d.unanimous + "/" + d.total +
      " unanimous across all 7 recognizers &middot; language audit " +
      (d.audit_ok ? '<span class="okword">OK</span>'
                  : '<span class="badword">FAILED</span>') +
      " &middot; TM suite " + d.tm_passed + "/" + d.tm_total;
    var rows = d.results.map(function(t){
      return "<tr" + (t.passed ? "" : ' class="hl"') + "><td>" + t.n + "</td><td>" +
        esc(t.category) + '</td><td>"' + esc(t.input) + '"</td><td>' + t.expected +
        '</td><td class="' + (t.actual==="accept" ? "acc" : "rej") + '">' + t.actual +
        "</td><td>" + (t.unanimous ? "7/7" : "!!") + "</td><td>" + esc(t.reason) +
        '</td><td class="' + (t.passed ? "acc" : "rej") + '">' +
        (t.passed ? "PASS" : "FAIL") + "</td></tr>";
    }).join("");
    var tt = $("testtable");
    tt.hidden = false;
    tt.innerHTML = "<table><tr><th>#</th><th>category</th><th>input</th>" +
      "<th>expected</th><th>actual</th><th>agree</th><th>reason</th>" +
      "<th>result</th></tr>" + rows + "</table>";
    var tmRows = d.tm_results.map(function(t){
      return "<tr" + (t.passed ? "" : ' class="hl"') + "><td>" + t.n + "</td><td>" +
        esc(t.machine) + "</td><td>" + esc(t.category) + '</td><td>"' +
        esc(t.input) + '"</td><td>' + esc(t.projected) + "</td><td>" +
        t.expected + '</td><td class="' + (t.actual==="accept" ? "acc" : "rej") +
        '">' + t.actual + "</td><td>" + t.steps + "</td><td>" + esc(t.reason) +
        '</td><td class="' + (t.passed ? "acc" : "rej") + '">' +
        (t.passed ? "PASS" : "FAIL") + "</td></tr>";
    }).join("");
    var tm = $("tmtesttable");
    tm.hidden = false;
    tm.innerHTML = '<div class="tmtestlabel">Turing-machine suite: ' +
      d.tm_passed + "/" + d.tm_total + " passed</div>" +
      "<table><tr><th>#</th><th>machine</th><th>category</th><th>input</th>" +
      "<th>projected tape</th><th>expected</th><th>actual</th><th>steps</th>" +
      "<th>reason</th><th>result</th></tr>" + tmRows + "</table>";
  });
}

/* ------------------- formal machines + design tabs ----------------- */
var machineData = null;
function withMachines(cb){
  if (machineData){ cb(machineData); return; }
  fetch("/api/machines").then(function(r){ return r.json(); }).then(function(m){
    machineData = m; cb(m);
  });
}
var machLoaded = false;
function loadMachines(){
  if (machLoaded) return;
  machLoaded = true;
  withMachines(function(m){ buildMachines(m); buildDesign(m); });
}

function buildMachines(m){
  var w = [];
  w.push('<div class="card"><h3 class="cardtitle">Language L (8 commands)</h3><div>' +
    m.language.map(function(c){ return '<span class="tok">' + esc(c) + "</span>"; }).join("") +
    '</div><p class="note">Token alphabet: &Sigma; = { ' +
    m.sigma.map(esc).join(", ") + ' } - the 12 tokens produced by the lexical analyzer. ' +
    'Every recognizer below consumes the same token sequence.</p></div>');

  w.push('<div class="card"><h3 class="cardtitle">Regular expression</h3>' +
    '<div class="mono" style="color:var(--blue);word-break:break-all">' +
    esc(m.regex) + "</div>" +
    '<p class="note">Used with fullmatch: the whole normalized string must match.</p></div>');

  var dt = m.dfa.table.map(function(row){
    return "<tr><td><b>" + row.state + "</b></td>" + m.dfa.alphabet.map(function(t){
      var v = row.moves[t];
      return "<td class=" + (v==="X" ? "rej" : (v==="F" ? "acc" : "")) + ">" + v + "</td>";
    }).join("") + "</tr>";
  }).join("");
  var meanings = m.dfa.states.map(function(s){
    return '<div class="kv"><b>' + s + "</b> : " + esc(m.dfa.meanings[s]) + "</div>";
  }).join("");
  w.push('<div class="card"><h3 class="cardtitle">DFA - M = (Q, &Sigma;, &delta;, ' +
    m.dfa.start + ", {" + m.dfa.accept.join(",") + "})</h3>" + meanings +
    '<div class="scroll" style="margin-top:10px"><table><tr><th>&delta;</th>' +
    m.dfa.alphabet.map(function(t){ return "<th>" + esc(t) + "</th>"; }).join("") +
    "</tr>" + dt + "</table></div>" +
    '<p class="note">Deterministic: exactly one next state for every (state, token) pair; missing moves go to the trap X.</p></div>');

  var nt = m.nfa.table.map(function(row){
    return "<tr><td><b>" + row.state + "</b></td>" + m.nfa.symbols.map(function(t){
      return "<td>" + esc(row.moves[t]) + "</td>";
    }).join("") + "</tr>";
  }).join("");
  w.push('<div class="card"><h3 class="cardtitle">NFA - N = (Q, &Sigma;, &delta;, ' +
    m.nfa.start + ", {" + m.nfa.accept.join(",") + "})</h3>" +
    '<div class="scroll"><table><tr><th>&delta;</th>' +
    m.nfa.symbols.map(function(t){
      return "<th>" + (t === "eps" ? "&epsilon;" : esc(t)) + "</th>"; }).join("") +
    "</tr>" + nt + "</table></div>" +
    '<p class="note">Nondeterministic: from q0 the machine takes &epsilon;-moves into four branches at once and "guesses" the command family. The subset construction on this NFA yields the DFA above, so both recognize the same language.</p></div>');

  w.push('<div class="card"><h3 class="cardtitle">Context-free grammar G = (V, &Sigma;, R, S)</h3>' +
    '<div class="mono" style="line-height:1.9;font-size:13px">' +
    m.grammar.map(esc).join("<br>") + "</div>" +
    '<p class="note">LL(1): the first token always decides the production, so the top-down parser never backtracks.</p></div>');

  var pt = m.pda.map(function(t){
    return "<tr><td>" + esc(t.read) + "</td><td>" + esc(t.pop) + "</td><td>" +
      esc(t.push) + "</td><td>" + esc(t.kind) + "</td></tr>";
  }).join("");
  w.push('<div class="card"><h3 class="cardtitle">PDA (built from the CFG)</h3>' +
    '<p class="note" style="margin:0 0 10px">Single state p; start stack = S; accept on empty stack with all input read. Expand rules pop a non-terminal and push its right-hand side; match rules pop a terminal while reading the same token.</p>' +
    '<div class="scroll"><table><tr><th>read</th><th>pop</th><th>push</th>' +
    "<th>meaning</th></tr>" + pt + "</table></div></div>");

  /* ---- LR: productions, item sets, ACTION/GOTO table ---- */
  var lt = m.lr.table;
  var prods = lt.productions.map(function(p){
    return '<div class="mono" style="font-size:12.5px">' + esc(p) + "</div>";
  }).join("");
  var isets = m.lr.item_sets.map(function(s){
    var items = s.items.map(function(it){
      return '<div class="isitem">' +
        esc(it).replace(" . ", ' <span class="dot">&bull;</span> ')
               .replace(/ \.$/, ' <span class="dot">&bull;</span>') + "</div>";
    }).join("");
    return '<div class="iset"><div class="ishead">state ' + s.state + "</div>" + items + "</div>";
  }).join("");
  var head2 = "<tr><th rowspan=2>state</th><th class='grp' colspan=" + lt.terminals.length +
    ">ACTION</th><th class='grp' colspan=" + lt.nonterminals.length + ">GOTO</th></tr>";
  head2 += "<tr>" + lt.terminals.map(function(t){
      return "<th>" + (t === "$" ? "$" : esc(t)) + "</th>"; }).join("") +
    lt.nonterminals.map(function(n){ return "<th>" + esc(n) + "</th>"; }).join("") + "</tr>";
  var body = lt.rows.map(function(row){
    var cells = lt.terminals.map(function(t){
      var v = row.action[t];
      var cls = v.indexOf("s")===0 ? "sh" : v.indexOf("r")===0 ? "re" : v==="acc" ? "acc" : "";
      return '<td class="' + cls + '">' + esc(v) + "</td>";
    }).join("");
    var g = lt.nonterminals.map(function(n){
      var v = row.goto[n];
      return '<td class="' + (v ? "go" : "") + '">' + esc(v) + "</td>";
    }).join("");
    return "<tr><td><b>" + row.state + "</b></td>" + cells + g + "</tr>";
  }).join("");
  w.push('<div class="card"><h3 class="cardtitle">LR parser - SLR(1)' +
    '<span class="tag">table-driven</span></h3>' +
    '<p class="note" style="margin:0 0 10px">The grammar is augmented with ' +
    'S&rsquo; &rarr; S, then ' + lt.num_states + ' LR(0) item sets are built and the ' +
    'ACTION/GOTO tables are filled using FOLLOW sets. Conflicts: <b class="' +
    (lt.conflicts === 0 ? "okword" : "badword") + '">' + lt.conflicts +
    '</b> - the grammar is SLR(1). Cells: <span class="sh">s<i>n</i></span> shift to state n, ' +
    '<span class="re">r<i>n</i></span> reduce by rule n, <span class="okword">acc</span> accept.</p>' +
    '<div class="mono" style="font-size:12.5px;margin-bottom:10px">' + prods + "</div>" +
    '<div class="scroll"><table>' + head2 + body + "</table></div>" +
    '<h3 class="cardtitle" style="margin:16px 0 8px">LR(0) item sets (parser states)</h3>' +
    '<div class="isets">' + isets + "</div></div>");

  var ct = m.complexity.map(function(row){
    return "<tr><td>" + esc(row[0]) + '</td><td class="yel">' + esc(row[1]) +
      "</td><td>" + esc(row[2]) + "</td></tr>";
  }).join("");
  w.push('<div class="card"><h3 class="cardtitle">Complexity comparison</h3>' +
    '<div class="scroll"><table><tr><th>component</th><th>time</th>' +
    "<th>why</th></tr>" + ct + "</table></div>" +
    '<p class="note">n = number of tokens in the input command.</p></div>');

  $("machwrap").className = "";
  $("machwrap").innerHTML = w.join("");
}

function buildDesign(m){
  /* Static design diagrams are already in the HTML. */
}

/* --------------------------- turing machines ------------------------ */
var tmFrames = [], tmPos = 0, tmTimer = null, tmAccepted = false;
var tmLoaded = false, tmCatalog = [], currentTM = "parentheses";

function loadTM(){
  if (tmLoaded) return;
  tmLoaded = true;
  withMachines(function(m){
    tmCatalog = m.tm_catalog;
    var pick = $("tmpick");
    pick.innerHTML = "";
    tmCatalog.forEach(function(mc){
      var b = document.createElement("button");
      b.textContent = mc.name;
      b.addEventListener("click", function(){ selectTM(mc.id); });
      pick.appendChild(b);
    });
    selectTM(tmCatalog[0].id);
  });
}

function tmSpec(id){
  for (var i = 0; i < tmCatalog.length; i++){
    if (tmCatalog[i].id === id) return tmCatalog[i];
  }
  return tmCatalog[0];
}

function selectTM(id){
  currentTM = id;
  var spec = tmSpec(id);
  Array.prototype.forEach.call($("tmpick").children, function(b){
    b.classList.toggle("on", b.textContent === spec.name);
  });
  $("tmdesc").innerHTML = esc(spec.desc) +
    ' <span class="abc">tape alphabet: ' + esc(spec.alphabet) + "</span>";
  var ch = $("tmchips");
  ch.innerHTML = '<span class="chiplabel">try</span>';
  spec.examples.forEach(function(x){
    var b = document.createElement("button");
    b.className = "chip"; b.textContent = x;
    b.addEventListener("click", function(){ $("tmin").value = x; tmStart(); });
    ch.appendChild(b);
  });
  $("tmin").value = spec.examples[0];
  $("tmreadout").innerHTML = 'Projected tape appears here after the machine runs.';
  var tmt = spec.table.map(function(r){
    return "<tr><td>" + r.state + "</td><td>" + esc(r.read) + "</td><td>" +
      esc(r.write) + "</td><td>" + r.move + "</td><td>" + r.next + "</td></tr>";
  }).join("");
  $("tmtable").innerHTML = "<table><tr><th>state</th><th>read</th>" +
    "<th>write</th><th>move</th><th>next</th></tr>" + tmt + "</table>";
  tmStop(); tmFrames = []; tmPos = 0;
  $("tape").innerHTML = ""; $("tmstate").innerHTML = "";
  $("tmctl").hidden = true; $("tmverdict").className = "verdict";
}

$("tmrun").addEventListener("click", tmStart);
$("tmin").addEventListener("keydown", function(e){ if (e.key === "Enter") tmStart(); });
$("tmplay").addEventListener("click", function(){
  if (tmTimer){ tmStop(); } else { tmPlay(); }
});
$("tmstep").addEventListener("click", function(){ tmStop(); tmShow(tmPos + 1); });
$("tmreset").addEventListener("click", function(){ tmStop(); tmShow(0); tmPlay(); });

function tmStart(){
  post("/api/tm", {input: $("tmin").value, machine: currentTM}).then(function(d){
    tmFrames = d.frames; tmAccepted = d.accepted;
    $("tmreadout").innerHTML = "projected tape " +
      '<span class="proj">' + esc(d.projected.length ? d.projected.join("") : "_") +
      '</span><span class="count">' + d.steps + " transition" +
      (d.steps === 1 ? "" : "s") + "</span>";
    $("tmctl").hidden = false;
    $("tmverdict").className = "verdict";
    tmShow(0);
    tmPlay();
  });
}
function tmPlay(){
  if (REDUCED){ tmShow(tmFrames.length - 1); return; }
  tmStop();
  $("tmplay").textContent = "Pause";
  tmTimer = setInterval(function(){
    if (tmPos >= tmFrames.length - 1){ tmStop(); return; }
    tmShow(tmPos + 1);
  }, 240);
}
function tmStop(){
  if (tmTimer){ clearInterval(tmTimer); tmTimer = null; }
  $("tmplay").textContent = "Play";
}
function tmShow(i){
  if (!tmFrames.length) return;
  tmPos = Math.max(0, Math.min(i, tmFrames.length - 1));
  var f = tmFrames[tmPos];
  $("tape").innerHTML = f.tape.map(function(c, idx){
    return '<div class="cell' + (idx === f.head ? " head" : "") + '">' +
      esc(c) + "</div>";
  }).join("");
  $("tmstate").innerHTML = "state <b>" + f.state + "</b> &middot; step " +
    tmPos + "/" + (tmFrames.length - 1) + ' &middot; <span class="kv">' +
    esc(f.action) + "</span>";
  if (tmPos === tmFrames.length - 1){
    var v = $("tmverdict");
    var spec = tmSpec(currentTM);
    v.className = "verdict shown " + (tmAccepted ? "acc" : "rej");
    v.innerHTML = '<div class="vword">' +
      (tmAccepted ? "ACCEPTED - " + esc(spec.accept_msg)
                  : "REJECTED - " + esc(spec.reject_msg)) + "</div>" +
      '<div class="vmsg">Machine: <code>' + esc(spec.name) + "</code></div>";
  } else {
    $("tmverdict").className = "verdict";
  }
}
</script>
</body>
</html>
'''


# ---------------------------------------------------------------------------
# HTTP server (standard library only)
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "TOCAssistant/1.0"

    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj), "application/json")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, HTML, "text/html")
        elif self.path == "/api/machines":
            self._json(machines_info())
        elif self.path == "/api/tests":
            results, passed, unanimous = engine.run_tests()
            audit_ok, _ = engine.consistency_audit()
            tm_results, tm_passed, tm_total = engine.run_tm_tests()
            self._json({"results": results, "passed": passed,
                        "total": len(results), "unanimous": unanimous,
                        "audit_ok": audit_ok,
                        "tm_results": tm_results, "tm_passed": tm_passed,
                        "tm_total": tm_total})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, TypeError):
            self._json({"error": "bad request"}, 400)
            return
        if self.path == "/api/check":
            self._json(engine.full_check(str(payload.get("command", ""))))
        elif self.path == "/api/tm":
            self._json(engine.tm_details(
                str(payload.get("input", "")),
                str(payload.get("machine", "parentheses"))))
        else:
            self._json({"error": "not found"}, 404)

    def log_message(self, *args):        # keep the console clean
        pass


def main():
    host = "127.0.0.1"
    server = None
    port = 8002
    for candidate in range(8002, 8013):
        try:
            server = ThreadingHTTPServer((host, candidate), Handler)
            port = candidate
            break
        except OSError:
            continue
    if server is None:
        print("Could not find a free port between 8002 and 8012.")
        return

    url = "http://%s:%d" % (host, port)
    print("=" * 60)
    print(" CSC 304 - Rule-Based Academic Assistant")
    print(" Serving the Rule-Based Academic Assistant at:  %s" % url)
    print(" (Press Ctrl+C to stop)")
    print("=" * 60)
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Goodbye!")
        server.server_close()


if __name__ == "__main__":
    main()
