"""The two Premier League TV windows, 2013-14 on -> the TV Windows view.

HIS WINDOWS ARE UK KICKOFF TIMES (his call 2026-09-21), not Eastern ones:
Saturday 17:30 and Sunday 16:30 in England. That keeps the few weeks each
spring and autumn when the two countries change their clocks on different
dates and the match lands at 1:30pm ET instead of 12:30.

The fixtures come from openfootball, which is the only source with the
official MATCHWEEK (see BRIEF.md). ESPN supplies the US network, which it
only really has from 2024-25 on, and the ESPN ids behind the crests.
"""
import datetime as dt
import re
import harvest as h
import tv

# SATURDAY is 17:30 UK in every season. SUNDAY MOVED: the late Sky game was
# 16:00 UK to 2018-19 and 16:30 from 2019-20, so the window is read per era --
# with the other time accepted when a matchweek has no match at the usual one
# (2016-18 used both).
SATURDAY, SUNDAY_LATE, SUNDAY_EARLY = "17:30", "16:30", "16:00"


def sunday_time(season):
    return SUNDAY_LATE if season >= 2019 else SUNDAY_EARLY


def dow(f):
    return dt.date(*map(int, f["date"].split("-"))).strftime("%a")


# THE LAST DAY HAS NO WINDOW (his call 2026-10-09): all ten matches kick off
# together, so neither broadcaster has a game of its own that afternoon.
LAST_MD = 38

# ESPN carries next to no US broadcast before this (3-11 matches a season), so
# the older windows are not worth a call a day for
TV_FROM = 2024
MONTHS = {m: i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}


def parse(season):
    """Every match of a Premier League season from openfootball:
    {md, date, uk (HH:MM), home, away, hs, as}. Three layouts, see
    harvest.matchweeks for the same file."""
    text = h.openfootball_text(season)
    SCORE = r"(\d+)-(\d+)(?:\s*\(\d+-\d+\))?"
    out, md, date = [], None, None
    for line in text.splitlines():
        m = re.search(r"(?:Matchday|Regular Season -)\s+(\d+)", line)
        if m:
            md = int(m.group(1))
            continue
        # a date header: "Sat Aug 17" or "Fri Aug 16 2024"
        m = re.match(r"^\s*[A-Z][a-z]{2}\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$", line)
        if m:
            mon, day, year = MONTHS[m.group(1)], int(m.group(2)), m.group(3)
            # AUGUST OPENS A SEASON, so a month before it belongs to the
            # following year. The test used to be "mon >= 7", which read
            # 2019-20's Covid restart -- it ran into JULY 2020 -- as July
            # 2019, a year early: the weekday then came out wrong and three
            # matchweeks lost their windows. The league's own schedule
            # supplies every season but 2013-14 now, so this no longer
            # decides anything, but the trap is not worth leaving in.
            year = int(year) if year else (season if mon >= 8 else season + 1)
            date = "%04d-%02d-%02d" % (year, mon, day)
            continue
        body = line.strip()
        if not body or body.startswith("(") or not date or md is None:
            continue
        m = re.match(r"^(\d{1,2})[:.](\d{2})\s+(.+)$", body)
        if not m:
            continue
        uk = "%02d:%s" % (int(m.group(1)), m.group(2))
        rest = m.group(3)
        # "Home FC  v Away FC  1-0" or "Home FC  1-0 (1-0)  Away FC"
        g = re.match(r"^(.+?)\s+v\s+(.+?)(?:\s{2,}" + SCORE + r".*)?$", rest)
        if g:
            home, away, hs, as_ = g.group(1), g.group(2), g.group(3), g.group(4)
        else:
            g = re.match(r"^(.+?)\s{2,}" + SCORE + r"\s{2,}(.+?)$", rest)
            if not g:
                continue
            home, hs, as_, away = g.group(1), g.group(2), g.group(3), g.group(4)
        out.append({"md": md, "date": date, "uk": uk,
                    "home": home.strip(), "away": away.strip(),
                    "hs": int(hs) if hs else None, "as": int(as_) if as_ else None})
    return out


# ------------------------------------------------------- the fixture list
# EACH SOURCE FOR WHAT IT IS AUTHORITATIVE ABOUT (2026-12-03):
#
#   WHEN a fixture kicked off -> the Premier League's own schedule (tv.py).
#   WHICH MATCHWEEK it belongs to -> openfootball (harvest.matchweeks).
#
# The window population used to come from openfootball entire, because it is
# the only source with the official matchweek. But it publishes a kickoff TIME
# only once the broadcasters confirm one, so a matchweek it has not got yet
# sits in its file as a provisional ten-match "Sat 15:00" block and no window
# can be read off it. That cost 27 cards: 18 of this season from MW10 on, 3 in
# 2025-26 whose Sunday times it had an hour early (BST written as UTC), and 6
# in 2019-20.
#
# The league's schedule has every one of the 380, with real times -- but its
# "gameweek" is the round a fixture was PLAYED in, not the one it belongs to,
# and the two disagree 234 times across fourteen seasons wherever a fixture
# was rearranged (NOTES.md, 2026-10-29: openfootball is the right one).
# Taking the time from one and the matchweek from the other is what BRIEF.md
# already prescribes for the Tottenham tab, and it joins on the home/away
# pair, which happens once a season.
#
# This is also why 2013-14 needs no exception any more: the feed's gameweek
# numbering for that season is nonsense -- it runs to 40 -- but its KICKOFFS
# are fine, and the matchweek no longer comes from it.


def fixture_list(season):
    """That season's fixtures, with the league's kickoffs under
    openfootball's matchweek: [{md, date, uk, home, away, hs, as}]."""
    got = tv.schedule(season)
    mw = h.matchweeks(season)
    if got and mw:
        out, lost = [], set()
        for f in got:
            md = mw.get((h.flat(f["home"]), h.flat(f["away"])))
            if md is None:
                lost.add("%s v %s" % (f["home"], f["away"]))
                continue
            out.append(dict(f, md=md))
        if lost:
            print("  WARN: %s, %d fixtures with no openfootball matchweek: %s"
                  % (h.season_label(season), len(lost), ", ".join(sorted(lost)[:4])))
        return out
    # a brand-new season neither source has yet, or an outage with nothing
    # cached: openfootball alone still carries the matchweek
    print("  WARN: %s falling back to openfootball alone (schedule %d, matchweeks %d)"
          % (h.season_label(season), len(got), len(mw)))
    return parse(season)


def nets_for(date, home_id, away_id):
    """The US broadcast, from ESPN's scoreboard for that day."""
    try:
        d = h.fetch("%s/eng.1/scoreboard" % h.BASE,
                    {"dates": date.replace("-", ""), "limit": 500},
                    cacheable=date < dt.date.today().isoformat())
    except Exception:
        return [], None
    for e in d.get("events") or []:
        c = e["competitions"][0]
        ids = {str(x["id"]) for x in c["competitors"]}
        if {home_id, away_id} <= ids:
            # the SCOREBOARD names them in "names"; a team schedule uses
            # "media.shortName". Take whichever is there.
            nets = []
            for b in c.get("broadcasts") or []:
                nets += b.get("names") or []
                if (b.get("media") or {}).get("shortName"):
                    nets.append(b["media"]["shortName"])
            return nets, e
    return [], None


def espn_score(date, home_id, away_id):
    """ESPN's FINAL score for one fixture, or (None, None).

    openfootball carries the official matchweek and the UK kickoff time, which
    is what picks a window and is why the whole population is built from it --
    but its RESULTS lag. In October 2026 it was three weeks behind, so the
    weekend's two cards sat on the site with no score while ESPN had both the
    same evening. Only a match ESPN calls finished is taken: a kickoff that has
    not happened must stay upcoming.
    """
    _, e = nets_for(date, home_id, away_id)
    if not e:
        return None, None
    c = e["competitions"][0]
    if (((c.get("status") or {}).get("type") or {}).get("name")) != "STATUS_FULL_TIME":
        return None, None
    by = {str(x["id"]): x.get("score") for x in c.get("competitors") or []}
    try:
        return int(by[home_id]), int(by[away_id])
    except (KeyError, TypeError, ValueError):
        return None, None


# A LISTING NOBODY HAS, supplied by him. Keyed by the card's own id, since a
# date holds ten matches. Two reasons a match ends up here: the three seasons
# before the Premier League's own feed begins depend on livesoccertv, which
# had nothing for Liverpool v Norwich under either spelling of either club
# (2026-10-15); and ESPN deletes a broadcast once a match is a few weeks old
# (see nets_store), which is how Forest v Man City slipped through before
# data/nets.json existed to catch it.
NET_FIX = {
    "w2015-09-20-364-381": ["USA Network"],              # Liverpool 1-1 Norwich (2026-10-15)
    "w2026-11-07-393-382": ["NBC"],                      # Forest v Man City (2026-12-03)
}
# AND ONE HE RULED OUT the same day: Ipswich v Aston Villa, MW12, 28 November
# 2026, the other 17:30 Saturday no source had a channel for. NBC did not show
# it, so it is not a card and needs no entry -- written down so nobody goes
# looking for it twice.


# ESPN DELETES A MATCH'S BROADCAST once it is a few weeks old, and the
# league's own US listing stopped being populated after 2024-25 (both found
# 2026-12-03). So for a recent season the ONLY record of what showed a match
# is the one taken while it was fresh -- and the NBC Saturday gate turns a
# card away without it. Spurs v Crystal Palace on 31 October 2026 went out on
# NBC, was on the site, and vanished from a rebuild a month later.
#
# It is kept in data/nets.json, which is committed, the way tv.json and
# sheet-cache already keep every other derived fact a source later loses: a
# live answer wins and is written back, and the stored one stands in when the
# source has gone quiet.
_nets = None


def nets_store():
    global _nets
    if _nets is None:
        _nets = h.load_data("nets.json", {})
    return _nets


def save_nets():
    if _nets is not None:
        h.save_data("nets.json", _nets)


def us_nets(season, f, ids):
    """The US broadcast of one fixture: ESPN for the newest seasons, the
    Premier League's own listing for 2016-17 to 2023-24 (see tv.py), and
    data/nets.json for whatever both have since forgotten."""
    home, away = ids.get(h.flat(f["home"])), ids.get(h.flat(f["away"]))
    nets = []
    if season >= TV_FROM:
        nets, _ = nets_for(f["date"], home, away)
    if not nets:
        nets = tv.networks(season, f["home"], f["away"])
    nets = tv.clean(nets)
    key = "%s|%s|%s" % (f["date"], home, away)
    st = nets_store()
    if not nets:
        return list(st.get(key, []))
    # today's listing can still change; a played match's never does
    if f["date"] < dt.date.today().isoformat():
        st[key] = nets
    return nets


def channels(season, f, ids):
    """Every US channel any source names for one fixture."""
    return set(us_nets(season, f, ids)) | set(tv.clean(
        tv.networks(season, f["home"], f["away"])))


def rank(nets):
    """How prominent the best channel a match went out on was: 0 is NBC, and
    the overflow streams sort last. tv.LSTV_ORDER is already his preference
    order for exactly this -- the networks he watches, then the streams."""
    best = len(tv.LSTV_ORDER)
    for n in nets:
        if n in tv.LSTV_ORDER:
            best = min(best, tv.LSTV_ORDER.index(n))
    return best


# WHICH MATCH SKY HAD, where no source can say (his call 2026-12-03). These
# are the only three of the 24 Sunday ties the channel cannot settle: in each
# one the single match with a listing is on the overflow feed and the one Sky
# plainly had has nothing in any source. HE NAMED THESE, from knowing the
# games -- they are not read off anything, which is why they are written down
# here rather than inferred. Keyed (season, matchweek) -> the flat pair.
SKY_FIX = {
    (2014, 5): ("mancity", "chelsea"),       # 21 Sep 2014, over Everton v Palace
    (2015, 33): ("tottenham", "manutd"),     # 10 Apr 2016, over Liverpool v Stoke
    (2015, 37): ("mancity", "arsenal"),      # 8 May 2016, over Liverpool v Watford
}


def sky_pick(season, group, ids):
    """Which of two kickoffs at the Sunday window time is his Sky Sunday: the
    one that went out on the BEST US channel.

    HIS CALL 2026-12-03. THE UK CHANNEL WOULD BE THE REAL ANSWER -- Sky
    picked one and that is what the window means -- but the Premier League's
    broadcasting feed answers with US broadcasters whatever country you ask
    it for (GBR, FRA, DEU, AUS and no account header all come back
    "United States"), and livesoccertv geolocates its schedule pages. The US
    channel mirrors the UK pick anyway: NBC carried whichever match Sky had
    chosen on a real network and pushed the rest onto NBC Sports Gold.

    It happens 24 times in fourteen seasons (MW38 aside) and the ranking
    settles 21: one match goes out on NBC, NBCSN, USA Network or CNBC and the
    rest are on the overflow feed or nothing. The other three are in SKY_FIX.

    It also has to be a rule at all because the fixture lists disagree: the
    old one and the new one order a tied pair oppositely, so without this the
    2026-12-03 source switch would have slid 2014-15 MW29 off Manchester
    United v Tottenham onto Everton v Newcastle, and 2018-19 MW35 off Cardiff
    v Liverpool onto Arsenal v Crystal Palace.
    """
    want = SKY_FIX.get((season, group[0]["md"]))
    if want:
        for f in group:
            if (h.flat(f["home"]), h.flat(f["away"])) == want:
                return f
        print("  WARN: SKY_FIX %s %d matches nothing that Sunday"
              % (h.season_label(season), group[0]["md"]))
    return sorted(group, key=lambda f: rank(us_nets(season, f, ids)))[0]


def nbc_pick(season, group, ids):
    """Which of two 17:30 Saturday kickoffs is the NBC Saturday.

    HIS CALL 2026-12-03: THE ONE ON NBC ITSELF, never NBCSN, and no card at
    all when NBC showed neither -- it is possible for neither to be his.
    (Nor when NBC somehow showed both, which has never happened: one card a
    weekend is the whole point, so an ambiguous pair is no pick.)
    Before this the window was whichever the fixture list happened to print
    first, which is no rule: openfootball and the league's own schedule order
    a tied pair oppositely.

    It happens twice in fourteen seasons. 2019-20 MW20 (28 December 2019)
    had Norwich v Tottenham on NBC and West Ham v Leicester on NBC Sports
    Gold, so the old ordering was right by luck. 2025-26 MW30 (14 March
    2026) had Arsenal v Everton on USA Network and Chelsea v Newcastle on
    NBCSN, so NBC showed neither and that weekend has no NBC Saturday.
    """
    on = [f for f in group if "NBC" in channels(season, f, ids)]
    return on[0] if len(on) == 1 else None


def collect(teams):
    this = h.current_season()
    out = []
    ids = {}
    for season in range(h.FIRST_SEASON, this + 1):
        table = h.league_table("eng.1", season)
        for tid in table:
            info = h.team_info(tid, teams)
            ids[h.flat(info["name"])] = tid
        missing = set()
        # one match per window per matchweek: the usual time for that era, or
        # the other Sunday time when the week has nothing at the usual one
        sun_pref = sunday_time(season)
        sun_other = SUNDAY_EARLY if sun_pref == SUNDAY_LATE else SUNDAY_LATE
        fixtures = fixture_list(season)
        # the preferred time wins outright; a tie AT that time goes to the
        # better channel (see sky_pick)
        sun_tied = {}
        for f in fixtures:
            if dow(f) != "Sun" or f["uk"] not in (sun_pref, sun_other):
                continue
            group = sun_tied.setdefault(f["md"], [])
            if group and group[0]["uk"] != f["uk"]:
                # 2016-18 ran both times: the era's own time is the window
                if group[0]["uk"] == sun_pref:
                    continue
                group.clear()
            # a split matchweek's LATER weekend is not the window, as on
            # Saturday; the earlier date wins outright
            if group and group[0]["date"] != f["date"]:
                if group[0]["date"] < f["date"]:
                    continue
                group.clear()
            group.append(f)
        sundays = {}
        for md, group in sun_tied.items():
            sundays[md] = (group[0] if len(group) == 1
                           else sky_pick(season, group, ids))
        # SATURDAY IS ALWAYS EXACTLY 17:30 UK, AND ALWAYS ONE MATCH (his
        # calls 2026-10-09). A matchweek split over two weekends -- 2019-20
        # MW26, 2023-24 MW21 -- has two of them, and the window is the FIRST.
        # A week with no 17:30 at all simply has no NBC Saturday: in fourteen
        # seasons the 16:00-17:29 fallback that used to stand in had produced
        # two cards, Newcastle v Leicester in 2014-15 MW8 with no channel
        # listed anywhere, and Liverpool v Fulham in 2025-26 MW32, which NBC
        # did show at 11:30 ET.
        # A tied pair on ONE day is settled by NBC (see nbc_pick); a pair on
        # two different days is a split matchweek, and the window is the
        # FIRST weekend's, which is what dropping the later date does.
        tied = {}
        for f in sorted(fixtures, key=lambda f: (f["date"], f["uk"])):
            if dow(f) != "Sat" or f["uk"] != SATURDAY:
                continue
            group = tied.setdefault(f["md"], [])
            if not group or group[0]["date"] == f["date"]:
                group.append(f)
        saturdays = {}
        for md, group in tied.items():
            saturdays[md] = (group[0] if len(group) == 1
                             else nbc_pick(season, group, ids))
        # NEITHER SLOT FALLS BACK (his calls 2026-10-09). A window is its
        # own kickoff time or it is nothing: 17:30 UK on a Saturday, 16:30 on
        # a Sunday (16:00 to 2018-19). A weekend whose schedule never reached
        # that time simply had no window, and inventing one from whatever
        # else was on that day was the wrong answer.
        #
        # It costs 66 weekends of 419 across the thirteen completed seasons,
        # about five a year: 58 of them had Sunday football at some other
        # hour, 8 had no Sunday fixture at all. The fallbacks that used to
        # fill them stood from earlier the same day until he saw the count.
        for f in fixtures:
            if f["md"] == LAST_MD:
                continue
            if dow(f) == "Sat" and saturdays.get(f["md"]) is f:
                label = "NBC Saturday"
            elif dow(f) == "Sun" and sundays.get(f["md"]) is f:
                label = "Sky Sunday"
            else:
                continue
            home, away = ids.get(h.flat(f["home"])), ids.get(h.flat(f["away"]))
            if not home or not away:
                missing.add(f["home"] if not home else f["away"])
                continue
            # the UK kickoff, converted to Eastern for the card
            naive = dt.datetime.strptime(f["date"] + " " + f["uk"], "%Y-%m-%d %H:%M")
            uk_dt = naive.replace(tzinfo=h.UK)
            et = uk_dt.astimezone(h.ET)
            m = {"team": "windows", "season": season, "comp": "PL", "stage": "",
                 "window": label, "mw": f["md"],
                 "date": et.strftime("%Y-%m-%d"), "time": et.strftime("%H:%M"),
                 "dow": et.strftime("%a"), "uk": f["uk"],
                 "home": home, "away": away, "hs": f["hs"], "as": f["as"],
                 "id": "w%s-%s-%s" % (f["date"], home, away)}
            # A SCORE OPENFOOTBALL HAS NOT CAUGHT UP WITH comes from ESPN
            # (2026-10-12). It only ever fires on the current season: a
            # finished one is complete, and openfootball stays the authority
            # wherever it does have the result.
            if f["hs"] is None and f["date"] < dt.date.today().isoformat():
                hs, as_ = espn_score(f["date"], home, away)
                if hs is not None:
                    m["hs"], m["as"] = hs, as_
            # ESPN for the newest seasons, the Premier League's own listing
            # for 2016-17 to 2023-24 (see tv.py). Nothing before that exists.
            nets = us_nets(season, f, ids)
            if not nets:
                # 2013-14 to 2015-16, which nothing else has
                nets = tv.clean(tv.networks_any(m["date"], f["home"], f["away"]))
            if m["id"] in NET_FIX:
                nets = NET_FIX[m["id"]]
            if nets:
                m["nets"] = nets
            # AN NBC SATURDAY MUST SAY NBC (his call 2026-10-09, tightening
            # 2026-10-06). It is not enough that nothing contradicts NBC: a
            # source has to name it, or the window is not his. ESPN and the
            # league's own listing disagree exactly once -- Everton v Fulham
            # on 26 October 2024, USA Network to one and NBC to the other --
            # and NBC from EITHER is enough. Today this turns away nothing
            # extra: all 297 surviving cards name NBC and not one is unknown.
            if label == "NBC Saturday":
                said = set(nets) | channels(season, f, ids)
                if "NBC" not in said:
                    continue
                m["nets"] = sorted(said)
            out.append(m)
        if missing:
            print("  WARN: %s clubs not matched to ESPN: %s"
                  % (h.season_label(season), ", ".join(sorted(missing))))
    # upcoming only through the COMING SUNDAY (as games-history's TV Windows
    # does): the rest of the fixture list is not a TV listing yet
    today = dt.datetime.now(h.ET).date()
    horizon = (today + dt.timedelta(days=(6 - today.weekday()) % 7)).isoformat()
    out = [m for m in out if m["hs"] is not None or m["date"] <= horizon]
    tv.save()
    tv.save_schedule()
    save_nets()
    out.sort(key=lambda m: (m["date"], m["time"]))
    played = [m for m in out if m["hs"] is not None]
    print("  windows: %d matches (%d played)" % (len(out), len(played)))
    return out
