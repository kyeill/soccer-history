"""US networks for Premier League matches, from the Premier League's own data.

ESPN has no broadcast at all before 2024-25 (checked: its public API, its core
API and its scoreboards are all empty), so the networks come from
footballapi.pulselive.com -- what premierleague.com itself lists. That has the
US listing for every match from 2016-17 on; 2013-14 to 2015-16 have none
anywhere I could find.

One call per match, kept in data/tv.json for good: a finished match's network
never changes. Premier League only -- the cups and Europe are not in it.
"""
import json
import sys
import time
import urllib.parse
import urllib.request
import harvest as h

API = "https://footballapi.pulselive.com/football"
HEADERS = {"Origin": "https://www.premierleague.com",
           "Referer": "https://www.premierleague.com/",
           "User-Agent": "Mozilla/5.0", "Account": "premierleague"}
FIRST = 2016                       # the first season with US listings
# their abbreviations -> the names the cards use
NAMES = {"NBC": "NBC", "USANBCSN": "NBCSN", "USANET": "USA Network", "USACNBC": "CNBC",
         "USPEA": "Peacock", "NBCGOLD": "NBC Sports Gold", "USASYFY": "Syfy",
         "UNIVERSO": "Universo", "TELEMUND": "Telemundo", "USATELEXITOS": "TeleXitos"}

_seasons = {}
_index = {}
_raw = {}
_store = None


def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def season_id(season):
    """Their compSeason id for a season.

    THE LABEL IS NOT ALWAYS "2026/27" (found 2026-12-03). A finished season
    reads "2025/26", but the one IN PROGRESS reads "English Premier League
    Season 2026/2027" -- so a lookup for the short form found nothing and the
    current season had no id at all, every year, until the label settled after
    the season ended. It went unnoticed because ESPN carries the networks from
    2024-25 on, so nothing on a card was missing. Both spellings are accepted
    now, exact match first.
    """
    if not _seasons:
        for page in range(6):
            try:
                d = get("%s/competitions/1/compseasons?page=%d&pageSize=20" % (API, page))
            except Exception as e:
                print("  WARN: Premier League seasons: %s" % e, file=sys.stderr)
                break
            for c in d.get("content") or []:
                _seasons[c["label"]] = int(c["id"])
            if page + 1 >= (d.get("pageInfo") or {}).get("numPages", 0):
                break
    want = ("%d/%02d" % (season, (season + 1) % 100), "%d/%d" % (season, season + 1))
    for w in want:
        if w in _seasons:
            return _seasons[w]
    for w in want:
        for label, sid in _seasons.items():
            if w in label:
                return sid
    return None


def season_fixtures(season):
    """Every fixture the league lists for a season, as it gives them.

    ONE FETCH PER SEASON, shared by fixtures() and schedule(): both want the
    same four pages, and asking twice drew read timeouts off the feed.
    """
    if season in _raw:
        return _raw[season]
    got = []
    sid = season_id(season)
    if sid:
        for page in range(8):
            url = ("%s/fixtures?comps=1&compSeasons=%d&page=%d&pageSize=100&sort=asc"
                   "&statuses=C,U" % (API, sid, page))
            try:
                d = get(url)
            except Exception as e:
                print("  WARN: Premier League fixtures %s: %s" % (season, e), file=sys.stderr)
                break
            got += d.get("content") or []
            if page + 1 >= (d.get("pageInfo") or {}).get("numPages", 0):
                break
    _raw[season] = got
    return got


def fixtures(season):
    """{(home flat, away flat): fixture id} for a season."""
    if season in _index:
        return _index[season]
    out = {}
    for f in season_fixtures(season):
        teams = [t["team"]["name"] for t in f.get("teams") or []]
        if len(teams) == 2:
            out[(h.flat(teams[0]), h.flat(teams[1]))] = int(f["id"])
    _index[season] = out
    return out


# ------------------------------------------------------- the fixture list
# WHO PLAYED WHOM, WHEN, IN WHICH MATCHWEEK -- which is what picks a TV window
# (see windows.py). This is the league's own schedule, and it replaced
# openfootball there on 2026-12-03: openfootball carries the official
# matchweek, but it only publishes a kickoff TIME once the broadcasters have
# confirmed it, so a matchweek it has not got yet sits in its file as a
# provisional ten-match "Sat 15:00" block and no window can be read off it.
#
# Kept in data/schedule.json, one entry per season: a finished season never
# changes, and a feed outage then reads the last good copy rather than
# emptying the view.
MONTHS_SHORT = {m: i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_sched = None


def sched_store():
    global _sched
    if _sched is None:
        _sched = h.load_data("schedule.json", {})
    return _sched


def save_schedule():
    if _sched is not None:
        h.save_data("schedule.json", _sched)


def kickoff(label):
    """"Sun 6 Dec 2026, 16:30 GMT" -> ("2026-12-06", "16:30"). The time is
    LOCAL UK, which is the whole point of reading it off the league: it is
    the clock a window is defined on."""
    head, time = label.rsplit(",", 1)
    bits = head.split()
    if len(bits) != 4:
        return None, None
    _, day, mon, year = bits
    if mon not in MONTHS_SHORT:
        return None, None
    return ("%04d-%02d-%02d" % (int(year), MONTHS_SHORT[mon], int(day)),
            time.strip().split()[0])


# stored as bare rows, not objects: the field names repeated 5,320 times
# were two thirds of the file
COLS = ("md", "date", "uk", "home", "away", "hs", "as")


def rows_to_dicts(rows):
    return [dict(zip(COLS, r)) for r in rows]


def schedule(season):
    """[{md, date, uk, home, away, hs, as}] for a season, or []."""
    key = str(season)
    st = sched_store()
    if h.season_over(season) and key in st:
        return rows_to_dicts(st[key])
    out = []
    for f in season_fixtures(season):
        ko = f.get("kickoff") or {}
        # COMPLETENESS 3 IS A CONFIRMED KICKOFF. Anything less is a date
        # without a time, or nothing at all, and a window must not be read
        # off a time nobody has set yet.
        if ko.get("completeness") != 3 or not ko.get("label"):
            continue
        date, uk = kickoff(ko["label"])
        if not date:
            continue
        teams = f.get("teams") or []
        gw = (f.get("gameweek") or {}).get("gameweek")
        if len(teams) != 2 or gw is None:
            continue
        # THEIR SCORES ARE JSON FLOATS -- 2.0, not 2 -- and a card would
        # print "2.0-0.0" straight out of games.json (caught 2026-12-03)
        score = lambda t: None if t.get("score") is None else int(t["score"])
        out.append({"md": int(gw), "date": date, "uk": uk,
                    "home": teams[0]["team"]["name"],
                    "away": teams[1]["team"]["name"],
                    "hs": score(teams[0]), "as": score(teams[1])})
    if out:
        st[key] = [[f[c] for c in COLS] for f in out]
        return out
    return rows_to_dicts(st.get(key, []))


def store():
    global _store
    if _store is None:
        _store = h.load_data("tv.json", {})
    return _store


def save():
    if _store is not None:
        h.save_data("tv.json", _store)


def networks(season, home_name, away_name, final=True):
    """["NBC", "Universo"] for one Premier League match, or []."""
    if season < FIRST:
        return []
    key = "%d|%s|%s" % (season, h.flat(home_name), h.flat(away_name))
    st = store()
    if key in st:
        return st[key]
    fid = fixtures(season).get((h.flat(home_name), h.flat(away_name)))
    if not fid:
        return []
    try:
        d = get("%s/broadcasting-schedule/fixtures/%d?countryCode=USA" % (API, fid))
    except Exception:
        return []
    nets = []
    for b in d.get("broadcasters") or []:
        name = NAMES.get(b.get("abbreviation"), b.get("abbreviation"))
        if name and name not in nets:
            nets.append(name)
    if final:                      # a played match keeps its listing for good
        st[key] = nets
    return nets


# ---------------------------------------------------------------- 2013-16
# The Premier League's own data starts at 2016-17, and ESPN at 2024-25, so the
# first three seasons -- and the older cup and European matches -- come from
# livesoccertv's daily schedule pages, which list the US channels per match
# (his suggestion 2026-09-26). One page per DATE, cached in cache/ as raw HTML
# and the result kept in data/tv.json like everything else.
import html as html_lib
import os
import re as _re
import unicodedata

LSTV = "https://www.livesoccertv.com/schedules/%s/"
LSTV_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/129.0 Safari/537.36")
# what to keep off a row, in the order a card should prefer: the networks
# first, then the overflow streams. Radio (SiriusXM, TalkSport), club sites
# and the carriers that only sold the overflow package are dropped.
# livesoccertv writes a channel a dozen ways -- "Fox Sports 2 USA", "NBCSN
# (United States)", "ESPN3 USA" -- so a name is cleaned first (country tails
# removed) and then looked up. Radio (SiriusXM, TalkSport, Westwood One),
# carriers and aggregators (DIRECTV, fuboTV, beIN SPORTS CONNECT), club sites
# and regional channels are simply absent from the table, so they are dropped.
LSTV_NAMES = {
    "nbc": "NBC", "nbcsn": "NBCSN", "nbc sports network": "NBCSN",
    "nbc sports": "NBCSN", "usa network": "USA Network", "cnbc": "CNBC", "syfy": "Syfy",
    "peacock": "Peacock", "nbc sports gold": "NBC Sports Gold",
    "premier league extra time": "PL Extra Time",
    "nbc sports app": "NBC Sports App", "nbc sports live extra": "NBC Sports App",
    "fox sports 1": "FS1", "fs1": "FS1", "fox sports 2": "FS2", "fs2": "FS2",
    "fox soccer plus": "FOX Soccer Plus", "fox": "FOX", "fox sports": "FOX",
    "fox network": "FOX",
    "espn": "ESPN", "espn2": "ESPN2", "espnews": "ESPNEWS", "espn3": "ESPN3",
    "espn+": "ESPN+", "espn plus": "ESPN+", "espn app": "ESPN App",
    "cbs": "CBS", "cbs sports network": "CBSSN", "cbssn": "CBSSN",
    "paramount+": "Paramount+", "cbs sports golazo": "CBS Sports Golazo",
    "bein sports": "beIN", "bein sports connect": "beIN",
    "goltv": "GOLTV",
    "tnt": "TNT", "b/r live": "B/R Live", "bleacher report live": "B/R Live",
    "bleacher report app": "B/R Live", "univision now": "Univision",
    "unimas": "UniMas", "galavision": "Galavision", "tudn app": "TUDN",
    "tudn.com": "TUDN", "tudnxtra": "TUDN", "universo now": "Universo",
    "telemundo deportes en vivo": "Telemundo",
    "cbs all access": "CBS All Access", "watch espn": "ESPN App",
    "fox sports go": "FOX Sports GO", "fox sports plus": "FOX Soccer Plus",
    "univision deportes network": "UDN", "udn": "UDN", "galavision": "Galavisión",
    "espn deportes+": "ESPN Deportes", "telemundo deportes": "Telemundo",
    "telemundo": "Telemundo", "universo": "Universo", "telexitos": "TeleXitos",
    "univision": "Univision", "unimas": "UniMas", "tudn": "TUDN",
    "fox deportes": "FOX Deportes", "espn deportes": "ESPN Deportes",
    "azteca america": "Azteca America",
}
# what a card prefers when a match was on several: the networks he watches
# first, the streams next, Spanish last
LSTV_ORDER = ["NBC", "NBCSN", "USA Network", "CNBC", "Syfy", "FS1", "FS2", "FOX",
              "FOX Soccer Plus", "ESPN", "ESPN2", "ESPNEWS", "CBS", "CBSSN",
              "beIN", "GOLTV", "Peacock", "Paramount+", "ESPN+", "ESPN3",
              "ESPN App", "CBS Sports Golazo", "NBC Sports Gold", "TNT",
              "B/R Live", "CBS All Access", "FOX Sports GO",
              "PL Extra Time", "NBC Sports App", "Telemundo", "Universo",
              "TeleXitos", "Univision", "UniMas", "TUDN", "Galavision",
              "FOX Deportes",
              "ESPN Deportes", "Azteca America"]


def lstv_channel(title):
    """"Fox Sports 2 USA" -> "FS2"; a radio station or carrier -> None.
    Accents are folded, so "UniMas" matches "UniMas"."""
    t = _re.sub(r"\s*\([^)]*\)\s*$", "", title).strip()
    t = _re.sub(r"\s+(?:U\.?S\.?A\.?|United States)$", "", t, flags=_re.I).strip()
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return LSTV_NAMES.get(t.lower())


def lstv_page(date):
    """That day's schedule page, cached on disk -- a past day never changes.

    Retries: fetching hundreds of pages in a row draws the odd refusal, and a
    failure that is taken for "no TV" would be cached for good (it was, on the
    first run: 657 matches came out blank that do have a network).
    """
    path = os.path.join(h.CACHE, "lstv-%s.html" % date)
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    wait = 2
    for attempt in range(4):
        try:
            req = urllib.request.Request(LSTV % date,
                                         headers={"User-Agent": LSTV_UA,
                                                  "Accept-Language": "en-US,en;q=0.9"})
            with urllib.request.urlopen(req, timeout=45) as r:
                body = r.read().decode("utf-8", "replace")
            os.makedirs(h.CACHE, exist_ok=True)
            open(path, "w", encoding="utf-8").write(body)
            time.sleep(0.4)               # their site, their pace
            return body
        except Exception as e:
            if attempt == 3:
                raise
            print("  retry %d for livesoccertv %s (%s)" % (attempt + 1, date, e),
                  file=sys.stderr)
            time.sleep(wait)
            wait *= 2


_days = {}


def lstv_day(date):
    """({(home flat, away flat): [networks]}, [(home, away, networks)]).

    The list is kept because the two sites spell clubs differently -- Sheriff
    Tiraspol is their "Sheriff", CSKA Moscow their "CSKA Moskva", Red Star
    Belgrade their "Crvena Zvezda" -- so a match is found by whichever side
    DOES match (see lstv_find).
    """
    if date in _days:
        return _days[date]
    out = {}
    rows = []
    try:
        body = lstv_page(date)
    except Exception as e:
        # a page that could not be read is NOT "no TV": leave it unknown so
        # the next run tries again
        print("  WARN: livesoccertv %s: %s" % (date, e), file=sys.stderr)
        return None
    # some rows carry class="matchrow" and some an empty class, so the row is
    # found by its kickoff attribute instead
    for row in _re.findall(r'<tr[^>]*data-ko="[^"]*".*?</tr>', body, _re.S):
        m = _re.search(r'title="([^"]+?) vs ([^"]+?)"', row)
        if not m:
            continue
        home, away = html_lib.unescape(m.group(1)), html_lib.unescape(m.group(2))
        # class="homech" marks the channels of the country asked from, which
        # is the US
        names = {html_lib.unescape(x) for x in
                 _re.findall(r'<a href="/channels/[^"]*"\s+title="([^"]+)"\s+class="homech"', row)}
        got = {lstv_channel(n) for n in names} - {None}
        nets = [n for n in LSTV_ORDER if n in got]
        rows.append((h.flat(home), h.flat(away), nets))
        if nets:
            out[(h.flat(home), h.flat(away))] = nets
    _days[date] = (out, rows)
    return _days[date]


def lstv_find(day, home, away):
    """That day's US channels for one match, however the two sites spell it.

    The pair is tried as written first. Failing that, a club plays at most one
    senior match a day, so a row whose HOME is ours, or whose AWAY is ours,
    names the match -- as long as exactly one row does. A youth side keeps its
    U19 in the name and so never matches. This is what was blanking 34 of his
    European nights: their Sheriff is our Sheriff Tiraspol, their CSKA Moskva
    our CSKA Moscow, their Crvena Zvezda our Red Star Belgrade (2026-10-05).
    """
    keyed, rows = day
    hf, af = h.flat(home), h.flat(away)
    if (hf, af) in keyed:
        return keyed[(hf, af)]
    hit = [r for r in rows if r[0] == hf or r[1] == af]
    return hit[0][2] if len(hit) == 1 else []


def networks_any(date, home_name, away_name, final=True):
    """A US network for any match, from livesoccertv, by date and clubs."""
    key = "d%s|%s|%s" % (date, h.flat(home_name), h.flat(away_name))
    st = store()
    if key in st:
        return st[key]
    day = lstv_day(date)
    if day is None:
        return []                     # unknown, not empty -- nothing is stored
    nets = lstv_find(day, home_name, away_name)
    if final:
        st[key] = nets
    return nets


# ---------------------------------------------------------------- one list
# Every source spells a channel its own way -- ESPN says "USA Net" and "Tele",
# the Premier League "USANBC", livesoccertv "Fox Sports 2 USA" -- so every
# list of networks passes through here before it reaches a card.
CANON = {
    "USA Net": "USA Network", "USA": "USA Network", "USANET": "USA Network",
    "USANBC": "NBC", "USANBCSN": "NBCSN", "NBC Sports Network": "NBCSN",
    "USACNBC": "CNBC", "USPEA": "Peacock", "NBCGOLD": "NBC Sports Gold",
    "Tele": "Telemundo", "TELEMUND": "Telemundo", "UNIVERSO": "Universo",
    "Fox Sports 1": "FS1", "Fox Sports 2": "FS2",
}
# SPANISH-LANGUAGE AND FOREIGN CHANNELS ARE DROPPED (his call 2026-09-26)
HIDE = {"Telemundo", "Universo", "TeleXitos", "Univision", "UniMas", "TUDN",
        "Galavision", "FOX Deportes", "ESPN Deportes", "Azteca America",
        "Disney+", "UniMás",
        # his call 2026-09-26
        "GOLTV", "ESPN App"}
# ...BUT THESE TWO COME BACK WHERE THERE IS NOTHING ELSE (his call
# 2026-10-06). He does not want to read beIN or FOX Soccer Plus on a card
# that also had a channel he watches, but a blank card is worse: these were
# where the League Cup lived for years.
FALLBACK = {"beIN", "FOX Soccer Plus"}
# what a card prefers when a match was on more than one
ORDER = ["NBC", "NBCSN", "USA Network", "CNBC", "Syfy", "FOX", "FS1", "FS2",
         "FOX Soccer Plus", "CBS", "CBSSN", "ESPN", "ESPN2", "ESPNEWS", "TNT",
         "beIN", "GOLTV", "Peacock", "Paramount+", "ESPN+", "B/R Live",
         "CBS All Access", "NBC Sports Gold", "ESPN3", "PL Extra Time",
         "NBC Sports App", "ESPN App", "FOX Sports GO", "CBS Sports Golazo"]


def clean(nets):
    """Canonical names, the hidden ones dropped, in the order a card wants.

    A FALLBACK name is held back and used only when nothing else survives.
    """
    got, held = [], []
    for n in nets or []:
        n = CANON.get(n, n)
        if not n or n in got or n in held:
            continue
        if n in FALLBACK:
            held.append(n)
        elif n not in HIDE:
            got.append(n)

    def ordered(xs):
        return [n for n in ORDER if n in xs] + [n for n in xs if n not in ORDER]

    return ordered(got) or ordered(held)
