"""Airline Route Access - Flask web app (run: python app.py, open http://localhost:8080)"""
import csv, math, os
from collections import Counter
from flask import Flask, request, render_template_string
from jinja2 import DictLoader

# ====== CHANGE THESE LATER ======
STUDENT_ID = "20724029"        # De Anza student ID
STUDENT_NAME = "Star Saheli"
# ================================

D = os.path.dirname(os.path.abspath(__file__))
AL_F = ["Airline ID", "Name", "Alias", "IATA", "ICAO", "Callsign", "Country", "Active"]
AP_F = ["Airport ID", "Name", "City", "Country", "IATA", "ICAO", "Latitude", "Longitude",
        "Altitude (ft)", "Timezone (UTC offset)", "DST", "Tz database name", "Type", "Source"]


def load(fn):
    with open(os.path.join(D, fn), encoding="utf-8", newline="") as f:
        return [["" if c == "\\N" else c for c in r] for r in csv.reader(f) if r]


airlines = {r[3]: dict(zip(AL_F, r)) for r in load("SB-airlines.txt")}
airports = {r[4]: dict(zip(AP_F, r)) for r in load("SB-airports.txt")}
al_by_id = {a["Airline ID"]: a for a in airlines.values()}
ap_by_id = {a["Airport ID"]: a for a in airports.values()}
# route: (airline_iata, src_iata, dst_iata, stops, equipment)
routes = [(r[0], r[2], r[4], int(r[7] or 0), r[8]) for r in load("SB-routes.txt")]


def miles(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [float(a["Latitude"]), float(a["Longitude"]),
                                            float(b["Latitude"]), float(b["Longitude"])])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


TPL = {
"base.html": """<!doctype html><html><head><meta charset="utf-8"><title>Airline Route Access</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
body{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f3f6fb;color:#1c2733}
nav{background:#12355b;padding:10px 20px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;position:sticky;top:0;z-index:1000}
nav b{color:#f39c12;margin-right:14px;letter-spacing:1px}
nav a{color:#fff;text-decoration:none;padding:7px 12px;border-radius:6px;font-size:14px}
nav a:hover{background:#2a5d99}
main{max-width:1100px;margin:20px auto;padding:0 16px}
.card{background:#fff;border-radius:10px;padding:18px;box-shadow:0 1px 4px #0002;margin-bottom:18px}
h1,h2{margin-top:0;color:#12355b}
input{padding:8px;border:1px solid #9ab;border-radius:6px;margin-right:6px;text-transform:uppercase}
button{padding:8px 14px;background:#2a5d99;color:#fff;border:0;border-radius:6px;cursor:pointer}
.scroll{max-height:65vh;overflow:auto;border:1px solid #cdd7e3;border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:14px}
th{position:sticky;top:0;background:#12355b;color:#fff;text-align:left;padding:8px}
td{padding:6px 8px;border-bottom:1px solid #e3e9f1}
tr:nth-child(even) td{background:#f7f9fc}
.err{color:#b00020;font-weight:600}
#map{height:420px;border-radius:8px}
.vs{position:relative;height:calc(100vh - 48px);min-height:480px;display:flex;align-items:center;justify-content:center;text-align:center;overflow:hidden;background:#111;color:#fff}
.bg{position:absolute;top:50%;left:50%;min-width:100%;min-height:100%;transform:translate(-50%,-50%);object-fit:cover;filter:brightness(.55)}
.ct{position:relative;z-index:2;max-width:800px;padding:0 20px;animation:rise 1.2s ease both}
.ct h1{font-size:clamp(34px,6vw,64px);color:#fff;margin:0 0 16px;text-shadow:2px 2px 8px #0008}
.ct p{font-size:20px;line-height:1.6;margin-bottom:28px;text-shadow:1px 1px 4px #0008}
.btn{display:inline-block;padding:13px 26px;background:#f39c12;color:#fff;text-decoration:none;font-weight:bold;border-radius:5px;margin:4px;transition:.3s}
.btn:hover{background:#d68910;transform:translateY(-2px)}.btn.ghost{background:transparent;border:2px solid #fff}.btn.ghost:hover{background:#fff;color:#000}
.stats{display:flex;gap:30px;justify-content:center;margin-bottom:28px}.stats div{font-size:15px}.stats b{display:block;font-size:42px;color:#f39c12}
.flow{stroke-dasharray:8 8;animation:dash 1.2s linear infinite}@keyframes dash{to{stroke-dashoffset:-16}}
pre.code{max-height:70vh;overflow:auto;background:#0e1b2c;color:#d6e4f5;padding:14px;border-radius:8px;font-size:12.5px}
select{padding:8px;border:1px solid #9ab;border-radius:6px;margin-right:6px}
@keyframes rise{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:none}}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
</style></head><body>
<nav><b>&#9992; SKYBRIDGE</b><a href="/">Home</a><a href="/search">Search</a><a href="/airlines">Airlines</a><a href="/airports">Airports</a>
<a href="/onehop">One-Hop</a><a href="/map">Route Map</a><a href="/charts">Charts</a><a href="/code">Code</a><a href="/about">About</a><a href="/id">Get ID</a></nav>
<datalist id="aps">{% for c,n in ap_opts %}<option value="{{ c }}">{{ n }}</option>{% endfor %}</datalist><datalist id="als">{% for c,n in al_opts %}<option value="{{ c }}">{{ n }}</option>{% endfor %}</datalist>
{% block outer %}<main>{% block body %}{% endblock %}</main>{% endblock %}</body></html>""",

"landing.html": """{% extends "base.html" %}{% block outer %}
<section class="vs"><video class="bg" autoplay loop muted playsinline><source src="/static/airplane_mp4.mp4" type="video/mp4"></video>
<div class="ct"><h1>Elevate Your Journey</h1><p>Explore airlines, airports and routes across the network. Look up any IATA code, rank routes, and discover one-hop connections on a live map.</p>
<a class="btn" href="/search">Search the Database</a><a class="btn ghost" href="/onehop">Find One-Hop Routes</a></div></section>
<section class="vs"><video class="bg" autoplay loop muted playsinline><source src="/static/globe_at_night_mp4.mp4" type="video/mp4"></video>
<div class="ct"><h1>Serving the World</h1><p>One connected network, day and night.</p>
<div class="stats"><div><b>{{ na }}</b>Airlines</div><div><b>{{ np }}</b>Airports</div><div><b>{{ nr }}</b>Routes</div></div>
<a class="btn" href="/charts">View Charts</a><a class="btn ghost" href="/about">About this Project</a><p style="font-size:14px;margin-top:30px">Created by Star Saheli &middot; CIS 51 Vibe Coding &middot; De Anza College</p></div></section>{% endblock %}""",

"map.html": """{% extends "base.html" %}{% block body %}
<form class="card" action="/map"><h2>Airline routes on the world map</h2>
<select name="code">{% for c,n in opts %}<option value="{{ c }}" {{ "selected" if c==sel }}>{{ c }} - {{ n }}</option>{% endfor %}</select><button>Show routes</button>
<p>{{ nlines }} distinct city pairs, {{ npts }} airports.{% if animated %} Animated flow shows direction of the network.{% endif %}</p></form>
<div class="card"><div id="map" style="height:560px;border-radius:8px"></div></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>
const lines={{ lines|tojson }},pts={{ pts|tojson }},anim={{ animated|tojson }};
const m=L.map('map',{worldCopyJump:true});L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap'}).addTo(m);
lines.forEach(l=>L.polyline([[l[0],l[1]],[l[2],l[3]]],{color:'#d35400',weight:1.3,opacity:.65,className:anim?'flow':''}).addTo(m));
pts.forEach(p=>L.circleMarker([p.lat,p.lon],{radius:3+Math.min(p.n,60)/6,color:'#12355b',fillColor:'#f39c12',fillOpacity:.85}).addTo(m).bindPopup(p.code+' - '+p.city+': '+p.n+' routes'));
m.fitBounds(pts.map(p=>[p.lat,p.lon]),{padding:[30,30]});
</script>{% endblock %}""",

"code.html": """{% extends "base.html" %}{% block body %}<div class="card"><h2>Source code (app.py)</h2><pre class="code">{{ src }}</pre></div>{% endblock %}""",

"charts.html": """{% extends "base.html" %}{% block body %}
<div class="grid"><div class="card"><h2>Top 10 busiest airports (# routes)</h2><canvas id="c1"></canvas></div>
<div class="card"><h2>Routes per airline</h2><canvas id="c2"></canvas></div></div>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<script>
new Chart(c1,{type:'bar',data:{labels:{{ l1|tojson }},datasets:[{label:'# routes',data:{{ v1|tojson }},backgroundColor:'#2a5d99'}]},options:{indexAxis:'y',plugins:{legend:{display:false}}}});
new Chart(c2,{type:'doughnut',data:{labels:{{ l2|tojson }},datasets:[{data:{{ v2|tojson }},backgroundColor:['#12355b','#2a5d99','#f39c12','#6aa84f','#cc4125','#8e7cc3','#45818e']}]}});
</script>{% endblock %}""",

"about.html": """{% extends "base.html" %}{% block body %}<div class="card"><img src="/static/me.jpg" alt="Star Saheli" style="float:right;width:170px;height:170px;object-fit:cover;border-radius:50%;border:4px solid #f39c12;margin:0 0 10px 16px"><h2>About this Project</h2><small style="float:right;clear:right;width:170px;text-align:center;color:#667">Photo edited with AI (Gemini)</small>
<p>CIS 51 Vibe Coding assignment: an Air Travel Database front end built with an AI advisor (Claude), Python and Flask.</p>
<p><b>Student:</b> {{ name }} &nbsp; <b>De Anza ID:</b> {{ sid }}</p>
<p><b>Features:</b> entity lookup by IATA code, route-count reports, sortable IATA listings, one-hop route finder with GPS (Haversine) distances and map, charts, video landing page.</p>
<p><b>Tech:</b> Python 3, Flask, Leaflet / OpenStreetMap, Chart.js. Data: OpenFlights-style Airlines, Airports and Routes files.</p></div>{% endblock %}""",

"home.html": """{% extends "base.html" %}{% block body %}
<div class="card"><h1>Airline Route Access</h1><p>Look up airlines, airports and routes by IATA code.</p></div>
<div class="grid">
<form class="card" action="/airline"><h2>Airline entity</h2><input name="code" list="als" placeholder="AA" required><button>Find</button></form>
<form class="card" action="/airport"><h2>Airport entity</h2><input name="code" list="aps" placeholder="SFO" required><button>Find</button></form>
<form class="card" action="/report/airline"><h2>Airports by # routes for an Airline</h2><input name="code" list="als" placeholder="AA" required><button>Report</button></form>
<form class="card" action="/report/airport"><h2>Airlines by # routes for an Airport</h2><input name="code" list="aps" placeholder="DEN" required><button>Report</button></form>
<form class="card" action="/onehop"><h2>One-hop routes</h2><input name="src" list="aps" placeholder="SJC" required><input name="dst" list="aps" placeholder="JFK" required><button>Find</button></form>
</div>{% endblock %}""",

"entity.html": """{% extends "base.html" %}{% block body %}<div class="card"><h2>{{ title }}</h2>
{% if error %}<p class="err">{{ error }}</p>{% else %}
<table>{% for k,v in fields %}<tr><th style="position:static;width:230px">{{ k }}</th><td>{{ v }}</td></tr>{% endfor %}</table>{% endif %}
</div>{% endblock %}""",

"table.html": """{% extends "base.html" %}{% block body %}<div class="card"><h2>{{ title }}</h2>
{% if error %}<p class="err">{{ error }}</p>{% else %}{% if sub %}<p>{{ sub }}</p>{% endif %}
{% if pts %}<div id="map" style="height:380px;border-radius:8px;margin-bottom:14px"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>
const pts={{ pts|tojson }};const m=L.map('map');L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap'}).addTo(m);
pts.forEach(p=>L.circleMarker([p.lat,p.lon],{radius:4+Math.min(p.n,40)/2,color:'#12355b',fillColor:'#f39c12',fillOpacity:.7}).addTo(m).bindPopup(p.code+' - '+p.city+': '+p.n+' routes'));
m.fitBounds(pts.map(p=>[p.lat,p.lon]),{padding:[30,30]});</script>{% endif %}
<div class="scroll"><table><tr>{% for c in cols %}<th>{{ c }}</th>{% endfor %}</tr>
{% for r in rows %}<tr>{% for v in r %}<td>{{ v }}</td>{% endfor %}</tr>{% endfor %}</table></div>{% endif %}
</div>{% endblock %}""",

"onehop.html": """{% extends "base.html" %}{% block body %}
<form class="card" action="/onehop"><h2>One-hop routes (S &rarr; X &rarr; D, both legs 0 stops)</h2>
<input name="src" list="aps" placeholder="Source e.g. SJC" value="{{ src }}" required>
<input name="dst" list="aps" placeholder="Destination e.g. JFK" value="{{ dst }}" required><button>Find</button></form>
{% if error %}<div class="card"><p class="err">{{ error }}</p></div>{% elif rows is not none %}
<div class="card"><h2>{{ src }} &rarr; {{ dst }}: {{ rows|length }} one-hop route pairs</h2>
<p>Direct (GPS) distance: <b>{{ direct }} mi</b></p>
{% if rows %}<div id="map"></div>
<p>Top 5 intermediate airports by # routes (S&rarr;X plus X&rarr;D routes): {% for t in top %}{{ t[0] }} ({{ t[1] }}){{ ", " if not loop.last }}{% endfor %}</p>
<div class="scroll"><table><tr>{% for c in cols %}<th>{{ c }}</th>{% endfor %}</tr>
{% for r in rows %}<tr>{% for v in r %}<td>{{ v }}</td>{% endfor %}</tr>{% endfor %}</table></div>{% else %}<p>No one-hop connections found.</p>{% endif %}</div>
{% if rows %}<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const pts={{ pts|tojson }}, S={{ s|tojson }}, Dd={{ d|tojson }};
const m=L.map('map');L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap'}).addTo(m);
const all=[S,Dd,...pts];
all.forEach((p,i)=>L.marker([p.lat,p.lon]).addTo(m).bindPopup(p.code+' - '+p.city+(i>1?' ('+p.n+' routes)':'')));
pts.forEach(p=>{L.polyline([[S.lat,S.lon],[p.lat,p.lon],[Dd.lat,Dd.lon]],{color:'#2a5d99',weight:2}).addTo(m)});
m.fitBounds(all.map(p=>[p.lat,p.lon]),{padding:[30,30]});
</script>{% endif %}{% endif %}{% endblock %}""",
}

app = Flask(__name__)


@app.context_processor
def options():
    return dict(ap_opts=[(c, a["City"] + " - " + a["Name"]) for c, a in sorted(airports.items())],
                al_opts=[(c, a["Name"]) for c, a in sorted(airlines.items())])

app.jinja_loader = DictLoader(TPL)


def code_arg(name="code"):
    return request.args.get(name, "").strip().upper()


@app.route("/")
def landing():
    return render_template_string('{% extends "landing.html" %}', na=len(airlines), np=len(airports), nr=len(routes))


@app.route("/search")
def search():
    return render_template_string('{% extends "home.html" %}')


@app.route("/map")
def route_map():
    sel = code_arg() or "SB"
    if sel not in airlines:
        sel = "SB"
    seen, cnt = set(), Counter()
    for al, s, d, _, _ in routes:
        if al == sel:
            seen.add(tuple(sorted((s, d)))); cnt[s] += 1; cnt[d] += 1
    pt = lambda c: (float(airports[c]["Latitude"]), float(airports[c]["Longitude"]))
    lines = [[*pt(a), *pt(b)] for a, b in seen]
    pts = [{"code": c, "city": airports[c]["City"], "lat": pt(c)[0], "lon": pt(c)[1], "n": n} for c, n in cnt.items()]
    opts = [(c, a["Name"]) for c, a in sorted(airlines.items())]
    return render_template_string('{% extends "map.html" %}', opts=opts, sel=sel, lines=lines, pts=pts,
                                  nlines=len(lines), npts=len(pts), animated=len(lines) <= 200)


@app.route("/code")
def show_code():
    with open(os.path.join(D, "app.py"), encoding="utf-8") as f:
        return render_template_string('{% extends "code.html" %}', src=f.read())


@app.route("/about")
def about():
    return render_template_string('{% extends "about.html" %}', name=STUDENT_NAME, sid=STUDENT_ID)


@app.route("/charts")
def charts():
    cnt = Counter()
    for al, s, d, _, _ in routes:
        cnt[s] += 1; cnt[d] += 1
    top = cnt.most_common(10)
    per = Counter(r[0] for r in routes).most_common()
    return render_template_string('{% extends "charts.html" %}',
                                  l1=[f"{c} ({airports[c]['City']})" for c, _ in top], v1=[n for _, n in top],
                                  l2=[airlines[c]["Name"] for c, _ in per], v2=[n for _, n in per])


@app.route("/airline")
def airline():
    c = code_arg(); a = airlines.get(c)
    return render_template_string('{% extends "entity.html" %}', title=f"Airline {c}",
                                  error=None if a else f"No airline with IATA code '{c}'.",
                                  fields=list(a.items()) if a else [])


@app.route("/airport")
def airport():
    c = code_arg(); a = airports.get(c)
    return render_template_string('{% extends "entity.html" %}', title=f"Airport {c}",
                                  error=None if a else f"No airport with IATA code '{c}'.",
                                  fields=list(a.items()) if a else [])


@app.route("/report/airline")
def report_airline():
    c = code_arg(); a = airlines.get(c)
    if not a:
        return render_template_string('{% extends "table.html" %}', title="Airline report", error=f"No airline '{c}'.")
    cnt = Counter()
    for al, s, d, _, _ in routes:
        if al == c:
            cnt[s] += 1; cnt[d] += 1
    rows = [[n] + [airports[ap][f] for f in AP_F] for ap, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))]
    return render_template_string('{% extends "table.html" %}', title=f"{a['Name']} ({c}) - airports by # routes",
                                  sub=f"{len(rows)} airports", cols=["# routes"] + AP_F, rows=rows, error=None,
                                  pts=[{"code": ap, "city": airports[ap]["City"], "lat": float(airports[ap]["Latitude"]),
                                        "lon": float(airports[ap]["Longitude"]), "n": n} for ap, n in cnt.items()])


@app.route("/report/airport")
def report_airport():
    c = code_arg(); a = airports.get(c)
    if not a:
        return render_template_string('{% extends "table.html" %}', title="Airport report", error=f"No airport '{c}'.")
    cnt = Counter()
    for al, s, d, _, _ in routes:
        if c in (s, d):
            cnt[al] += 1
    rows = [[n] + [airlines[al][f] for f in AL_F] for al, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))]
    return render_template_string('{% extends "table.html" %}', title=f"{a['Name']} ({c}) - airlines by # routes",
                                  sub=f"{len(rows)} airlines", cols=["# routes"] + AL_F, rows=rows, error=None)


@app.route("/airlines")
def all_airlines():
    rows = [[a[f] for f in AL_F] for _, a in sorted(airlines.items())]
    return render_template_string('{% extends "table.html" %}', title="All airlines (by IATA code)",
                                  sub=f"{len(rows)} airlines", cols=AL_F, rows=rows, error=None)


@app.route("/airports")
def all_airports():
    rows = [[a[f] for f in AP_F] for _, a in sorted(airports.items())]
    return render_template_string('{% extends "table.html" %}', title="All airports (by IATA code)",
                                  sub=f"{len(rows)} airports", cols=AP_F, rows=rows, error=None)


@app.route("/id")
def get_id():
    return render_template_string('{% extends "entity.html" %}', title="Student ID", error=None,
                                  fields=[("Name", STUDENT_NAME), ("De Anza Student ID", STUDENT_ID)])


@app.route("/onehop")
def onehop():
    s, d = code_arg("src"), code_arg("dst")
    kw = dict(src=s, dst=d, rows=None, error=None, cols=[], top=[], pts=[], s={}, d={})
    if not s and not d:
        return render_template_string('{% extends "onehop.html" %}', **kw)
    for c in (s, d):
        if c not in airports:
            kw["error"] = f"No airport with IATA code '{c}'."
            return render_template_string('{% extends "onehop.html" %}', **kw)
    if s == d:
        kw["error"] = "Source and destination must differ."
        return render_template_string('{% extends "onehop.html" %}', **kw)
    first, second = {}, {}
    for al, a, b, stops, _ in routes:
        if stops != 0:
            continue
        if a == s and b not in (s, d):
            first.setdefault(b, []).append(al)
        if b == d and a not in (s, d):
            second.setdefault(a, []).append(al)
    rows, n_routes = [], {}
    for x in first.keys() & second.keys():
        d1 = miles(airports[s], airports[x]); d2 = miles(airports[x], airports[d])
        n_routes[x] = len(first[x]) + len(second[x])
        for a1 in first[x]:
            for a2 in second[x]:
                rows.append([f"{s} → {x} → {d}", a1, a2, x, airports[x]["City"],
                             round(d1), round(d2), round(d1 + d2)])
    rows.sort(key=lambda r: r[-1])
    top = sorted(n_routes.items(), key=lambda t: (-t[1], t[0]))[:5]
    pt = lambda c, n=0: {"code": c, "city": airports[c]["City"], "lat": float(airports[c]["Latitude"]),
                         "lon": float(airports[c]["Longitude"]), "n": n}
    kw.update(direct=round(miles(airports[s], airports[d])), rows=rows, top=top, pts=[pt(c, n) for c, n in top], s=pt(s), d=pt(d),
              cols=["Route", "Airline 1", "Airline 2", "Via", "Via city", "Leg 1 (mi)", "Leg 2 (mi)", "Total (mi)"])
    return render_template_string('{% extends "onehop.html" %}', **kw)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
