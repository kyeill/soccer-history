"""Fetch every competitive Tottenham match from 2013-14 and write output/games.json.

Sources (see BRIEF.md "Research results"):
  ESPN        schedules, scores, venues, US TV, goal minutes, standings
  openfootball  the official Premier League MATCHWEEK -- ESPN has none, and
              FPL's gameweek renumbers postponed matches

Finished seasons never change, so what is slow to rebuild -- every match's goal
list, every opponent's finish -- is kept in data/ and committed. The daily
build then only asks ESPN for the current season and anything new.
"""
import collections, datetime as dt, hashlib, json, os, re, sys, time
import unicodedata
from zoneinfo import ZoneInfo
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")      # raw ESPN answers, local speed-up only
DATA = os.path.join(HERE, "data")        # committed: derived facts that never change
OUT = os.path.join(HERE, "output")
ET = ZoneInfo("America/New_York")
UK = ZoneInfo("Europe/London")
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
STANDINGS = "https://site.api.espn.com/apis/v2/sports/soccer"
OPENFOOTBALL = ("https://raw.githubusercontent.com/openfootball/england/master/"
                "%s/1-premierleague.txt")

SPURS = "367"
# A MATCH WHOSE US NETWORK HE HAS CORRECTED HIMSELF (2026-10-06), by date.
# The first four were listed only as "NBC Sports App"; the 2016-17 ones all
# came back as NBC from the Premier League's own feed, which over-reports the
# broadcast network for that season.
# A KICKOFF ESPN HAS WRONG (found 2026-10-28, auditing every league card
# against the Premier League's own feed). Tottenham v Southampton on 8 May
# 2016 kicked off at 13:30 BST -- openfootball and the league itself agree --
# and ESPN files it 90 minutes late at 15:00, which put the card at 10:00am
# Eastern instead of 8:30. It is the ONLY kickoff of 1,297 that disagreed.
KICKOFF_FIX = {"422300": "2016-05-08T12:30Z"}

TV_FIX = {"2015-12-13": ["PL Extra Time"],
          "2016-02-02": ["PL Extra Time"],
          "2016-03-13": ["NBCSN"],
          "2016-03-20": ["PL Extra Time"],
          "2016-08-13": ["CNBC"],
          "2016-08-20": ["PL Extra Time"],
          "2016-08-27": ["NBCSN"],
          "2016-09-10": ["CNBC"],
          "2016-09-18": ["NBCSN"],
          "2016-09-24": ["PL Extra Time"],
          "2016-10-02": ["NBCSN"],
          "2016-10-15": ["PL Extra Time"],
          "2016-10-22": ["NBCSN"],
          "2016-10-29": ["CNBC"],
          "2016-11-06": ["NBCSN"],
          "2017-04-01": ["PL Extra Time"],
          "2017-04-05": ["PL Extra Time"],
          "2017-05-21": ["MSNBC"]}
FIRST_SEASON = 2013
# Arsenal, Chelsea, Liverpool, Man United, Man City -- the Top Six bar Spurs,
# for late equalizers (BRIEF: only against these)
TOP_SIX = {"359", "363", "364", "360", "382"}

# ESPN league slug -> (competition code, name). Qualifying rounds file under
# their competition. Friendlies and preseason tournaments are simply absent.
COMPS = {
    "eng.1": ("PL", "Premier League"),
    "eng.fa": ("FAC", "FA Cup"),
    "eng.league_cup": ("LC", "League Cup"),
    "uefa.champions": ("UCL", "Champions League"),
    "uefa.champions_qual": ("UCL", "Champions League"),
    "uefa.europa": ("UEL", "Europa League"),
    "uefa.europa_qual": ("UEL", "Europa League"),
    "uefa.europa.conf": ("UECL", "Conference League"),
    "uefa.europa.conf_qual": ("UECL", "Conference League"),
    "uefa.super_cup": ("USC", "Super Cup"),
}
# the slug an opponent's run through a competition is read from
MAIN_SLUG = {"FAC": "eng.fa", "LC": "eng.league_cup", "UCL": "uefa.champions",
             "UEL": "uefa.europa", "UECL": "uefa.europa.conf"}
# a floor per finished season (a Premier League season alone; 2023-24 had no
# Europe and only 41): fewer means ESPN answered
# short, and a green run must not hide it (BRIEF: check counts)
MIN_MATCHES = 38


def current_season(today=None):
    today = today or dt.datetime.now(ET).date()
    return today.year if today.month >= 7 else today.year - 1


def season_over(y):
    # the last European final is in early June
    return dt.datetime.now(ET).date() >= dt.date(y + 1, 6, 20)


def season_label(y):
    return "%d-%02d" % (y, (y + 1) % 100)


# ---------------------------------------------------------------- fetching
def get_json(url, params=None, tries=4):
    """ESPN with retries on transient failures; a 4xx is real and raises."""
    wait = 2
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, timeout=60)
            if r.status_code >= 500:
                raise requests.HTTPError("%d" % r.status_code, response=r)
            r.raise_for_status()
            return r.json()
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            if attempt == tries - 1 or (status is not None and status < 500):
                raise
            print("  retry %d after %s" % (attempt + 1, e), file=sys.stderr)
            time.sleep(wait)
            wait *= 2


def fetch(url, params=None, cacheable=True):
    key = url + "?" + "&".join("%s=%s" % kv for kv in sorted((params or {}).items()))
    path = os.path.join(CACHE, hashlib.sha1(key.encode()).hexdigest()[:20] + ".json")
    if cacheable and os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    data = get_json(url, params)
    if cacheable:
        os.makedirs(CACHE, exist_ok=True)
        json.dump(data, open(path, "w", encoding="utf-8"))
    return data


def load_data(name, default):
    path = os.path.join(DATA, name)
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def save_data(name, obj):
    os.makedirs(DATA, exist_ok=True)
    json.dump(obj, open(os.path.join(DATA, name), "w", encoding="utf-8"),
              indent=0, sort_keys=True, ensure_ascii=False)


# ---------------------------------------------------------------- stages
NUMBER = {"1": "First", "2": "Second", "3": "Third", "4": "Fourth", "5": "Fifth",
          "6": "Sixth"}


def norm_stage(comp, raw, season, qual=False):
    """ESPN spells one round several ways ('Round 3', '3rd Round', 'Football
    League Cup - Third Round', 'Quarter-finals'). One spelling each here."""
    s = (raw or "").strip()
    if comp == "PL":
        return ""
    if qual:
        # a qualifying league's "Second Round" is the second QUALIFYING round
        s = s.replace("Play-off", "Playoff")
        if s.startswith("Playoff"):
            return "Playoff Round"
        return re.sub(r"^(\w+) Round$", r"\1 Qualifying Round", s)
    s = re.sub(r"^Football League Cup - ", "", s)
    s = s.replace("Quarter-finals", "Quarterfinals").replace("Semi-finals", "Semifinals")
    # "Play-off" -> "Playoff"; the bare round is "Playoff Round", but a longer
    # name keeps its own words ("Knockout Round Playoffs", the 2024-25 format)
    s = s.replace("Play-off", "Playoff")
    if s in ("Playoff", "Playoff Round"):
        s = "Playoff Round"
    m = re.match(r"^(\d)(?:st|nd|rd|th) Round$", s)
    if m:
        s = NUMBER[m.group(1)] + " Round"
    m = re.match(r"^Round (\d)$", s)
    if m:
        s = NUMBER[m.group(1)] + " Round"
    # the Europa League of 2013-16, which ESPN names by its own numbering:
    # "2013 First Round" is the group stage, then the knockouts
    if comp == "UEL" and season <= 2015:
        if re.match(r"^\d{4} First Round$", s):
            s = "Group Stage"
        elif s == "Second Round":
            s = "Round of 32"
        elif s == "Third Round":
            s = "Round of 16"
    if re.match(r"^\d{4} ", s):          # "2025 UEFA Super Cup"
        s = ""
    return s


def is_qualifier(slug):
    return slug.endswith("_qual")


# ---------------------------------------------------------------- goals
def minute_of(clock):
    """"90'+3'" -> (90, 3); "83'" -> (83, 0)."""
    m = re.match(r"^\s*(\d+)'?(?:\s*\+\s*(\d+))?", clock or "")
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


# ESPN carries no commentary at all for a few matches, so their scorers are
# written out here, by match id: minute -> name (his, 2026-10-02)
GOAL_NAMES = {
    "581809": {80: "Kane", 84: "Ndombele"},     # Lokomotiv Plovdiv, Sep 2020
}
# a name that does not end in the family name (his cards want "Son 86'")
SHORT_NAME = {"Son Heung-Min": "Son", "Heung-Min Son": "Son", "Son Heung-min": "Son",
              "Hwang Hee-Chan": "Hwang", "Kim Min-Jae": "Kim"}


# the lowercase words that belong to the family name: "Micky van de Ven" is
# Van de Ven, not Ven (caught 2026-10-02)
PARTICLES = {"van", "von", "de", "del", "della", "di", "da", "dos", "den", "der",
             "ten", "ter", "el", "al", "le", "la", "mac", "mc", "bin"}


def short_name(full):
    """"Dejan Kulusevski" -> "Kulusevski", "Micky van de Ven" -> "Van de Ven";
    a one-word name stays whole."""
    full = (full or "").strip()
    if not full:
        return ""
    if full in SHORT_NAME:
        return SHORT_NAME[full]
    parts = full.split()
    if len(parts) < 2:
        return full
    start = next((i for i, w in enumerate(parts[1:], 1) if w.lower() in PARTICLES),
                 len(parts) - 1)
    name = " ".join(parts[start:])
    return name[0].upper() + name[1:]


def scorers_from_commentary(summary):
    """[(clock, scorer)] from the commentary, which names who scored -- the
    keyEvents do not (their athletesInvolved is empty). The TEXT is parsed, not
    the participants: on older matches participants[0] is not the scorer.

        Goal!  Crystal Palace 0, Tottenham Hotspur 1. Roberto Soldado (Totten...
        Own Goal by Gareth McAuley, West Bromwich Albion.  Tottenham 2, ...
    """
    out = []
    for c in summary.get("commentary") or []:
        text = (c.get("text") or "").strip()
        clock = ((c.get("time") or {}).get("displayValue") or "").strip()
        m = re.match(r"^Own Goal by ([^,]+),", text)
        if m:
            out.append((clock, "OG"))          # no name on an own goal
            continue
        if not text.startswith("Goal!"):
            continue
        # two wordings across the years:
        #   Goal!  Spurs 2, Sheffield United 1. Dejan Kulusevski (Tottenham)...
        #   Goal!! Roberto Soldado hits a right footed shot high through...
        # Two wordings across the years, and each pattern can misfire on
        # the other's text -- the verb pattern swallows a whole sentence
        # ("Tottenham Hotspur 1, Hull City 0. Roberto Soldado (Tottenham
        # Hotspur) converts"), the score pattern grabs the "Assisted by"
        # tail -- so whatever is captured must LOOK like a name.
        def name_like(x):
            x = (x or "").strip()
            return x if re.match(r"^[^\d,().]{2,40}$", x) else ""

        who = ""
        m = re.match(r"^Goal!+\s+(.+?)\s+(?:hits|scores|converts|heads|fires|"
                     r"slots|taps|shoots|curls|drills|chips|blasts|strikes)", text)
        if m:
            who = name_like(m.group(1))
        if not who:
            m = re.search(r"\d+[,.]\s*[^.]*?\d+\.\s*([^(]+?)\s*\(", text)
            if m and "Assisted by" not in m.group(1):
                who = name_like(m.group(1))
        out.append((clock, short_name(who)))
    return out


def goals_of(slug, eid, home_id, final):
    """[(minute, added, team_id, scorer)] in order, from the match summary.
    Checked against the final score: a mismatch returns None rather than a
    wrong flag."""
    s = fetch("%s/%s/summary" % (BASE, slug), {"event": eid})
    named = scorers_from_commentary(s)
    out = []
    for k in s.get("keyEvents") or []:
        if not k.get("scoringPlay") or k.get("shootout"):
            continue
        if (k.get("period") or {}).get("number") == 5:
            continue
        tid = str((k.get("team") or {}).get("id") or "")
        clock = (k.get("clock") or {}).get("displayValue")
        mn, add = minute_of(clock)
        out.append([mn, add, tid, (clock or "").strip()])
    out.sort(key=lambda g: (g[0], g[1]))
    # THE COMMENTARY CLOCK DRIFTS from the event clock by a minute or two
    # (Cardiff 2013: 90'+3' against 90'+4'), so names are matched BY ORDER when
    # both lists are the same length, and by the nearest clock otherwise.
    by_hand = GOAL_NAMES.get(str(eid)) or {}
    if by_hand:
        for g in out:
            if g[0] in by_hand:
                g[3] = by_hand[g[0]]
    elif len(named) == len(out):
        for g, (_c, who) in zip(out, named):
            g[3] = who
    else:
        for g in out:
            want = minute_of(g[3])[0] + minute_of(g[3])[1]
            best, gap = "", 99
            for c, who in named:
                mn2, add2 = minute_of(c)
                d = abs((mn2 + add2) - want)
                if who and d < gap:
                    best, gap = who, d
            g[3] = best if gap <= 3 else ""
    adds_up = lambda gs: [collections.Counter(g[2] for g in gs).get(t, 0)
                          for t in final] == list(final.values())
    if adds_up(out):
        return out
    # ESPN lists every goal TWICE on a few old matches (Barnsley 2017, West
    # Ham 2018) -- the same minute and team back to back
    once = [g for i, g in enumerate(out) if i == 0 or g != out[i - 1]]
    if adds_up(once):
        return once
    # a match AWARDED without being played (Rennes 2021, the Covid forfeit)
    # has a 3-0 score and no goals at all
    if not out and sorted(final.values()) == [0, 3]:
        return "awarded"
    return None


def when_of(mn, add):
    return "%d'" % mn + ("+%d" % add if add else "")


def listed_goals(gs, unknown="Late Winner"):
    """"Kane 80', Ndombele 84'", a brace grouped: "Kane 86', 90'".

    Lifted out of late_flags (2026-10-07) because his Sheet can ask for a
    late line on a card the rule would not give one.
    """
    order, mins = [], {}
    for mn, add, who in gs:
        who = who or unknown
        if who not in mins:
            order.append(who)
            mins[who] = []
        mins[who].append(when_of(mn, add))
    return ", ".join("%s %s" % (w, ", ".join(mins[w])) for w in order)


def late_flags(goals, us, them_id, result):
    """(late winner minute, late equalizer minute) as display strings or None.

    Late winner: Spurs won, and the goal that put them ahead FOR GOOD came in
    the 80th minute or later (stoppage and extra time included).
    Late equalizer: the match ended level after play, Spurs scored last, at
    80'+, levelling it -- and only against the Top Six."""
    if goals is None:
        return None, None
    lead, ahead_since = 0, None
    for mn, add, tid, who in goals:
        before = lead
        lead += 1 if tid == us else -1
        if lead > 0 and before <= 0:
            ahead_since = (mn, add, who)
        if lead <= 0:
            ahead_since = None
    # HIS WORDING (2026-10-02): the card names the scorer -- "Kane 86'" --
    # and falls back to "Late Winner 86'" when the commentary did not name one
    winner = eq = None
    if result == "W" and lead > 0 and ahead_since and ahead_since[0] >= 80:
        # EVERY Spurs goal from the 80th minute on, not only the one that put
        # them ahead (his call 2026-10-02): Lokomotiv 2020 reads
        # "Kane 80', Ndombele 84'" even though the 84th won it
        late = [(mn, add, who) for mn, add, tid, who in goals if tid == us and mn >= 80]
        winner = listed_goals(late) if late else "Late Winner " + when_of(*ahead_since[:2])
    if lead == 0 and goals and them_id in TOP_SIX:
        mn, add, tid, who = goals[-1]
        if tid == us and mn >= 80:
            # EVERY goal from the 80th, as the winner's line is (his call
            # 2026-10-07): Wanyama's 80th at Liverpool in 2018 belongs with
            # Kane's 90'+5, both of them equalizers on the night
            late = [(g[0], g[1], g[3]) for g in goals
                    if g[2] == us and g[0] >= 80]
            eq = listed_goals(late, "Late Equalizer")
    return winner, eq


# ---------------------------------------------------------------- matchweeks
def flat(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = s.replace("&", "and")
    s = re.sub(r"\b(fc|afc)\b", "", s)
    s = re.sub(r"[^a-z]", "", s)
    return {"wolverhamptonwanderers": "wolves", "brightonandhovealbion": "brighton",
            "manchesterunited": "manutd", "manchestercity": "mancity",
            "tottenhamhotspur": "tottenham", "westhamunited": "westham",
            "newcastleunited": "newcastle", "leicestercity": "leicester",
            "leedsunited": "leeds", "norwichcity": "norwich", "stokecity": "stoke",
            "swanseacity": "swansea", "cardiffcity": "cardiff", "hullcity": "hull",
            "westbromwichalbion": "westbrom", "huddersfieldtown": "huddersfield",
            "ipswichtown": "ipswich", "lutontown": "luton", "sheffieldunited": "sheffutd",
            "queensparkrangers": "qpr", "boltonwanderers": "bolton",
            "wiganathletic": "wigan", "bournemouth": "bournemouth",
            "coventrycity": "coventry"}.get(s, s)


def openfootball_text(season):
    """That season's openfootball file. It is plain text, not JSON, so it has
    its own tiny cache; a finished season is never re-fetched."""
    path = os.path.join(CACHE, "of-%d.txt" % season)
    if season_over(season) and os.path.exists(path):
        return open(path, encoding="utf-8").read()
    r = requests.get(OPENFOOTBALL % season_label(season), timeout=60)
    r.raise_for_status()
    text = r.content.decode("utf-8")
    os.makedirs(CACHE, exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)
    return text


def matchweeks(season):
    """{(home flat, away flat): matchweek} from openfootball."""
    text = openfootball_text(season)
    # Two layouts. To 2023-24 the score sits between the clubs:
    #     15:00  Arsenal FC               1-3 (1-1)  Aston Villa
    # From 2024-25 a "v" does, and the score trails:
    #     15:00  Arsenal FC              v Wolverhampton Wanderers FC  2-0 (1-0)
    SCORE = r"\d+-\d+(?:\s*\(\d+-\d+\))?"
    out, md = {}, None
    for line in text.splitlines():
        # "Matchday 1", or "Regular Season - 1" in 2025-26
        m = re.search(r"(?:Matchday|Regular Season -) (\d+)", line)
        if m:
            md = int(m.group(1))
            continue
        if not md or not line.startswith(" "):
            continue
        body = re.sub(r"^\s+(?:\d{1,2}[:.]\d{2}\s+)?", "", line).rstrip()
        body = re.sub(r"\s*@.*$", "", body)
        m = re.match(r"^(.+?)\s+v\s+(.+?)(?:\s{2,}" + SCORE + r".*)?$", body)
        if not m:
            m = re.match(r"^(.+?)\s{2,}" + SCORE + r"\s{2,}(.+?)$", body)
        if m:
            out[(flat(m.group(1).strip()), flat(m.group(2).strip()))] = md
    return out


# ---------------------------------------------------------------- teams
# THE NAME ON A CARD: ESPN's full name, except where it is long or not what
# anyone says. ESPN's own short names read worse ("Boro", "C Palace",
# "Lokomotiv Pl"), so they are not used.
CARD_NAME = {
    # ESPN's displayName is used in FULL (his call 2026-10-02): "Manchester
    # United", "Brighton & Hove Albion", "Paris Saint-Germain". Only names
    # ESPN itself abbreviates or writes oddly are mapped here, and the
    # club-type letters in front of a name ("AS", "IF", "KAA") are dropped.
    "AFC Bournemouth": "Bournemouth", "Internazionale": "Inter Milan", "F.C. Kobenhavn": "Copenhagen",
    "AEL": "AEL Limassol", "Apoel Nicosia": "APOEL Nicosia", "NS Mura": "Mura",
    "IF Elfsborg": "Elfsborg", "KAA Gent": "Gent", "TSG Hoffenheim": "Hoffenheim",
    "FK Qarabag": "Qarabag", "Stade Rennais": "Rennes", "Ajax Amsterdam": "Ajax",
    "AS Monaco": "Monaco", "AS Roma": "Roma",
}
# ESPN gives a handful of clubs a PURE BLUE (0000fa), which darkens to purple
# on a card (his catch 2026-10-02). These are their real blues.
COLOUR_FIX = {
    "Cardiff City": "0070b5", "Norwich City": "00a650", "Crystal Palace": "1b458f", "Everton": "003399",
    "Ipswich Town": "3a64a3", "Leicester City": "003090",
    "Brighton & Hove Albion": "0057b8", "Portsmouth": "001489",
    "Sheffield Wednesday": "1c3f94", "Gent": "1f4ba5", "Cruz Azul": "003b7f",
    # his shades (2026-10-07): ESPN paints half of these plain white, which
    # washes out to the same grey on every card
    "Manchester City": "1c6bb0", "Manchester United": "f0a02c",
    "Fulham": "141418", "Leeds United": "ffcd00", "Swansea City": "101014",
    "Real Madrid": "efc444", "Eintracht Frankfurt": "0f0f12",
    "Marseille": "2fa0dc", "F.C. K\u00f8benhavn": "1a4f9c", "Valencia": "141418",
    "Wolfsberger": "1a8a3c",
    # A WIN WEARS THE REAL COLOUR AT FULL STRENGTH NOW (2026-12-30), so a wrong
    # one shows. ESPN gives these pure white, pure black or that same pure blue;
    # each is read off the club's own crest or flag.
    "RB Leipzig": "dd0741", "Sevilla": "d4021d", "FC Cologne": "ed1c24",
    "Preston North End": "14284b", "Tranmere Rovers": "0c3c9c",
    "Dynamo Kyiv": "0068b5", "Saudi Arabia": "006c35", "Canada": "d80621",
    "Germany": "111114", "Asteras Tripoli": "24539c", "Tromso": "c8102e",
    "Alajuelense": "d0202e", "FC Motagua": "243c9c", "Herediano": "c8102e",
    "Feh\u00e9rv\u00e1r": "c8203c", "Chattanooga FC": "0c2454",
    "Queens Park Rangers": "1d5ba4", "Dinamo Zagreb": "0c54b4",
    "FC Porto": "0c5cab", "Schalke 04": "0c549c", "APOEL Nicosia": "243c9c",
    "Dinamo Tbilisi": "24549c", "AFC Wimbledon": "1f3f94",
    "Colchester United": "1f6fae", "Gillingham": "2454b4",
    "Cura\u00e7ao": "0c2484", "El Salvador": "0f47af",
    # ...and two yellows too sharp to fill a card with
    "Watford": "fbee23", "Villarreal": "ffe600",
}


# the English divisions under the Premier League, for a cup opponent's league
ENG_LEAGUES = [("eng.2", "EFL"), ("eng.3", "Lg One"), ("eng.4", "Lg Two"),
               ("eng.5", "Natl Lg")]
# Spain, France, Italy and Germany: their clubs share a section of the Team
# filter, between the English clubs and everyone else (his call 2026-10-02)
BIG_FOUR = ["esp.1", "fra.1", "ita.1", "ger.1"]


def big_four_ids():
    """Every club that played in those four leagues over the archive's years."""
    out = set()
    for slug in BIG_FOUR:
        for season in range(FIRST_SEASON, current_season() + 1):
            out |= set(league_table(slug, season))
    return out


def team_info(tid, teams):
    """Name, short name, colour and crest, fetched once per team ever."""
    if tid in teams:
        return teams[tid]
    info = {"name": tid, "short": tid, "color": "", "logo": ""}
    try:
        t = fetch("%s/all/teams/%s" % (BASE, tid)).get("team", {})
        info = {"name": t.get("displayName") or tid,
                "short": t.get("shortDisplayName") or t.get("displayName") or tid,
                "abbr": t.get("abbreviation") or "",
                "color": t.get("color") or "", "alt": t.get("alternateColor") or "",
                "logo": ((t.get("logos") or [{}])[0]).get("href") or ""}
    except requests.RequestException as e:
        print("  WARN: team %s: %s" % (tid, e), file=sys.stderr)
        return info
    teams[tid] = info
    return info


# ---------------------------------------------------------------- finishes
def ordinal(n):
    """A league finish; FIRST reads "Winner" (his call 2026-10-02)."""
    n = int(n)
    if n == 1:
        return "Winner"
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


# ---------------------------------------------------------------- the slate
# WAS ANYBODY ELSE PLAYING? (his call 2026-10-12) A league card spells its day
# out -- SUNDAY, not SUN -- when nothing else in England kicked off within the
# hour. ENGLAND means the Premier League, the FA Cup and the League Cup (he
# added the two cups on 2026-10-12); Europe does not count, and neither does
# the match itself.
#
# The kickoffs are kept in data/slate.json, one entry per date, so the build
# asks ESPN about a day once and every season after that reads it off disk.
# Today and tomorrow are never stored: a fixture can still move.
SLATE_SLUGS = ("eng.1", "eng.fa", "eng.league_cup")
WITHIN = 3600          # strictly inside the hour (his call 2026-10-12)


def slate(date, store):
    """Every English kickoff on one date, as UTC "YYYY-MM-DDTHH:MM" strings."""
    if date in store:
        return store[date]
    got = []
    for slug in SLATE_SLUGS:
        try:
            d = fetch("%s/%s/scoreboard" % (BASE, slug),
                      {"dates": date.replace("-", ""), "limit": 500},
                      cacheable=False)
        except Exception:
            continue
        for e in d.get("events") or []:
            got.append("%s|%s" % (e["id"], e["date"][:16]))
    got.sort()
    if date < (dt.datetime.now(ET).date() + dt.timedelta(days=1)).isoformat():
        store[date] = got
    return got


def alone_that_hour(m, store):
    """True when nothing else in England kicked off within the hour."""
    if m.get("time") == "TBD":
        return False
    mine = dt.datetime.strptime(m["date"] + " " + m["time"], "%Y-%m-%d %H:%M"
                                ).replace(tzinfo=ET).astimezone(dt.timezone.utc)
    for row in slate(m["date"], store):
        eid, when = row.split("|", 1)
        if eid == str(m["id"]):
            continue
        k = dt.datetime.strptime(when, "%Y-%m-%dT%H:%M").replace(
            tzinfo=dt.timezone.utc)
        if abs((k - mine).total_seconds()) < WITHIN:
            return False
    return True


def holiday_of(date):
    """The two days he wants named on a card (2026-10-09): THANKSGIVING, the
    fourth Thursday of November -- which is why every one of his falls in
    Europe, Thursday being Europa League night -- BOXING DAY, and NEW YEAR'S
    DAY, which carries its own year.
    """
    y, mth, day = (int(x) for x in date.split("-"))
    # NEW YEAR'S DAY CARRIES ITS YEAR (his call 2026-10-09), because the name
    # and the year together ARE the date: "New Year's Day 2023 | Peacock"
    if mth == 1 and day == 1:
        return "New Year's Day %d" % y
    if mth == 12 and day == 26:
        return "Boxing Day"
    if mth == 11:
        first = dt.date(y, 11, 1)
        if day == 1 + ((3 - first.weekday()) % 7) + 21:
            return "Thanksgiving"
    return None


def place(n):
    """A position in a table, 1st and all: ordinal() reads 1 as "Winner",
    which a league phase never means (his call 2026-10-07)."""
    n = int(n)
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20
                     else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def league_table(slug, season):
    """{team id: position}. A finished season is cached for good."""
    try:
        d = fetch("%s/%s/standings" % (STANDINGS, slug), {"season": season},
                  cacheable=season_over(season))
    except requests.RequestException:
        return {}
    out = {}
    for ch in d.get("children") or []:
        for e in (ch.get("standings") or {}).get("entries") or []:
            rank = next((s.get("value") for s in e.get("stats") or [] if s.get("name") == "rank"), None)
            if rank:
                out[str(e["team"]["id"])] = int(rank)
    return out


# his wording (2026-10-02): every qualifying exit reads "Qual", the 2024-25
# knockout play-off reads "Playoff", and the league phase "Lg Phase"
STAGE_SHORT = {"Final": "Final", "Semifinals": "SF", "Quarterfinals": "QF",
               "Round of 16": "R16", "Round of 32": "R32", "Group Stage": "Group",
               "League Phase": "Lg Phase", "Knockout Round Playoffs": "Playoff",
               "Playoff Round": "Qual", "Fifth Round": "R5", "Fourth Round": "R4",
               "Third Round": "R3", "Second Round": "R2", "First Round": "R1",
               "Sixth Round": "R6", "Second Qualifying Round": "Qual",
               "Third Qualifying Round": "Qual"}
QUAL_SLUG = {"UCL": "uefa.champions_qual", "UEL": "uefa.europa_qual",
             "UECL": "uefa.europa.conf_qual"}


def cup_run(code, season, tid, finishes):
    """How far a club went in a competition that season: "Winner", "Final",
    "SF"... Kept in data/finishes.json once the season is over."""
    key = "%s|%d|%s" % (code, season, tid)
    if key in finishes:
        return finishes[key]
    # the main competition first; a club that never reached it went out in
    # qualifying, which ESPN files under a league of its own
    ev, qual = [], False
    for slug in (MAIN_SLUG[code], QUAL_SLUG.get(code)):
        if not slug:
            continue
        try:
            d = fetch("%s/%s/teams/%s/schedule" % (BASE, slug, tid),
                      {"season": season}, cacheable=season_over(season))
        except requests.RequestException:
            return ""
        ev = sorted((e for e in d.get("events") or []
                     if e["competitions"][0]["status"]["type"].get("completed")),
                    key=lambda e: e["date"])
        if ev:
            qual = slug == QUAL_SLUG.get(code)
            break
    if not ev:
        return ""
    last = ev[-1]
    stage = norm_stage(code, (last.get("seasonType") or {}).get("name"), season, qual)
    me = next(c for c in last["competitions"][0]["competitors"] if str(c["id"]) == str(tid))
    out = "Winner" if stage == "Final" and me.get("winner") else STAGE_SHORT.get(stage, stage)
    if season_over(season):
        finishes[key] = out
    return out


# ---------------------------------------------------------------- matches
def score_of(c):
    s = c.get("score")
    if isinstance(s, dict):
        s = s.get("displayValue") if s.get("displayValue") is not None else s.get("value")
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return None


def shootout_of(notes):
    """ESPN only says it in words: "Tottenham Hotspur advance 5-4 on penalties."
    -> (winner is Spurs, "5-4"). The name varies -- Hull 2013 reads "Spurs win
    8-7 on penalties" -- so Spurs is recognised by either word."""
    for n in notes:
        m = re.search(r"^(.*?) (?:advance|advances|win|wins) (\d+)-(\d+) on penalties", n or "")
        if m:
            ours = bool(re.search(r"Tottenham|Spurs", m.group(1)))
            return ours, m.group(2) + "-" + m.group(3)
    return None


def pens_from_summary(eid, team):
    """The shootout, from the match summary: {team: score} on the competitors.
    ESPN's NOTE is not always there -- the 2013 Super Cup has none -- but the
    summary carries shootoutScore whenever penalties were taken. Returns
    (this team won it, "5-4") or None."""
    try:
        s = fetch("%s/all/summary" % BASE, {"event": eid})
    except requests.RequestException:
        return None
    comps = ((s.get("header") or {}).get("competitions") or [{}])[0].get("competitors") or []
    got = {str(c["team"]["id"]): c.get("shootoutScore") for c in comps
           if c.get("team") and c.get("shootoutScore") is not None}
    if len(got) != 2 or str(team) not in got:
        return None
    mine = got[str(team)]
    theirs = next(v for k, v in got.items() if k != str(team))
    if mine == theirs:
        return None
    return mine > theirs, "%d-%d" % (max(mine, theirs), min(mine, theirs))


# THEIR OWN GROUND, in both its lives. A home match anywhere else is one of
# the 52 they played away from home (his call 2026-10-09): Wembley for the
# 2016-17 European nights, the whole of 2017-18, and 2018-19 until the new
# stadium opened -- plus the one League Cup tie at Stadium MK.
HOME_GROUNDS = ("White Hart Lane", "Tottenham Hotspur Stadium")


def elsewhere(where, venue):
    if where != "H" or not venue:
        return None
    return None if any(g in venue for g in HOME_GROUNDS) else venue


def venue_place(venue):
    """A neutral ground is named by city -- except Wembley, which is the story."""
    name = (venue or {}).get("fullName") or ""
    if "Wembley" in name:
        return "Wembley"
    return ((venue or {}).get("address") or {}).get("city") or name


def build_match(e, season, teams, goal_store, finishes, pl_table, mw_map, lp_tables,
                eng_tables=None, holder=None):
    import tv
    slug = e["league"]["slug"]
    code, comp_name = COMPS[slug]
    c = e["competitions"][0]
    status = c["status"]["type"]
    us = next(x for x in c["competitors"] if str(x["id"]) == SPURS)
    them = next(x for x in c["competitors"] if str(x["id"]) != SPURS)
    tid = str(them["id"])
    info = team_info(tid, teams)
    when = dt.datetime.strptime(KICKOFF_FIX.get(str(e["id"]), e["date"]),
                                "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
    et, uk = when.astimezone(ET), when.astimezone(UK)
    stage = norm_stage(code, (e.get("seasonType") or {}).get("name"), season,
                       is_qualifier(slug))
    notes = [n.get("text") for n in c.get("notes") or [] if n.get("text")]
    neutral = (stage == "Final" or code == "USC" or
               (code == "FAC" and stage == "Semifinals"))
    upcoming = not status.get("completed")
    postponed = status.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_ABANDONED")
    m = {
        "id": e["id"], "season": season, "comp": code, "stage": stage,
        "qual": is_qualifier(slug),
        "date": et.strftime("%Y-%m-%d"), "time": et.strftime("%H:%M") if e.get("timeValid", True) else "TBD",
        "dow": et.strftime("%a"), "uk": uk.strftime("%H:%M"), "ukdow": uk.strftime("%a"),
        "where": "N" if neutral else ("H" if us.get("homeAway") == "home" else "A"),
        # the side ESPN lists as home, kept even on neutral ground: the score
        # boxes always read home then away (his call 2026-09-21)
        "home": us.get("homeAway") == "home",
        "venue": (c.get("venue") or {}).get("fullName") or "",
        "opp": tid,
        "nets": [n.get("media", {}).get("shortName") for n in c.get("broadcasts") or []
                 if n.get("media", {}).get("shortName")],
    }
    away_home = elsewhere(m["where"], m["venue"])
    if away_home:
        m["elsewhere"] = away_home
    if neutral:
        m["place"] = venue_place(c.get("venue"))
    if postponed:
        m["status"] = status.get("name")
        return m
    if upcoming:
        m["upcoming"] = True
    else:
        m["us"], m["them"] = score_of(us), score_of(them)
        so = shootout_of(notes)
        # a drawn CUP tie was settled somehow: ask the summary, which carries
        # the shootout even when the note does not
        if not so and m["us"] == m["them"] and code != "PL":
            so = pens_from_summary(e["id"], SPURS)
        if so:
            m["pens"] = so[1]
            m["result"] = "W" if so[0] else "L"
        elif m["us"] > m["them"]:
            m["result"] = "W"
        elif m["us"] < m["them"]:
            m["result"] = "L"
        else:
            m["result"] = "D"
        if any("extra time" in (n or "").lower() or "aet" in (n or "").lower() for n in notes):
            m["aet"] = True
        # WHO WENT THROUGH, from ESPN's note -- a tie can be won on a night the
        # match was lost (Man City 2019: beaten 4-3, through on away goals), so
        # the aggregate must not read as a defeat (his catch 2026-10-02)
        for n in notes:
            low = (n or "").lower()
            if ("advance" in low or "on away goals" in low or "on penalties" in low
                    or "wins on" in low):
                m["through"] = bool(re.search(r"Tottenham|Spurs", n or ""))
                break
        # goals, kept forever once read
        if e["id"] not in goal_store:
            g = goals_of(slug, e["id"], SPURS, {SPURS: m["us"], tid: m["them"]})
            goal_store[e["id"]] = g
        goals = goal_store.get(e["id"])
        if goals == "awarded":
            m["awarded"] = True
            goals = None
        elif goals is None:
            m["goals_bad"] = True
        elif any(g[0] > 90 for g in goals):
            m["aet"] = True
        # ...and ESPN'S OWN STATUS, for a match whose goals were never read
        # (2026-10-27). The goal list stays the first word, since ESPN files
        # some older ties as FULL TIME that plainly were not.
        if "AET" in (status.get("name") or ""):
            m["aet"] = True
        # THE SHEET IS THE ONLY SOURCE OF A SCORER LINE (his call
        # 2026-10-12): "just make me do it". Nothing reaches a card unless
        # his Footer column asks for it. What the old rules WOULD have shown
        # is remembered privately, so the build can still tell him which
        # cards have something waiting.
        w, q = late_flags(goals, SPURS, tid, m["result"])
        if w or q:
            m["_auto_late"] = True
        # A WIN OR A DRAW WITH THE TOP SIX lists every Tottenham scorer (his
        # calls 2026-10-02): "Son 12', Kane 45'+2, Johnson 77'"
        # ONLY against the Top Six -- every win was tried once and read as too
        # much -- and not on a loss.
        # EVERY match keeps its scorer list and its late goals under a private
        # name, because his Sheet can ask for either on any card (2026-10-07).
        # They are dropped again before the file is written.
        if goals:
            order, mins = [], {}
            for mn, add, team, who in goals:
                if team != SPURS:
                    continue
                who = who or "Goal"
                if who not in mins:
                    order.append(who)
                    mins[who] = []
                mins[who].append("%d'%s" % (mn, "+%d" % add if add else ""))
            if order:
                m["_scorers"] = ["%s %s" % (w, ", ".join(mins[w])) for w in order]
            late = [(mn, add, who) for mn, add, team, who in goals
                    if team == SPURS and mn >= 80]
            if late:
                m["_late"] = listed_goals(late)
            if m.get("_scorers") and m["result"] in ("W", "D") and tid in TOP_SIX:
                m["_auto_scorers"] = True
    # THE OPPONENT'S FINISH: its Premier League position that season, or how
    # far it went in THIS competition when it is not a Premier League club.
    # A SEASON STILL BEING PLAYED SETTLES NOTHING (his call 2026-10-07), so it
    # shows no finish at all -- only a caret on the holder, the club that won
    # it last season, or in Europe the one that won the Champions League.
    hol = holiday_of(m["date"])
    if hol:
        m["holiday"] = hol
    euro = code in ("UCL", "UEL", "UECL")
    held = (cup_run("UCL", season - 1, tid, finishes) == "Winner" if euro
            else tid == holder)
    if season == current_season() and not season_over(season):
        if held:
            m["fin"] = "^"
    elif tid in pl_table:
        m["fin"] = ordinal(pl_table[tid])
    elif code in ("FAC", "LC"):
        # A DOMESTIC CUP NEVER SHOWS A CUP RUN (his call 2026-10-02): a club
        # Spurs knocked out would only read back the round it just lost. A club
        # below the Premier League shows its LEAGUE instead, "+" if it won it.
        m["fin"] = "Non-Lg"          # below the National League (Marine, 2021)
        for slug, label in ENG_LEAGUES:
            table = (eng_tables or {}).get(slug) or {}
            if tid in table:
                m["fin"] = label + ("+" if table[tid] == 1 else "")
                break
    elif code in MAIN_SLUG:
        run = cup_run(code, season, tid, finishes)
        # A CLUB THAT DID NOT COME THROUGH THE LEAGUE PHASE shows its PLACE in
        # it, which says far more than the words do (his call 2026-10-07)
        if run == "Lg Phase":
            t = (lp_tables.get(code) or {})
            if tid in t:
                run = place(t[tid])
        m["fin"] = run
    # the league phase (2024-25 on): both clubs' positions, on knockout cards
    if code in ("UCL", "UEL", "UECL") and season >= 2024 and stage not in ("League Phase", ""):
        t = lp_tables.get(code) or {}
        if tid in t:
            m["opp_lp"] = t[tid]
        if SPURS in t:
            m["us_lp"] = t[SPURS]
    if code == "PL":
        home, away = (SPURS, tid) if m["home"] else (tid, SPURS)
        key = (flat(teams[home]["name"]), flat(teams[away]["name"]))
        if key in mw_map:
            m["mw"] = mw_map[key]
        # ESPN has no US network before 2024-25; the Premier League's own
        # listing has one for every match from 2016-17 (see tv.py)
        if not m["nets"] and not upcoming:
            m["nets"] = tv.networks(season, teams[home]["name"], teams[away]["name"])
    # ...and livesoccertv for whatever is still blank -- the 2013-16 seasons,
    # and the cup and European matches of every season before 2024-25
    if not m["nets"] and not upcoming and not postponed:
        home, away = (SPURS, tid) if m["home"] else (tid, SPURS)
        m["nets"] = tv.networks_any(m["date"], teams[home]["name"], teams[away]["name"])
    m["nets"] = tv.clean(m["nets"])
    # HIS OWN CORRECTIONS (2026-10-06). livesoccertv kept only the streaming
    # app for these four 2015-16 nights; he knows where they really were.
    if m["date"] in TV_FIX:
        m["nets"] = TV_FIX[m["date"]]
    # WHERE THE LISTINGS RUN OUT, he knows who held the rights (his call
    # 2026-10-06): the 2020-21 Europa League was CBS All Access in the US and
    # the 2021-22 Conference League Paramount+, whatever livesoccertv kept.
    if not m["nets"] and not upcoming and not postponed:
        if code == "UEL" and season == 2020:
            m["nets"] = ["CBS All Access"]
        elif code == "UECL" and season == 2021:
            m["nets"] = ["Paramount+"]
    return m


def two_legged(matches):
    """The second leg of a two-legged tie carries the aggregate, Spurs first."""
    ties = collections.defaultdict(list)
    for m in matches:
        if m["comp"] in ("PL", "USC") or m["stage"] in ("Final", "Group Stage", "League Phase", ""):
            continue
        if m["comp"] == "FAC":
            continue                      # FA Cup draws went to replays, not legs
        ties[(m["season"], m["comp"], m["stage"], m["opp"])].append(m)
    for legs in ties.values():
        legs.sort(key=lambda m: m["date"])
        if len(legs) == 2 and all("us" in m for m in legs):
            ours, theirs = sum(m["us"] for m in legs), sum(m["them"] for m in legs)
            legs[1]["agg"] = "%d-%d" % (ours, theirs)
            legs[0]["leg"], legs[1]["leg"] = 1, 2
            # WHO WENT THROUGH. A tie can be won on a night the match was lost
            # (Man City 2019: beaten 4-3, through on away goals), so it is
            # worked out here rather than read off the second leg's result.
            # ESPN's note wins when it has one; then the aggregate; then away
            # goals, which UEFA used through 2020-21; then the shootout.
            # the FIRST leg needs the tie's outcome too: how its card reads
            # depends on it (his call 2026-10-06)
            if "through" not in legs[1]:
                away = next((m for m in legs if not m["home"]), None)
                home = next((m for m in legs if m["home"]), None)
                # AWAY GOALS ONLY IN EUROPE, and only to 2020-21: the League
                # Cup never used them, so the 2019 Chelsea semi is decided by
                # its shootout, not by Spurs' away goal (caught 2026-10-02)
                euro = legs[1]["comp"] in ("UCL", "UEL", "UECL")
                if ours != theirs:
                    legs[1]["through"] = ours > theirs
                elif legs[1].get("pens"):
                    legs[1]["through"] = legs[1]["result"] == "W"
                elif euro and legs[1]["season"] <= 2020 and away and home and \
                        away["us"] != home["them"]:
                    legs[1]["through"] = away["us"] > home["them"]
                else:
                    # A SHOOTOUT AFTER THE SECOND LEG settles the TIE, not the
                    # match, so it is never read while the match is built: the
                    # 2019 League Cup semi was a 1-2 defeat on the night, 2-2
                    # over the two, and Chelsea took it 4-2 on penalties (his
                    # leg rules turned this up, 2026-10-06)
                    so = pens_from_summary(legs[1]["id"], SPURS)
                    if so:
                        legs[1]["pens"] = so[1]
                        legs[1]["through"] = so[0]
            if "through" in legs[1]:
                legs[0]["through"] = legs[1]["through"]


def replays(matches):
    """An FA Cup tie played twice: the second is the replay."""
    seen = collections.defaultdict(list)
    for m in matches:
        if m["comp"] == "FAC":
            seen[(m["season"], m["stage"], m["opp"])].append(m)
    for ms in seen.values():
        ms.sort(key=lambda m: m["date"])
        for m in ms[1:]:
            m["stage"] += " Replay"


# ---------------------------------------------------------------- his Sheet
SHEET_ID = "1sDNdbA0dlk7BBIoURKhwau4VJM7BXYxdUMo9aPdpfjo"
# his columns, in the order the CSVs give them. Read by NAME, never position.
SHEET_COLS = ["Year", "Date", "Opponent", "Comp", "Case", "Attended", "Shade",
              "Border", "Footer", "Notes", "Team BG", "Team Font", "Opp BG", "Opp Font"]

# A COLLAPSED ROW GROUP IS INVISIBLE TO gviz (games-history caught this
# 2026-09-14; it reached this repo 2026-10-20, when his Tottenham tab read 40
# rows of 709 and the daily build published a site stripped of every Footer,
# shade and kit he has ever written).
#
# THE SHEET CACHE, mirroring what games-history settled on 2026-10-19. He
# wants to WORK with the old seasons folded away and the current one open, so
# a floor alone -- a loud failure -- is not enough. Every tab is remembered
# row by row in data/sheet-cache, and each build merges:
#
#     a date the live read returns  ->  LIVE wins, always
#     a date only the cache has     ->  the cache stands in
#
# A collapsed row keeps whatever it last said; an open row is authoritative,
# so an edit needs the row open THROUGH a build, not merely while he types;
# and a new row in an open group is live from the first build that sees it.
#
# THE ONE THING THIS CANNOT DO IS FORGET. A deleted row and a collapsed row
# are both simply absent, so the cache holds a deleted row for ever. To retire
# one, BLANK ITS CELLS -- an edit, which wins. To drop it for real, expand
# everything and run `python harvest.py --resnap`, which ignores the cache and
# rewrites it from that read.
#
# THE FLOORS stay as the backstop, set well under the real counts so ordinary
# editing never trips them: they catch a read that fails even WITH the cache
# merged in, rather than letting it publish an empty site.
SHEET_CACHE = os.path.join(DATA, "sheet-cache")
SHEET_FLOOR = {"Tottenham": 600, "USMNT": 120, "Atlanta United": 45}
RESNAP = "--resnap" in sys.argv

# HIS ROW'S OTHER NAME (his call 2026-12-07). The date is how a row finds its
# match, and in a season still being scheduled THE DATE MOVES: the league
# confirms its broadcast picks five or six weeks out, and a fixture his sheet
# holds on the provisional Saturday is played on the Sunday. Six of his
# 2026-27 rows had drifted by 7 December 2026, four of them carrying colours
# he had just written -- the Arsenal derby among them, which is how he found
# it. The join said nothing; the cards simply read plain.
#
# So a marked row NO DATE CAN PLACE is tried again on YEAR + OPPONENT + COMP,
# which his sheet already spells out -- "2026-27", "Arsenal", "Premier League
# MW 14" -- and which a kickoff move does not touch. Only the Tottenham tab
# is matched this way: USMNT and Atlanta take their Comp cell from the RAW
# ESPN round, before others.tidy_stage respells it, so the same key would not
# line up there. Neither tab has ever had a row drift.
#
# THE DATE STILL GOES FIRST, so nothing that already lands moves, and a
# rescued row only ever takes a match the date left unmarked.
SHEET_COMP = {"PL": "Premier League", "FAC": "FA Cup", "LC": "League Cup",
              "UCL": "Champions League", "UEL": "Europa League",
              "UECL": "Conference League", "USC": "Super Cup"}


def sheet_key(year, opp, comp):
    """One comparable string from his Year, Opponent and Comp cells."""
    return "|".join(" ".join(str(x or "").split()).lower()
                    for x in (year, opp, comp))


def sheet_comp(m):
    """His Comp cell for one of his own matches: the competition, then the
    matchweek or the round. sheet_csv.py writes the column from this same
    function, so the two cannot drift apart."""
    return SHEET_COMP[m["comp"]] + (
        " MW %d" % m["mw"] if m.get("mw")
        else (" " + m["stage"] if m.get("stage") else ""))


def card_name(tid, teams):
    """The opponent as his sheet writes it. teams[tid]["card"] is not set
    until the end of the harvest and the marks go on long before that, so the
    name is mapped here the same way."""
    name = (teams.get(tid) or {}).get("name") or tid
    return CARD_NAME.get(name, name)


def apply_marks(tab, ms, marks, keys, keyfn=None):
    """Put his rows on the matches: the date first, then the row's name.

    See SHEET_COMP above. Whatever is left over after both passes is PRINTED
    -- a marked row that reaches no card is the failure this whole mechanism
    exists for, and it used to be silent."""
    left, landed = dict(marks), set()
    for m in ms:
        if m["date"] in left:
            m["mx"] = left.pop(m["date"])
            landed.add(m["date"])
    moved = []
    if left and keyfn:
        # one match per name, and a name two matches share is no name at all
        by_key = {}
        for m in ms:
            if not m.get("mx"):
                by_key.setdefault(keyfn(m), []).append(m)
        for d in sorted(left):
            k = keys.get(d)
            hits = by_key.get(k) or [] if k else []
            if len(hits) == 1 and not hits[0].get("mx"):
                hits[0]["mx"] = left.pop(d)
                moved.append("%s -> %s" % (d, hits[0]["date"]))
                landed.add(d)
    if moved:
        print("  sheet: %s, %d marked rows landed by name, not by date -- HIS "
              "DATES HAVE DRIFTED: %s" % (tab, len(moved), ", ".join(moved)))
    # A ROW HE RE-DATES LEAVES ITS OLD COPY BEHIND, because the cache cannot
    # forget (see SHEET_CACHE). Where that same Year|Opponent|Comp has already
    # reached a card, the leftover is the old copy and not a loss -- counted,
    # never warned about, or every date he ever corrects would nag for ever.
    names = {keys[d] for d in landed if keys.get(d)}
    stale = sorted(d for d in left if keys.get(d) and keys[d] in names)
    lost = sorted(d for d in left if d not in stale)
    if stale:
        print("  sheet: %s, %d rows he has re-dated are still remembered at "
              "their old date (%s) -- harmless; `python harvest.py --resnap` "
              "with the tab expanded forgets them"
              % (tab, len(stale), ", ".join(stale)))
    if lost:
        print("  WARN: %s, %d marked rows reach no match at all (check their "
              "Date, Opponent and Comp cells): %s"
              % (tab, len(lost), ", ".join(lost)), file=sys.stderr)


def sheet_cache(tab, live, live_keys):
    """Merge a live tab read with the remembered one, and write it back."""
    path = os.path.join(SHEET_CACHE, tab + ".json")
    old, old_keys = {}, {}
    if os.path.exists(path) and not RESNAP:
        try:
            was = json.load(open(path, encoding="utf-8"))
            old = was.get("rows") or {}
            # THE NAMES ARE REMEMBERED TOO (2026-12-07), so a row that is
            # collapsed when its date drifts can still be found by name.
            old_keys = was.get("keys") or {}
        except (ValueError, TypeError, KeyError):
            print("  WARN: the %s cache is unreadable -- rebuilding it from "
                  "this read" % tab, file=sys.stderr)
    merged = dict(old)
    merged.update(live)
    keys = dict(old_keys)
    keys.update(live_keys)
    keys = {d: k for d, k in keys.items() if d in merged}
    stood = len(merged) - len(live)
    if stood:
        print("  sheet: %s, %d rows stood in from the cache" % (tab, stood))
    if RESNAP:
        print("  sheet: %s cache rewritten from scratch (%d rows)" % (tab, len(merged)))
    os.makedirs(SHEET_CACHE, exist_ok=True)
    json.dump({"_note": "Last good read of his sheet, row by row. A row the "
                        "live read does not return -- collapsed in the "
                        "browser, or a tab that failed -- stands in from here. "
                        "Rewrite with: python harvest.py --resnap",
               "keys": keys, "rows": merged},
              open(path, "w", encoding="utf-8"), separators=(",", ":"),
              ensure_ascii=False, indent=0, sort_keys=True)
    return merged, keys


def sheet_date(s):
    """His Date column, M/D/YY."""
    try:
        mo, d, y = (s or "").strip().split("/")
        y = "20" + y if len(y) == 2 else y
        return "%s-%02d-%02d" % (y, int(mo), int(d))
    except (ValueError, AttributeError):
        return None


def remembered(tab):
    """His rows as the cache remembers them, for a read that came to nothing.
    Only the MARKED ones, as the live path returns (2026-12-07): an empty row
    handed to a match used to put a bare "mx": {} on the card."""
    rows, keys = sheet_cache(tab, {}, {})
    rows = floor_check(tab, rows)
    return {d: mx for d, mx in rows.items() if mx}, keys


def load_sheet(tab, dates):
    """({date: his row}, {date: its name}) from one tab, via the gviz CSV
    export. The second is for the drift fallback -- see SHEET_COMP.

    A TAB THAT DOES NOT EXIST IS NOT AN ERROR TO GVIZ: it silently answers
    with the FIRST tab. Comparing against a made-up tab's answer is no test,
    because the first tab is itself one he asks for (Tottenham, since he
    deleted the Michigan tabs 2026-09-21). So the tab must PROVE itself: most
    of its dates must be dates this team actually played (`dates`)."""
    import csv, io
    url = ("https://docs.google.com/spreadsheets/d/%s/gviz/tq?tqx=out:csv&headers=1&sheet=%s"
           % (SHEET_ID, "%s"))
    try:
        r = requests.get(url % requests.utils.quote(tab), timeout=60)
        r.raise_for_status()
        body = r.content.decode("utf-8-sig")
    except requests.RequestException as e:
        # a tab that would not load keeps every row it had
        print("  WARN: could not read the %s tab (%s)" % (tab, e), file=sys.stderr)
        return remembered(tab)
    rows = list(csv.reader(io.StringIO(body)))
    if not rows:
        return {}, {}
    head = rows[0]
    # EVERY COLUMN IS READ BY ITS NAME, and a headerless one is simply skipped
    # -- he keeps working columns of his own in the sheet and asked that their
    # position not matter (2026-10-06). Reading stopped at the first blank
    # header until then, which would have hidden anything to its right.
    # Where a name repeats, the leftmost wins.
    col = {}
    for i, x in enumerate(head):
        k = (x or "").strip().lower()
        if k and k not in col:
            col[k] = i
    if "date" not in col:
        print("  WARN: the %s tab has no Date column" % tab, file=sys.stderr)
        return {}, {}
    found = [sheet_date(r[col["date"]]) for r in rows[1:] if col["date"] < len(r)]
    found = [d for d in found if d]
    hits = sum(1 for d in found if d in dates)
    if not found or hits < 0.5 * len(found):
        print("  WARN: the %s tab is missing (Google sent another tab: %d of %d dates match)"
              " -- its remembered rows stand in" % (tab, hits, len(found)), file=sys.stderr)
        return remembered(tab)
    out, ids = {}, {}
    # TWO ROWS ON ONE DATE (2026-12-07). Correcting a drifted date is how this
    # happens: he fixed three 2026-27 rows and typed the year as 26, which put
    # them on top of three 2025-26 matches. The row written LAST used to win
    # the date outright, which quietly took West Ham's colours off a 2026
    # card and stripped Burnley's altogether.
    #
    # Now the FIRST row keeps the date and the rest are handed to the name
    # pass, which is where a row with the wrong date belongs anyway. They are
    # held outside the cache: a doubled date is a mistake to correct, not
    # state to remember.
    dupes, dupe_ids, seen, clash = {}, {}, {}, {}
    for raw in rows[1:]:
        cell = lambda k: (raw[col[k]] or "").strip() if k in col and col[k] < len(raw) else ""
        d = sheet_date(cell("date"))
        if not d:
            continue
        mx = {"case": cell("case"), "kit": cell("kit"),
              "attended": bool(cell("attended")),
              "shade": bool(cell("shade")), "border": cell("border"), "footer": cell("footer"),
              "note": cell("notes") or cell("note"),
              "team_bg": cell("team bg"), "team_font": cell("team font"),
              "opp_bg": cell("opp bg"), "opp_font": cell("opp font")}
        # EVERY DATED ROW IS REMEMBERED, marked or not: the floor counts rows
        # he HAS, and a tab he has not annotated yet -- USMNT, Atlanta -- is
        # full of blank ones. Only the marked ones reach a card.
        who = ("%s %s" % (cell("year"), cell("opponent"))).strip() or d
        key = sheet_key(cell("year"), cell("opponent"), cell("comp"))
        if d in out:
            slot, n = d, 2
            while slot in dupes or slot == d:
                slot, n = "%s#%d" % (d, n), n + 1
            dupes[slot] = {k: v for k, v in mx.items() if v}
            dupe_ids[slot] = key
            clash.setdefault(d, [seen[d]]).append(who)
            continue
        out[d] = {k: v for k, v in mx.items() if v}
        ids[d], seen[d] = key, who
    if clash:
        print("  WARN: %s, %d dates are claimed by more than one row -- the "
              "first keeps the date, the rest are placed by name: %s"
              % (tab, len(clash), "; ".join(
                  "%s (%s)" % (d, ", ".join(w)) for d, w in sorted(clash.items()))),
              file=sys.stderr)
    merged, keys = sheet_cache(tab, out, ids)
    merged = floor_check(tab, merged)
    marked = {d: mx for d, mx in merged.items() if mx}
    marked.update({d: mx for d, mx in dupes.items() if mx})
    keys = dict(keys)
    keys.update(dupe_ids)
    print("  sheet: %s tab, %d rows seen, %d marked" % (tab, len(merged), len(marked)))
    return marked, keys


def floor_check(tab, rows):
    floor = SHEET_FLOOR.get(tab)
    if floor and len(rows) < floor:
        raise SystemExit(
            "ABORT: his %s tab came to only %d rows, below the floor of %d, "
            "WITH the cache merged in. Rows collapsed in the browser are "
            "omitted from the gviz export -- expand them and run again. If "
            "the rows are gone for good, expand what is left and run "
            "`python harvest.py --resnap`." % (tab, len(rows), floor))
    return rows


def main():
    this = current_season()
    teams = load_data("teams.json", {})
    goal_store = load_data("goals.json", {})
    finishes = load_data("finishes.json", {})
    team_info(SPURS, teams)
    matches = []
    for season in range(FIRST_SEASON, this + 1):
        over = season_over(season)
        events = fetch("%s/all/teams/%s/schedule" % (BASE, SPURS), {"season": season},
                       cacheable=over).get("events") or []
        if season == this:
            more = fetch("%s/all/teams/%s/schedule" % (BASE, SPURS),
                         {"season": season, "fixture": "true"}, cacheable=False).get("events") or []
            ids = {e["id"] for e in events}
            events += [e for e in more if e["id"] not in ids]
        events = [e for e in events if (e.get("league") or {}).get("slug") in COMPS]
        pl_table = league_table("eng.1", season)
        # WHO HELD THE LEAGUE going into this season: in a season still being
        # played nothing is settled, so the champions wear a caret and nobody
        # else wears anything (his call 2026-10-07)
        last = league_table("eng.1", season - 1) if season > FIRST_SEASON else {}
        holder = next((t for t, r in last.items() if r == 1), None)
        mw_map = matchweeks(season)
        lp_tables = {}
        if season >= 2024:
            for code, slug in (("UCL", "uefa.champions"), ("UEL", "uefa.europa"),
                               ("UECL", "uefa.europa.conf")):
                if any(COMPS[e["league"]["slug"]][0] == code for e in events):
                    lp_tables[code] = league_table(slug, season)
        eng_tables = {}
        if any(COMPS[x["league"]["slug"]][0] in ("FAC", "LC") for x in events):
            for slug, _label in ENG_LEAGUES:
                eng_tables[slug] = league_table(slug, season)
        got = [build_match(e, season, teams, goal_store, finishes, pl_table, mw_map,
                           lp_tables, eng_tables, holder) for e in events]
        played = [m for m in got if "us" in m]
        missing_mw = [m for m in got if m["comp"] == "PL" and "mw" not in m]
        print("  %s  %d matches (%d played)%s" % (
            season_label(season), len(got), len(played),
            ("  NO MATCHWEEK: %d" % len(missing_mw)) if missing_mw else ""))
        if over and len(played) < MIN_MATCHES:
            raise SystemExit("ABORT: %s has only %d played matches -- ESPN answered short"
                             % (season_label(season), len(played)))
        matches += got
    replays(matches)
    two_legged(matches)
    # A EUROPEAN KNOCKOUT HE WON SHOWS NO FINISH (his call 2026-10-07), as a
    # domestic cup does not: the club would only read back the round it lost
    # to him. The caret on a holder stays.
    for m in matches:
        if m.get("comp") not in ("UCL", "UEL", "UECL"):
            continue
        if m.get("stage") in ("Group Stage", "League Phase"):
            continue
        won = m.get("through") if m.get("leg") else (m.get("result") == "W")
        if won and m.get("fin") != "^":
            m.pop("fin", None)
    # A LATE GOAL INSIDE A TIE (his call 2026-10-06): it settles nothing in a
    # first leg, and nothing in a second leg his side went out of -- Simons in
    # the 90th against Atletico in 2026 did not win anything. It counts only
    # on the second leg of a tie Tottenham went through.
    for m in matches:
        if m.get("leg") == 1 or (m.get("leg") == 2 and not m.get("through")):
            m.pop("_auto_late", None)
    matches.sort(key=lambda m: (m["date"], m["time"]))
    # THE MATCHDAY OF A GROUP OR LEAGUE PHASE (his call 2026-10-07). ESPN does
    # not number them, but Tottenham play every one, so the order within a
    # season's competition IS the number: "UEL Group Stage MD4".
    seen_md = {}
    for m in matches:
        if m["comp"] not in ("UCL", "UEL", "UECL"):
            continue
        if m["stage"] not in ("Group Stage", "League Phase"):
            continue
        key = (m["season"], m["comp"])
        seen_md[key] = seen_md.get(key, 0) + 1
        m["md"] = seen_md[key]
    # his Sheet, matched on the date (Spurs never play twice in a day) and
    # then on the row's own name, for a date that has drifted -- see SHEET_COMP
    marks, keys = load_sheet("Tottenham", {m["date"] for m in matches})
    for m in matches:
        m["team"] = "spurs"
    apply_marks("Tottenham", matches, marks, keys,
                lambda m: sheet_key(season_label(m["season"]),
                                    card_name(m["opp"], teams), sheet_comp(m)))
    # HIS FOOTER COLUMN IS THE WHOLE LINE (2026-10-07). Each part, split on a
    # bar, is either an INSTRUCTION -- "Scorers" puts the whole Tottenham list
    # on a card the Top Six rule would not give one, "Late Winner" and "Late
    # Equalizer" put the late goals there -- or TEXT OF HIS OWN, printed
    # exactly as written and always last. So "Scorers | Clinched UCL" reads
    # "Son 12', Kane 64' | Clinched UCL".
    ASKS = {"scorers": "scorers", "late winner": "late_win",
            "late equalizer": "late_eq"}
    for m in matches:
        cell = str((m.get("mx") or {}).get("footer") or "").strip()
        if not cell:
            continue
        # THE ORDER HE WRITES IS THE ORDER IT READS (his call 2026-10-09):
        # words before the instruction lead the line, words after it follow.
        # "Midweek | Late Winner" reads "Midweek | Holtby 82'".
        pre, post, asked = [], [], False
        for part in cell.split("|"):
            part = part.strip()
            if not part:
                continue
            field = ASKS.get(part.lower())
            if field:
                asked = True
                if field == "scorers" and m.get("_scorers"):
                    m["scorers"] = m["_scorers"]
                elif field != "scorers" and m.get("_late"):
                    m[field] = m["_late"]
            else:
                (post if asked else pre).append(part)
        if pre:
            m["mx"]["say_pre"] = " | ".join(pre)
        if post:
            m["mx"]["say"] = " | ".join(post)
    for m in matches:
        m.pop("_scorers", None)
        m.pop("_late", None)
    # USMNT and Atlanta United (others.py), each with its own Sheet tab
    import others
    us, atl = others.main()
    for key, tab, ms in (("usmnt", "USMNT", us), ("atlanta", "Atlanta United", atl)):
        ms = others.tidy(key, ms)
        marks, keys = load_sheet(tab, {m["date"] for m in ms})
        # the date alone here: their Comp cell is written from the RAW ESPN
        # round, which others.tidy_stage has already respelled by now
        apply_marks(tab, ms, marks, keys)
        for m in ms:
            team_info(m["opp"], teams)
            m.pop("opp_name", None)
        matches += ms
    for t in (others.USA, others.ATL):
        team_info(t, teams)
    # the EPL/Rivals tab: Arsenal and Chelsea's bad results, and the two
    # Premier League TV windows
    import rivals, windows
    matches += rivals.collect(teams)
    matches += windows.collect(teams)

    # WAS ANYBODY ELSE PLAYING? -- on his own league cards and on the rivals'
    # (his call 2026-10-12). A card that stood alone spells its day out.
    slate_store = load_data("slate.json", {})
    for m in matches:
        if m["comp"] != "PL" or m["team"] not in ("spurs", "rivals"):
            continue
        if alone_that_hour(m, slate_store):
            m["solo"] = True
    save_data("slate.json", slate_store)
    print("  the slate: %d dates known, %d league cards stood alone"
          % (len(slate_store), sum(1 for m in matches if m.get("solo"))))

    bad = [m["id"] for m in matches if m.get("goals_bad")]
    if bad:
        print("  WARN: %d matches whose goal list does not add up: %s" % (len(bad), bad[:10]))
    # a goal list that failed to add up is not stored as final -- retry next run
    for k in bad:
        goal_store.pop(k, None)
    import tv
    tv.save()
    save_data("teams.json", teams)
    save_data("goals.json", goal_store)
    save_data("finishes.json", finishes)

    big4 = big_four_ids()
    used = ({m["opp"] for m in matches if m.get("opp")} |
            {m["home"] for m in matches if m.get("team") == "windows"} |
            {m["away"] for m in matches if m.get("team") == "windows"} |
            {m["rival"] for m in matches if m.get("team") == "rivals"} |
            {SPURS, others.USA, others.ATL})
    for t in used:
        if t in teams:
            teams[t]["card"] = CARD_NAME.get(teams[t]["name"], teams[t]["name"])
            # a few clubs (PSG) come back with no logo link; ESPN's crest is
            # still at its usual address
            teams[t]["grp"] = "euro4" if t in big4 else ""
            fix = COLOUR_FIX.get(teams[t]["name"]) or COLOUR_FIX.get(teams[t]["card"])
            if fix:
                teams[t]["color"] = fix
            if not teams[t].get("logo"):
                teams[t]["logo"] = "https://a.espncdn.com/i/teamlogos/soccer/500/%s.png" % t
    # WHAT HIS SHEET HAS NOT PICKED UP YET (his call 2026-10-12). Nothing is
    # automatic any more, so the useful thing to report is the opposite of
    # what this used to report: the cards with a late goal or a Top Six
    # scorer list sitting there that his Footer column has not asked for.
    # It lists only what the old rules would have printed by themselves, so
    # it stays short enough to act on.
    # ASKED PER KIND, not "did the Footer say any of the three". The old
    # report counted a card whose Footer said "Scorers" as settled even when
    # its LATE line was still coming from the rules, which is how seventeen
    # of them hid (2026-10-12).
    LATE = {"late winner", "late equalizer"}
    waiting = []
    for m in matches:
        cell = str((m.get("mx") or {}).get("footer") or "")
        got = {p.strip().lower() for p in cell.split("|")}
        if (m.get("_auto_late") and not (got & LATE)) or            (m.get("_auto_scorers") and "scorers" not in got):
            waiting.append(m["date"])
    for m in matches:
        m.pop("_auto_late", None)
        m.pop("_auto_scorers", None)
    os.makedirs(OUT, exist_ok=True)
    out = {"built": dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M"),
           "current": this,
           "teams": {t: teams[t] for t in sorted(used) if t in teams},
           "matches": matches}
    json.dump(out, open(os.path.join(OUT, "games.json"), "w", encoding="utf-8"),
              separators=(",", ":"), ensure_ascii=False)
    lw = sum(1 for m in matches if m.get("late_win"))
    le = sum(1 for m in matches if m.get("late_eq"))
    print("output/games.json  %d matches, %d opponents, %d late winners, %d late equalizers"
          % (len(matches), len(used) - 1, lw, le))
    if waiting:
        print("  %d cards have scorer info his sheet does not ask for: %s"
              % (len(waiting), ", ".join(sorted(waiting))))
    else:
        print("  his sheet asks for every scorer line there is to show")


if __name__ == "__main__":
    main()
