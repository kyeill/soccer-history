"""Build Soccer History into docs/, which GitHub Pages serves.

The CSS is games-history's, trimmed to the Michigan card and the filter bar
it shares -- copied, not imported: the two apps share nothing at runtime.
"""
import json
import os
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
SITE = os.path.join(HERE, "docs")

CSS = """
:root{
  --slab:"Roboto Slab",Rockwell,Georgia,serif;
  --bg:#121414; --card:#1c1f20; --ink:#fffff7; --muted:#a3a9ab;
  --line:#343839; --rank:#6ab4e3; --accent:#f8ee58;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Google Sans",system-ui,-apple-system,"Segoe UI",sans-serif;
  font-size:14.2px;line-height:1.53;
  /* its default 1 is far narrower than its 0, so every figure is fixed-width */
  font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased;
  overscroll-behavior-y:none}
/* a sideways swipe changes tab (2026-12-30), so on a touch screen it must not
   also pull the browser back a page; a trackpad keeps its own back gesture */
@media (pointer:coarse){body{overscroll-behavior-x:none}}
.wrap{max-width:1180px;margin:0 auto;padding:0 14px 90px}
header{display:flex;align-items:baseline;gap:9px;padding:18px 0 10px}
h1{font-family:var(--slab);font-size:20.8px;margin:0;letter-spacing:-.2px;font-weight:700;line-height:1.2}
.count{color:var(--muted);font-size:12.8px;font-variant-numeric:tabular-nums;
  line-height:1.2}
.spacer{flex:1}
.iconbtn{background:none;border:1px solid var(--line);color:var(--muted);
  border-radius:7px;padding:4px 9px;font:inherit;font-size:12.3px;cursor:pointer}
.iconbtn:hover{color:var(--ink);border-color:#4a5052}
.iconbtn:focus-visible{outline:2px solid var(--rank);outline-offset:2px}

nav{position:sticky;top:0;z-index:6;background:var(--bg);display:flex;gap:2px;
  border-bottom:1px solid var(--line);margin-bottom:10px}
nav button{flex:1;background:none;border:0;border-bottom:2px solid transparent;
  color:var(--muted);font:inherit;font-size:13.7px;font-weight:600;
  padding:9px 4px;cursor:pointer}
nav button[aria-selected="true"]{color:var(--ink);border-bottom-color:#ffffff}

/* the two views inside EPL/Rivals -- a segmented control, not more tabs */
.viewbar{display:inline-flex;gap:0;margin:0 0 12px;border:1px solid var(--line);
  border-radius:8px;overflow:hidden;background:var(--card)}
.viewbar button{background:none;border:0;color:var(--muted);font:inherit;
  font-size:12.8px;font-weight:600;padding:6px 16px;cursor:pointer;white-space:nowrap}
/* the chosen view wears Tottenham's official navy (2026-12-30) */
.viewbar button[aria-selected="true"]{background:#132257;color:#fffff7}

/* A TWO-TEAM CARD (TV Windows, Rivals): away line over home line, the
   winner's line fading from its own colour */
.row.two .tl2{display:grid;grid-template-columns:22px minmax(0,1fr) auto;
  column-gap:8px;align-items:center;height:26px;padding:0 6px 0 7px;
  margin-left:-7px;border-radius:5px}
.row.two .tl2.won{background:linear-gradient(90deg,var(--winwash,transparent) 30%,var(--card))}
.row.two .tl2.won.flat{background:var(--winwash)}
.row.two .tl2.won .nm{font-weight:600}
.row.two .tl2:not(.won) .nm{color:var(--loser,#a9afb0)}
.row.two .sc{font-size:13.7px;font-variant-numeric:tabular-nums;font-weight:600;
  min-width:18px;text-align:right}
/* the two-team header is a row of fields: it breaks between them, never
   inside a channel's name (410px, 2026-10-02) */
.row.two{grid-template-columns:minmax(0,1fr)}
.row.two .sport{gap:7px}
.row.two .sport>span{white-space:nowrap}
/* THE BAR SITS BETWEEN THE TWO FIELDS, not against the second one (his catch
   2026-10-12). It rides inside the span it introduces, so the flex gap fell
   entirely on its left -- 7px before, 3.2px after -- and the old rule meant
   to even that up never matched, being written for a bar that was a direct
   child of .sport. */
.row.two .sport>span>.msep:first-child{margin-left:-4px}
/* a filled card: the whole thing wears the winner's colour, so the winner's
   own line stops wearing it too (his call 2026-10-02) */
.row.two.mwash .tl2.won{background:transparent}
/* HIS TWO CLUBS ARE NEVER IN BOLD (his call 2026-10-02) */
.row.two .tl2.won.nobold .nm,.row.two .tl2.nobold .sc{font-weight:400}
/* A SHOOTOUT UNDERLINES THE WINNER'S SCORE (his call 2026-10-27), the same
   mark his own cards use for a match settled past ninety minutes */
.row.two .sc.u{text-decoration:underline;text-underline-offset:3px}
/* HIS RANKING COLOURS, the ones the CFB cards wear (his call 2026-10-09):
   two of the top six meeting reads light blue, one of them beaten or held by
   anyone else reads the upset yellow */
.row.two.scbig .sc{color:var(--rank)}
.row.two.scup .sc{color:var(--accent)}
/* A GOOD NIGHT FOR ARSENAL OR CHELSEA takes the weight off BOTH scores (his
   call 2026-10-09), where before only their own lost it; A BAD ONE FOR
   TOTTENHAM greys both, which outranks the blue and the yellow -- hence last */
.row.two.scsoft .sc{font-weight:400}
.row.two.scgrey .sc{color:var(--muted);font-weight:400}
/* THE DATE SITS AT THE FAR RIGHT of a windows header (his call 2026-10-09),
   lined up with the scores below it, which is why it wears no bar */
.row.two .hright{margin-left:auto;padding-right:6px;white-space:nowrap}

.filters{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.f{border:1px solid var(--line);background:var(--card);color:var(--muted);
  border-radius:999px;padding:3px 11px;font:inherit;font-size:12.3px;
  cursor:pointer;white-space:nowrap}
.f[aria-pressed="true"]{background:#244798;border-color:#244798;color:#fffff7}
.f:focus-visible{outline:2px solid var(--rank);outline-offset:2px}
.fgroup{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.fsel{background:var(--card);border:1px solid var(--line);color:var(--ink);
  border-radius:999px;padding:5px 10px;font:inherit;font-size:12.3px;
  max-width:210px;cursor:pointer}
.fsel:focus-visible{outline:2px solid var(--rank);outline-offset:2px}
.flabel{font-size:10.4px;text-transform:uppercase;letter-spacing:.07em;
  color:var(--muted);font-weight:700;margin-right:2px}
.flabel:empty{margin-right:0}

/* minmax(0,..) here and on the two-team card: a long header must never widen
   the page; trimHeads() shortens it instead (2026-12-31) */
#list{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;align-content:start}
@media (min-width:900px){#list{grid-template-columns:1fr 1fr;gap:9px}}
@media (min-width:1240px){
  #list{grid-template-columns:repeat(3,1fr);gap:9px}
  #list .row{padding:10px 11px;--px:11px}
  /* the TV Windows view stops at two (his call 2026-10-09) */
  #list.two-up{grid-template-columns:1fr 1fr}
}
/* ...and in those two, NBC keeps the left and Sky the right, so a matchweek
   with two Sundays and no Saturday leaves the gap it really had. A phone has
   one column, where this must not apply. */
@media (min-width:900px){
  #list.two-up.pinned .row.col-nbc{grid-column:1}
  #list.two-up.pinned .row.col-sky{grid-column:2}
}
#list .empty{grid-column:1/-1}

/* THE CARD -- games-history's Michigan card */
.row{display:grid;background:var(--card);border:1px solid var(--line);
  border-radius:9px;padding:10px 13px;grid-template-columns:1fr;
  grid-template-areas:"sport" "teams" "tags";align-items:start;align-content:start}
/* A SOLID BORDER IS 2px (his call 2026-12-30): one pixel was lost against real
   team colours. It is an OUTLINE drawn inward, so a framed card stays the size
   of its neighbour. A DASHED one -- a night they went out, a bad one for
   Tottenham -- keeps the single pixel: its card is dark, so it shows. */
.row.celebrate{border-color:transparent;background-origin:border-box;
  outline:2px solid var(--celeb,#8a8a92);outline-offset:-2px}
.row.celebrate.predash{outline:0;border:1px dashed var(--celeb,#8a8a92)}
/* type is set on the coloured element itself: a refitted --ink alone does not
   reach a `color` already computed on body */
.row.mwash,.row.wfade,.tl2.won{color:var(--ink)}
.sport{grid-area:sport;display:flex;flex-wrap:wrap;row-gap:2px;align-items:baseline;
  gap:10px;font-size:12.3px;font-weight:400;letter-spacing:0;
  text-transform:uppercase;color:var(--muted);margin-bottom:5px}
.hdate{font-variant-numeric:tabular-nums}
.teams{grid-area:teams;display:flex;flex-direction:column;gap:3px}
.tl{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:6px;
  align-items:center}
.crest{width:21px;height:21px;object-fit:contain;display:block}
/* a crest shown as a white silhouette: ESPN's Tottenham one is dark on nothing
   (his call 2026-10-09). `edge` is the thin outline crestOn puts on (2026-12-30) */
.crest.white{filter:brightness(0) invert(1)}
.crest.edge{filter:drop-shadow(.8px 0 0 #fffff7) drop-shadow(-.8px 0 0 #fffff7) drop-shadow(0 .8px 0 #fffff7) drop-shadow(0 -.8px 0 #fffff7)}
.mstripe{display:grid;grid-template-columns:22px minmax(0,1fr);column-gap:7px;
  align-items:baseline;align-content:center;min-width:0;height:26px;
  padding:0 6px 0 7px;margin-left:-7px;border-radius:5px}
.mstripe .crest{align-self:center}
/* dark by 64% of the way (his pick 2026-12-31 on games-history; 78% until then) */
.row.wfade{background:linear-gradient(90deg,var(--winwash) 8%,var(--card) 64%)}
/* a draw he shaded or bordered: app.js halves the colour, this halves the distance */
.row.wfade.wsoft{background:linear-gradient(90deg,var(--winwash) 4%,var(--card) 42%)}
.nm{font-size:14.6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* THE COLOUR BAR, THE BOLD AND THE STRIKE ARE THREE SEPARATE MARKS (his leg
   rules 2026-10-06): a tie can be won on a night that was drawn, and lost on
   a night that was won, so each card sets them for itself. */
.tl.bold .nm{font-weight:600}
.tl:not(.won) .nm{color:var(--loser,#a9afb0)}
/* ...but a draw wearing the soft fade names them in white, as a win does (his call
   2027-01-01). A dashed draw has no fade, and stays grey */
.row.wsoft .tl .nm{color:var(--ink)}
.nm.mnm{display:flex;align-items:baseline;min-width:0}
.mn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
/* a loss strikes the opponent through, as a Michigan loss does -- unless the
   tie it belongs to says otherwise (his leg rules 2026-10-06) */
.tl.struck .mn{text-decoration:line-through;text-decoration-thickness:1.5px}
/* the holder's caret sits against the name, not spaced off it (2026-10-09) */
.mfin.tight{margin-left:0}
.mfin{flex:none;margin-left:6px;font-size:11.3px;font-weight:400;
  color:var(--muted);font-style:normal}
/* the league-phase position in front of the name */
.rkin{color:var(--rank);font-weight:600;font-variant-numeric:tabular-nums}
/* on a two-team card BOTH clubs carry a seed, so the numbers are boxed to a
   width and the names start together whether it is 1 or 15 (2026-10-09) */
.row.two .rkin{display:inline-block;min-width:1.6em;text-align:right}
.row.dimmed .rkin{color:var(--muted)}
.sc.mbox{display:inline-flex;align-items:center;justify-content:center;
  box-sizing:border-box;height:26px;padding:0 8px;border-radius:4px;
  font-size:13.3px;font-weight:400;font-variant-numeric:tabular-nums;
  white-space:nowrap;min-width:calc(5.4ch + 16px)}
.sc.mbox.u{text-decoration:underline;text-underline-offset:3px}
.sc.mbox.l{font-style:italic}
/* two boxes, Spurs' then the opponent's (his call 2026-09-21), each sized for
   two digits so a 10-goal night does not jump the card */
.boxes{display:inline-flex;gap:4px}
.boxes .sc.mbox{min-width:calc(2ch + 16px);padding:0 6px}
/* ONE BUBBLE ON THE UNITED STATES CARDS (his call 2026-10-16) -- "2-1" the
   way a Lions score reads on games-history -- so it is sized for the pair */
.row.mich.onebox .boxes .sc.mbox{min-width:calc(3.4ch + 16px)}
/* ATLANTA CARRIES NO BUBBLE AT ALL (his call 2026-10-16), as the Tigers'
   regular season does not: the figures keep the box's geometry so they land
   where a boxed number would, and sit bare on the line. A defeat greys them,
   as it greys everything else on a card he lost. */
.row.mich.nobox .sc.mbox{background:transparent!important;color:var(--ink)!important}
.row.mich.nobox.dimmed .sc.mbox{color:var(--muted)!important}

/* his Shade column fills the whole card in the opponent's colour, on a win. It
   runs into the club's SECOND colour at the bottom right (his call 2026-12-31, as
   on games-history): tilted, so it is never taken for an ordinary win's straight
   fade. fitFades in app.js reads this same angle and start, and moves the start */
.row.mwash{background:linear-gradient(150deg,
  var(--winwash) var(--from,74%),var(--second,var(--winwash)) var(--to,84%))}
/* THE HEADER BAND (his call 2026-12-31, from games-history): a special win fills its
   header strip, inside the 2px border if it has one. Every header on a one-team card
   sits 3px higher so a banded one lines up with its neighbours; the space comes back
   below it. The strip runs 1px UNDER the border, or a hairline shows between them. */
.row.mich .sport{margin-top:-3px;margin-bottom:8px}
.row.mich.hb .sport{margin:-10px calc(0px - var(--px,13px)) 5px;
  padding:7px var(--px,13px) 3px;border-radius:8px 8px 0 0;background:var(--band)}
.row.mich.hb .sport,.row.mich.hb .sport *{color:var(--bandink)!important}
.row.mich.trophy .sport,.row.mich.trophy .sport *{font-weight:700}
/* HE WAS THERE: a star under the crest, grey on a loss */
.tags.mdets{position:relative}
.mstar{position:absolute;left:0;top:50%;transform:translateY(-50%);width:22px;
  text-align:center;color:var(--ink);font-weight:700;font-size:15.1px;line-height:1}
.row.dimmed .mstar{color:var(--muted)}
/* A HOME MATCH PLAYED SOMEWHERE ELSE: a dagger in the bottom-left corner,
   in the same gutter the star uses. On the few cards that would carry both,
   the star takes the top and the dagger keeps the bottom. */
.mwem{position:absolute;left:0;bottom:0;width:22px;text-align:center;
  color:var(--ink);opacity:.85;font-size:14.2px;line-height:1}
.row.dimmed .mwem{color:var(--muted)}
.tags.mdets.both .mstar{top:0;transform:none}
/* TWO GREY LINES (his call 2026-10-02): a European night's day/date/network
   sits above whatever else the card has to say */
.tags.mdets{grid-area:tags;display:flex;flex-direction:column;
  align-items:flex-start;row-gap:2px;font-size:12.3px;
  letter-spacing:.05em;color:var(--muted);margin-top:5px}
.tags.mdets:empty{display:none}
.mdl{display:flex;flex-wrap:wrap;gap:7px;align-items:center;min-width:0;
  padding-left:29px}
.msep{color:var(--muted)}
/* THE NETWORK LIVES IN THE HEADER and only comes down when the header cannot
   hold it -- trimHeads puts .tvdown on the card (2026-10-06) */
.mtv{display:none}
/* THE DAY shows on its line, or in the header when the line cannot hold it */
.hhol{display:none}
.row.holup .hhol{display:inline}
.row.holup .mhol{display:none}
.row.tvdown .mtv{display:inline}
.row.tvdown .htv{display:none}
.hdow{text-transform:uppercase}

.empty{color:var(--muted);text-align:center;padding:44px 10px;font-size:13.7px}
@media (max-width:560px){h1{font-size:18.9px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

BODY = """
<div class="wrap">
<header>
  <h1>Soccer History</h1>
  <span class="count" id="count"></span>
  <span class="spacer"></span>
  <button class="iconbtn" id="clearbtn">Clear Filters</button>
</header>
<nav>
  <button data-top="spurs" aria-selected="true">Tottenham</button>
  <button data-top="epl" aria-selected="false">EPL/Rivals</button>
  <button data-top="usmnt" aria-selected="false">USMNT</button>
  <button data-top="atlanta" aria-selected="false">Atlanta</button>
</nav>
<div class="viewbar" id="viewbar" style="display:none"></div>
<div class="filters" id="filters"></div>
<div id="list"></div>
</div>
"""

MANIFEST = {
    "name": "Soccer History", "short_name": "Soccer",
    "start_url": ".", "scope": ".", "display": "standalone",
    "background_color": "#121414", "theme_color": "#121414",
    # One entry per purpose, and different files: "any" is shown as it is, so it
    # has rounded corners (his call: no pointy squares), while "maskable" fills
    # the square for Android to crop to the launcher's own shape.
    "icons": [
        {"src": "%s-%d.png" % (stem, n), "sizes": "%dx%d" % (n, n),
         "type": "image/png", "purpose": purpose}
        for n in (192, 512)
        for stem, purpose in (("icon", "any"), ("maskable", "maskable"))
    ],
}

# Bumped on every build so a redeploy is never served from the old cache.
SW = """
const CACHE="soccer-history-__BUILD__";
const ASSETS=["./","./index.html","./manifest.webmanifest"];
self.addEventListener("install",e=>{
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c=>c.addAll(
    ASSETS.map(u=>new Request(u,{cache:"reload"})))).catch(()=>{}));
});
self.addEventListener("activate",e=>{
  e.waitUntil(caches.keys().then(ks=>Promise.all(
    ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>
      self.clients.claim()));
});
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(u.host!==location.host) return;
  if(e.request.mode==="navigate"){
    e.respondWith(fetch(e.request,{cache:"no-store"})
      .catch(()=>caches.match("./index.html")));
    return;
  }
  e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request)));
});
"""


ICON_FILES = ("favicon-32.png", "icon-180.png", "icon-192.png", "icon-512.png",
              "maskable-192.png", "maskable-512.png")


def build():
    data = json.load(open(os.path.join(OUT, "games.json"), encoding="utf-8"))
    os.makedirs(SITE, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    js = open(os.path.join(HERE, "app.js"), encoding="utf-8").read().replace("__BUILD__", stamp)
    html = ("<!doctype html>\n<html lang=\"en\">\n<head>\n"
            "<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,"
            "initial-scale=1,viewport-fit=cover\">\n"
            "<title>Soccer History</title>\n"
            "<meta name=\"theme-color\" content=\"#121414\">\n"
            "<link rel=\"manifest\" href=\"manifest.webmanifest\">\n"
            # ...and its own file, never one the manifest names: sharing one is
            # what stopped Android shaping the Sports Daily icon
            "<link rel=\"icon\" type=\"image/png\" sizes=\"32x32\" "
            "href=\"favicon-32.png\">\n"
            "<link rel=\"apple-touch-icon\" href=\"icon-180.png\">\n"
            "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">\n"
            "<link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>\n"
            "<link rel=\"stylesheet\" href=\"https://fonts.googleapis.com/"
            "css2?family=Google+Sans:wght@400;500;600;700"
            "&family=Roboto+Slab:wght@700&display=swap\">\n"
            "<style>%s</style>\n</head>\n<body>%s\n"
            "<script src=\"app.js?v=%s\"></script>\n</body>\n</html>\n"
            % (CSS, BODY, stamp))
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(html)
    open(os.path.join(SITE, "app.js"), "w", encoding="utf-8").write(js)
    open(os.path.join(SITE, "sw.js"), "w", encoding="utf-8").write(SW.replace("__BUILD__", stamp))
    json.dump(MANIFEST, open(os.path.join(SITE, "manifest.webmanifest"), "w",
                             encoding="utf-8"), indent=1)
    # how light each crest is (crests.py), so the page can tell where one vanishes
    try:
        crests = json.load(open(os.path.join(HERE, "data", "crests.json"), encoding="utf-8"))
    except (OSError, ValueError):
        crests = {}
    for tid, row in crests.items():
        if row and tid in data["teams"]:
            data["teams"][tid]["lq"] = row
    json.dump(data, open(os.path.join(SITE, "games.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    # drawn once and committed: neither the build nor his machine has an image
    # library. art/icon.svg is the drawing the PNGs were made from
    for name in ICON_FILES:
        shutil.copyfile(os.path.join(HERE, "art", name), os.path.join(SITE, name))
    total = sum(os.path.getsize(os.path.join(SITE, f)) for f in os.listdir(SITE))
    print("docs/  %d matches, %.0f KB total, build %s"
          % (len(data["matches"]), total / 1024, stamp))


if __name__ == "__main__":
    build()
