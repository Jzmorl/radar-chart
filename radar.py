"""
Radar Chart — Live Plant Assessment
Single-file Flask app with room isolation.
Each presenter gets their own room code — votes never mix.

Local:   python radar.py
Deploy:  Railway / Render (see README)
"""

import os, json, uuid, secrets, string
from flask import Flask, request, jsonify, redirect, Response

app = Flask(__name__)

PARAMS = [
    "Data Integration",
    "Traceability",
    "Instrumentation",
    "Governance",
    "Predictive Capability",
    "Analytics",
    "Control Stability",
    "Yeast Strategy",
]

# rooms = { room_id: { voter_id: [s1..s8] } }
rooms: dict[str, dict] = {}


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_room_id():
    chars = string.ascii_uppercase + string.digits
    while True:
        rid = "".join(secrets.choice(chars) for _ in range(6))
        if rid not in rooms:
            return rid


def averages(room_id):
    votes = rooms.get(room_id, {})
    if not votes:
        return [0] * len(PARAMS)
    totals = [0.0] * len(PARAMS)
    for v in votes.values():
        for i, s in enumerate(v):
            totals[i] += s
    n = len(votes)
    return [round(t / n, 1) for t in totals]


def base_url():
    """Public base URL — set PUBLIC_URL env var on Railway."""
    pub = os.environ.get("PUBLIC_URL", "").rstrip("/")
    return pub if pub else ""


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Create a new room and drop the presenter into the chart view."""
    rid = make_room_id()
    rooms[rid] = {}
    return redirect(f"/{rid}/chart")


@app.route("/<room_id>")
def vote_page(room_id):
    if room_id not in rooms:
        return "Room not found. Ask the presenter for the correct link.", 404
    return Response(render_vote(room_id), mimetype="text/html")


@app.route("/<room_id>/chart")
def chart_page(room_id):
    rooms.setdefault(room_id, {})   # auto-create if presenter navigates directly
    return Response(render_chart(room_id), mimetype="text/html")


@app.route("/<room_id>/api/vote", methods=["POST"])
def submit_vote(room_id):
    if room_id not in rooms:
        return jsonify({"status": "error", "message": "Room not found"}), 404
    data = request.get_json(force=True)
    voter_id = data.get("voter_id") or str(uuid.uuid4())
    scores = data.get("scores", [])
    if len(scores) == len(PARAMS) and all(
        isinstance(s, (int, float)) and 1 <= s <= 10 for s in scores
    ):
        rooms[room_id][voter_id] = [int(s) for s in scores]
        return jsonify({"status": "ok", "voters": len(rooms[room_id])})
    return jsonify({"status": "error", "message": "Invalid scores"}), 400


@app.route("/<room_id>/api/results")
def get_results(room_id):
    rooms.setdefault(room_id, {})
    return jsonify({
        "averages": averages(room_id),
        "voters": len(rooms.get(room_id, {})),
        "params": PARAMS,
    })


@app.route("/<room_id>/api/reset", methods=["POST"])
def reset_room(room_id):
    rooms[room_id] = {}
    return jsonify({"status": "ok"})


# ── HTML templates (embedded) ─────────────────────────────────────────────────

def render_vote(room_id):
    vote_url = f"{base_url()}/{room_id}"
    sliders = ""
    for i, p in enumerate(PARAMS):
        sliders += f"""
        <div class="card">
          <div class="row">
            <span class="pname">{p}</span>
            <span class="pval" id="v{i}">5</span>
          </div>
          <input type="range" min="1" max="10" value="5"
                 id="s{i}" oninput="upd({i},this.value)">
          <div class="minmax"><span>1 — Low</span><span>10 — Ideal</span></div>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rate Your Plant</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
     background:#f0f2f5;padding:18px 14px 40px;max-width:480px;margin:auto}}
header{{text-align:center;margin-bottom:20px}}
h1{{color:#1a3a5c;font-size:22px;margin-bottom:4px}}
.sub{{color:#888;font-size:13px}}
.card{{background:#fff;border-radius:14px;padding:16px;margin-bottom:10px;
       box-shadow:0 1px 4px rgba(0,0,0,.07)}}
.row{{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}}
.pname{{font-weight:600;color:#1a3a5c;font-size:15px}}
.pval{{font-size:24px;font-weight:700;color:#2980b9}}
input[type=range]{{width:100%;-webkit-appearance:none;height:6px;border-radius:3px;outline:none;cursor:pointer}}
input[type=range]::-webkit-slider-thumb{{-webkit-appearance:none;width:24px;height:24px;
  border-radius:50%;background:#1a3a5c;cursor:pointer;box-shadow:0 2px 6px rgba(0,0,0,.2)}}
input[type=range]::-moz-range-thumb{{width:24px;height:24px;border-radius:50%;
  background:#1a3a5c;border:none;cursor:pointer}}
.minmax{{display:flex;justify-content:space-between;font-size:11px;color:#bbb;margin-top:4px}}
.btn{{width:100%;padding:16px;background:#1a3a5c;color:#fff;border:none;border-radius:14px;
      font-size:17px;font-weight:600;cursor:pointer;margin-top:6px;transition:background .2s}}
.btn:hover{{background:#22497a}}
.btn:disabled{{background:#bbb;cursor:default}}
#thanks{{display:none;text-align:center;background:#fff;border-radius:14px;
         padding:32px 20px;box-shadow:0 1px 4px rgba(0,0,0,.07)}}
#thanks h2{{color:#1a3a5c;font-size:20px;margin-bottom:6px}}
#thanks p{{color:#777;font-size:14px;margin-bottom:20px}}
.redo{{color:#2980b9;cursor:pointer;font-size:14px;text-decoration:underline;
       margin-top:16px;display:inline-block}}
#qr{{margin:0 auto 8px}}
</style>
</head>
<body>
<div id="form">
  <header>
    <h1>Rate Your Plant</h1>
    <p class="sub">Slide each bar &nbsp;·&nbsp; 1 = low &nbsp;|&nbsp; 10 = ideal</p>
  </header>
  {sliders}
  <button class="btn" id="btn" onclick="submitVote()">Submit My Ratings</button>
</div>
<div id="thanks">
  <h2>Thanks for voting!</h2>
  <p id="cnt"></p>
  <div id="qr"></div>
  <p style="font-size:12px;color:#aaa">Share to invite others</p>
  <span class="redo" onclick="redo()">Update my ratings</span>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
<script>
const N={len(PARAMS)}, ROOM="{room_id}", VOTE_URL="{vote_url}";
let vid=localStorage.getItem('rid_'+ROOM)||(()=>{{
  const v='v_'+Math.random().toString(36).slice(2,9);
  localStorage.setItem('rid_'+ROOM,v);return v}})();
function upd(i,v){{
  document.getElementById('v'+i).textContent=v;
  const s=document.getElementById('s'+i),p=((v-1)/9)*100;
  s.style.background=`linear-gradient(to right,#2980b9 ${{p}}%,#ddd ${{p}}%)`;
}}
const saved=localStorage.getItem('rv_'+ROOM);
(saved?JSON.parse(saved):Array(N).fill(5)).forEach((v,i)=>{{
  document.getElementById('s'+i).value=v;upd(i,v);
}});
function submitVote(){{
  const scores=Array.from({{length:N}},(_,i)=>+document.getElementById('s'+i).value);
  const btn=document.getElementById('btn');
  btn.disabled=true;btn.textContent='Submitting…';
  fetch('/'+ROOM+'/api/vote',{{method:'POST',
    headers:{{'Content-Type':'application/json'}},
    body:JSON.stringify({{voter_id:vid,scores}})}})
  .then(r=>r.json()).then(d=>{{
    localStorage.setItem('rv_'+ROOM,JSON.stringify(scores));
    const n=d.voters;
    document.getElementById('cnt').textContent=n+' participant'+(n!==1?'s have':' has')+' voted';
    document.getElementById('form').style.display='none';
    document.getElementById('thanks').style.display='block';
    if(!document.getElementById('qr').hasChildNodes())
      new QRCode(document.getElementById('qr'),{{text:VOTE_URL,
        width:160,height:160,colorDark:'#1a3a5c',colorLight:'#fff'}});
  }}).catch(()=>{{btn.disabled=false;btn.textContent='Submit My Ratings';
    alert('Failed — check your connection.')}});
}}
function redo(){{
  document.getElementById('thanks').style.display='none';
  document.getElementById('form').style.display='block';
  const btn=document.getElementById('btn');btn.disabled=false;btn.textContent='Update My Ratings';
}}
</script>
</body></html>"""


def render_chart(room_id):
    vote_url = f"{base_url()}/{room_id}"
    params_js = json.dumps(PARAMS)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plant Digital Maturity — Live</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
     background:#f0f2f5;min-height:100vh;display:flex;flex-direction:column;
     align-items:center;justify-content:center;padding:20px}}
h1{{color:#1a3a5c;font-size:26px;font-weight:700;margin-bottom:4px;text-align:center}}
.sub{{color:#888;font-size:14px;margin-bottom:18px}}
.room-badge{{background:#1a3a5c;color:#fff;border-radius:8px;padding:3px 10px;
             font-size:13px;font-weight:600;letter-spacing:1px;margin-bottom:18px}}
.card{{background:#fff;border-radius:20px;padding:28px 28px 16px;
       box-shadow:0 4px 24px rgba(0,0,0,.09);width:100%;max-width:680px}}
canvas{{display:block;width:100%!important}}
.footer{{display:flex;justify-content:space-between;align-items:center;
         margin-top:16px;width:100%;max-width:680px;flex-wrap:wrap;gap:10px}}
.vc{{color:#555;font-size:15px}} .vc strong{{color:#1a3a5c;font-size:22px;font-weight:700}}
.legend{{display:flex;gap:16px}}
.li{{display:flex;align-items:center;gap:6px;font-size:13px;color:#555}}
.sw{{width:16px;height:10px;border-radius:3px;flex-shrink:0}}
.live{{display:flex;align-items:center;gap:6px;font-size:12px;font-weight:700;
       color:#c0392b;letter-spacing:.5px}}
.dot{{width:8px;height:8px;background:#e74c3c;border-radius:50%;
      animation:pulse 1.6s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1;transform:scale(1)}}50%{{opacity:.35;transform:scale(.75)}}}}
.scores{{width:100%;max-width:680px;margin-top:12px;background:#fff;border-radius:14px;
         padding:14px 20px;box-shadow:0 2px 10px rgba(0,0,0,.06);
         display:grid;grid-template-columns:repeat(4,1fr);gap:8px 10px}}
.si{{text-align:center}}
.sl{{font-size:10px;color:#999;margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.sv{{font-size:20px;font-weight:700;color:#2980b9}}
.sv.z{{color:#ddd}}
.qrw{{text-align:center;margin-top:14px}}
.qrw p{{font-size:13px;color:#999;margin-bottom:6px}}
.reset-btn{{background:none;border:1px solid #ddd;border-radius:8px;padding:6px 14px;
            font-size:12px;color:#aaa;cursor:pointer;margin-top:10px}}
.reset-btn:hover{{border-color:#e74c3c;color:#e74c3c}}
</style>
</head>
<body>
<h1>Plant Digital Maturity</h1>
<p class="sub">Live Audience Assessment</p>
<div class="room-badge">Room: {room_id}</div>
<div class="card"><canvas id="rc" height="400"></canvas></div>
<div class="footer">
  <div class="vc"><strong id="vn">0</strong> voters</div>
  <div class="legend">
    <div class="li">
      <div class="sw" style="background:rgba(41,128,185,.3);border:2px solid #2980b9"></div>Your Plant
    </div>
    <div class="li">
      <div class="sw" style="background:transparent;border:2px dashed #1a3a5c"></div>Ideal
    </div>
  </div>
  <div class="live"><div class="dot"></div>LIVE</div>
</div>
<div class="scores" id="tbl"></div>
<div class="qrw">
  <p>Scan to vote</p>
  <div id="qrc"></div>
  <button class="reset-btn" onclick="resetVotes()">Reset votes</button>
</div>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
<script>
const P={params_js}, ROOM="{room_id}", VOTE_URL="{vote_url}";
const chart=new Chart(document.getElementById('rc').getContext('2d'),{{
  type:'radar',
  data:{{labels:P,datasets:[
    {{label:'Your Plant',data:Array(P.length).fill(0),
     backgroundColor:'rgba(41,128,185,.25)',borderColor:'#2980b9',borderWidth:2.5,
     pointBackgroundColor:'#2980b9',pointRadius:4,pointHoverRadius:7,order:1}},
    {{label:'Ideal',data:Array(P.length).fill(10),
     backgroundColor:'rgba(26,58,92,.05)',borderColor:'#1a3a5c',borderWidth:2.5,
     borderDash:[6,4],pointBackgroundColor:'#1a3a5c',pointRadius:3,order:2}}
  ]}},
  options:{{responsive:true,maintainAspectRatio:true,
    scales:{{r:{{min:0,max:10,
      ticks:{{stepSize:2,font:{{size:11}},color:'#bbb',backdropColor:'transparent'}},
      grid:{{color:'rgba(100,160,220,.25)',lineWidth:1}},
      angleLines:{{color:'rgba(100,160,220,.25)',lineWidth:1}},
      pointLabels:{{font:{{size:13,weight:'600'}},color:'#4a5568'}}
    }}}},
    plugins:{{legend:{{display:false}},
      tooltip:{{callbacks:{{label:c=>` ${{c.dataset.label}}: ${{c.raw}}/10`}}}}
    }},
    animation:{{duration:700,easing:'easeInOutQuart'}}
  }}
}});
function renderTbl(avgs){{
  document.getElementById('tbl').innerHTML=P.map((p,i)=>{{
    const v=avgs[i];
    return `<div class="si"><div class="sl" title="${{p}}">${{p}}</div>
            <div class="sv ${{v===0?'z':''}}">${{v>0?v.toFixed(1):'—'}}</div></div>`;
  }}).join('');
}}
renderTbl(Array(P.length).fill(0));
function poll(){{
  fetch('/'+ROOM+'/api/results').then(r=>r.json()).then(d=>{{
    chart.data.datasets[0].data=d.averages;chart.update();
    document.getElementById('vn').textContent=d.voters;
    renderTbl(d.averages);
  }}).catch(()=>{{}});
}}
poll();setInterval(poll,3000);
new QRCode(document.getElementById('qrc'),{{text:VOTE_URL,width:110,height:110,
  colorDark:'#1a3a5c',colorLight:'#fff'}});
function resetVotes(){{
  if(!confirm('Reset all votes for this room?'))return;
  fetch('/'+ROOM+'/api/reset',{{method:'POST'}}).then(()=>poll());
}}
</script>
</body></html>"""


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  Radar Chart — http://localhost:{port}/  (Ctrl+C to stop)\n")
    app.run(host="0.0.0.0", port=port, debug=False)
