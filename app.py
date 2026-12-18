"""PocketTrack. Run python app.py to open the local dashboard, or python app.py --evaluate."""
import csv
import json
import math
import re
import sys
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

with Path(__file__).with_name("expenses.csv").open(encoding="utf-8") as source:
    rows = list(csv.DictReader(source))

# Multinomial naive Bayes. Count word occurrences separately for each class.
categories = list(dict.fromkeys(r["category"] for r in rows))
words = {label: Counter() for label in categories}
counts = Counter()


STOP_WORDS = set(
    "a an and at by for from in is my of on or the to with i paid spent got "
    "bought buy me rs inr rupees expenses new today yesterday morning evening".split()
)
SPELLINGS = {
    "cloth": "clothes", "clothes": "clothes", "cloths": "clothes",
    "clouthes": "clothes", "clothings": "clothing", "shoping": "shopping",
    "travelling": "travel", "traveling": "travel", "travell": "travel",
    "traval": "travel", "travle": "travel", "travels": "travel",
    "luch": "lunch", "lanch": "lunch", "lunche": "lunch", "lunchh": "lunch",
    "eats": "eat", "eating": "eat", "ate": "eat", "eatin": "eat",
}


def tokens(description):
    text = re.sub(r"\bwi[\s-]?fi\b", "wifi", description.lower())
    return [SPELLINGS.get(w, w) for w in re.findall(r"[a-z]+", text)
            if w not in STOP_WORDS]


for row in rows:
    if row["split"] == "train":
        label = row["category"]
        counts[label] += 1
        words[label].update(tokens(row["description"]))

vocabulary = set().union(*words.values())


def predict(description):
    known = [w for w in tokens(description) if w in vocabulary]
    if not known:
        return "Other"
    # Use log probabilities and add-one smoothing for unseen word/class pairs.
    scores = {}
    for label, freq in words.items():
        denominator = sum(freq.values()) + len(vocabulary)
        scores[label] = math.log(counts[label] / sum(counts.values())) + sum(
            math.log((freq[w] + 1) / denominator) for w in known
        )
    return max(scores, key=scores.get)


def evaluate():
    test = [r for r in rows if r["split"] == "test"]
    correct = 0
    for row in test:
        result = predict(row["description"])
        if result == row["category"]:
            correct += 1
        else:
            print(row["description"], "expected", row["category"], "got", result)
    print(f"{correct}/{len(test)} correct ({correct / len(test):.2%})")


PAGE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PocketTrack · Weekly expenses</title>
<style>
:root{color-scheme:dark;--paper:#0f1011;--line:#303133;--ash:#aaa;--serif:"Lyon Display","Times New Roman",serif;--mono:"Roboto Mono",Consolas,monospace}
*{box-sizing:border-box;scrollbar-width:none}
*::-webkit-scrollbar{display:none;width:0;height:0}
body{margin:0;background:var(--paper);color:#f5f5f7;font:15px/1.45 "Suisse Int'l",Inter,Arial,sans-serif;font-variant-numeric:tabular-nums}
button,input,select{font:inherit;color:inherit}button,select{cursor:pointer}
button{background:none;border:0;padding:0;display:inline-flex;align-items:center;justify-content:center;gap:8px}
button:disabled{opacity:.32;cursor:default}:focus-visible{outline:2px solid white;outline-offset:3px}
svg{vertical-align:middle;flex-shrink:0}header{border-bottom:1px solid var(--line)}
.wrap{width:min(1160px,91%);margin:auto}.bar,.between,.row,.brand{display:flex;align-items:center;gap:12px}.bar,.between{justify-content:space-between}
.bar{min-height:78px}.brand{text-decoration:none;border-radius:5px;font:normal 30px/1 var(--serif);letter-spacing:-1.2px;gap:8px;color:white}
.btn,.primary,.dateNav{padding:10px 16px;border-radius:8px;font-size:14px;border:1px solid #515253;background:transparent}
.btn:hover,.square:hover{background:#353638}
.primary{background:white;color:black;border:none;min-height:46px;padding:12px 18px;font-size:16px;gap:14px}
.primary:hover{background:#dedede}.square{width:32px;height:32px;border-radius:8px}
#banner,.micro,label,.tag,#ratio,.name small,.legendRow small{font:400 11px/1.4 var(--mono);text-transform:uppercase;letter-spacing:.055em;color:#b9b9ba}
#banner{border:1px solid #ffffff30;padding:6px 11px;border-radius:99px;background:#ffffff0d}
h1,h2,p{margin:0}h2{font:normal clamp(28px,2.6vw,36px)/1.07 var(--serif);letter-spacing:-.04em}
p,small,.muted{color:#aaa}
.dateNav{padding:4px 6px;gap:10px;background:#ffffff06;border-color:#ffffff1f}.dateNav i{color:#cacaca}
.top{display:grid;grid-template-columns:1fr 1.1fr;gap:32px 7%;margin:38px 0}
.allowance{min-width:0;display:flex;flex-direction:column;justify-content:center}
#balanceLabel{color:#cacaca;font:400 12px var(--mono);letter-spacing:.1em;text-transform:uppercase}
#editBudget{color:#cacaca;font-size:14px}#editBudget:hover,.link:hover{color:white;text-decoration:underline}
#daily{font:normal clamp(66px,7.4vw,96px)/.96 var(--serif);letter-spacing:-.05em;margin:14px 0 8px;overflow-wrap:anywhere}
#daily.long{font-size:clamp(36px,4.4vw,58px)}
#remaining{font-size:17px;color:#aaa;min-height:25px}
#balance{color:#f5f5f7}.track{height:6px;border-radius:8px;background:#3f4041;margin:34px 0 13px;overflow:hidden}
.fill{height:100%;border-radius:inherit;transition:width .25s}
.summaryLine{color:#cacaca;font-size:14px;flex-wrap:wrap;gap:6px}
#add{grid-column:1/-1;background:#1f2022;border-radius:16px;padding:21px 24px 24px;display:grid;align-items:end;grid-template-columns:2.2fr 1fr 1fr auto;gap:16px}
label{display:block;min-width:0}.tag{gap:5px;letter-spacing:0;color:#cacaca}
input,select{display:block;margin-top:8px;padding:0 13px;height:46px;width:100%;min-width:0;border:1px solid #414244;border-radius:8px;font:15px Arial,sans-serif;background:#090a0b;color:white}
input:focus,select:focus{outline:1px solid #cacaca;outline-offset:1px}
.error{color:#fff;font-size:14px;grid-column:1/-1;grid-row:2}
.grid{display:grid;grid-template-columns:1.36fr 1fr;gap:7%}
.ledger,.breakdown{min-width:0}.link{color:#ccc;font-size:14px}
#entries{margin-top:14px}.entry{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(74px,auto) 30px;gap:16px;padding:13px 0;border-bottom:1px solid var(--line)}
.entry .name{min-width:0;overflow-wrap:anywhere}.name small{display:block;margin-top:4px;color:#aaa}.name b{font-weight:400;font-size:16px}
.entry>strong{text-align:right;font:400 15px var(--mono)}.entry select{font-size:13px;height:34px;margin:0;background:#ffffff09;color:#ddd;border-color:#393a3b;width:106px;padding:0 9px}
option{background:#151617}
.icon{width:41px;height:41px;display:grid;place-items:center;border-radius:50%;background:#292a2b;color:#ddd;flex-shrink:0}
#total{font:400 18px var(--mono);letter-spacing:-.03em}
#ring{height:17px;display:flex;gap:3px;overflow:hidden;margin:26px 0 17px}
#ring span{min-width:2px;border-radius:4px}.legendRow{width:100%;padding:9px 8px;border-radius:8px;font-size:15px}
.legendRow:hover,.legendRow[aria-pressed=true]{background:#2e2e2e}
.legendRow[aria-pressed=true]{box-shadow:inset 2px 0 white}
.legendRow b{font:400 15px var(--mono);min-width:74px;text-align:right}.legendRow small{font-size:13px}.dot{width:11px;height:11px;border-radius:3px}
.empty{text-align:center;padding:45px 0;color:#aaa;line-height:1.8}.empty .icon{margin:0 auto 10px}
footer{font-size:13px;color:#aaa;padding:28px 0 38px}
dialog{border:1px solid #444;background:#202122;border-radius:20px;padding:28px;width:min(430px,92%);color:inherit}
dialog::backdrop{background:#000a}dialog form,.fields{display:grid;gap:16px;margin-top:18px}.fields{grid-template-columns:1fr 1fr}dialog p{font-size:14px}
#notice{position:fixed;bottom:22px;left:50%;transform:translateX(-50%);background:white;color:black;padding:13px 19px;border-radius:10px;max-width:94%;width:max-content;z-index:3}
#clear{margin-top:10px}#today{margin-left:auto}
[hidden]{display:none!important}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media(max-width:1050px){
.wrap{width:93%}.top,.grid{column-gap:4%}
#add{padding:18px;gap:10px;grid-template-columns:1.9fr 1fr 1fr auto}
#banner,.tag i{display:none}.entry{gap:7px}.primary{padding-inline:12px}
}
@media(max-width:880px){
.top{grid-template-columns:1fr 1fr;margin:28px 0}.grid{grid-template-columns:1fr;gap:32px}
#add{grid-template-columns:1fr 1fr;gap:16px}.error{grid-row:3}.brand{font-size:25px}.bar .row{gap:6px}
.bar .btn{padding:9px}.dateNav{font-size:13px}#export span{display:none}
}
@media(max-width:730px){
.wrap{width:min(92%,560px)}.bar{flex-wrap:wrap;padding:16px 0}.brand svg{width:29px}
.dateNav{order:3;width:100%;justify-content:space-between;padding-block:2px}.dateNav i{display:none}
.top{grid-template-columns:minmax(0,1fr);gap:23px;margin:24px 0 32px}
#daily{font-size:72px}.track{margin-top:23px}
#add{grid-row:2;padding:16px;gap:13px;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr)}
#add label:first-child,#save{grid-column:1/-1}.tag,label{font-size:10px}
input,select{font-size:14px;padding-inline:9px;height:44px}
#remaining{font-size:16px}.summaryLine{font-size:13px}.entry .name.row{gap:9px}.name b{font-size:14px}
footer{flex-wrap:wrap}#total{font-size:16px}
}
@media(max-width:475px){
.entry{grid-template-columns:minmax(0,1fr) auto 30px;gap:5px 8px}
.entry .name.row{grid-column:1;grid-row:1/3}.entry>strong{grid-column:2;grid-row:1}.entry select{height:29px;width:90px;grid-row:2;grid-column:2;font-size:12px}
.entry button{grid-row:1/3;grid-column:3}.icon{width:36px;height:36px}
#add label:first-child .between{flex-wrap:wrap;gap:3px 8px}.tag{letter-spacing:0}
}
.dailyChart {
  container-type:inline-size;
  color:#100f1c;
  background:#d1c9ff;
  box-sizing:border-box;
  padding:24px clamp(15px,3vw,30px);
  border-radius:30px;
  min-width:0;
  min-height:255px;
  display:flex;
  flex-direction:column;
  justify-content:space-between;
  gap:15px;
}
.dailyChart .dcHead {
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap:6px 10px;
  flex-wrap:wrap;
}
.dailyChart #dailyTitle {
  margin:0;
  font:400 clamp(26px,7cqw,38px)/1 var(--serif);
  letter-spacing:-.035em;
  color:inherit;
}
.dailyChart #dailyReadout, .dailyChart .dcDay {
  font:500 11px/1.35 var(--mono);
  text-transform:uppercase;
  letter-spacing:.02em;
  color:#393462;
}
.dailyChart #dailyReadout {font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.dailyChart #dailyBars {
  display:grid;
  grid-template-columns:repeat(7,minmax(0,1fr));
  flex:1;
  min-height:145px;
  align-items:stretch;
}
.dailyChart .dcBar {
  border:0;
  padding:0;
  margin:0;
  min-width:0;
  display:grid;
  grid-template-columns:minmax(0,1fr);
  grid-template-rows:1fr auto;
  justify-content:stretch;
  text-align:center;
  gap:10px;
  justify-items:stretch;
  align-items:stretch;
  color:inherit;
  background:none;
  cursor:pointer;
  border-radius:6px;
}
.dailyChart .dcBar:focus-visible {outline:2px solid #24213a;outline-offset:1px}
.dailyChart .dcPlot {
  display:flex;
  align-items:center;
  justify-content:flex-end;
  flex-direction:column;
  border-bottom:1px solid #a39ad9;
  position:relative;
}
.dailyChart .dcAmount {
  font:500 clamp(10px,2.45cqw,12px)/1.3 var(--mono);
  font-variant-numeric:tabular-nums;
  letter-spacing:-.02em;
  margin-bottom:7px;
  white-space:nowrap;
}
.dailyChart .dcFill {
  height:calc((100% - 27px)*var(--ratio));
  min-height:3px;
  width:64%;
  max-width:49px;
  border-radius:7px 7px 0 0;
  background:#847dff;
  transition:background-color .2s ease;
}
.dailyChart .dcBar[data-empty] .dcFill {background:#a39ad9}
.dailyChart .dcBar[data-peak] .dcFill {background:#17152a}
.dailyChart .dcBar:hover .dcFill,.dailyChart .dcBar[aria-pressed=true] .dcFill {background:#4b49aa}
.dailyChart .dcBar[aria-pressed=true] .dcDay {text-decoration:underline;text-underline-offset:4px}
.dailyChart .dcBar[data-peak] .dcDay {font-weight:700;color:#100f1c}
@container (max-width:355px) {
  .dailyChart .dcHead {flex-direction:column;align-items:flex-start}
  .dailyChart .dcDay {font-size:10px}
  .dailyChart .dcFill {border-radius:4px 4px 0 0}
}
@media(prefers-reduced-motion:reduce) {
  .dailyChart .dcFill {transition:none}
}

.dateNav{position:relative;gap:3px}
#weekToggle{padding:7px 10px;border-radius:6px;gap:8px}
#weekToggle:hover,#weekToggle[aria-expanded=true],#explain:hover,#explain[aria-expanded=true]{background:#ffffff19}
#weekToggle::after{content:"";width:6px;height:6px;border:solid #cacaca;border-width:0 1.5px 1.5px 0;transform:rotate(45deg);margin:-4px 2px 0 3px}
.panel{position:absolute;z-index:20;top:calc(100% + 10px);padding:12px;border:1px solid #444;background:#1c1d1f;color:#f5f5f7;border-radius:16px;font:14px/1.45 Arial,sans-serif;text-align:left}
#weekBox{width:min(348px,91vw);left:50%;transform:translateX(-50%);max-height:68vh;overflow:auto}
#weekList button{border-radius:8px;display:flex;width:100%;padding:11px 10px;justify-content:space-between;font-size:14px}
#weekList button:hover{background:#343538}
#weekList button[aria-current=true]{background:white;color:#111}
#weekList button[aria-current=true] small{color:#444}
#weekBox label{margin:10px 6px 4px;border-top:1px solid #3f4041;padding-top:14px}
#weekBox input{height:38px;background:#121314}
#weekBox .micro{margin:4px 10px 8px}
.allowance{position:relative}
#explain{width:22px;height:22px;border-radius:50%;border:1px solid #777;color:#ccc;font-size:13px}
#math{padding:18px;top:36px;left:0;width:min(100%,370px)}
#math p{margin-top:9px;color:#cacaca}
#math strong{font-size:16px;font-weight:500}
.entry select{width:121px}
@media(max-width:475px){.entry select{width:110px}.tag{font-size:10px}#weekToggle{padding-inline:5px}.dateNav{padding-inline:2px}}
select:hover,#weekToggle:hover{border-color:#828387}
#weekToggle[aria-expanded=true]::after{transform:rotate(225deg);margin-top:3px}
#weekList button{gap:9px;text-align:left;font-variant-numeric:tabular-nums}
#weekList button small{margin-left:auto;font:13px var(--mono)}
#weekList button::before{content:"";width:12px;flex:none}
#weekList button[aria-current=true]::before{content:"✓"}
#weekBox .micro{display:flex;justify-content:space-between}
#weekBox .micro::after{content:"Spent"}
@supports (appearance:base-select){
 select,select::picker(select){appearance:base-select}
 select,.entry select{display:flex;align-items:center;justify-content:space-between;gap:5px;text-transform:none;letter-spacing:normal}
 select::picker-icon{content:"";width:6px;height:6px;flex:none;border:solid #ccc;border-width:0 1.5px 1.5px 0;transform:rotate(45deg);margin:-3px 3px 0 0}
 select:open::picker-icon{transform:rotate(225deg);margin-top:3px}
 select::picker(select){box-sizing:border-box;background:#1c1d1f;color:white;border:1px solid #48494c;padding:4px;border-radius:16px;width:anchor-size(width);min-width:0;max-width:none;max-height:min(220px,45dvh);overflow-y:auto;overscroll-behavior:contain;margin:5px 0;scrollbar-width:none}
 .entry select option{padding-inline:6px;gap:5px}
 @media(max-width:475px){select option,.entry select option{font-size:12px;padding-inline:4px;gap:3px}}
 option{display:flex;align-items:center;gap:7px;min-height:31px;padding:6px 9px;background:transparent;font:13px Arial,sans-serif;letter-spacing:normal;text-transform:none;color:#eee;border-radius:11px;cursor:pointer}
 @media(pointer:coarse){option{min-height:38px}}
 option::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--swatch,#fff)}
 option::checkmark{order:3;margin-left:auto}
 option:checked{background:#39393f;color:white}
 option:hover,option:focus-visible{background:#494950;outline:none}
}
@media(max-width:475px){.entry select{width:114px;height:34px}#category{font-size:13px;padding-inline:7px}}
#category,.entry select{
 --tone:#cacaca;
 appearance:none;
 color:#f5f5f7;
 background-color:color-mix(in srgb,var(--tone) 9%,#141516);
 border:1px solid color-mix(in srgb,var(--tone) 25%,#202123);
 background-image:radial-gradient(circle,var(--tone) 3.7px,transparent 4.3px),url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='m4 6 4 4 4-4' fill='none' stroke='%23d4d4d8' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
 background-repeat:no-repeat;background-size:10px 10px,16px 16px;
 background-position:12px center,right 10px center;
 padding:0 31px 0 30px;cursor:pointer;font-weight:500;
}
.entry select{width:139px;height:34px;border-radius:16px}
#category{border-radius:16px}
#category:hover,.entry select:hover{border-color:var(--tone)}
@supports (appearance:base-select){
 #category,.entry select{appearance:base-select}
 select::picker-icon{display:none}
}
@media(max-width:475px){
 .entry select,#category{padding:0 22px;background-position:7px center,right 4px center;font-size:12px}
 .entry select{width:122px}
}
.noteField{min-width:0}
.noteField .between{flex-wrap:wrap;gap:4px 8px}
#category{line-height:normal;text-decoration:none;font-family:Arial,sans-serif}
#category:disabled{opacity:.7}
@media(max-width:730px){.noteField{grid-column:1/-1}}
</style></head><body>
<header><div class="wrap bar">
<a class="brand" id="home" href="/" title="Refresh PocketTrack" aria-label="Refresh PocketTrack"><svg viewBox="0 0 40 40" width="35" height="35" fill="none" stroke="white" stroke-width="2" aria-hidden="true"><ellipse cx="20" cy="20" rx="10" ry="18" transform="rotate(35 20 20)"/><ellipse cx="20" cy="20" rx="10" ry="18" transform="rotate(-35 20 20)"/><ellipse cx="20" cy="20" rx="18" ry="10"/></svg>PocketTrack</a>
<div class="row dateNav"><button class="square" id="prev" aria-label="Previous week" data-i="left"></button><button id="weekToggle" aria-expanded="false" aria-controls="weekBox" title="Choose a week"><i data-i="calendar"></i><span id="week"></span></button>
<div hidden id="weekBox" class="panel"><div class="micro">Choose a week</div><div id="weekList"></div><label>Jump to a date<input id="jumpDate" type="date"></label></div><button id="next" class="square" aria-label="Next week" data-i="right"></button></div>
<div class="row"><span id="banner" hidden>Sample data</span><button id="demo" class="btn">Try demo</button><button id="export" class="btn" aria-label="Export all expenses to CSV"><i data-i="download"></i><span>Export CSV</span></button></div>
</div></header>
<main class="wrap">
<div class="top">
<section class="allowance">
<div class="between"><div class="row"><h1 id="balanceLabel"></h1><button id="explain" aria-label="How is this calculated?" aria-expanded="false" aria-controls="math">?</button></div>
<div id="math" class="panel" hidden><strong id="equation"></strong><p id="meaning"></p></div><button id="editBudget"><i data-i="edit"></i>Edit budget</button></div>
<div id="daily"></div>
<div id="remaining"><span id="balance"></span><span id="daysLeft"></span></div>
<div class="track"><div class="fill" id="progress"></div></div>
<div class="between summaryLine"><span><span id="spent"></span> of <span id="limit"></span></span><span id="ratio"></span></div></section>
<section class="dailyChart" aria-labelledby="dailyTitle">
  <div class="dcHead">
    <h2 id="dailyTitle">Daily spending</h2>
    <output id="dailyReadout" aria-live="polite"></output>
  </div>
  <div id="dailyBars" role="group" aria-label="Select a day for the exact amount"></div>
</section>

<form id="add">
<div class="noteField"><div class="between"><label for="note">Amount and description</label><span class="tag row"><i data-i="spark"></i><span id="auto" aria-live="polite">Automatic</span></span></div><input id="note" placeholder="₹80 for lunch" required maxlength="100" autocomplete="off" aria-describedby="auto"></div>
<label>Category<select id="category"></select></label><label>Date<input type="date" id="date" required></label>
<button class="primary" id="save">Add expense <svg width="20" height="20" aria-hidden="true" viewBox="0 0 20 20"><path d="M2 10h16m-6-6 6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></button><div class="error" id="error" role="alert" hidden></div>
</form></div>
<div class="grid">
<section class="ledger"><div class="between"><h2 id="heading">Recent expenses</h2><button id="more" class="link"></button></div>
<button hidden class="link" id="clear">Show all categories</button><div id="entries"></div></section>
<section class="breakdown"><div class="between"><h2>By category</h2><strong id="total"></strong></div>
<div id="ring"></div><div id="legend"></div></section></div>
<footer class="between"><span class="row"><i data-i="lock"></i><span id="storage"></span></span><button id="today" class="link">Back to this week</button></footer>
</main>
<dialog id="modal"><h2>Weekly budget</h2><form id="budgetForm"><label>Budget for each week (₹)<input id="budget" type="number" min="1" max="9999999" step=".01" required></label><p>This weekly limit applies to all weeks, Monday through Sunday. Daily allowance divides the remaining amount by the days left, including today.</p><div class="fields"><button id="cancel" type="button" class="btn">Cancel</button><button class="primary">Save budget</button></div></form></dialog>
<div id="notice" role="status" hidden></div>
<script>
const $=id=>document.getElementById(id);
const paths={
wallet:"M20 8H5a3 3 0 0 1 0-6h13v6M2 5v14q0 2 3 2h15q2 0 2-2V9q0-1-2-1M22 12h-6v5h6",
left:"m15 6-6 6 6 6",right:"m9 6 6 6-6 6",plus:"M12 4v16M4 12h16",
download:"M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5",calendar:"M3 5h18v16H3zM7 3v4m10-4v4M3 10h18",
edit:"m15 5 4 4M4 20l5-1L21 7l-4-4L5 15z",lock:"M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3",
spark:"M10 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2zM19 1v6m-3-3h6",
Food:"M4 3v6q3 4 6 0V3M7 3v18M19 21V3q-6 3-4 10h4",
Travel:"M5 4q7-3 14 0v13H5zM5 11h14M8 17l-3 4m11-4 3 4M8 14h1m6 0h1",
Study:"M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
Bills:"M5 2v20l4-3 3 3 3-3 4 3V2zM9 7h6m-6 5h4",
Fun:"M9 17V5l11-3v12M9 17a3 3 0 1 1-3-3h3m11 0a3 3 0 1 1-3-3h3",
Shopping:"M4 8h16l1 13H3zM8 10V6a4 4 0 0 1 8 0v4",
Health:"M9 3h6v6h6v6h-6v6H9v-6H3V9h6z",
"Personal care":"M8 4h8m-4 0v4M7 8h10v13H7zM7 13h10",
Other:"M4 12h2m5 0h2m5 0h2",remove:"M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"};
function icon(k,size=18){return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`}
document.querySelectorAll('[data-i]').forEach(el=>el.innerHTML=icon(el.dataset.i,el.classList.contains('logo')?23:17));
const colors={Food:'#847dff',Travel:'#00b3dd',Study:'#d1c9ff',Bills:'#90b8f0',Fun:'#dd90d8',Shopping:'#f0ad90',Health:'#93dbca','Personal care':'#efc765',Other:'#cacaca'};
let filter='';
$('clear').onclick=()=>{filter='';expanded=false;render()};
function drawWeek(list,start) {
  const bars=$('dailyBars'), readout=$('dailyReadout');
  const totals=new Map();
  for(const {amount,date} of list) totals.set(date,(totals.get(date)||0)+amount);
  const days=Array.from({length:7},(_,i)=>shift(start,i));
  const values=days.map(d=>totals.get(iso(d))||0);
  const peak=Math.max(...values),peakIndex=values.indexOf(peak);
  const weekday=d=>d.toLocaleDateString('en-GB',{weekday:'short'});
  const summary=peak?'Peak · '+weekday(days[peakIndex])+' '+money(peak):'No expenses this week';
  const compact=new Intl.NumberFormat('en-IN',{notation:'compact',maximumSignificantDigits:2});
  const today=iso(new Date());
  bars.replaceChildren();
  readout.textContent=summary;
  days.forEach((day,i)=>{
    const amount=values[i],date=iso(day),future=date>today;
    const label=weekday(day),exact=money(amount);
    const detail=short(day)+' · '+(future?'Upcoming':exact);
    const bar=document.createElement('button');
    bar.type='button';
    bar.className='dcBar';
    bar.title=detail;
    bar.setAttribute('aria-label',label+' '+detail+(amount&&amount===peak?', highest spending':''));
    bar.setAttribute('aria-pressed','false');
    if(!amount) bar.dataset.empty='';
    else if(amount===peak) bar.dataset.peak='';
    bar.style.setProperty('--ratio',peak?amount/peak:0);
    const plot=document.createElement('span'),number=document.createElement('span');
    const fill=document.createElement('span'),caption=document.createElement('span');
    plot.className='dcPlot';
    number.className='dcAmount';
    fill.className='dcFill';
    caption.className='dcDay';
    number.textContent=future?'–':exact.length<=5?exact:'₹'+compact.format(amount/100);
    caption.textContent=label;
    plot.append(number,fill);
    bar.append(plot,caption);
    bar.onclick=()=>{
      const active=bar.getAttribute('aria-pressed')!=='true';
      for(const other of bars.children) other.setAttribute('aria-pressed','false');
      bar.setAttribute('aria-pressed',String(active));
      readout.textContent=active?detail:summary;
    };
    bars.append(bar);
  });
}


const categories=Object.keys(colors);
function categoryOption(c,selected=false){
 const option=new Option(c,c,false,selected);
 option.style.setProperty('--swatch',colors[c]||'#fff');
 return option;
}
for(const c of ['Auto',...categories])$('category').add(categoryOption(c));
const money=p=> '₹'+(p/100).toLocaleString('en-IN',{minimumFractionDigits:p%100?2:0,maximumFractionDigits:2});
function shift(d,n){const a=new Date(d);a.setDate(a.getDate()+n);return a}
function iso(d){return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')}
const monday=d=>shift(d,-((d.getDay()+6)%7));
const short=d=>d.toLocaleDateString('en-GB',{day:'numeric',month:'short'});
let start=monday(new Date()),demo=false,expanded=false,timer,revision=0;
const key='pockettrack.v1';
let personal={budget:250000,items:[]},writable=true;
try{personal=JSON.parse(localStorage.getItem(key))||personal}catch{writable=false}
function samples(){
 const examples=[['Canteen lunch','Food',120],['Metro recharge','Travel',250],['Lab notebook','Study',85],['Coffee with friends','Food',160],['Movie tickets','Fun',300],['Mobile data','Bills',199],['Groceries','Food',240],['Bus pass','Travel',100],['Printouts','Study',50]];
 return {budget:250000,items:examples.map(([name,cat,rupees],i)=>({name,cat,amount:rupees*100,date:iso(shift(new Date(),-Math.min(Math.floor(i/2),(new Date().getDay()+6)%7)))}))}
}
let sample=samples();
const current=()=>demo?sample:personal;
function toast(msg){clearTimeout(timer);$('notice').textContent=msg;$('notice').hidden=false;timer=setTimeout(()=>$('notice').hidden=true,3000)}
function commit(value){
 if(demo)sample=value;
 else try{if(!writable)throw Error();localStorage.setItem(key,JSON.stringify(value));personal=value}
 catch{toast('Could not save. Check browser storage and available space.');return false}
 render();return true;
}
function weekName(d){
 const end=shift(d,6);
 return short(d)+(d.getFullYear()!==end.getFullYear()?' '+d.getFullYear():'')+' – '+short(end)+' '+end.getFullYear();
}
function fillWeeks(){
 const today=new Date(),now=monday(today),list=$('weekList');
 list.replaceChildren();
 const dates=new Set([iso(now),iso(start)]);
 for(let i=1;i<=4;i++)dates.add(iso(shift(now,-7*i)));
 if(iso(start)<iso(shift(now,-28)))dates.add(iso(shift(start,-7)));
 for(const key of [...dates].sort()){
  const d=new Date(key+'T12:00'),end=iso(shift(d,6));
  const total=current().items.reduce((sum,e)=>sum+(e.date>=key&&e.date<=end?e.amount:0),0);
  const btn=document.createElement('button');
  btn.setAttribute('aria-current',String(key===iso(start)));
  btn.innerHTML='<span>'+weekName(d)+'</span><small>'+money(total)+'</small>';
  btn.onclick=()=>{jump(d);$('weekToggle').focus()};
  list.append(btn);
 }
 $('jumpDate').max=iso(today);
 $('jumpDate').value=iso(start);
}
const panels=[['weekToggle','weekBox'],['explain','math']];
function closePanels(){
 for(const [id,panel] of panels){
  $(id).setAttribute('aria-expanded','false');$(panel).hidden=true;
 }
}
for(const [id,panel] of panels){
 $(id).onclick=()=>{
  const opening=$(panel).hidden;
  closePanels();
  if(!opening)return;
  if(id==='weekToggle')fillWeeks();
  $(panel).hidden=false;$(id).setAttribute('aria-expanded','true');
 };
}
document.addEventListener('click',event=>{
 if(!panels.some(([id,panel])=>$(id).contains(event.target)||$(panel).contains(event.target)))closePanels();
});
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'){
  const active=panels.find(([,panel])=>!$(panel).hidden);
  if(active){closePanels();$(active[0]).focus()}
 }
});
$('jumpDate').onchange=()=>{
 const field=$('jumpDate');
 if(field.value&&field.validity.valid){jump(monday(new Date(field.value+'T12:00')));$('weekToggle').focus()}
};
function render(){
 const now=new Date(),end=shift(start,6),live=iso(start)===iso(monday(now));
 $('week').textContent=weekName(start);
 $('date').max=iso(now);$('next').disabled=live;$('today').hidden=live;
 $('storage').textContent=demo?'Demo entries reset on reload':'Saved in this browser on this device';
 $('demo').textContent=demo?'Exit demo':'Try demo';$('banner').hidden=!demo;
 const {budget,items}=current(),list=items.filter(e=>e.date>=iso(start)&&e.date<=iso(end));
 const sum=list.reduce((s,e)=>s+e.amount,0),left=budget-sum;
 const days=7-(now.getDay()+6)%7;
 const daily=live&&left>0;
 $('balanceLabel').textContent=left<0?'Over budget':left===0?'Budget fully used':daily?'Daily allowance':'Unspent that week';
 $('daily').textContent=money(daily?Math.floor(left/days):Math.abs(left));
 $('equation').textContent=daily?money(left)+' ÷ '+days+(days===1?' day':' days')+' = '+$('daily').textContent:
   left<0?money(sum)+' − '+money(budget)+' = '+money(-left):money(budget)+' − '+money(sum)+' = '+money(left);
 $('meaning').textContent=daily?'Your weekly budget minus spending, divided by the days left through Sunday, including today. This is a suggested daily amount, rounded down to the nearest paisa.':
   left<0?'Your spending exceeded this week’s budget by this amount. You can still record expenses.':
   left===0?'You have spent your entire weekly budget. You can still record expenses.':'This is what remained of the budget after that week’s spending.';
 $('daily').classList.toggle('long',$('daily').textContent.length>8);
 $('balance').textContent=money(Math.abs(left));
 $('balance').hidden=!daily;
 $('daysLeft').textContent=daily?' left ÷ '+days+(days===1?' day':' days')+' including today':left<0?'Above your weekly limit':left===0?'No budget remaining':'Week ended';
 $('spent').textContent=money(sum)+' spent';$('limit').textContent=money(budget);
 $('progress').style.width=Math.min(100,100*sum/budget)+'%';
 $('progress').style.background=left<0?'#dd90d8':'#f5f5f7';
 $('ratio').textContent=Math.round(100*sum/budget)+'% used';
 drawWeek(list,start);
 $('entries').replaceChildren();
 const visible=filter?list.filter(e=>e.cat===filter):list;
 $('heading').textContent=filter?filter+' expenses':'Recent expenses';
 $('clear').hidden=!filter;
 $('more').hidden=visible.length<=4;
 $('more').textContent=expanded?'Show less':'View all ('+visible.length+')';
 if(!visible.length)$('entries').innerHTML='<div class="empty"><div class="icon">'+icon('wallet',22)+'</div>'+(filter?'No more expenses in this category.':'No expenses this week.<br>Try adding “₹80 for lunch”.')+'</div>';
 for(const e of visible.slice(0,expanded?visible.length:4)){
  const line=document.createElement('div');line.className='entry between';

  line.innerHTML=`<div class="row name"><span class="icon">${icon(e.cat,21)}</span><div class="name"><b></b><small></small></div></div><select></select><strong>${money(e.amount)}</strong><button class="square muted" aria-label="Delete expense">${icon('remove',16)}</button>`;
  line.querySelector('b').textContent=e.name;
  line.querySelector('small').textContent=e.date===iso(now)?'Today':short(new Date(e.date+'T12:00'));
  const select=line.querySelector('select');
  select.setAttribute('aria-label','Category for '+e.name);
  for(const c of categories)select.add(categoryOption(c,c===e.cat));
  select.style.setProperty('--tone',colors[e.cat]);
  select.onchange=()=>{
   if(commit({budget,items:items.map(x=>x===e?{...x,cat:select.value}:x)}))toast('Moved '+money(e.amount)+' to '+select.value);
   else select.value=e.cat;
  };
  line.querySelector('button').onclick=()=>{if(confirm('Delete '+e.name+' ('+money(e.amount)+')?'))commit({budget,items:items.filter(x=>x!==e)})};
  $('entries').append(line);
 }
 $('total').textContent=money(sum);
 $('legend').replaceChildren();$('ring').replaceChildren();
 const groups=categories.map(c=>[c,list.filter(e=>e.cat===c).reduce((s,e)=>s+e.amount,0)]).sort((a,b)=>b[1]-a[1]);
 if(!sum){
  $('legend').innerHTML='<p>Each category’s share will appear here when you add an expense.</p>';
  $('ring').innerHTML='<span style="background:#393a3b;flex:1"></span>';
 }
 for(const [cat,value] of groups){
  if(!value)continue;
  const share=Math.round(100*value/sum);
  $('ring').insertAdjacentHTML('beforeend',`<span style="background:${colors[cat]};flex:${value}"></span>`);
  const row=document.createElement('button');
  row.className='between legendRow';row.setAttribute('aria-pressed',filter===cat);
  row.innerHTML=`<span class="row"><span class="dot" style="background:${colors[cat]}"></span>${cat}</span><span class="row"><small>${share||'&lt;1'}%</small><b>${money(value)}</b></span>`;
  row.title='Filter expenses by '+cat;
  row.onclick=()=>{filter=cat===filter?'':cat;expanded=false;render();if(innerWidth<=880)$('heading').scrollIntoView()};
  $('legend').append(row);
 }
}

// Recognize one positive rupee amount. Store integer paise to avoid rounding errors.
function parse(input=$('note').value) {
  if(typeof input!=='string'||input.length>500)return null;
  let text=input.normalize('NFKC').trim().replace(/\s+/g,' ');
  if(!text||/[−–—+\-]\s*(?:₹|rs\.?|inr|\d)|\b(?:minus|negative)\b|[$€£%]/i.test(text))return null;
  text=text.replace(/[.!?]$/,'')
    .replace(/\b(?:rs|inr)\.?(?=\d|\s|$)|₹/gi,' ₹ ')
    .replace(/(\d)(?=rs\b|inr\b|rupees?\b|paise\b|lakhs?\b|k\b)/gi,'$1 ')
    .replace(/\b(?:rs\.?|inr|rupees?|rupay|rupaye|bucks)\b\.?/gi,' ₹ ')
    .replace(/\b(a|an) (hundred|thousand|lakh)\b/gi,'one $2')
    .replace(/\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)-(?=\w)/gi,'$1 ')
    .replace(/(\d)\/-(?=\s|$)/g,'$1')
    .replace(/,\s+(?!\d)/g,' ').trim();
  const raw=text.split(/\s+/), tokens=raw.map(s=>s.toLowerCase());
  const small='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ');
  const tens='- - twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
  const scale={lakh:100000,lakhs:100000,lac:100000,lacs:100000,thousand:1000,thousands:1000,k:1000,hundred:100,hundreds:100};
  const digit=/^(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d{1,2})?$/;
  const numberWord=w=>small.includes(w)||tens.indexOf(w)>=2||Object.hasOwn(scale,w);
  if(tokens.some(w=>/\d/.test(w)&&!digit.test(w)))return null;
  const begin=tokens.findIndex(w=>numberWord(w)||digit.test(w));
  if(begin===-1||/[-+−(]$/.test(tokens[begin-1]||''))return null;
  let i=begin;
  // Parse a number under 100, or a single digit string including optional paise.
  function part() {
    const word=tokens[i];
    if(digit.test(word)){
      i++;
      const [whole,fraction='']=word.replaceAll(',','').split('.');
      return Number(whole)*100+Number(fraction.padEnd(2,'0'));
    }
    const t=tens.indexOf(word),unit=small.indexOf(word);
    if(t>=2){
      i++;
      const u=small.indexOf(tokens[i]);
      if(u>0&&u<10){i++;return (t*10+u)*100}
      return t*1000;
    }
    if(unit>=0){i++;return unit*100}
    return null;
  }
  let amount=0,previous=Infinity;
  while(i<tokens.length){
    const n=part();
    if(n===null){if(i===begin)return null;break}
    const factor=Object.hasOwn(scale,tokens[i])?scale[tokens[i]]:1;
    if(factor>=previous||n*factor>=previous*100)return null;
    amount+=n*factor;
    if(factor===1)break;
    previous=factor;
    i++;
    if(tokens[i]==='and'&&(numberWord(tokens[i+1])||digit.test(tokens[i+1])))i++;
  }
  if(tokens[i]==='₹')i++;
  const extra=i;
  if(tokens[i]==='and')i++;
  const coins=part();
  if(coins!==null&&/^(?:paisa|paise|paises)$/.test(tokens[i])){
    if(coins>=10000||coins%100||amount%100)return null;
    amount+=coins/100;
    i++;
  }else i=extra;
  if(!Number.isSafeInteger(amount)||amount<1||amount>999999900)return null;
  const left=begin-(tokens[begin-1]==='₹'?1:0);
  const rest=tokens.slice(0,left).concat(tokens.slice(i));
  if(rest.some(w=>numberWord(w)||digit.test(w)||/^(?:₹|paise|paisa|point|minus)$/.test(w)))return null;
  const preamble=/^(?:(?:i|we)(?:'ve|’ve)?\s+)?(?:(?:have|had|has|just|been|was|already|am)\s+)*(?:spent|spend|paid|pay|paying|purchased|bought|got|gave|given|used|received|ordered|cost|charged|add|record|log)\b\s*/i;
  const before=raw.slice(0,left).join(' ').replace(preamble,'')
    .replace(/\b(?:worth|cost(?:s|ed)?|price|amount|for|of|at|is|was|total(?:ling)?|paid|spent|on|to)\s*[:=]?$/i,'')
    .replace(/[\s,:=]+$/,'').trim();
  const after=raw.slice(i).join(' ').replace(/^[,:]\s*/,'')
    .replace(/^(?:(?:spent|paid|given|used|on|for|at|towards?|to|in|buy|a|an|the)\b\s*)+/i,'').trim();
  const name=[before,after].filter(Boolean).join(' ').replace(/^(?:a|an|the)\s+/i,'').trim();
  if(!/\p{L}/u.test(name)||/^(?:and|i|we|for|on|only|please|expense|about|around|exactly|approximately|to|at|a|the)$/i.test(name))return null;
  return {name,amount};
}
let pending,prediction;
function predictOnce(name){
 if(!prediction||prediction.name!==name){
  const request=classify(name);
  prediction={name,request};
  request.catch(()=>{if(prediction?.request===request)prediction=null});
 }
 return prediction.request;
}
function revealExpense(before,after){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 $('entries').firstElementChild?.animate([{opacity:0,transform:'translateY(4px)'},{opacity:1,transform:'none'}],{duration:180,easing:'ease-out'});
 const total=$('total'),begin=performance.now(),expected=money(after);
 let previous=expected;
 function tick(now){
  if(total.textContent!==previous)return;
  const t=Math.min(1,Math.max(0,(now-begin)/300));
  previous=money(Math.round(after+(before-after)*(1-t)**3));
  total.textContent=previous;
  if(t<1)requestAnimationFrame(tick);
 }
 requestAnimationFrame(tick);
}
function resetForm(){
 $('category').style.removeProperty('--tone');
 revision++;clearTimeout(pending);prediction=null;$('note').value='';syncDate();$('category').value='Auto';$('auto').parentElement.hidden=false;$('error').hidden=true;$('auto').textContent='Automatic';
}
async function classify(name){
 const res=await fetch('/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name})});
 if(!res.ok)throw Error();
 return (await res.json()).category;
}
function refreshCategory(){
 const field=$('category'),manual=field.value!=='Auto',id=++revision;
 clearTimeout(pending);
 $('error').hidden=true;
 $('auto').parentElement.hidden=manual;
 field.style.setProperty('--tone',colors[field.value]||'#cacaca');
 if(manual)return;
 const entry=parse();
 $('auto').textContent=entry?'Checking…':'Automatic';
 if(!entry)return;
 pending=setTimeout(async()=>{
  try{
   const cat=await predictOnce(entry.name);
   if(id!==revision)return;
   field.style.setProperty('--tone',colors[cat]||'#cacaca');
   $('auto').textContent=cat==='Other'?'Check category':'Suggested · '+cat;
  }catch{if(id===revision)$('auto').textContent='Select manually'}
 },180);
}
$('category').onchange=refreshCategory;
$('note').oninput=refreshCategory;
$('add').onsubmit=async event=>{
 event.preventDefault();
 const entry=parse(),date=$('date').value,cat=$('category').value,id=revision;
 const error=msg=>{$('error').textContent=msg;$('error').hidden=false};
 if(!entry)return error('Enter one amount and what you bought, like “₹300 for drinks” or “lunch 80”.');
 if(!date||date>iso(new Date()))return error('Choose today or an earlier date.');
 clearTimeout(pending);
 const controls=[$('save'),$('date'),$('category'),$('note')];
 controls.forEach(el=>el.disabled=true);
 try{
  entry.cat=cat==='Auto'?await predictOnce(entry.name):cat;
  if(id!==revision)return;
  entry.date=date;
  const old=start;filter='';start=monday(new Date(date+'T12:00'));expanded=false;
  if(commit({...current(),items:[entry,...current().items]})){
   const sum=current().items.reduce((v,e)=>v+(e.date>=iso(start)&&e.date<=iso(shift(start,6))?e.amount:0),0);
   revealExpense(sum-entry.amount,sum);
   resetForm();toast(money(entry.amount)+' added to '+entry.cat);
  }else start=old;
 }catch{error('Model unavailable. Restart the app or choose a category manually.')}
 finally{controls.forEach(el=>el.disabled=false)}
};
$('editBudget').onclick=()=>{$('budget').value=current().budget/100;$('modal').showModal()};
$('cancel').onclick=()=>$('modal').close();
$('budgetForm').onsubmit=e=>{
 e.preventDefault();$('modal').close();
 commit({...current(),budget:Math.round(Number($('budget').value)*100)});
};
function syncDate(){$('date').value=iso(start)===iso(monday(new Date()))?iso(new Date()):iso(shift(start,6))}
function jump(d){closePanels();filter="";expanded=false;start=d;syncDate();render()}
$('prev').onclick=()=>jump(shift(start,-7));
$('next').onclick=()=>jump(shift(start,7));
$('today').onclick=()=>jump(monday(new Date()));
$('more').onclick=()=>{expanded=!expanded;render()};
$('home').onclick=event=>{
 if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
 event.preventDefault();
 location.reload();
};
$('demo').onclick=()=>{
 demo=!demo;
 $('home').href=demo?'/#demo':'/';
 history.replaceState(null,'',$('home').href);
 resetForm();jump(monday(new Date()));
};
$('export').onclick=()=>{
 const safe=s=>'"'+(/^[=+\-@\t\r]/.test(s)?"'":"")+s.replaceAll('"','""')+'"';
 const csv=['Date,Description,Category,Amount (INR)',...current().items.map(e=>[e.date,safe(e.name),e.cat,(e.amount/100).toFixed(2)].join(','))].join('\r\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download=demo?'demo.csv':'my-expenses.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
resetForm();render();
if(location.hash==='#demo')$('demo').click();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def respond(self, data, mime):
        body = data.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.respond(PAGE, "text/html")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/predict" or self.headers.get_content_type() != "application/json":
            return self.send_error(400)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 2048:
                raise ValueError
            name = json.loads(self.rfile.read(size))["name"]
            if not isinstance(name, str):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        self.respond(json.dumps({"category": predict(name)}), "application/json")


if __name__ == "__main__":
    if "--evaluate" in sys.argv:
        evaluate()
    else:
        with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
            url = "http://127.0.0.1:8765/"
            print("PocketTrack:", url, " | Stop with Ctrl+C", flush=True)
            if "--no-browser" not in sys.argv:
                webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
