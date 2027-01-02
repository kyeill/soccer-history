/* Soccer History -- the whole app. site.py copies this in and fills
   20270102-110536. Modelled on games-history's Michigan view (michCard): one card
   per match, the opponent on a colour stripe, the score in a box. */
const BUILD = "20270102-110536";
const SPURS = "367";
// the Top Six bar Spurs: they lead the Team filter
// Arsenal, Chelsea, Liverpool, Man City, Man United (his order 2026-10-02)
const TOP_SIX = ["359", "363", "364", "382", "360"];
// and the six WITH Spurs, who wear capitals on the EPL/Rivals cards and
// lead that tab's Team filter (his calls 2026-10-02)
const BIG_SIX = ["367", "359", "363", "364", "382", "360"];
let ALL = [], MATCHES = [], TEAMS = {}, CURRENT = null;
// "date|home|away" -> "NBC Saturday" / "Sky Sunday", built at load from
// the TV Windows population so his teams' cards agree with that view
let WINDOW_OF = {};
let FILT = {};
let SORT = "asc";
// the tab along the top: one view per team of his, plus EPL/Rivals, which
// holds two views of its own (2026-09-24)
let VIEW = "spurs";
let SUB = "tv";
// which population each tab reads out of the one file
function population() {
  return VIEW === "epl" ? (SUB === "tv" ? "windows" : "rivals") : VIEW;
}

const COMP = {
  PL: { name: "Premier League", short: "PL" },
  FAC: { name: "FA Cup", short: "FA Cup" },
  LC: { name: "League Cup", short: "League Cup" },
  UCL: { name: "Champions League", short: "UCL" },
  UEL: { name: "Europa League", short: "UEL" },
  UECL: { name: "Conference League", short: "UECL" },
  USC: { name: "Super Cup", short: "Super Cup" },
  // USMNT
  WC: { name: "World Cup", short: "World Cup" },
  WCQ: { name: "World Cup Qualifying", short: "WCQ" },
  GC: { name: "Gold Cup", short: "Gold Cup" },
  NL: { name: "Nations League", short: "Nations League" },
  CA: { name: "Copa América", short: "Copa América" },
  CCUP: { name: "CONCACAF Cup", short: "CONCACAF Cup" },
  CONF: { name: "Confederations Cup", short: "Confed Cup" },
  // Atlanta United
  MLS: { name: "MLS Cup Playoffs", short: "MLS Playoffs" },
  CCL: { name: "CONCACAF Champions League", short: "CCL" },
  LGC: { name: "Leagues Cup", short: "Leagues Cup" },
  USOC: { name: "U.S. Open Cup", short: "Open Cup" },
  CAMP: { name: "Campeones Cup", short: "Campeones Cup" },
};
/* EACH VIEW: its competitions in his order, its own score box until the Sheet
   colours it, and the clubs that lead its Team filter */
const VIEWS = {
  spurs: { team: SPURS, comps: ["PL", "FAC", "LC", "UCL", "UEL", "UECL", "USC"],
           box: "#132257", lead: TOP_SIX },
  // Mexico, then Canada
  usmnt: { team: "660", comps: ["WC", "WCQ", "GC", "NL", "CA", "CCUP", "CONF"],
           box: "#213065", lead: ["203", "206"] },
  atlanta: { team: "18418", comps: ["MLS", "CCL", "LGC", "USOC", "CAMP"],
             box: "#9d2235", lead: [] },
  // the two EPL/Rivals views draw two-team cards, so they need no box colour
  // both EPL/Rivals views lead with Tottenham, then the Top Six, and group
  // the rest as his own tab does (his call 2026-10-02)
  rivals: { comps: ["PL", "FAC", "LC", "UCL", "UEL", "UECL", "USC"], lead: BIG_SIX },
  windows: { comps: ["PL"], lead: BIG_SIX },
};
const ARSENAL = "359", CHELSEA = "363";
// these must read exactly as windows.py labels a match: the filter
// compares them, and an option that said "Super Sunday" while the
// matches said "Sky Super Sunday" found nothing (his catch 2026-10-02)
const WINDOWS = ["NBC Saturday", "Sky Sunday"];
/* WHAT KIND OF WINDOWS MATCH IT IS (his Type filter, 2026-10-09). These are
   the same two tests that colour the scores, so the dropdown and the card
   can never disagree: both clubs in the top six reads light blue, and one of
   them beaten or held by anybody outside it reads the upset orange.
   Tottenham is left out of the upsets exactly as they are left out of the
   orange -- their own marks on the card say it already. A fixture yet to be
   played is still a Top Six tie; it cannot yet be an upset. */
function isTopSix(m) {
  return m.team === "windows" &&
    BIG_SIX.indexOf(m.home) > -1 && BIG_SIX.indexOf(m.away) > -1;
}
function isUpset(m) {
  if (m.team !== "windows" || m.hs === null || m.hs === undefined) return false;
  const hBig = BIG_SIX.indexOf(m.home) > -1, aBig = BIG_SIX.indexOf(m.away) > -1;
  if (hBig === aBig) return false;
  if ((hBig ? m.home : m.away) === SPURS) return false;
  return hBig ? m.as >= m.hs : m.hs >= m.as;
}
// a European header wears its competition's colour, lightened to read on a
// card; the English cups stay plain
const COMP_COLOUR = { UCL: "#5b9bea", UEL: "#f68e1f", UECL: "#2fc27a", USC: "#dcdce6",
                      FAC: "#d71921", LC: "#008f5e",
  // HIS USMNT COLOURS (2026-10-16). Each reads at the weight the European
  // ones do on a dark card; the two blues sit far enough apart to tell
  // apart, and they never share a card with the Champions League blue.
  GC: "#e3b23c",        // the Gold Cup, gold
  NL: "#2bb3ad",        // the Nations League, teal
  CA: "#7f93e6",        // Copa America, CONMEBOL's blue lifted to read
  CCUP: "#1fa0e8",      // the CONCACAF Cup, blue
  WC: "#f2f2f0" };      // the World Cup, white
// HIS CUP COLOURS (2026-10-06): BOTH domestic cups wear theirs only from the
// SEMIFINALS, where the ties move to Wembley -- the rounds before are league
// clubs against non-league ones and read plain grey. Europe wears its colour
// throughout, and the Super Cup has a gold of its own.
const WEMBLEY = ["FAC", "LC"];
/* A TV WINDOW STANDS OUT on his own cards (his colours, 2026-10-08): the
   Premier League's own cyan for Sky, dropped from #14dcff to #00b4d8 so it
   reads at 6.7:1, the weight the rest of the palette sits at.
   NBC IS GOLD (his call 2026-12-30; a lifted purple, #c08cff, until then) and
   yellower than the Europa League's orange. It stops short of the upset
   yellow, #f8ee58, which can sit on the same card. */
const WINDOW_COLOUR = { "NBC Saturday": "#e6b800", "Sky Sunday": "#00b4d8" };
function headColour(m) {
  const win = windowOf(m);
  if (win) return WINDOW_COLOUR[win] || null;
  // ...except on the RIVALS tab, where the cups wear theirs from the first
  // round: the card itself carries how far they went (his call 2026-10-09)
  if (m.team !== "rivals" && WEMBLEY.indexOf(m.comp) > -1 &&
      m.stage !== "Semifinals" && m.stage !== "Final") {
    return null;
  }
  return COMP_COLOUR[m.comp] || null;
}
/* ---------- TRUE COLOURS (his calls 2026-12-30) --------------------------
   A win wears the club's real colour, as it does on games-history, instead of
   a muted wash of it:

     ONE-TEAM CARD (Tottenham, USMNT, Atlanta) -- the opponent's colour
       a win                 the card fades from it
       a win he shaded       the whole card, ending in the club's SECOND
                             colour at the bottom right corner
       a draw he shaded, or  half the colour, over half the distance
       with a solid border
     TWO-TEAM CARD (EPL/Rivals) -- the winner's colour
       a win                 the fade, on the winner's line alone
       a card a mark fills   the whole card, into the second colour

   A draw or a loss never fills, shaded or not; HIS LEG RULES still decide
   which night of a two-legged tie wears the fade. Everything printed on a
   colour has to survive it:
     trueFill  darkens a colour only until white reads on it (4.6:1), and lifts
               a near-black off the page. A LIGHT club (Dortmund, Leeds) is left
               at full strength on a filled card and takes dark type instead;
               its fade starts from a dark gold, since dark type cannot follow
               a fade down to the card.
     fitText   keeps a header's own hue and moves it only until it reads (4.5:1)
     crestOn   the crest, outlined in white where its own colour would hide it
     ringFor   a club's border, a lighter shade of its own card
   TOTTENHAM IS THE EXCEPTION, as Michigan is there: plain white with navy
   type, never darkened. A filled card of theirs ends in the navy. */
const INK = [255, 255, 247], NAVY = [19, 34, 87], BLACK = [17, 17, 20];
const PAGE = [18, 20, 20], CARD = [28, 31, 32], WHITE = [255, 255, 255];
const hexRgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const rgbHex = c => "#" + c.map(v => Math.round(v).toString(16).padStart(2, "0")).join("");
const mixRgb = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const ratio = (a, b) => contrast(rgbHex(a), rgbHex(b));
const isLight = bg => lum(rgbHex(bg)) > .35;
const FILLS = {}, FITS = {};
/* A YELLOW DARKENED GOES OLIVE, so one is turned to gold first: same strength,
   the hue moved to 43 degrees. Anything that is not a yellow is left alone. */
function golden(c) {
  const hi = Math.max.apply(null, c), lo = Math.min.apply(null, c), d = hi - lo;
  if (d < 60 || c[2] !== lo) return c;
  const hue = 60 * (c[0] === hi ? (c[1] - c[2]) / d : 2 + (c[2] - c[0]) / d);
  return hue > 43 && hue < 72 ? [hi, lo + d * 43 / 60, lo] : c;
}
// -> [r, g, b]
function trueFill(hex, filled) {
  hex = (hex || "").replace("#", "").toLowerCase();
  if (!/^[0-9a-f]{6}$/.test(hex)) hex = "6a6a70";
  const raw = hexRgb("#" + hex);
  if (filled && isLight(raw)) return raw;
  if (FILLS[hex]) return FILLS[hex];
  let c = isLight(raw) ? golden(raw) : raw, t = 0;
  while (ratio(INK, mixRgb(c, [0, 0, 0], t)) < 4.6 && t < .8) t += .01;
  c = mixRgb(c, [0, 0, 0], t);
  t = 0;
  while (ratio(mixRgb(c, WHITE, t), PAGE) < 1.75 && t < .5) t += .01;
  return (FILLS[hex] = mixRgb(c, WHITE, t).map(Math.round));
}
// toward white on a dark fill, navy on Tottenham's white, black on a light club
function fitText(hex, bg) {
  const key = hex + bg;
  if (FITS[key]) return FITS[key];
  const to = !isLight(bg) ? INK : bg === WHITE ? NAVY : BLACK;
  const c = hexRgb(hex);
  let t = 0;
  while (ratio(mixRgb(c, to, t), bg) < 4.5 && t < 1) t += .02;
  return (FITS[key] = rgbHex(mixRgb(c, to, Math.min(t, 1))));
}
/* the page's own text colours, refitted for one coloured surface: set on the
   card (or the line) they cascade to everything printed on it */
const TEXT_VARS = { ink: "#fffff7", muted: "#a3a9ab", rank: "#6ab4e3",
                    accent: "#f8ee58", loser: "#a9afb0" };
// `second` is a FILLED card's far corner (secondColour), and only a filled card's
function colourVars(bg, filled, second) {
  return "--winwash:" + rgbHex(bg) + (filled && second ? ";--second:" + second : "") + Object.keys(TEXT_VARS).map(k =>
    ";--" + k + ":" + (k === "ink" && isLight(bg) ? rgbHex(bg === WHITE ? NAVY : BLACK)
      : fitText(TEXT_VARS[k], bg))).join("") +
    (filled ? ";--line:" + rgbHex(isLight(bg) ? mixRgb(bg, BLACK, .2)
      : mixRgb(bg, WHITE, .16)) : "") + ";";
}
/* ...and the colours written INLINE -- a competition's header, his Footer
   colour -- refitted the same way. A score box carries its own background, so
   its type is left alone; one too close to a filled card, or to the second
   colour the boxes at the right can sit on, takes a hairline. */
// A TV WINDOW'S COLOUR (--mq) IS PRINTED EXACTLY, readable or not (his call
// 2026-12-31 for games-history's Marquee games): only a card of nearly the same
// colour turns it white, and a light card still takes dark type.
function inlineOn(html, bg, filled, second) {
  html = html.replace(/style="color:(#[0-9a-f]{6})(;--mq:1)?/gi, (m, c, mq) =>
    !mq || isLight(bg) ? 'style="color:' + fitText(c, bg)
      : apart(hexRgb(c), bg) < 38 ? 'style="color:#fffff7' : m);
  return !filled ? html : html.replace(/style="background:(#[0-9a-f]{6});/gi,
    (m, c) => ratio(hexRgb(c), bg) >= 1.8 &&
      !(second && ratio(hexRgb(c), hexRgb(second)) < 1.8) ? m
      : m + "box-shadow:inset 0 0 0 1px " + (isLight(bg) ? "#00000059" : "#ffffff59") + ";");
}
/* HIS CLUB COLOURS (his review on the Club Colors page, 2026-12-31): the card, the
   border and the crest he chose, by ESPN team id, printed as he picked them. The card
   beats ESPN's colour and harvest.COLOUR_FIX. A club not listed follows the rules:
   ESPN's colour, and a border a lighter shade of it. No club's border is ever WHITE,
   which is Tottenham's. The corner colours from the same review are in SECOND. */
const CLUB_CARD = {
  "382": "6cabdd", "360": "da291c", "83": "a50044",  // Manchester City, Manchester United, Barcelona
  "183": "fedd00", "20232": "f7b5cd", "373": "0b4088",  // Columbus Crew, Inter Miami CF, Ipswich Town
  "227": "ffd400", "139": "000000", "17362": "9bcde4",  // América, Ajax, Minnesota United FC
  "189": "ce0e2d", "94": "ff6f00", "432": "fdb912",  // New England Revolution, Valencia, Galatasaray
};
const CLUB_BORDER = {
  "382": "1c6bb0", "364": "00b2a9", "360": "f0a02c",  // Manchester City, Liverpool, Manchester United
  "359": "e20520", "363": "3562a1", "371": "1bb1e7",  // Arsenal, Chelsea, West Ham United
  "86": "efc444", "83": "2164a5",  // Real Madrid, Barcelona
};
const CLUB_CREST = { "110": "" };  // Inter in its own colours, on its blue card
// a club ESPN paints plain white wears its second colour: white is Tottenham's
function clubColour(id) {
  if (CLUB_CARD[id]) return CLUB_CARD[id];
  const t = TEAMS[id] || {};
  const c = (t.color || t.alt || "6a6a70").toLowerCase();
  return c === "ffffff" && t.alt ? t.alt : c;
}
function winFill(id, filled) {
  if (id === SPURS) return WHITE;
  return trueFill(clubColour(id), filled);
}
/* A CLUB'S SECOND COLOUR, the corner a filled card runs into (his call
   2026-12-31, from games-history). ESPN's alternate is no use here: it is this
   season's away shirt (Arsenal navy, Bournemouth lilac). So these are typed: the
   pairing he gives the club's home kit in his Sheet's score boxes where he has
   one, and the club's own colours where he does not. A club not listed takes
   ESPN's, and one with nothing that differs stays solid. */
const SECOND = {
  // England
  "359": "ffffff", "362": "95bfe5", "349": "000000",  // Arsenal, Aston Villa, Bournemouth
  "337": "fefe2b", "331": "ffffff", "379": "99d6ea",  // Brentford, Brighton, Burnley
  "363": "ffffff", "384": "c4122e", "368": "ffffff",  // Chelsea, Crystal Palace, Everton
  "370": "ffffff", "306": "000000", "373": "ffffff",  // Fulham, Hull, Ipswich
  "357": "1e3674", "375": "fdbe11", "364": "00b2a9",  // Leeds, Leicester, Liverpool
  "301": "002d62", "382": "1c6bb0", "360": "f0a02c",  // Luton, Man City, Man United
  "361": "000000", "381": "fff200", "393": "ffffff",  // Newcastle, Norwich, Forest
  "398": "000000", "376": "ffffff", "366": "000000",  // Sheff United, Southampton, Sunderland
  "318": "ffffff", "367": "132257", "395": "ed2127",  // Swansea, Tottenham, Watford
  "383": "122f67", "371": "1bb1e7", "380": "000000",  // West Brom, West Ham, Wolves
  "347": "ffffff", "336": "ffffff", "369": "ffffff",  // Cardiff, Stoke, Middlesbrough
  "335": "ffffff", "334": "ffffff", "385": "ffffff",  // Huddersfield, QPR, Portsmouth
  "387": "ffb81c", "399": "ffffff", "3891": "ffffff",  // Bradford, Sheff Wed, Fleetwood
  "372": "ffffff", "394": "ffffff", "391": "ffffff",  // Charlton, Preston, Millwall
  // Europe
  "132": "ffffff", "124": "000000", "125": "e1000f",  // Bayern, Dortmund, Frankfurt
  "11420": "ffffff", "122": "ffffff", "160": "da291c",  // Leipzig, Cologne, Paris
  "174": "ffffff", "176": "ffffff", "83": "004d98",  // Monaco, Marseille, Barcelona
  "86": "ffffff", "1068": "ffffff", "102": "005187",  // Real Madrid, Atletico, Villarreal
  "243": "ffffff", "110": "000000", "103": "000000",  // Sevilla, Inter, Milan
  "111": "ffffff", "104": "f0bc42", "109": "ffffff",  // Juventus, Roma, Fiorentina
  "139": "d2122e", "140": "ffffff", "148": "ffffff",  // Ajax, AZ, PSV
  "1929": "ffffff", "437": "ffffff", "432": "a90432",  // Benfica, Porto, Galatasaray
  "435": "ffffff", "2290": "ffffff", "1963": "293484",  // Olympiacos, Red Star, CSKA
  "2497": "ffdd00", "2980": "000000", "13294": "000000",  // APOEL, Bodo/Glimt, Wolfsberger
  "494": "ffffff", "600": "ffffff", "909": "ffffff",  // Slavia, Dnipro, Copenhagen
  "597": "ffffff", "440": "ffffff",  // Dinamo Zagreb, Dynamo Kyiv
  // the rest of his review
  "8357": "f9ce00", "593": "008800", "8354": "f4d21d",  // AEL Limassol, Anzhi Makhachkala, Asteras Tripoli
  "498": "ffffff", "5270": "ffffff", "344": "003362",  // Dinamo Tbilisi, Tromso, Wycombe Wanderers
  "989": "0a4b9c", "339": "ffffff", "4411": "ffffff",  // FC Basel, Colchester United, LASK Linz
  "635": "000000", "3713": "009448", "303": "ffffff",  // Newport County, Paços de Ferreira, Rochdale
  "154": "000000", "397": "ffffff", "279": "ffffff",  // Vitesse, Barnsley, Doncaster Rovers
  "529": "000000", "622": "ffffff", "389": "ffffff",  // Elfsborg, Ferencvaros, Gillingham
  "7911": "ffffff", "2952": "ffffff", "611": "ffffff",  // Hoffenheim, Lokomotiv Plovdiv, Maccabi Haifa
  "20771": "c9ae79", "278": "ffffff", "345": "ffffff",  // Marine, Morecambe, Tranmere Rovers
  "105": "000000", "175": "ffd100", "94": "141418",  // Atalanta, Lens, Valencia
  "131": "000000", "1895": "e00505", "169": "000000",  // Bayer Leverkusen, Besiktas, Rennes
};
// how different two colours LOOK, hue included: 0 is the same
function apart(a, b) {
  const lab = c => {
    const v = c.map(x => (x /= 255) <= .04045 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4));
    const f = t => t > .008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
    const x = f((v[0] * .4124 + v[1] * .3576 + v[2] * .1805) / .95047),
      y = f(v[0] * .2126 + v[1] * .7152 + v[2] * .0722),
      z = f((v[0] * .0193 + v[1] * .1192 + v[2] * .9505) / 1.08883);
    return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
  };
  a = lab(a); b = lab(b);
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
}
function secondColour(id, bg) {
  const h = (SECOND[id] || (TEAMS[id] || {}).alt || "").toLowerCase();
  return /^[0-9a-f]{6}$/.test(h) && apart(hexRgb("#" + h), bg) > 20 ? "#" + h : null;
}
/* HOW MUCH OF A CREST STANDS OFF A COLOUR, 0 to 1. `steps` is its lightness at
   eleven even steps (crests.py); 2.2:1 is where a mark starts to read. */
function stands(steps, bg) {
  const y = lum(rgbHex(bg));
  let n = 0;
  for (let i = 0; i < 40; i++) {
    const at = (i + .5) / 4, k = Math.floor(at);
    const v = steps[k] + (steps[Math.min(k + 1, 10)] - steps[k]) * (at - k);
    if ((Math.max(v, y) + .05) / (Math.min(v, y) + .05) >= 2.2) n++;
  }
  return n / 40;
}
/* THE CREST ON A COLOUR (his pick 2026-12-30 from three): its own colours with a
   thin white outline where they would vanish -- Arsenal's red on Arsenal red.
   ESPN's white version goes on instead where it has a good one (Liverpool,
   Forest, Juventus), and a one-colour line mark (Olympiacos) turns white.
   All-white for everyone made blank shields, and blank flags. */
function crestOn(id, bg) {
  const t = TEAMS[id] || {}, src = t.logo || "", q = t.lq || {};
  const as = (kind, url) => ({ src: url || src, cls: kind ? " " + kind : "" });
  if (id === SPURS) return as(isLight(bg) ? "" : "white");
  if (id in CLUB_CREST) return as(CLUB_CREST[id]);
  if (!q.l || stands(q.l, bg) >= .4) return as("");
  if (q.d && stands(q.d, bg) >= .6) return as("", src.replace("/500/", "/500-dark/"));
  if (isLight(bg)) return as("");
  if (src.indexOf("/countries/") < 0 && stands(q.l, bg) <= .05) return as("white");
  return as("edge");
}
// `on` is crestOn's answer, or nothing for a crest on a plain card. A club ESPN
// keeps no crest for (Dnipro, dissolved) leaves a blank, not a broken image
function crestImg(id, on) {
  const c = on || { src: (TEAMS[id] || {}).logo || "", cls: "" };
  return '<img class="crest' + c.cls + '" loading="lazy" src="' + esc(c.src) +
    '" alt="" onerror="this.style.visibility=&quot;hidden&quot;">';
}
/* A CLUB'S BORDER IS A LIGHTER SHADE OF ITS CARD (his call 2026-12-31, from
   games-history): a quarter of the way to white, further for a club too dark for
   that to show on the page. It was ESPN's colour brightened, which put a gold
   border round Manchester United. */
function ringFor(id) {
  if (CLUB_BORDER[id]) return "#" + CLUB_BORDER[id];
  const c = mixRgb(winFill(id, false), WHITE, .25);
  let k = 0;
  while (ratio(mixRgb(c, WHITE, k), PAGE) < 3 && k < 1) k += .01;
  return rgbHex(mixRgb(c, WHITE, k));
}
/* THE HEADER BAND of a special win, [strip, type] */
function bandOf(c) {
  return [c, c === "#ffffff" ? rgbHex(NAVY)
    : ratio(WHITE, hexRgb(c)) >= 4.5 ? "#ffffff" : rgbHex(BLACK)];
}
// a border on a FILLED card: any other colour is stepped until it shows there
function ringOn(hex, bg) {
  if (ratio(hexRgb(hex), bg) >= 1.6) return hex;
  let t = 0;
  const to = isLight(bg) ? BLACK : WHITE;
  while (ratio(mixRgb(hexRgb(hex), to, t), bg) < 2.2 && t < .8) t += .02;
  return rgbHex(mixRgb(hexRgb(hex), to, t));
}
function teamColour(id) {
  const t = TEAMS[id] || {};
  return t.color || t.alt || "6a6a70";
}
function esc(s) {
  return String(s).replace(/[&<>"]/g,
    c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}
function fmtDate(d) {
  return String(+d.slice(5, 7)) + "/" + String(+d.slice(8, 10)) + "/" + d.slice(0, 4);
}
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/* THE DATES HE SPELLS OUT (2026-10-06): one match of his own -- City away,
   19 February 2022 -- and EVERY WIN ON 21 SEPTEMBER, whatever the year. */
const SPELLED = ["2022-02-19"];
function spelled(m) {
  return SPELLED.indexOf(m.date) > -1 ||
    (m.date.slice(5) === "09-21" && m.result === "W");
}
function dateOf(m) {
  if (!spelled(m)) return fmtDate(m.date);
  return MONTHS[+m.date.slice(5, 7) - 1] + " " + (+m.date.slice(8, 10)) +
    ", " + m.date.slice(0, 4);
}
function fmtTime(t) {
  if (!t || t === "TBD") return "TBD";
  const p = t.split(":"), h = +p[0] % 12 || 12;
  return h + ":" + p[1] + (+p[0] < 12 ? "am" : "pm");
}
function seasonLabel(y) { return y + "-" + String((y + 1) % 100).padStart(2, "0"); }

// ESPN lists the network beside its streams ("NBC, Peacock"); the TV channel
// wins, the stream only when there is nothing else
const NET_RANK = ["NBC", "CBS", "USA Network", "CNBC", "MSNBC", "NBCSN",
                  "ESPN", "ESPN2", "FS1",
                  "FOX", "TNT", "truTV", "CBSSN", "Telemundo", "Universo", "UniMás"];
const STREAMERS = ["Peacock", "Paramount+", "ESPN+", "Max", "HBO Max", "fuboTV"];
function primaryNet(nets, season) {
  if (!nets || !nets.length) return "";
  // PEACOCK WINS OVER NBCSN FROM 2021-22 (his call 2026-10-06), the season
  // NBCSN closed -- a listing naming it after that is the feed's memory, not
  // where he watched
  if (season >= 2021 && nets.indexOf("Peacock") > -1 &&
      nets.indexOf("NBCSN") > -1) {
    return "Peacock";
  }
  const rank = n => NET_RANK.indexOf(n) > -1 ? NET_RANK.indexOf(n)
    : STREAMERS.indexOf(n) > -1 ? 900 + STREAMERS.indexOf(n) : 500;
  let best = nets[0];
  nets.forEach(n => { if (rank(n) < rank(best)) best = n; });
  // every source's spelling of the channel reads as he says it (2026-10-02)
  return best === "USA Net" || best === "USA" ? "USA Network" : best;
}

// HIS OWN TWO MARKS (2026-10-06), both read straight off his Sheet: a WHITE
// border makes a night SPECIAL, and any shade or border at all makes it
// MEMORABLE -- so every special night is a memorable one too.
function borderWord(m) {
  return String(((m.mx || {}).border || "")).trim();
}
function isSpecial(m) {
  // EVERY TROPHY IS SPECIAL (his call 2026-10-06), border or no border --
  // which today means the 2025 Europa League and nothing else
  if (isFinal(m) && m.result === "W") return true;
  const w = borderWord(m);
  return !!w && colourOf(w) === "#ffffff";
}
function isMemorable(m) {
  return !!(m.mx || {}).shade || !!borderWord(m);
}
/* A NETWORK'S SHORT NAME, kept for last (his call 2026-10-06). It is used
   only when his line still wraps with the full one -- "Paramount+ 3:00pm |
   Solanke 15', 54', Kulusevski 46', Son 88'" is the one card that needs it
   today, and it reads "P+ 3:00pm" there and nowhere else. */
// CBS All Access and FOX Soccer Plus are spelled out whatever happens, as he
// asked (2026-10-06), so they are not in here
const NET_SHORT = { "Paramount+": "P+", "NBC Sports Gold": "NBC Gold",
  "NBC Sports App": "NBC App", "PL Extra Time": "PL Extra",
  "CBS Sports Golazo": "CBS Golazo", "B/R Live": "B/R" };
function shortNets(s) {
  let out = String(s);
  Object.keys(NET_SHORT).forEach(k => { out = out.split(k).join(NET_SHORT[k]); });
  return out;
}
/* A EUROPEAN TIE THEY WENT OUT OF (his filter, 2026-10-09): the collapsed
   ties, and the one-off knockouts they lost -- a final, a qualifying round
   played once. A group or league phase is not a knockout. */
function isElim(m) {
  if (m.team !== "rivals") return false;
  // A DOMESTIC CUP FINAL THEY LOST IS AN ELIMINATION TOO (his call
  // 2026-10-16): it is the night they went out, whatever the trophy.
  if (m.comp === "FAC" || m.comp === "LC") {
    return m.stage === "Final" && m.result === "L";
  }
  if (["UCL", "UEL", "UECL"].indexOf(m.comp) < 0) return false;
  if (m.stage === "Group Stage" || m.stage === "League Phase") return false;
  return !!m.legs || m.result === "L";
}
/* THE ROUNDS A UNITED STATES SIDE CAN GO OUT IN (his call 2026-10-16).
   Concacaf qualifying calls its group phases "Third Round" and "Fourth
   Round", and they are tables, not ties -- the United States met Jamaica
   twice in 2012 with four other sides in the same group. THIRD PLACE is not
   an elimination either: they were already out when they got there. */
const US_KNOCKOUT = ["Round of 32", "Round of 16", "Second Round",
                     "Quarterfinals", "Semifinals", "Final"];
const NORTH_AMERICA = ["USA", "Canada", "Mexico"];
function usKnockout(m) { return US_KNOCKOUT.indexOf(m.stage) > -1; }
function wentOut(m) {
  // a tie over two legs goes out on the aggregate, not on either night
  return m.leg ? m.through === false : m.result === "L";
}
/* WHO SCORED, on the cards he wants it on (his call 2026-10-16): every World
   Cup win or draw, and a knockout win anywhere else. The harvest keeps the
   list on every match they did not lose, so this rule can change without a
   refetch. */
function usScorers(m) {
  if (m.team !== "usmnt" || !m.scorers || !m.scorers.length) return false;
  if (m.comp === "WC") return m.result === "W" || m.result === "D";
  // ...and OUTSIDE THE WORLD CUP, only a final (his call 2026-10-16): a Gold
  // Cup quarterfinal won 6-0 was five names on a line that could not hold
  // them, and it is not the night anyone remembers.
  return m.stage === "Final" && m.result === "W";
}
/* IN NORTH AMERICA THE CARD NAMES THE CITY (his call 2026-10-16) -- home,
   away or neutral, because that is where he could have been. Anywhere else
   it names one only on neutral ground, as every tab already did. */
function usPlace(m) {
  if (NORTH_AMERICA.indexOf(m.country) > -1) {
    return ((m.city || m.place || "").split(",")[0] || "").trim();
  }
  // anywhere else, the city it has always shown on neutral ground
  return m.where === "N" && m.place ? cityOf(m) : "";
}
function upcoming(m) { return !!m.upcoming || !!m.status; }

/* WHICH SLOT A LEAGUE MATCH KICKED OFF IN (his call 2026-12-03), read on the
   UK clock, which is the clock a window is defined on -- the Eastern one
   drifts by an hour in the weeks when the two countries change at different
   dates. Saturday splits three ways around the 3pm blackout.

   STANDARD IS THE WHOLE 3 O'CLOCK HOUR, not 15:00 to the minute: ESPN files
   two of them late (15:07 in April 2014, 15:15 in April 2023) and they are
   plainly the same slot. Nothing else kicks off on a Saturday between 15:15
   and 17:30, so the hour boundary costs nothing.

   WEEKDAY IS EVERY MONDAY-TO-FRIDAY MATCH, evening or not, so the five
   options leave none of the 532 out. He asked for "Weeknight" and renamed it
   on 2026-12-03 once the thirteen that are not one turned up: eight Boxing
   Days and two 28 Decembers in the afternoon, three New Year's Days at 17:30.
   The festive programme, in other words, which the holiday marks already
   name on the cards themselves.

   Premier League only: the cups and Europe have no window. */
function plWindow(m) {
  if (m.comp !== "PL" || !m.uk || !m.ukdow) return null;
  const mins = +m.uk.slice(0, 2) * 60 + +m.uk.slice(3, 5);
  if (m.ukdow === "Sun") return "sun";
  if (m.ukdow !== "Sat") return "week";
  if (mins < 15 * 60) return "satearly";
  return mins < 16 * 60 ? "satstd" : "satlate";
}
const PL_WINDOW = [["Early Saturday", "satearly"], ["Standard", "satstd"],
                   ["Late Saturday", "satlate"], ["Sunday", "sun"],
                   ["Weekday", "week"]];
// the button cycles in this order, and its label is the state it is IN --
// as the sort button's is (2026-12-03)
const WHEN = [["all", "All Matches"], ["done", "Completed"], ["up", "Upcoming"]];
function won(m) { return m.result === "W"; }
function lost(m) { return m.result === "L"; }
function isFinal(m) {
  return m.stage === "Final" || m.stage === "MLS Cup" || m.comp === "USC" || m.comp === "CAMP";
}
/* KNOCKOUTS (his call 2026-09-21): every European knockout round -- not the
   group stage or league phase, and not qualifying -- plus the semi-finals and
   finals of the FA Cup and the League Cup, and the Super Cup */
function isKnockout(m) {
  // USMNT and Atlanta: every round that is not a group, a league phase or
  // qualifying
  if (m.team !== "spurs") {
    return m.comp !== "WCQ" && !/^(Group|League)/.test(m.stage || "");
  }
  if (m.comp === "USC") return true;
  if (m.comp === "FAC" || m.comp === "LC") return /^(Semifinals|Final)/.test(m.stage || "");
  if (m.comp === "UCL" || m.comp === "UEL" || m.comp === "UECL") {
    return !m.qual && ["Group Stage", "League Phase", "Playoff Round", ""]
      .indexOf(m.stage || "") < 0;
  }
  return false;
}
// the neutral-ground cards -- finals and FA Cup semi-finals -- lift the round
// and the PLACE into the header, like a Michigan tournament card
function bigStage(m) {
  // ...for USMNT and Atlanta only a FINAL: every tournament match of the
  // national team is neutral, and a frame on all of them would say nothing
  return m.team === "spurs" ? m.where === "N" : m.where === "N" && isFinal(m);
}
// "Inglewood, California" -> "Inglewood"
function cityOf(m) { return (m.place || "").split(",")[0]; }

/* THE HEADER. The Premier League reads by MATCHWEEK; a cup match names its
   competition and round. A match off the weekend names its day. */
function stageText(m) {
  const c = COMP[m.comp];
  // HOW IT ENDED, at the end of the header (his calls 2026-10-06):
  //     FA Cup Quarterfinals (4-3 Pen)
  //     League Cup Fourth Round (ET)
  //     UEL Round of 16 (2nd Leg: 3-3 agg, 4-3 Pen)
  // A shootout always follows extra time, so ET is said only when there was
  // no shootout. The first leg settles nothing, so it says only which leg.
  const how = m.pens ? m.pens + " Pen" : (m.aet ? "ET" : "");
  let tail;
  if (m.leg === 1) tail = "1st Leg";
  else if (m.leg === 2) {
    const inner = [];
    if (m.agg) inner.push(m.agg + " agg");
    if (how) inner.push(how);
    tail = "2nd Leg" + (inner.length ? ": " + inner.join(", ") : "");
  } else tail = how;
  // IT IS HANDED BACK SEPARATELY (his call 2026-10-06), because it belongs at
  // the very END of the header -- after a final's city: "2025 UEFA Super Cup |
  // Udine (4-3 Pen)".
  const end = tail ? " (" + tail + ")" : "";
  if (m.comp === "USC") return { full: "UEFA Super Cup", short: "Super Cup", end: end };
  // a one-match event is its own name: MLS Cup, the Campeones Cup
  if (m.stage === "MLS Cup") return { full: "MLS Cup", short: "MLS Cup", end: end };
  if (m.comp === "CAMP" || m.comp === "CCUP") return { full: c.name, short: c.short,
                                                       end: end };
  let st = (m.stage || "").replace(/ Replay$/, " (Replay)");
  // Europe reads SHORT and without its season (his call 2026-10-06): "UEL
  // Group Stage", not "2015-16 Europa League: Group Stage". A FINAL is spelled
  // out and keeps its year, which cardHead puts in front: "2019 Champions
  // League Final".
  const euro = m.comp === "UCL" || m.comp === "UEL" || m.comp === "UECL";
  const name = euro && !isFinal(m) ? c.short : c.name;
  // a round shortens further only if the header would wrap: "League Cup Third
  // Round" -> "League Cup R3" (his overflow check 2026-10-02)
  const ROUND_SHORT = { "First Round": "R1", "Second Round": "R2",
    "Third Round": "R3", "Fourth Round": "R4", "Fifth Round": "R5",
    "Sixth Round": "R6", "Quarterfinals": "QF", "Semifinals": "SF",
    "Round of 32": "R32", "Round of 16": "R16", "League Phase": "Lg Phase" };
  let shortSt = st;
  Object.keys(ROUND_SHORT).forEach(k => {
    if (shortSt.indexOf(k) === 0) shortSt = ROUND_SHORT[k] + shortSt.slice(k.length);
  });
  // the matchday rides at the end of a group or league phase (his call
  // 2026-10-07): "UEL Group Stage MD4"
  if (m.md) { st += " MD" + m.md; shortSt += " MD" + m.md; }
  return { full: name + " " + st, short: c.short + " " + shortSt, end: end };
}
/* HIS HEADER AND HIS LINES BELOW (2026-10-02).

   A PREMIER LEAGUE match spells its day out and keeps the date and network
   underneath:
       [MW1] Sunday 9:00 AM
       4/12/2026 | USA Network
   and when the card has something of its own to say, those move up beside a
   shortened day, leaving the bottom line to him:
       [MW1] SUN 9:00 AM | 4/12/2026 | USA Network
       Son 12', Kane 64'
   A CUP OR A EUROPEAN NIGHT names the round up top, so its day, date and
   network already have a line to themselves -- and anything else takes a
   FOURTH line (his call 2026-10-02):
       2018-19 CHAMPIONS LEAGUE: SEMIFINALS (2ND LEG)
       Ajax 2  3
       WED 5/8/2019 | TNT 3:00pm
       Llorente 87', Moura 90'+5 */
const DAY_FULL = { SUN: "Sunday", MON: "Monday", TUE: "Tuesday",
  WED: "Wednesday", THU: "Thursday", FRI: "Friday", SAT: "Saturday" };
/* A HOLIDAY THAT WILL NOT FIT GIVES UP ITS NAME BEFORE ANYTHING LEAVES THE
   LINE (his call 2026-10-12): "New Year's Day 2015" reads "NYD 2015". Boxing
   Day and Thanksgiving have no shorter name worth having, so they keep
   theirs and trimHeads moves on to the network instead. */
function holShort(h) { return String(h).replace("New Year's Day", "NYD"); }
function holMark(h) {
  const t = holShort(h);
  return t === h ? "" : ' data-hol="' + esc(h) + '" data-hol-short="' +
    esc(t) + '"';
}
function windowOf(m) {
  if (m.comp !== "PL") return null;
  // A WINDOWS CARD KNOWS ITS OWN WINDOW, so it wears the gold and the blue
  // his own tab does (his call 2026-10-09). It had been the only one of the
  // three populations whose headers stayed grey.
  if (m.team === "windows") return m.window || null;
  // his own cards and the rivals' both name two clubs
  const me = m.team === "spurs" ? SPURS : m.team === "rivals" ? m.rival : null;
  if (!me) return null;
  const home = m.home ? me : m.opp, away = m.home ? m.opp : me;
  return WINDOW_OF[m.date + "|" + home + "|" + away] || null;
}
function cardHead(m) {
  // USMNT and Atlanta carry no TV -- day, date and time only (his call)
  const net = m.team === "spurs" ? primaryNet(m.nets, m.season) : "";
  const tv = (net ? net + " " : "") + fmtTime(m.time);
  const dow = m.dow.toUpperCase();
  // the day spells itself out while it has the line to itself, and shortens
  // when the date and network move up beside it
  // THE DAY SPELLS ITSELF OUT WHEN NOTHING ELSE WAS ON (his call 2026-10-12):
  // no other Premier League, FA Cup or League Cup match kicked off inside the
  // hour. It used to depend on how busy the card was, which said nothing
  // about the match. `pick` is the one the card uses; `long` and `short` stay
  // because the holiday branch still needs both shapes of the SAME choice.
  const dayTime = { long: (DAY_FULL[dow] || dow) + " " + fmtTime(m.time),
                    short: dow + " " + fmtTime(m.time) };
  dayTime.pick = m.solo ? dayTime.long : dayTime.short;
  const win = windowOf(m);
  if (m.comp === "PL") {
    const wk = m.mw != null ? "[MW" + m.mw + "]" : "Premier League";
    if (win) {
      // HIS WINDOW SHAPE (2026-10-02):
      //     [MW9] Sky Sunday 12:30pm
      //     10/26/2025 | USA Network
      // The window names the day, so the time is all the header needs; the
      // date and network read below, where every other league card puts them,
      // and his details take a line under that. Saturday's window already
      // says NBC, so it does not say it twice.
      return { head: wk + " " + (win === "NBC Saturday" ? esc(win)
                 : '<span class="hstage" data-short="' +
                   esc(win.replace("Sky ", "")) + '">' + esc(win) + "</span>") +
                 " " + fmtTime(m.time),
               down: [dateOf(m)].concat(
                 net && net !== "NBC" ? [net] : []) };
    }
    return { head: wk, dayTime: dayTime,
             tail: [dateOf(m)].concat(net ? [net] : []) };
  }
  const s = stageText(m);
  const lab = s.full !== s.short
    ? '<span class="hstage" data-short="' + esc(s.short) + '">' + esc(s.full) + "</span>"
    : esc(s.full);
  const big = bigStage(m);
  // how it ended reads LAST, after a final's city (his call 2026-10-06)
  const end = esc(s.end || "");
  // the year leads a final, as it does a Michigan tournament card -- in Europe
  // too, now that the label no longer carries the season: "2019 UCL Final".
  // The city of a final rides up there with it.
  // A UNITED STATES HEADER ALWAYS OPENS WITH THE YEAR (his call 2026-10-16),
  // and it is the year of the MATCH, not of the tournament it leads to: the
  // qualifiers played in 2021 read "2021 World Cup Qualifying", not 2022.
  const usmnt = m.team === "usmnt";
  // THE GROUND GOES IN THE FOOTER (his call 2026-10-16). He allowed an
  // exception for cards that also list scorers; the header cannot take it --
  // the year, the round, the ground and the date put five World Cup group
  // cards onto two lines, and these labels have no short form to give up.
  // ...and the Nations League reads by the year of its FINAL, which the
  // harvest works out from the edition (2026-10-16)
  const year = usmnt || big
    ? String(usmnt && m.cycle ? m.cycle : m.date.slice(0, 4)) + " " : "";
  // a final's city rides up here on his own tab; on the United States tab
  // the ground is the footer's, so the header must not say it as well --
  // the 2021 Nations League final read DENVER twice (caught 2026-10-16)
  const head = year + lab +
    (big && !usmnt && m.place ? " | " + esc(cityOf(m)) : "") + end;
  // EVERY CUP -- the domestic ones, Europe, and his other teams' tournaments --
  // carries nothing but the round up top, so the day, date, network and time
  // have a line of their own below the score.
  const down = [dow + " " + dateOf(m), tv];
  // THE GROUND IS THE LINE'S, not the network's: it is handed back on its
  // own rather than pushed into `down`, so it never rides up to the header
  // with the time and come back down with it. Keeping the time up there is
  // what lets the 2026 World Cup group card hold its scorers (2026-10-16).
  const foot = usmnt ? usPlace(m)
    : (!big && m.team !== "spurs" && m.where === "N" && m.place ? cityOf(m) : "");
  return { head: head, down: down, ground: foot };
}

/* ---------- colour words from his Sheet --------------------------------- */
const COLOUR_WORDS = { white: "#ffffff", black: "#111114", navy: "#132257",
  blue: "#1d4ed8", "light blue": "#6cabdd", "sky blue": "#6cabdd", red: "#c8102e",
  yellow: "#fdd20e", gold: "#c28c19", grey: "#8a8a92", gray: "#8a8a92",
  green: "#1d7a3a", orange: "#f68e1f", purple: "#5b2a86", pink: "#fd1272",
  lilac: "#b7a4d6", teal: "#0f8b8d", maroon: "#7a1f2b", silver: "#c0c0c0",
  claret: "#7a263a", cream: "#f3ead3" };
function colourOf(v) {
  const s = String(v || "").trim();
  if (/^#?[0-9a-f]{6}$/i.test(s)) return "#" + s.replace("#", "");
  return COLOUR_WORDS[s.toLowerCase()] || null;
}
function lum(hex) {
  const v = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(x => x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
}
// white or near-black, whichever reads on the box
function inkFor(bg) { return lum(bg) > 0.4 ? "#111114" : "#ffffff"; }
function contrast(a, b) {
  const x = lum(a), y = lum(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
/* INK THAT VANISHES INTO A LIGHT BOX (his call 2026-10-06). His European
   kits put a near-white number on the white shirt -- #d9d9d9 on #ffffff reads
   at 1.4:1 and simply is not there on a phone. On a LIGHT box only, the ink
   is darkened a step at a time until it can be seen, which leaves it silver
   rather than navy. A dark box is left alone: Palace's red on blue and City's
   white on sky are his kits and his business. */
function visibleInk(bg, fg) {
  if (!fg || fg.length !== 7 || !bg || bg.length !== 7) return fg;
  if (lum(bg) <= 0.6 || contrast(bg, fg) >= 2.4) return fg;
  let p = [1, 3, 5].map(i => parseInt(fg.slice(i, i + 2), 16));
  const hex = q => "#" + q.map(c => c.toString(16).padStart(2, "0")).join("");
  for (let n = 0; n < 40 && contrast(bg, hex(p)) < 2.4; n++) {
    p = p.map(c => Math.max(0, Math.round(c * 0.94) - 1));
  }
  return hex(p);
}
function paintBox(bg, fg) {
  return ' style="background:' + bg + ";color:" +
    visibleInk(bg, fg || inkFor(bg)) + '"';
}
function card(m) {
  const opp = TEAMS[m.opp] || { card: m.opp };
  const mx = m.mx || {};
  const up = upcoming(m);
  const L = lost(m), W = won(m);
  const h = cardHead(m);
  const where = m.where === "A" ? "at " : m.where === "N" ? "vs. " : "";
  // the league phase (2024-25 on): the opponent's position rides in front of
  // its name on a knockout card, as a conference-tournament seed does
  const seed = m.opp_lp ? '<span class="rkin">' + m.opp_lp + "</span> " : "";
  const fin = m.fin || "";
  let name = opp.card || opp.name;
  // his Case column: "UPPER" puts the opponent in capitals
  if (String(mx.case || "").trim().toUpperCase() === "UPPER") name = name.toUpperCase();
  // TWO SCORE BOXES (his call 2026-09-21): Spurs', then the opponent's, each
  // coloured from his Sheet. Until he gives colours, Spurs is navy and white
  // and the opponent wears its own colour. A loss is italic; extra time or a
  // shootout underlines both.
  // HIS TEAM'S BOX ALWAYS COMES FIRST (his call 2026-10-05), home or away or
  // on neutral ground -- the card is read down his column, not the fixture's.
  // It read home-then-away from 2026-09-21 until then.
  // ITALICS on both: any loss, and a Premier League draw with a club outside
  // the Top Six.
  // An UNDERLINE marks only the WINNER'S box when it took extra time or
  // penalties.
  // A NIGHT INSIDE A TIE HE WON IS NOT A DEFEAT (his call 2026-10-06): City
  // 2019 was beaten 4-3 and the score stands upright, like the card around it
  const italic = !up && m.through !== true && (L || (m.comp === "PL" &&
    m.result === "D" && TOP_SIX.indexOf(m.opp) < 0));
  const lineUs = !up && (m.aet || m.pens) && W;
  const lineThem = !up && (m.aet || m.pens) && L;
  const boxCls = line => "sc mbox" + (line ? " u" : "") + (italic ? " l" : "");
  // NO KIT, NO COLOUR (his calls 2026-10-06, extended to every tab
  // 2026-10-07): a match still to come wears plain grey boxes, and so does
  // any match he has not given a kit -- which today means all of USMNT and
  // Atlanta, until he colours them.
  const GREY = "#6a6a70";
  const plain = up || !mx.team_bg;
  const usBg = plain ? GREY : (colourOf(mx.team_bg) || VIEWS[m.team].box);
  const themBg = plain ? GREY
    : (colourOf(mx.opp_bg) || "#" + teamColour(m.opp).replace("#", ""));
  const usBox = '<span class="' + boxCls(lineUs) + '"' +
    paintBox(usBg, plain ? null
      : (colourOf(mx.team_font) || (mx.team_bg ? null : "#ffffff"))) + ">" +
    (up ? "" : m.us) + "</span>";
  const themBox = '<span class="' + boxCls(lineThem) + '"' +
    paintBox(themBg, plain ? null : colourOf(mx.opp_font)) + ">" +
    (up ? "" : m.them) + "</span>";
  // NOTHING RIDES BESIDE THE BOXES any more: the header carries the aggregate
  // and the shootout both (his calls 2026-10-06).
  // AN AWARDED MATCH SHOWS NO SCORE AT ALL (his call 2026-10-06): Rennes at
  // home in 2021 was never played -- UEFA gave it to them 3-0 -- so a score
  // on the card would say it was.
  // ONE BUBBLE ON THE UNITED STATES CARDS (his call 2026-10-16), the way
  // games-history reads a Lions score: "2-1", his side first as it is in
  // both boxes everywhere else. ATLANTA CARRIES NO BUBBLE AT ALL -- the
  // games-history banded card, where the figures sit bare on the line.
  const oneBox = m.team === "usmnt";
  const joined = '<span class="' + boxCls(lineUs || lineThem) + '"' +
    paintBox(GREY, null) + ">" + (up ? "" : m.us + "-" + m.them) + "</span>";
  const boxes = m.awarded ? "" :
    '<span class="boxes">' + (oneBox ? joined : usBox + themBox) + "</span>";
  // HIS LEG RULES (2026-10-06). A two-legged tie is one result, so the TIE
  // decides how each night reads, not the night's own score:
  //   WON the tie   leg 1 lost  -- grey, but NOT struck through
  //                 leg 1 level -- the colour bar, not bold
  //                 leg 2       -- always coloured; bold only if it was a win
  //   LOST the tie  leg 1 won   -- coloured, never bold
  //                 leg 1 lost  -- grey and struck, as any defeat
  //                 leg 2 won   -- no colour, but not struck either
  //                 leg 2 else  -- struck
  // A level first leg of a LOST tie settled nothing either way: grey, plain.
  // A MATCH NOBODY PLAYED IS NOT STRUCK THROUGH (his call 2026-10-07):
  // Rennes at home in 2021 was awarded 3-0 and never kicked off, so the card
  // reads plain -- no score, no colour, no line through their name.
  let bar = W, bold = W, struck = L && !m.awarded;
  if (m.leg && m.through === true) {
    struck = false;
    if (m.leg === 2) bar = true;
    else bar = W || m.result === "D";
  } else if (m.leg && m.through === false) {
    if (m.leg === 2) { bar = false; bold = false; struck = m.result !== "W"; }
    else bold = false;
  }
  // HIS BORDER COLUMN: a colour word, a hex, or "Opponent" for their colour.
  // A final he did not win, or a neutral night of Tottenham's, wears a grey
  // frame without being asked, dashed on a loss. A WIN never does (see below).
  let dashed = false;
  let bc = null;
  const bword = String(mx.border || "").trim().toLowerCase();
  if (bword === "opponent") bc = ringFor(m.opp);
  else if (bword) bc = colourOf(bword) || COMP_COLOUR[bword.toUpperCase()] || null;
  if (!bc && bigStage(m) && !up && !W) {
    bc = "#8a8a92";
    if (L) dashed = true;
  }
  // ELIMINATED (his call 2026-10-07): the night Tottenham went out of a
  // knockout wears a dashed grey border, and so does the first leg of that
  // tie -- the two of them are one result. A group or league phase is not a
  // knockout, so a defeat there is just a defeat.
  const CUPS = ["FAC", "LC", "UCL", "UEL", "UECL"];
  const phase = m.stage === "Group Stage" || m.stage === "League Phase";
  if (!bc && !up && CUPS.indexOf(m.comp) > -1 && !phase &&
      (m.leg ? m.through === false : L)) {
    bc = "#8a8a92";
    dashed = true;
  }
  // THE SAME FOR THE UNITED STATES (his call 2026-10-16): every knockout
  // they went out of, in any of their competitions.
  if (!bc && !up && m.team === "usmnt" && usKnockout(m) && wentOut(m)) {
    bc = "#8a8a92";
    dashed = true;
  }
  // A SPECIAL WIN FILLS ITS HEADER, NOT ITS BORDER (his calls 2026-12-31, from
  // games-history): a colour he typed in Border (White, UEL), or a final won, is
  // the band across the top. The border goes back to the opponent, and is there
  // only where his Sheet has one: a final he left blank has the band alone.
  let band = null;
  if (W && bc && !dashed && bword !== "opponent") { band = bc; bc = ringFor(m.opp); }
  else if (W && isFinal(m)) band = COMP_COLOUR[m.comp] || "#e8e8e8";
  // ONLY A WIN FILLS (his call 2026-12-30). A DRAW HE SHADED, OR ONE WITH A
  // SOLID BORDER (his call 2026-12-31), takes a softer fade than a win: half
  // the colour, over half the distance -- unless his leg rules already give
  // it the win's fade. A dashed border is a defeat, and colours nothing.
  const filled = !!mx.shade && W;
  const soft = m.result === "D" && !bar && (!!mx.shade || (!!bc && !dashed));
  const bg = filled || bar ? winFill(m.opp, filled)
    : soft ? mixRgb(winFill(m.opp, false), CARD, .5).map(Math.round) : null;
  const second = filled ? secondColour(m.opp, bg) : null;
  const oppLine = '<div class="tl' + (bar ? " won" : "") + (bold ? " bold" : "") +
    (struck ? " struck" : "") + '"><span class="mstripe">' +
    crestImg(m.opp, bg && crestOn(m.opp, bg)) +
    '<span class="nm mnm"><span class="mn">' + esc(where) + seed + esc(name) +
    "</span>" + (fin ? '<span class="mfin' + (fin === "^" ? " tight" : "") +
      '">' + esc(fin) + "</span>" : "") +
    "</span></span>" + boxes + "</div>";

  // THE LINES BELOW THE SCORE: plain grey details, pipes between. What the
  // card has of its own goes in parts; the day, date and network find their
  // place around it (see cardHead's note).
  const parts = [];
  // HIS WORDS LEAD when he wrote them in front of the instruction (2026-10-09)
  if (mx.say_pre) parts.push(mx.say_pre);
  // the scorer and minute, already worded by the harvest ("Kane 86'")
  if (m.late_win && !m.scorers) parts.push(m.late_win);
  if (m.late_eq && !m.scorers) parts.push(m.late_eq);
  // every Tottenham scorer, on a win or a draw with the Top Six -- always the
  // whole list, in order, even when one of them won or saved it late (his
  // calls 2026-10-02), so the late line is left off those cards
  if (m.scorers && (m.team !== "usmnt" || usScorers(m))) {
    parts.push(m.scorers.join(", "));
  }
  if (m.status) parts.push("Postponed");
  // HIS OWN WORDS COME LAST (2026-10-06): the Notes column, and whatever of
  // his Footer column was not an instruction -- the harvest has already told
  // them apart and left the text in `say`.
  if (mx.note) parts.push(mx.note);
  // his Footer column paints the line when the WHOLE cell is a colour word --
  // anything longer is words of his, and words are printed, not read (his
  // call 2026-10-07). This has to happen HERE, while parts is still being
  // filled: it read after the rows were built, and five cards said nothing.
  const footer = String(mx.footer || "").trim();
  const footCol = colourOf(footer);
  if (mx.say && !footCol) parts.push(mx.say);
  // HIS SHAPES (2026-10-02). A cup's day/date/network line is always there and
  // his own details take a fourth; a league match keeps the day up top and
  // sends the date and network below -- unless it needs that line for him.
  // NO CARD REACHES A FOURTH LINE (his call 2026-10-06). Whatever he has to
  // say -- scorers, a late winner, a note -- is the THIRD line and nothing
  // else, so the date goes up to the end of the header and the network goes
  // with it. When the header cannot hold the network, trimHeads drops it back
  // down in front of his line, where it loses nothing by being.
  const rows = [];
  let head = h.head;
  const dateUp = d => ' | <span class="hdate">' + esc(d) + "</span>";
  const tvUp = c => '<span class="htv"> | ' + esc(c.join(" | ")) + "</span>";
  if (m.holiday) {
    // THE DAY ITSELF LEADS THE LINE BELOW (his call 2026-10-09), and the date
    // with it, which drops its three-letter day -- the holiday has already
    // said which day it was:
    //     UEL Group Stage MD5
    //     THANKSGIVING | 11/27/2014 | ESPN3 3:05pm
    //     [MW18] Saturday 10:00am
    //     BOXING DAY | 12/26/2014 | PL Extra Time
    const base = (h.down || h.tail || []).map(p => String(p));
    // A HOLIDAY THAT CARRIES ITS YEAR IS the date, so the date does not
    // repeat: "New Year's Day 2023 | Peacock" (his call 2026-10-09)
    const dated = /\d{4}$/.test(m.holiday);
    if (dated) base.shift();
    else if (h.down && base.length) base[0] = base[0].replace(/^[A-Za-z]{3} /, "");
    if (parts.length) {
      // ...unless he has something to say as well, and then the date and the
      // network ride up as they do on any other busy card, so the line is the
      // day and his words: "New Year's Day 2014 | Adebayor 34', Eriksen 66'"
      head += h.dayTime ? " " + h.dayTime.pick : "";
      if (!dated && base.length) head += dateUp(base.shift());
      if (base.length) head += tvUp(base);
      rows.push({ items: [m.holiday].concat(parts), tv: 0, hol: true });
    } else {
      head += h.dayTime ? " " + h.dayTime.pick : "";
      rows.push({ items: [m.holiday].concat(base), tv: 0, hol: true });
    }
    // AND THE DAY IS KEPT UP HERE TOO, hidden: if that line still will not
    // hold it -- the 5-3 against Chelsea, five scorers deep -- trimHeads
    // shows this one instead (his call 2026-10-09)
    head += '<span class="hhol"> | <span' + holMark(m.holiday) + ">" +
      esc(m.holiday) + "</span></span>";
  } else if (h.down) {
    const gnd = h.ground ? [h.ground] : [];
    if (parts.length) {
      const chunk = h.down.slice(1);
      head += dateUp(h.down[0]) + (chunk.length ? tvUp(chunk) : "");
      rows.push({ items: chunk.concat(gnd).concat(parts), tv: chunk.length });
    } else {
      rows.push({ items: h.down.concat(gnd), tv: 0 });
    }
  } else if (parts.length) {
    const tail = h.tail || [];
    head += (h.dayTime ? " " + h.dayTime.pick : "") +
      (tail.length ? dateUp(tail[0]) : "");
    const chunk = tail.slice(1);
    if (chunk.length) head += tvUp(chunk);
    rows.push({ items: chunk.concat(parts), tv: chunk.length });
  } else {
    head += h.dayTime ? " " + h.dayTime.pick : "";
    rows.push({ items: h.tail || [], tv: 0 });
  }

  let cls = " mich" + (L ? " dimmed" : "") + (filled ? " mwash" : bg ? " wfade" : "") + (soft ? " wsoft" : "") +
    (oneBox ? " onebox" : "") + (m.team === "atlanta" ? " nobox" : "") + (bc && dashed ? " predash" : "") +
    (band ? " hb" : "") + (W && isFinal(m) ? " trophy" : "");
  let ring = band ? "--band:" + bandOf(band)[0] + ";--bandink:" + bandOf(band)[1] + ";" : "";
  if (bc) {
    cls += " celebrate";
    ring += "--celeb:" + (filled && isLight(bg) && !CLUB_BORDER[m.opp] ? ringOn(bc, bg) : bc);
  }
  const headCol = headColour(m), mq = windowOf(m) ? ";--mq:1" : "";
  const html = '<div class="row' + cls + '" data-id="' + m.id + '" style="' +
    (bg ? colourVars(bg, filled, second) : "") + ring + '">' +
    '<div class="sport"' + (headCol ? ' style="color:' + headCol + mq + '"' : "") + "><span>" +
    head + "</span></div>" +
    '<div class="teams">' + oppLine + "</div>" +
    '<div class="tags mdets' + (mx.attended && m.elsewhere ? " both" : "") +
      '">' + (mx.attended ? '<span class="mstar">*</span>' : "") +
    // A HOME MATCH PLAYED SOMEWHERE ELSE wears a dagger in the corner (his
    // call 2026-10-09) -- the asterisk was already his, for a match he was
    // at. The ground itself is in the tooltip.
    (m.elsewhere ? '<span class="mwem" title="Home match played at ' +
      esc(m.elsewhere) + '">†</span>' : "") +
    // his Footer colour word paints the line his own details sit on
    rows.map((r, i) => '<span class="mdl"' +
      (footCol && i === rows.length - 1 ? ' style="color:' + footCol + '"' : "") + ">" +
      // the network's own pieces carry .mtv: hidden here while the header
      // holds them, shown when trimHeads sends them down
      r.items.map((p, j) => {
        // the bar in FRONT of a hidden piece goes with it, so a line never
        // opens with a stray one (caught on his cards 2026-10-06)
        const holSep = r.hol && j <= 1 ? " mhol" : "";
        const holBit = r.hol && !j ? " mhol" : "";
        return (j ? '<span class="msep' + (j <= r.tv ? " mtv" : "") + holSep +
            '">|</span>' : "") +
          '<span class="mdet' + (j < r.tv ? " mtv" : "") + holBit + '"' +
          (holBit ? holMark(p) : "") +
          (shortNets(p) !== p ? ' data-net="' + esc(p) + '" data-net-short="' +
            esc(shortNets(p)) + '"' : "") + ">" + esc(p) + "</span>";
      })
        .join("") + "</span>").join("") +
    "</div></div>";
  return bg ? inlineOn(html, bg, filled, second) : html;
}

/* A TWO-TEAM CARD, for the matches that are nobody's of his: the TV windows
   and the rivals' results. Away line then home line, as games-history's cards
   read, the winner's line fading from its own colour. */
// THE TOP SIX IN CAPITALS on these cards (his call 2026-10-02) -- the five
// without Spurs, who read in plain case like everyone else (his call
// 2026-10-05). BIG_SIX still leads that tab's Team filter.
function bigName(id, t, rivals) {
  const n = (t || TEAMS[id] || {}).card || (t || {}).name || id;
  // the RIVALS tab capitalises Tottenham and nobody else; the TV Windows tab
  // shouts the Top Six AND Tottenham with them (his calls 2026-10-09)
  const caps = rivals ? id === SPURS : BIG_SIX.indexOf(id) > -1;
  return caps ? n.toUpperCase() : n;
}
/* A EUROPEAN KNOCKOUT ON THE RIVALS TAB NAMES ITS SEASON (his call
   2026-10-09): "2024-25 UCL Quarterfinals". A group or league phase does
   not -- the date beside it already says which season it was. */
/* A NEUTRAL GROUND READS IN THE HEADER (his call 2026-10-16), after the
   round: "2026 League Cup Final | Wembley", "2026 UCL Final | Budapest".
   Only where the match was actually played on one. */
function neutral(m) {
  return m.where === "N" && m.place
    ? ' <span class="msep">|</span> ' + esc(cityOf(m)) : "";
}
function euroYear(m) {
  const euro = ["UCL", "UEL", "UECL"].indexOf(m.comp) > -1;
  if (!euro || m.stage === "Group Stage" || m.stage === "League Phase") return "";
  return seasonLabel(m.season) + " ";
}
function twoCard(m) {
  const wins = m.team === "windows";
  // THE HOME SIDE IS ON TOP, AND THE SCORE READS HOME-AWAY (his call
  // 2026-10-09), which is how football lists a result everywhere else.
  // These cards read away-over-home from 2026-10-02 until then.
  //
  // A TIE OVER TWO LEGS HAS NO HOME SIDE (his call 2026-10-09): neither
  // night is the card, so it keeps its own order -- opponent first and rival
  // second, as the two leg scores in the header do -- and takes the top line
  // for the opponent.
  const homeId = m.legs ? m.opp
    : wins ? m.home : (m.home ? m.rival : m.opp);
  const awayId = m.legs ? m.rival
    : wins ? m.away : (m.home ? m.opp : m.rival);
  const hs = m.legs ? m.them : wins ? m.hs : (m.home ? m.us : m.them);
  const as = m.legs ? m.us : wins ? m.as : (m.home ? m.them : m.us);
  const up = hs === null || hs === undefined;
  // a shootout decides who won: the RESULT knows it, the score does not
  const rivalWon = !wins && m.result === "W", rivalLost = !wins && m.result === "L";
  // A COLLAPSED TIE is the opponent's: the rival went out of it, whatever
  // the second leg's own score said (2026-10-09)
  const winId = up ? null
    : wins ? (hs > as ? homeId : as > hs ? awayId : null)
    : m.legs ? m.opp
    : rivalWon ? m.rival : rivalLost ? m.opp : null;
  // HIS TWO CLUBS ARE NEVER IN BOLD (2026-10-02): a win of Arsenal's or
  // Chelsea's is coloured like any other, but their name and score stay plain
  const rivals = m.team === "rivals";
  // the league-phase seed, in front of the name as it is on his own cards
  const seedOf = id => {
    const n = id === m.rival ? m.rival_lp : id === m.opp ? m.opp_lp : null;
    return n ? '<span class="rkin">' + n + "</span> " : "";
  };
  // THE HEADER, IN PIECES so a phone breaks it between fields and never in
  // the middle of a channel's name (410px, 2026-10-02)
  const segs = [];
  let right = "";
  if (wins) {
    // HIS WINDOW HEADER (2026-10-02). The window, the time and the date, and
    // NO NETWORK -- naming it as well was what pushed a phone to two lines:
    //     [MW1] NBC Saturday 12:30pm | 8/22/2026
    //     [MW1] Sky Sunday 11:30am | 8/23/2026
    // Saturday's window still says NBC, since it is part of the window's name.
    // A SKY SUNDAY NAMES ITS US CHANNEL (his call 2026-10-15), as the same
    // match does on his own tab. An NBC SATURDAY does not: his own rule says
    // one of those was on NBC or it is no window of his, so printing it would
    // say the same thing twice.
    //
    // THE WINDOW ITSELF NEVER SHORTENS (his call 2026-10-15) -- "Sunday"
    // without the Sky is the one word worth keeping -- so it carries no
    // data-short and the NETWORK gives way instead, which is all that is
    // needed: nine cards of 359, every one of them NBC Sports Gold or
    // NBC Sports App.
    const wnet = m.window === "Sky Sunday" ? primaryNet(m.nets, m.season) : "";
    segs.push("[MW" + m.mw + "] " + '<span class="hstage">' + esc(m.window) +
      "</span> " + fmtTime(m.time) +
      (wnet ? ' | <span class="hnet"' +
        (shortNets(wnet) !== wnet ? ' data-net="' + esc(wnet) +
          '" data-net-short="' + esc(shortNets(wnet)) + '"' : "") + ">" +
        esc(wnet) + "</span>" : ""));
    // THE DATE SITS AT THE FAR RIGHT (his call 2026-10-09), lined up with the
    // scores below it, which is why it wears no bar
    right = '<span class="hdate">' + fmtDate(m.date) + "</span>";
  } else {
    const st = stageText(m);
    const win = windowOf(m);
    const lab = '<span class="hstage" data-short="' + esc(st.short) + '">' +
      esc(st.full) + "</span>";
    const date = '<span class="hdate">' + fmtDate(m.date) + "</span>";
    // the same rule as his own tab (his call 2026-10-12)
    const dow = m.dow.toUpperCase();
    const dayTime = (m.solo ? (DAY_FULL[dow] || dow) : dow) + " " + fmtTime(m.time);
    if (m.comp === "PL") {
      // HIS ORDER (2026-10-09): "[MW5] 9/19/2026 | SAT 10:00am", the window
      // standing in for the day where there was one
      segs.push((m.mw != null ? "[MW" + m.mw + "] " : "Premier League ") + date);
      // THE WINDOW NEVER SHORTENS HERE EITHER (his call 2026-10-15): "Sunday"
      // without the Sky is the word worth keeping, so it carries no
      // data-short. It only ever bit on a Sky Sunday anyway -- stripping
      // "Sky " from "NBC Saturday" leaves it as it was.
      segs.push(win ? '<span class="hstage">' + esc(win) + "</span> " +
        fmtTime(m.time) : dayTime);
    } else if (m.comp === "FAC" || m.comp === "LC") {
      // A DOMESTIC CUP CARRIES THE ROUND AND NOTHING ELSE (his call
      // 2026-10-09): no date, no time -- but THE YEAR LEADS IT (his call
      // 2026-10-16), as it leads a European knockout, and A NEUTRAL GROUND
      // FOLLOWS: "2026 League Cup Final | Wembley".
      segs.push(m.date.slice(0, 4) + " " + lab + esc(st.end || "") + neutral(m));
    } else if (m.legs) {
      // A TIE THEY WENT OUT OF (his call 2026-10-09): the round, then both
      // legs with the rival's score second -- "(1-0, 2-2)", "(1-0, 1-1 ET)",
      // "(1-0, 0-1; 4-3 pen)". The score boxes carry the aggregate, and the
      // date and time go, because neither night is the whole story.
      segs.push(euroYear(m) + '<span class="hstage" data-short="' + esc(st.short) +
        '">' + esc(st.full) + "</span> (" + esc(m.legs[0]) + ", " + esc(m.legs[1]) +
        (m.legs_aet ? " ET" : "") +
        (m.pens ? "; " + esc(m.pens) + " pen" : "") + ")");
    } else {
      // "UCL Group Stage | 12/11/2013 | WED 2:45pm"
      segs.push(euroYear(m) + lab + esc(st.end || "") + neutral(m));
      // A NEUTRAL GROUND MEANS A ONE-OFF -- every one of the fourteen on this
      // tab is a final, a Super Cup or a Wembley semifinal -- so it carries
      // the round and the ground and nothing else, exactly as a domestic cup
      // does (2026-10-16). Four fields is what pushed Budapest to two lines.
      if (!neutral(m)) {
        segs.push(date);
        segs.push(dayTime);
      }
    }
  }
  const winner = winId;
  const late = rivals ? (m.late_win || m.late_eq || "") : "";
  // the shootout is in the round's own label now ("League Cup Final (4-3
  // Pen)"), so this card no longer says it twice (2026-10-06)
  // HIS TOTTENHAM MARKS (2026-10-02), the way Michigan's TV windows read: a
  // white border on a Tottenham win or a draw with the Top Six, a dashed grey
  // one on a loss or a draw with anyone else, and a win over the Top Six
  // fills the card in white. Cards without Spurs wear nothing.
  // NBC KEEPS THE LEFT COLUMN AND SKY THE RIGHT (his call 2026-10-09), so a
  // matchweek with two Sundays and no Saturday leaves the gap it really had.
  // Only where there are two columns to keep it in: a phone has one.
  let cls = wins ? (m.window === "NBC Saturday" ? " col-nbc" : " col-sky") : "";
  let ring = "";
  // whose colour the card wears: the winner's, unless a mark below says other
  let paint = winner;
  const mark = (colour, fill) => {
    cls += " celebrate" + (fill ? " mwash" : "");
    ring = "--celeb:" + colour;
  };
  // THE TWO OF THEM MEETING FILLS NOTHING (his call 2026-10-16): a card
  // washed in Arsenal's red to mark a defeat of Chelsea's reads as though
  // the colour were the point, when both clubs are his rivals. The border
  // still says which round it was.
  const derby = rivals && (m.rival === ARSENAL ? m.opp === CHELSEA
    : m.opp === ARSENAL);
  if (rivals && !up) {
    // HIS MARKS ON A RIVAL'S CARD (2026-10-09). A cup counts from the
    // semifinal; a European knockout counts when they went out of it, the
    // Champions League filled and the others bordered. And a Tottenham
    // result outranks all of it: a win fills the card in white, a draw
    // takes the white border.
    const KNOCK = m.stage !== "Group Stage" && m.stage !== "League Phase";
    const euro = ["UCL", "UEL", "UECL"].indexOf(m.comp) > -1;
    const col = COMP_COLOUR[m.comp] || "#8a8a92";
    if (m.comp === "FAC" || m.comp === "LC") {
      // BEATEN BY A CLUB OUTSIDE THE TOP FLIGHT (his call 2026-10-27): the
      // card is FILLED in the colour of whoever did it and wears NO BORDER.
      // It outranks the round: going out to a Championship side is the
      // story whichever round it was.
      if (m.minnow && m.result === "L") {
        cls += " mwash";
        paint = m.opp;
      } else if (m.stage === "Final") {
        mark(col, true);
        // the fill is the club that beat them, as it is in Europe (his call
        // 2026-10-09); the border stays the competition's
        paint = m.opp;
      } else if (m.stage === "Semifinals") mark(col, false);
    }
    // a tie they went out of counts however the second leg itself ended
    if (euro && KNOCK && (m.legs || m.result === "L")) {
      mark(col, m.comp === "UCL");
      // THE FILL IS THE OPPONENT'S COLOUR (his call 2026-10-09) -- the club
      // that put them out -- while the border stays the competition's
      if (m.comp === "UCL") paint = m.opp;
    }
    if (m.opp === SPURS && m.result === "L") {
      // a Tottenham win fills the card WHITE, not navy (his call 2026-10-09)
      mark("#ffffff", true);
      paint = SPURS;
    } else if (m.opp === SPURS && m.result === "D") {
      mark("#ffffff", false);
    }
  }
  if (wins && !up) {
    // A BAD NIGHT FOR EITHER OF THEM (his call 2026-10-09): Arsenal or
    // Chelsea beaten, or held by anyone outside the top six, borders the card
    // in the colour of the club that did it. The two of them playing each
    // other is nobody's bad night, so it wears nothing, and a draw with the
    // top six is a point dropped by both.
    ["359", "363"].forEach(r => {
      if (m.home !== r && m.away !== r) return;
      const rHome = m.home === r, them = rHome ? m.away : m.home;
      if (them === "359" || them === "363") return;
      const rs = rHome ? hs : as, os = rHome ? as : hs;
      if (rs > os) return;
      if (rs === os && BIG_SIX.indexOf(them) > -1) return;
      mark(ringFor(them), false);
    });
    // ...and a GOOD night of theirs is played down (his call 2026-10-09):
    // a win of theirs, or a draw with the top six, takes the weight off BOTH
    // scores, not just their own
    if (["359", "363"].some(r => {
      if (m.home !== r && m.away !== r) return false;
      const rs = m.home === r ? hs : as, os = m.home === r ? as : hs;
      const them = m.home === r ? m.away : m.home;
      return rs > os || (rs === os && BIG_SIX.indexOf(them) > -1);
    })) cls += " scsoft";
    // HIS RANKING COLOURS, the ones the CFB cards wear (2026-10-09): two of
    // the top six meeting reads light blue, and one of them beaten or held by
    // anyone else reads the upset orange. Tottenham stays out of the orange --
    // their own marks say it already.
    if (isTopSix(m)) cls += " scbig";
    else if (isUpset(m)) cls += " scup";
  }
  if (wins && !up && (m.home === SPURS || m.away === SPURS)) {
    const usHome = m.home === SPURS;
    const us = usHome ? hs : as, them = usHome ? as : hs;
    const big = TOP_SIX.indexOf(usHome ? m.away : m.home) > -1;
    if (us > them || (us === them && big)) {
      cls += " celebrate";
      ring = "--celeb:#ffffff";
      // a win over the Top Six fills the card WHITE (his call 2026-10-09;
      // it was the navy from 2026-10-02 until then)
      if (us > them && big) { cls += " mwash"; paint = SPURS; }
    } else {
      // A LOSS, OR A DRAW WITH ANYONE OUTSIDE THE TOP SIX: the dashed grey
      // border, and the scores go grey and lose their weight too (his call
      // 2026-10-09), which outranks the blue and the orange
      cls += " celebrate predash scgrey";
      ring = "--celeb:#8a8a92";
    }
  }
  if (derby) { cls = cls.replace(/ mwash/g, ""); }
  // the colour goes under the winner's line, or under the whole card
  const filled = / mwash\b/.test(cls);
  const bg = up || derby || !paint ? null : winFill(paint, filled);
  const second = filled && bg ? secondColour(paint, bg) : null;
  if (filled && ring) ring = ring.replace(/#[0-9a-f]{6}/i, c => ringOn(c, bg));
  const line = (id, score, other) => {
    const t = TEAMS[id] || {};
    const win = !up && (winId ? id === winId : score > other);
    const lit = win && bg && !filled;
    return '<div class="tl2' + (win ? " won" : "") + (lit && bg === WHITE ? " flat" : "") +
      (win && (id === "359" || id === "363") ? " nobold" : "") + '"' +
      (lit ? ' style="' + colourVars(bg) + '"' : "") + '>' +
      crestImg(id, bg && (filled || lit) ? crestOn(id, bg)
        : id === SPURS ? crestOn(id, PAGE) : null) +
      '<span class="nm">' + seedOf(id) + esc(bigName(id, t, rivals)) + "</span>" +
      // SETTLED PAST NINETY MINUTES UNDERLINES THE WINNER'S SCORE (his calls
      // 2026-10-27), as it does on his own cards -- a shootout, or extra time
      // without one. The header says "(5-3 Pen)" as well; the underline is
      // what tells you at a glance WHICH side took it.
      '<span class="sc' +
      (!up && (m.pens || m.aet) && winId && id === winId ? " u" : "") +
      '">' + (up ? "" : score) + "</span></div>";
  };
  // the bar belongs to the field it introduces, so a wrap never leaves one
  // dangling at the end of a line
  const head = segs.map((x, i) => "<span>" +
    (i ? '<span class="msep">|</span> ' : "") + x + "</span>").join("") +
    (right ? '<span class="hright">' + right + "</span>" : "");
  const headCol = headColour(m), mq = windowOf(m) ? ";--mq:1" : "";
  const html = '<div class="row two' + cls + '" data-id="' + m.id +
    '" style="' + (filled && bg ? colourVars(bg, true, second) : "") + ring + '">' +
    '<div class="sport"' + (headCol ? ' style="color:' + headCol + mq + '"' : "") + ">" +
    head + "</div>" +
    '<div class="teams">' + line(homeId, hs, as) + line(awayId, as, hs) + "</div>" +
    // THE GOAL THAT DID FOR THEM, under the two clubs (his call 2026-10-09)
    (late ? '<div class="tags mdets"><span class="mdl"><span class="mdet">' +
      esc(late) + "</span></span></div>" : "") +
    "</div>";
  return filled && bg ? inlineOn(html, bg, true, second) : html;
}

/* ---------- filters ------------------------------------------------------ */
function isEpl() { return VIEW === "epl"; }
function defaults() {
  // Spurs open on the current season; USMNT and Atlanta on their latest year
  // with a match (the national team plays in only some years)
  const years = MATCHES.map(m => m.season);
  // RIVALS OPENS ON ARSENAL, THIS SEASON, OLDEST FIRST (his call
  // 2026-10-09). It opened on every year, newest first, until then.
  const rivals = VIEW === "epl" && SUB === "rivals";
  const open = rivals || VIEW === "spurs" ? CURRENT
    : (years.length ? Math.max.apply(null, years) : null);
  return { season: open, comp: null, team: null, hl: null, ko: false,
           type: null, rival: rivals ? ARSENAL : null, net: null,
           kit: null, elim: false, when: "all", plw: null };
}
// a Premier League year is a season: 2026-27, not 2026 (his call
// 2026-10-02). USMNT and Atlanta play calendar years, so they keep theirs.
function yearLabel(y) {
  return VIEW === "spurs" || isEpl() ? seasonLabel(y) : String(y);
}
function passes(m, skip) {
  if (skip !== "season" && FILT.season != null && m.season !== FILT.season) return false;
  if (skip !== "comp" && FILT.comp && m.comp !== FILT.comp) return false;
  if (skip !== "team" && FILT.team) {
    const ids = m.team === "windows" ? [m.home, m.away] : [m.opp];
    if (ids.indexOf(FILT.team) < 0) return false;
  }
  if (skip !== "net" && FILT.net && primaryNet(m.nets, m.season) !== FILT.net) {
    return false;
  }
  if (skip !== "kit" && FILT.kit && (m.mx || {}).kit !== FILT.kit) return false;
  if (skip !== "plw" && FILT.plw && plWindow(m) !== FILT.plw) return false;
  // no skip: the button is not a menu, and letting it narrow the OTHER menus
  // is the point -- pick Upcoming and the Year list holds only years with one
  if (FILT.when && FILT.when !== "all"
      && (FILT.when === "done") === upcoming(m)) return false;
  // THE TYPE OF A WINDOWS MATCH (his call 2026-10-09): what happened on the
  // card, or which window it was. It replaced the Window menu, which offered
  // only the latter.
  if (skip !== "type" && FILT.type) {
    if (FILT.type === "big" ? !isTopSix(m)
      : FILT.type === "upset" ? !isUpset(m)
      : m.window !== FILT.type) return false;
  }
  if (skip !== "rival" && FILT.rival && m.rival !== FILT.rival) return false;
  if (FILT.ko && !isKnockout(m)) return false;
  if (FILT.elim && !isElim(m)) return false;
  if (skip !== "hl" && FILT.hl) {
    // the equalizers sit under Late Winners, loose label and all (his call
    // 2026-10-06)
    if (FILT.hl === "late_win" && !m.late_win && !m.late_eq) return false;
    if (FILT.hl === "special" && !isSpecial(m)) return false;
    if (FILT.hl === "memorable" && !isMemorable(m)) return false;
  }
  return true;
}
function visible() {
  const out = MATCHES.filter(m => passes(m));
  out.sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1));
  if (SORT === "desc") out.reverse();
  return out;
}
function select(kind, allLabel, pairs, current) {
  return '<select class="fsel" data-kind="' + kind + '">' +
    '<option value="">' + allLabel + "</option>" +
    pairs.map(p => p[1] === null
      ? "<option disabled>" + esc(p[0]) + "</option>"
      : '<option value="' + esc(p[1]) + '"' +
        (String(current) === String(p[1]) ? " selected" : "") + ">" + esc(p[0]) +
        "</option>").join("") + "</select>";
}
function group(label, inner) {
  return '<div class="fgroup"><span class="flabel">' + label + "</span>" + inner + "</div>";
}
const BAR = ["─".repeat(12), null];
function filterBar() {
  // each list offers only what the OTHER filters leave, so a choice can never
  // return nothing
  // THE CHOSEN YEAR STAYS IN THE LIST even when nothing else leaves a match
  // in it, as every other menu here already keeps its own choice. Without it
  // the menu fell back to reading "All Years" while that year was still being
  // filtered on -- visible from the moment Upcoming stopped clearing the Year
  // (his call 2026-12-03): pick 2020-21, cycle to Upcoming, and the list is
  // rightly empty but the menu said it was showing everything.
  const years = new Set(MATCHES.filter(m => passes(m, "season")).map(m => m.season));
  if (FILT.season != null) years.add(FILT.season);
  const seasons = Array.from(years).sort((a, b) => b - a);
  let h = group("Year", select("season", "All Years",
    seasons.map(y => [yearLabel(y), y]), FILT.season));
  // TV Windows picks a window instead of a competition; Rivals picks the club
  if (VIEW === "epl" && SUB === "tv") {
    h += group("Type", select("type", "All Types",
      [["Top Six", "big"], ["Upsets", "upset"], BAR]
        .concat(WINDOWS.map(w => [w, w])), FILT.type));
  }
  if (VIEW === "epl" && SUB === "rivals") {
    h += group("Rival", select("rival", "Both Rivals",
      [[(TEAMS[ARSENAL] || {}).card || "Arsenal", ARSENAL],
       [(TEAMS[CHELSEA] || {}).card || "Chelsea", CHELSEA]], FILT.rival));
  }
  const comps = new Set(MATCHES.filter(m => passes(m, "comp")).map(m => m.comp));
  if (!(VIEW === "epl" && SUB === "tv")) h += group("Competition", select("comp", "All Competitions",
    VIEWS[population()].comps.filter(c => comps.has(c) || c === FILT.comp).map(c => [COMP[c].name, c]),
    FILT.comp));
  // TEAM: Spurs list the Top Six, then the other English clubs, then everyone
  // abroad -- a club counts as English if it ever met Spurs in an English
  // competition. USMNT leads with Mexico and Canada; Atlanta is alphabetical.
  const lead = VIEWS[population()].lead;
  const seen = new Set();
  MATCHES.filter(m => passes(m, "team")).forEach(m => {
    if (m.team === "windows") { seen.add(m.home); seen.add(m.away); }
    else seen.add(m.opp);
  });
  if (FILT.team) seen.add(FILT.team);
  // a TV Windows match names no opponent -- it names two clubs, and both are
  // English, so they are read off the card itself (2026-10-02)
  const english = VIEW === "spurs" || isEpl()
    ? new Set([].concat.apply([], MATCHES
        .filter(m => ["PL", "FAC", "LC"].indexOf(m.comp) > -1)
        .map(m => m.team === "windows" ? [m.home, m.away] : [m.opp])))
    : new Set(MATCHES.map(m => m.opp));
  const nameOf = id => (TEAMS[id] || {}).card || id;
  const alpha = ids => ids.sort((a, b) => nameOf(a).localeCompare(nameOf(b)))
    .map(id => [nameOf(id), id]);
  const ids = Array.from(seen);
  // ...then the clubs of Spain, France, Italy and Germany together, and
  // everyone else last (his call 2026-10-02)
  const euro4 = id => ((TEAMS[id] || {}).grp === "euro4");
  // his order at the head of that group (2026-10-02)
  const EURO_LEAD = ["Atlético Madrid", "Barcelona", "Real Madrid", "Bayern Munich",
                     "Borussia Dortmund", "Milan", "Inter Milan", "Juventus",
                     "Paris Saint-Germain"];
  // the English clubs split in two (his call 2026-10-02): those Spurs have met
  // in the PREMIER LEAGUE at least once, then the cup-only ones. Read off the
  // whole archive, not the current view, so the lists do not shuffle.
  const inPL = new Set(ALL.filter(m => m.team === "spurs" && m.comp === "PL").map(m => m.opp));
  // THE CONCACAF NATIONS SIT TOGETHER (his call 2026-10-16), after Mexico and
  // Canada and before the rest of the world. Who counts is read off the
  // archive rather than listed here: anybody the United States has met in a
  // CONCACAF competition is one.
  const concacaf = () => {
    // THE GOLD CUP INVITES GUESTS, and a guest is not a CONCACAF nation:
    // Qatar played the 2021 semifinal and Saudi Arabia the 2025 group stage.
    // Everyone else the United States has met in the Gold Cup, in Concacaf
    // qualifying, in the Nations League or in the CONCACAF Cup is a member,
    // which is why this is read off the archive rather than listed out.
    const GUESTS = ["4398", "655"];
    const CCF = new Set(ALL.filter(m => m.team === "usmnt" &&
      ["GC", "WCQ", "NL", "CCUP"].indexOf(m.comp) > -1 &&
      GUESTS.indexOf(m.opp) < 0).map(m => m.opp));
    const rest = ids.filter(id => lead.indexOf(id) < 0);
    return [lead.filter(id => seen.has(id)).map(id => [nameOf(id), id]),
            alpha(rest.filter(id => CCF.has(id))),
            alpha(rest.filter(id => !CCF.has(id)))];
  };
  const groups = (population() === "usmnt" ? concacaf()
    : [lead.filter(id => seen.has(id)).map(id => [nameOf(id), id]),
                  alpha(ids.filter(id => lead.indexOf(id) < 0 && english.has(id) && inPL.has(id))),
                  alpha(ids.filter(id => lead.indexOf(id) < 0 && english.has(id) && !inPL.has(id))),
                  (() => {
                    const mine = ids.filter(id => !english.has(id) && euro4(id));
                    const lead4 = EURO_LEAD.map(n => mine.find(id => nameOf(id) === n))
                      .filter(Boolean);
                    return lead4.map(id => [nameOf(id), id])
                      .concat(alpha(mine.filter(id => lead4.indexOf(id) < 0)));
                  })(),
                  alpha(ids.filter(id => !english.has(id) && !euro4(id)))])
    .filter(g => g.length);
  h += group("Team", select("team", "All Teams",
    [].concat.apply([], groups.map((g, i) => (i ? [BAR] : []).concat(g))), FILT.team));
  // HIS OWN MARKS LEAD (2026-10-06); the late goals the harvest found follow
  const HL = [["Special", "special"], ["Memorable", "memorable"],
              ["Late Winners", "late_win"]];
  if (isEpl()) {
    // the Rivals view can isolate the nights they went out of Europe
    const elim = SUB === "rivals"
      ? '<button class="f" data-act="elim" aria-pressed="' + !!FILT.elim +
        '">Elimination</button>' : "";
    return h + group("", elim + '<button class="f" data-act="sort">' +
      (SORT === "asc" ? "Oldest First" : "Newest First") + "</button>");
  }
  // HIS NETWORKS (2026-10-06): the six he watches lead, then a bar, then
  // whatever else a match in view was on, alphabetically. Only his own cards
  // show a network, so only his own tab offers the filter.
  if (VIEW === "spurs") {
    const NET_LEAD = ["NBC", "USA Network", "Peacock", "NBCSN", "Paramount+",
                      "ESPN+"];
    const seenNet = new Set();
    MATCHES.filter(x => passes(x, "net")).forEach(x => {
      const n = primaryNet(x.nets, x.season);
      if (n) seenNet.add(n);
    });
    if (FILT.net) seenNet.add(FILT.net);
    const lead = NET_LEAD.filter(n => seenNet.has(n));
    // alphabetical as he would read it, so beIN sits with the Bs
    const rest = Array.from(seenNet).filter(n => NET_LEAD.indexOf(n) < 0)
      .sort((a, b) => a.localeCompare(b, "en", { sensitivity: "base" }));
    const opts = lead.map(n => [n, n])
      .concat(lead.length && rest.length ? [BAR] : [])
      .concat(rest.map(n => [n, n]));
    h += group("Network", select("net", "All Networks", opts, FILT.net));
    // HIS KIT COLUMN (2026-10-07), in the order he wears them rather than
    // alphabetically; anything else he writes there follows
    const KIT_LEAD = ["home", "away", "third"];
    const kits = new Set();
    MATCHES.filter(x => passes(x, "kit")).forEach(x => {
      const k = (x.mx || {}).kit;
      if (k) kits.add(k);
    });
    if (FILT.kit) kits.add(FILT.kit);
    if (kits.size) {
      const rank = k => {
        const i = KIT_LEAD.indexOf(String(k).toLowerCase());
        return i < 0 ? KIT_LEAD.length : i;
      };
      const list = Array.from(kits).sort((a, b) =>
        rank(a) - rank(b) || a.localeCompare(b, "en", { sensitivity: "base" }));
      h += group("Kit", select("kit", "All Kits", list.map(k => [k, k]), FILT.kit));
    }
    // HIS PL WINDOW (2026-12-03): only the slots a match in view actually
    // used, so the menu never offers an empty choice
    const slots = new Set();
    MATCHES.filter(x => passes(x, "plw")).forEach(x => {
      const w = plWindow(x);
      if (w) slots.add(w);
    });
    if (FILT.plw) slots.add(FILT.plw);
    if (slots.size) {
      h += group("PL Window", select("plw", "All PL Windows",
        PL_WINDOW.filter(p => slots.has(p[1])), FILT.plw));
    }
  }
  // the late goals are read for Spurs only
  // "All Matches" is deliberate, and so is the fact that the status button
  // says it too: I renamed this to "All Highlights" for the collision and he
  // put it back the same day (2026-12-03).
  if (VIEW === "spurs") h += group("Highlights", select("hl", "All Matches", HL, FILT.hl));
  // ALL MATCHES / COMPLETED / UPCOMING (his call 2026-12-03), one button that
  // cycles. Only his own tab has fixtures still to play.
  const when = FILT.when || "all";
  const whenBtn = VIEW === "spurs"
    ? '<button class="f" data-act="when" aria-pressed="' + (when !== "all") +
      '">' + (WHEN.find(w => w[0] === when) || WHEN[0])[1] + "</button>" : "";
  h += group("", whenBtn + '<button class="f" data-act="ko" aria-pressed="' + !!FILT.ko +
    '">Knockouts</button><button class="f" data-act="sort">' +
    (SORT === "asc" ? "Oldest First" : "Newest First") + "</button>");
  return h;
}

/* A HEADER TOO LONG FOR THE PHONE gives things up in order (2026-10-06):
   first the network, which only moves down a line and loses nothing, then
   the competition's full name -- "Champions League Round of 16" -> "UCL
   Round of 16". Both are restored first, so a wider window gets them back. */
function trimHeads() {
  document.querySelectorAll(".row").forEach(row => {
    const head = row.querySelector(".sport");
    if (!head) return;
    const s = head.querySelector("[data-short]");
    row.classList.remove("tvdown", "holup");
    if (s && s.dataset.full) s.textContent = s.dataset.full;
    const hols = row.querySelectorAll("[data-hol-short]");
    hols.forEach(el => { el.textContent = el.dataset.hol; });
    const hnet = head.querySelector("[data-net-short]");
    if (hnet && hnet.dataset.net) hnet.textContent = hnet.dataset.net;
    const lh = parseFloat(getComputedStyle(head).lineHeight) || 19;
    // TOO WIDE COUNTS AS TOO TALL: a header that is ONE field has nowhere to
    // wrap, so it ran off the card instead and slid the whole page sideways
    // (the 2025-26 Champions League Final at 375px, 2026-12-31).
    // ...and its PADDING DOES NOT: a header band has some (games-history's
    // trap, where every banded header was shortened for nothing)
    const cs = getComputedStyle(head);
    const pad = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom);
    const tall = () => head.getBoundingClientRect().height - pad > lh * 1.5 ||
      head.scrollWidth > head.clientWidth + 1;
    // A HOLIDAY LINE THAT WILL NOT HOLD THE DAY sends it up to the header,
    // where there is room (2026-10-09). This runs first, so what follows
    // measures the header as it will actually read.
    const hline = row.querySelector(".mhol") && row.querySelector(".mdl");
    if (hline) {
      const dl = parseFloat(getComputedStyle(hline).lineHeight) || 18;
      const wraps = () => hline.getBoundingClientRect().height > dl * 1.5;
      // SHORTEN BEFORE MOVING, here too (his call 2026-10-12): a line that
      // holds once the holiday reads NYD keeps it, rather than sending the
      // day up to the header.
      if (wraps() && hols.length) {
        hols.forEach(el => { el.textContent = el.dataset.holShort; });
      }
      if (wraps()) row.classList.add("holup");
    }
    if (!tall()) return;
    // THE HOLIDAY SHORTENS FIRST, before anything moves off the line (his
    // call 2026-10-12): the 2015 New Year's Day card against Chelsea holds
    // THURSDAY once the day reads NYD.
    if (hols.length) {
      hols.forEach(el => { el.textContent = el.dataset.holShort; });
      if (!tall()) return;
    }
    // A WINDOWS HEADER GIVES UP THE NETWORK'S FULL NAME, never the window's
    // (his call 2026-10-15)
    if (hnet) {
      hnet.textContent = hnet.dataset.netShort;
      if (!tall()) return;
    }
    if (head.querySelector(".htv")) row.classList.add("tvdown");
    if (tall() && s) {
      s.dataset.full = s.dataset.full || s.textContent;
      s.textContent = s.dataset.short;
    }
  });
  // LAST OF ALL, the network gives up its full name -- but only on a line
  // that still wraps with it (his call 2026-10-06)
  document.querySelectorAll(".row .mdl").forEach(row => {
    row.querySelectorAll("[data-net]").forEach(el => {
      el.textContent = el.dataset.net;
    });
    const lh = parseFloat(getComputedStyle(row).lineHeight) || 18;
    if (row.getBoundingClientRect().height > lh * 1.5) {
      row.querySelectorAll("[data-net-short]").forEach(el => {
        el.textContent = el.dataset.netShort;
      });
    }
  });
}

/* A FILLED CARD'S FADE KEEPS OUT OF ITS TEXT (from games-history's fitFades,
   2026-12-31). Type is fitted to the club's own colour, and the second colour
   comes in from the bottom right corner, so the fade WAITS, card by card, until
   every word on it reads. Only where waiting to the end is not enough does a
   piece turn white or near-black: `last` is .96, not .92 as there, or the lower
   score on a wide TV Windows card lost the blue the upper one kept. FADE is the gradient in site.py's .mwash
   rule: change one, change both. Everything is measured before anything is
   written, so a long list lays out once. */
/* NO TEXT WRAPS TO AN EXTRA ROW (his call 2026-12-31, from games-history). Once
   the short forms above are used up, a line that still wraps closes its gaps and
   letter spacing, then its type shrinks, as far as 10px. One that cannot fit even
   then (five scorers on a small phone) is left at full size on two lines. */
const LINE_FLOOR = 10;                        // px of type
const LINE_PROPS = ["font-size", "letter-spacing", "line-height", "column-gap"];
function fitLines() {
  const all = Array.from(document.querySelectorAll("#list .sport,#list .mdl"));
  const clear = e => LINE_PROPS.forEach(p => e.style.removeProperty(p));
  all.forEach(clear);
  const over = e => {
    const cs = getComputedStyle(e);
    return e.getBoundingClientRect().height - parseFloat(cs.paddingTop) -
      parseFloat(cs.paddingBottom) > parseFloat(cs.lineHeight) * 1.5;
  };
  all.filter(over).forEach(e => {
    const cs = getComputedStyle(e), lh = cs.lineHeight;
    let size = parseFloat(cs.fontSize), ls = parseFloat(cs.letterSpacing) || 0;
    e.style.lineHeight = lh;
    e.style.columnGap = "5px";
    const tight = -.025 * size;
    while (over(e) && ls > tight) e.style.letterSpacing = (ls = Math.max(tight, ls - .1)) + "px";
    while (over(e) && size > LINE_FLOOR) e.style.fontSize = (size = Math.max(LINE_FLOOR, size - .2)) + "px";
    if (over(e)) clear(e);
  });
}
/* EVERY CORNER IS ONE SIZE (his calls 2026-12-31, from games-history): the second
   colour starts at .74 and is complete .10 later. */
const FADE = { deg: 150, from: .74, span: .10, last: .96 };
function fitFades() {
  document.querySelectorAll("#list [data-fade]").forEach(e => {
    e.style.color = e.dataset.fade;
    delete e.dataset.fade;
  });
  const sx = Math.sin(FADE.deg * Math.PI / 180), sy = -Math.cos(FADE.deg * Math.PI / 180);
  const range = document.createRange(), jobs = [];
  document.querySelectorAll("#list .row.mwash").forEach(row => {
    const second = row.style.getPropertyValue("--second").trim();
    if (!second) return;
    const a = hexRgb(row.style.getPropertyValue("--winwash").trim()), b = hexRgb(second);
    const R = row.getBoundingClientRect(), len = R.width * sx + R.height * sy;
    const place = (x, y) => ((x - R.left - R.width / 2) * sx +
      (y - R.top - R.height / 2) * sy) / len + .5;
    const at = (p, from) => mixRgb(a, b, Math.max(0, Math.min(1, (p - from) / FADE.span)));
    // every run of type printed straight on the card, not in a box of its own
    const bits = [], walk = document.createTreeWalker(row, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const e = walk.currentNode.parentElement;
      if (!walk.currentNode.data.trim()) continue;
      let up = e, boxed = false;
      for (; up !== row && !boxed; up = up.parentElement)
        boxed = getComputedStyle(up).backgroundColor !== "rgba(0, 0, 0, 0)";
      if (boxed) continue;
      const c = getComputedStyle(e).color.match(/[\d.]+/g).slice(0, 3).map(Number);
      range.selectNodeContents(walk.currentNode);
      Array.prototype.forEach.call(range.getClientRects(), q => {
        if (q.width) bits.push([e, c, place(q.left, q.top + q.height * .2),
                                place(q.right, q.top + q.height * .8)]);
      });
    }
    const reads = (c, p, q, from) => Math.min(ratio(c, at(p, from)), ratio(c, at(q, from)));
    let from = FADE.from;
    // a window's exact colour may not read on the card at all: the fade then only
    // has to make it no worse
    const need = c => Math.min(4.5, ratio(c, a) * .97);
    while (from < FADE.last && bits.some(([, c, p, q]) => reads(c, p, q, from) < need(c))) from += .02;
    const turn = bits.filter(([, c, p, q]) => reads(c, p, q, from) < need(c)).map(([e, c, p, q]) =>
      [e, rgbHex([c, WHITE, [10, 12, 12]].sort((x, y) =>
        reads(y, p, q, from) - reads(x, p, q, from))[0])]);
    jobs.push([row, from, turn]);
  });
  jobs.forEach(([row, from, turn]) => {
    row.style.setProperty("--from", (from * 100).toFixed(0) + "%");
    row.style.setProperty("--to", ((from + FADE.span) * 100).toFixed(0) + "%");
    turn.forEach(([e, c]) => {
      if (!("fade" in e.dataset)) e.dataset.fade = e.style.color;
      e.style.color = c;
    });
  });
}
function fitCards() { trimHeads(); fitLines(); fitFades(); }
// the first draw can beat the web font, and is then measured in the wrong one
if (document.fonts && document.fonts.addEventListener)
  document.fonts.addEventListener("loadingdone", fitCards);

function viewBar() {
  const bar = document.getElementById("viewbar");
  if (VIEW !== "epl") { bar.innerHTML = ""; bar.style.display = "none"; return; }
  bar.style.display = "";
  bar.innerHTML = [["tv", "TV Windows"], ["rivals", "Rivals"]].map(v =>
    '<button data-sub="' + v[0] + '" aria-selected="' + (SUB === v[0]) + '">' +
    v[1] + "</button>").join("");
}
function draw() {
  viewBar();
  document.getElementById("filters").innerHTML = filterBar();
  const list = visible();
  const n = list.filter(m => !upcoming(m)).length;
  const w = list.filter(won).length, d = list.filter(m => m.result === "D").length,
    l = list.filter(lost).length;
  document.getElementById("count").textContent = VIEW === "epl"
    ? list.length + (list.length === 1 ? " match" : " matches")
    : (n ? w + "-" + d + "-" + l : list.length + " upcoming");
  const render = VIEW === "epl" ? twoCard : card;
  // THE TV WINDOWS VIEW KEEPS TO TWO COLUMNS on a desktop (his call
  // 2026-10-09): three of these cards in a row reads as a wall
  const tv = VIEW === "epl" && SUB === "tv";
  document.getElementById("list").classList.toggle("two-up", tv);
  // ...and NBC holds the left column, Sky the right, only while every
  // matchweek is whole (his call 2026-10-09). Narrow the set and that
  // pairing is gone, so the blanks it would leave cost more than the
  // alignment is worth. The Year menu does not narrow it: a season still
  // arrives in NBC/Sky pairs.
  document.getElementById("list").classList.toggle(
    "pinned", tv && !FILT.type && !FILT.team);
  document.getElementById("list").innerHTML = list.length
    ? list.map(render).join("") : '<div class="empty">No matches.</div>';
  fitCards();
}

function openTab(b) {
  if (b.dataset.top === VIEW) return;
  VIEW = b.dataset.top;
  document.querySelectorAll("nav button").forEach(x =>
    x.setAttribute("aria-selected", String(x === b)));
  MATCHES = ALL.filter(m => m.team === population());
  FILT = defaults();
  SORT = "asc";
  draw();
  window.scrollTo({ top: 0 });
}
/* SWIPE BETWEEN THE FOUR TABS on a touch screen (2026-12-30): left for the
   next, right for the one before, stopping at either end. Only a quick, plainly
   sideways, one-finger stroke counts, so scrolling, pinching and holding to
   select text are left alone -- as is a stroke from the very edge of the
   screen, which is the phone's own back gesture. */
function swipeTabs() {
  const EDGE = 24, FAR = 60, QUICK = 600;
  let from = null;
  document.addEventListener("touchstart", e => {
    const t = e.touches[0];
    const zoomed = window.visualViewport && window.visualViewport.scale > 1.05;
    from = e.touches.length > 1 || zoomed || t.clientX < EDGE ||
      t.clientX > document.documentElement.clientWidth - EDGE
      ? null : { x: t.clientX, y: t.clientY, at: e.timeStamp };
  }, { passive: true });
  document.addEventListener("touchcancel", () => { from = null; }, { passive: true });
  document.addEventListener("touchend", e => {
    if (!from) return;
    const t = e.changedTouches[0];
    const dx = t.clientX - from.x, dy = t.clientY - from.y;
    const quick = e.timeStamp - from.at < QUICK;
    from = null;
    if (!quick || Math.abs(dx) < FAR || Math.abs(dx) < 2 * Math.abs(dy)) return;
    const tabs = Array.from(document.querySelectorAll("nav button"));
    const b = tabs[tabs.findIndex(x => x.dataset.top === VIEW) + (dx < 0 ? 1 : -1)];
    if (b) openTab(b);
  }, { passive: true });
}

async function init() {
  const r = await fetch("games.json?v=" + BUILD).then(x => x.json());
  ALL = r.matches; TEAMS = r.teams; CURRENT = r.current;
  ALL.forEach(m => {
    if (m.team === "windows") WINDOW_OF[m.date + "|" + m.home + "|" + m.away] = m.window;
  });
  MATCHES = ALL.filter(m => m.team === population());
  FILT = defaults();
  draw();
  document.querySelector("nav").addEventListener("click", e => {
    const b = e.target.closest("button[data-top]");
    if (b) openTab(b);
  });
  swipeTabs();
  document.getElementById("viewbar").addEventListener("click", e => {
    const b = e.target.closest("button[data-sub]");
    if (!b || b.dataset.sub === SUB) return;
    SUB = b.dataset.sub;
    MATCHES = ALL.filter(m => m.team === population());
    FILT = defaults();
    SORT = "asc";
    draw();
    window.scrollTo({ top: 0 });
  });
  document.getElementById("filters").addEventListener("change", e => {
    const k = e.target.dataset && e.target.dataset.kind;
    if (!k) return;
    const v = e.target.value;
    FILT[k] = v === "" ? null : (k === "season" ? +v : v);
    draw();
  });
  document.getElementById("filters").addEventListener("click", e => {
    const b = e.target.closest("button.f[data-act]");
    if (!b) return;
    if (b.dataset.act === "sort") SORT = SORT === "asc" ? "desc" : "asc";
    else if (b.dataset.act === "elim") {
      FILT.elim = !FILT.elim;
      // every one of them, not just this season's
      if (FILT.elim) FILT.season = null;
    } else if (b.dataset.act === "ko") {
      FILT.ko = !FILT.ko;
      // every knockout ever, not just this season's
      if (FILT.ko) FILT.season = null;
    } else if (b.dataset.act === "when") {
      const i = WHEN.findIndex(w => w[0] === (FILT.when || "all"));
      FILT.when = WHEN[(i + 1) % WHEN.length][0];
      // IT STAYS INSIDE THE CHOSEN YEAR (his call 2026-12-03), unlike
      // Knockouts and Elimination, which clear it
    }
    draw();
  });
  document.getElementById("clearbtn").addEventListener("click", () => {
    FILT = { season: null, comp: null, team: null, hl: null, ko: false,
             type: null, rival: null, net: null, kit: null, elim: false,
             when: "all", plw: null };
    draw();
    window.scrollTo({ top: 0 });
  });
  let t = null;
  window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(fitCards, 120); });
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => { });
}
init();
