# Soccer History — build brief

Written 2026-09-21 at the end of the games-history session, for the chat that
builds this app. Read all of it before writing code. Kyle's words are
paraphrased closely; where something is still open it says so.


A NOTE ON THE NUMBERS IN THIS FILE (2026-10-29). A count that changes every
time a match is played -- how many cards a population holds, how many wear a
mark -- is the misleading kind of stale: wrong without looking wrong. Those
have been taken out, or dated where they explain WHY a rule exists ("nine
cards of 359 wrap, so the network shortens"). Counts of things that cannot
change -- the five Eastern kickoff times, the two Super Cups -- stay as they
are. The build prints the live totals on every run.

## What it is

A separate app, **Soccer History**, in this folder, published the same way as
games-history (GitHub repo + GitHub Pages, `docs/` served from `main`, a 6am
Eastern daily build in Actions). It must not share code or data files with
games-history at runtime. Copying patterns and code from it is encouraged.

**Reference implementation:** `..\games-history\` (live at
https://kyeill.github.io/games-history/, repo github.com/kyeill/games-history).
The **Michigan views** there are the model for Tottenham — study `app.js`
(`michCard`, the filter bar, `highlightOf`, `JERSEYS`), `harvest.py`
(`load_sheet`, `SHEET_TABS`, the schedule harvests) and `site.py`. Its
`NOTES.md` records why things are the way they are.

It is **mostly history**. The only forward-looking parts are upcoming
Tottenham matches and the upcoming Premier League weekend windows.

## Scope

### 1. Tottenham Hotspur — the main event, from 2013-14

Every competitive match: score, date/time, US TV, competition details.
"Essentially mirror the features we have for Michigan."

- **Competition filter:** Premier League, FA Cup, League Cup, UCL, UEL, UECL.
- **Location:** home / away / neutral, with the city or venue on neutral
  ground and cup finals (Wembley etc.) — the way Michigan cards do it.
- **Late winners:** a filter for matches Spurs won with a goal in the **80th
  minute or later** (stoppage time included). Define it as the goal that put
  Spurs ahead for good.
- **Late equalizers:** 80'+ as well, but **only against the Top Six** (Arsenal,
  Chelsea, Liverpool, Man United, Man City).
- **Opponent's final placement**, like Michigan's final ranking / playoff
  finish after the opponent's name: for a Premier League opponent its final
  league position; for a cup opponent from another league, **how far it went
  in that competition**.
- **No rankings.** Soccer has no poll, so drop the rank column entirely and
  let the crest and name start further left. **The one exception:** the new
  (2024-25 on) league-phase format in the European competitions — in their
  knockout rounds, show the league-phase position **in line with the name**,
  the way conference-tournament seeds sit on Michigan basketball cards
  (`rankAfter` / `.rkaft` in games-history).
- Everything else Michigan has, adapted: Year and Team filters, Highlights,
  a Postseason-style button where it makes sense, Oldest/Newest First, Sheet-
  driven fills, borders, capitals, notes, footer colours, attended.

### 2. Rivals — Arsenal and Chelsea, from 2013-14

Their bad results, filtered by how their season went:

- **In a season Arsenal finished top four:** every draw and loss, EXCEPT
  draws against Chelsea, Liverpool, Man City or Man United, and EXCEPT losses
  to Chelsea.
- **In any other season:** losses only, EXCEPT losses to Chelsea.
- **In-season** nobody knows the final table, so include everything that
  could qualify until the season ends, then apply the rule.
- A loss to Spurs always counts (it's a Spurs win).
- **OPEN — confirm with Kyle:** he spelled the rule out for Arsenal only. The
  obvious mirror for Chelsea is the same rule with Arsenal and Chelsea swapped
  (draws vs Arsenal/Liverpool/City/United excused in a top-four season; losses
  to Arsenal excluded). Ask before building it.

### 3. Premier League TV windows

Two windows, **Eastern time**:

- **Saturday 12:30 pm** (the NBC match)
- **Sunday 11:30 am** (ideally Sky's Super Sunday in the UK; US network varies)

At most **one match per window**; some matchweeks have none (midweek rounds
especially). Include upcoming matches through the coming weekend, as
games-history's TV Windows does.

**Everything Premier League is organised by MATCHWEEK**, and matchweeks are
sometimes played out of order (postponements, cup clashes). ESPN's soccer feed
may not carry the matchweek at all — **research a source for it first.** Check
whether ESPN's event data has it; if not, look at the Fantasy Premier League
API (`fantasy.premierleague.com/api/fixtures/`, field `event`) for the current
season and a historical fixtures dataset for past ones.

**OPEN — confirm with Kyle:** for the few weeks each spring and autumn when
the UK and US change clocks on different dates, a 5:30 pm UK kickoff lands at
1:30 pm ET, not 12:30. Defining the windows by **UK kickoff time** (17:30
Saturday, 16:30 Sunday) avoids losing those weeks. Recommend that.

### 4. USMNT — every competitive match from 2010

Men only, **absolutely zero friendlies.** World Cup, World Cup qualifying,
Gold Cup, Nations League, Copa América. Always show which competition (and
round/stage) a match belongs to. Olympic teams are not the senior side — leave
them out unless he says otherwise.

### 5. Atlanta United — the unusual matches, from 2017

Everything EXCEPT MLS regular season: MLS Cup playoffs, CONCACAF Champions
League / Champions Cup, Leagues Cup, U.S. Open Cup, Campeones Cup.
**OPEN:** the 2020 "MLS is Back" tournament — ask whether it counts.

## Google Sheet

Kyle wants **a Sheet tab for each of his three teams — Tottenham, USMNT,
Atlanta United** — mirroring the Michigan tabs: the same columns (shade,
border, case/capitals, note, footer, attended, box colours) plus a **Kit**
column in place of Michigan's uniform columns. Columns are found by NAME,
never by position (see `load_sheet` in games-history).

**OPEN:** a new Google Sheet, or new tabs in the games-history one? Ask.
Then generate CSVs of every match for him to paste in, as was done for the
Detroit tabs (he pastes; you don't write to his Sheet).

## Data: ESPN, and its traps

ESPN's public API covers all of this:
`https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/...`
League slugs to verify: `eng.1` (Premier League), `eng.fa`, `eng.league_cup`,
`uefa.champions`, `uefa.europa`, `uefa.europa.conf`, `usa.1`,
`concacaf.champions`, `concacaf.leagues.cup`, `usa.open`, `campeones.cup`,
`fifa.world`, `fifa.worldq.concacaf`, `concacaf.gold`,
`concacaf.nations.league`, `conmebol.america`.
Team ids to verify: Tottenham 367, Arsenal 359, Chelsea 363, Liverpool 364,
Man United 360, Man City 382, Atlanta United 18418, USA men 660.
Goal minutes for late winners come from the match `summary` endpoint
(`keyEvents` / `scoringPlays`).

Traps already paid for (see memory `reference_espn_api_sept_2026.md`):

- A scoreboard **date range** answers HTTP 400 — walk ranges one day at a time.
- A scoreboard `limit` above ~500 silently returns 25 games — cap at 500.
- `seasontype` must be explicit on team schedules.
- A green CI run can hide an empty ESPN answer — check counts, don't trust
  exit codes.
- Cache past seasons (they never change); never cache the upcoming window.

## Build and publish habits (from games-history)

- `harvest.py` writes `output/`; `site.py` builds `docs/`; push deploys.
- **`output/` must not go stale:** if the cloud build has run since your last
  local harvest, re-harvest before building, or you will overwrite fresh live
  data with old data (this happened on 2026-09-21).
- cron-job.org starts the build at 6:05am and 6:05pm Eastern (Kyle's own jobs,
  "Soccer History" and "Soccer History PM"). GitHub's crons are the backup.
- The daily build: two UTC crons and a guard that only proceeds at 6am New
  York time (copy `games-history/.github/workflows/daily.yml`). Commit the
  caches it needs.
- Google Sheet via the gviz CSV endpoint. **An unknown tab name silently
  returns the FIRST tab** — detect and skip it.
- Write multi-line edit scripts to the scratchpad with the Write tool; bash
  heredocs mangle backslashes.
- Rebase before pushing — the daily build may have pushed first.

## How Kyle works (also in memory)

- **Verify at phone width (410 px) before every publish**, then commit, push,
  and poll the live site until the change is really there.
- End every reply with a **Questions** section.
- He has no coding background: spell out his action items plainly (paste this
  CSV into that tab, etc.).
- He iterates fast, one card detail at a time — keep each change small,
  publish it, and report what changed in a sentence or two.
- He makes the design calls; when a rule is ambiguous, ask rather than guess.

## Decisions (Kyle, 2026-09-21)

- **Chelsea:** no Premier League tracking at all — only Chelsea's European and
  domestic cup matches (FA Cup, League Cup, UCL/UEL/UECL). The Arsenal rule
  above stays as written. **Chelsea's draws and losses all count.** A match
  settled on penalties counts as a win for whoever advanced (a shootout exit
  is a loss, and it counts).
- **TV windows** go back to **2013-14**, not just the current season.
- **Repo:** public `kyeill/soccer-history`, Pages at kyeill.github.io/soccer-history.
- **Qualifiers and the Super Cup are in.**
- **Two score boxes**, his team's and the opponent's, each coloured from the
  Sheet (Team BG / Team Font / Opp BG / Opp Font). No rank box.
- **Knockouts** (not Finals): European knockout rounds, plus FA Cup and
  League Cup semis and finals.
- **USMNT and Atlanta cards need no TV** -- day, date and time only.
- **Sheet:** `1sDNdbA0dlk7BBIoURKhwau4VJM7BXYxdUMo9aPdpfjo`, tabs Tottenham,
  USMNT, Atlanta United, columns as in harvest.SHEET_COLS. **No Kit column**
  (he dropped it). He deleted the Michigan tabs, so Tottenham is the FIRST
  tab -- a missing tab is detected by its dates not matching, not by body.
- **USMNT home/away:** every tournament match is neutral; only World Cup
  qualifying and the Nations League group games and two-legged
  quarterfinals keep home and away.
- **TV windows:** defined by **UK kickoff time** — Saturday 17:30, Sunday
  16:30 UK.

SIX ON THE USMNT TAB (his calls 2026-10-16):

  THE COMPETITIONS WEAR COLOURS, as the European ones do on his own tab --
  Gold Cup #e3b23c gold, Nations League #2bb3ad teal, Copa America #7f93e6
  (CONMEBOL's blue lifted to read), CONCACAF Cup #1fa0e8, World Cup #f2f2f0
  white. Each is 6:1 or better on the card, the weight the rest read at.
  Qualifying stays grey: he did not ask for one and it is most of the tab.

  A KNOCKOUT THEY WENT OUT OF WEARS THE DASHED GREY BORDER, as Tottenham's
  does. ELEVEN of them. Concacaf qualifying calls its group phases "Third
  Round" and "Fourth Round" and they are TABLES, not ties, so US_KNOCKOUT
  lists the rounds by name rather than guessing. THIRD PLACE is not an
  elimination: they were already out when they got there.

  EVERY HEADER OPENS WITH THE YEAR (his call 2026-10-16), and it is the year
  of the MATCH, not of the tournament it leads to: the qualifiers played in
  2021 read "2021 World Cup Qualifying Third Round", not 2022.

  THE NATIONS LEAGUE IS THE EXCEPTION (his call 2026-10-16): it reads by the
  year of its FINAL, so a quarterfinal played in November 2024 says 2025, the
  edition it belongs to. ESPN's season name carries the edition -- "2024-25
  Concacaf Nations League" -- and the ending year is when the final is
  played, with ONE exception of its own: the 2019-20 final was put off to
  JUNE 2021 by the pandemic, so that whole edition reads 2021. The harvest
  works it out and keeps it as `cycle`; nothing outside the Nations League
  carries one.

  ONE SCORE BUBBLE, not two (his call 2026-10-16) -- "2-1", his side first as
  it is in both boxes everywhere else, the way a Lions score reads on
  games-history. Sized for the pair so a two-digit night does not jump.

  SCORERS on every World Cup win or draw, and OUTSIDE THE WORLD CUP ONLY ON
  A FINAL (his call 2026-10-16, cutting back the same morning's rule) -- 16
  cards. A Gold Cup quarterfinal won 6-0 was five names on a line that could
  not hold them, and it is not the night anyone remembers. The harvest keeps
  the list on every match they did not lose, so the rule can change again
  without a refetch.

  THE GROUND READS IN THE FOOTER (his call 2026-10-16) for anything played
  in the UNITED STATES, CANADA OR MEXICO, and for a neutral ground anywhere
  else, which is where it has always been. He allowed an exception for cards
  that also list scorers; the header cannot take it -- the year, the round,
  the ground and the date put five World Cup group cards onto two lines, and
  these labels have no short form to give up, as WCQ R3 does.

  THE GROUND IS THE LINE'S, not the network's. It is handed back from
  cardHead on its own rather than pushed into `down`, so it never rides up to
  the header with the time and come back down with it. Keeping the time up
  there is what lets the 2026 World Cup group card hold its scorers.

  A FINAL'S CITY RIDES UP ON HIS OWN TAB but not on this one, or the 2021
  Nations League final reads DENVER twice.

  THE ONLY TIE THEY PLAY OVER TWO LEGS is the Nations League quarterfinal,
  and it now reads as Tottenham's do -- leg, aggregate, who went through.
  Everything that LOOKS like a pair in qualifying is a group played home and
  away: the United States met Jamaica twice in 2012 with four other sides in
  the same table, where an aggregate means nothing.

  THE CONCACAF NATIONS SIT TOGETHER in the Team menu, after Mexico and
  Canada and before the rest of the world. Membership is read off the
  archive -- anyone met in the Gold Cup, Concacaf qualifying, the Nations
  League or the CONCACAF Cup -- MINUS THE GOLD CUP'S GUESTS, who are not
  members: Qatar played the 2021 semifinal and Saudi Arabia the 2025 group
  stage.

  ESPN'S ADDRESSES NEEDED HELP (others.VENUE_FIX): seven matches had no
  country at all and one had the wrong one -- ESPN files venue 5769, Toyota
  Stadium in Frisco, Texas, under Toyota, JAPAN, which would have kept the
  2015 Gold Cup group match out of the North American rule. A match the
  United States played AT HOME was in the United States, which covers the
  rest. Records carry `v` so a field added later remakes them from the
  summaries already on disk, without a single call.
- **Atlanta United:** the 2020 "MLS is Back" tournament is **out**, and so is
  the 2027 "Sprint Season", which is ESPN's name for that spring's regular
  season (2026-12-30). ITS CARDS
  CARRY NO SCORE BUBBLE AT ALL (his call 2026-10-16), as the Tigers' regular
  season does not on games-history: the figures keep the box's geometry, so
  they land where a boxed number would, and sit bare on the line. A defeat
  greys them, as it greys everything else on a card he lost.
- **Google Sheet:** a **new** Sheet for Soccer History, not the games-history
  one. Kyle creates it and shares the link.

## Research results (2026-09-21)

- **All 16 ESPN league slugs above are valid** (a bad slug answers HTTP 400,
  so a 200 is real). All 8 team ids are correct.
- **ESPN has no matchweek** on schedule events (no `week` field anywhere).
- **Don't use FPL's `event` as the matchweek.** It's the fantasy gameweek,
  and FPL moves postponed matches into it: Man City v Arsenal 2019-20 (played
  17 June 2020) is FPL event **39**.
- **Use openfootball for the MATCHWEEK ONLY** -- its kickoff times are not
  published until the broadcasters confirm them, and it writes some of them in
  UTC where the fixture was BST (NOTES 2026-12-03):
  `raw.githubusercontent.com/openfootball/england/master/{YYYY-YY}/1-premierleague.txt`.
  It covers every season from 2013-14, keeps the official matchweek
  (that match is under "Matchday 28"), and gives **UK local** kickoff times.
  It auto-updates weekly, and 2026-27 is current. Parse it for `(matchday,
  home, away)`. Take the date and time from ESPN, and join on the teams
  (each home/away pairing happens once a season). Club names need a mapping
  ("Arsenal FC" vs ESPN "Arsenal").

## Tottenham tab filters (2026-12-03)

- **All Matches / Completed / Upcoming** -- one button that cycles, label is
  the state it is in. It stays INSIDE the chosen Year, unlike Knockouts and
  Elimination, which clear it.
- **PL Window** -- which slot a league match kicked off in, on the UK clock:
  Early Saturday (before 15:00), Standard (the 3pm hour, which catches the two
  ESPN files late), Late Saturday (17:30 on), Sunday, Weekday. The five
  partition all 532 league matches and exclude the 205 cup and European ones.
  WEEKDAY IS EVERY MONDAY-TO-FRIDAY MATCH so nothing is orphaned -- he asked
  for "Weeknight" and renamed it once the 13 festive afternoons turned up.

## Built so far (2026-09-21)

Tabs for Tottenham (737 matches), USMNT (140) and Atlanta (56). Tottenham: Year /
Competition / Team / Highlights (Late Winners, Late Equalizers) filters, a
Finals button, Oldest/Newest. Qualifiers and the 2025 Super Cup are included
(confirmed). Not yet: rivals, TV windows,
the daily build.

## EPL/Rivals tab (built 2026-09-24)

Second tab, two views (a segmented bar, as in games-history):

- **TV Windows** -- every Saturday and Sunday window match since 2013-14,
  by matchweek -- the build prints the count, which grows every weekend.
  KICKOFFS from the Premier League's own schedule, MATCHWEEK from
  openfootball, joined on the home/away pair (NOTES 2026-12-03: openfootball
  only publishes a time once the broadcasters confirm one, and the league's
  "gameweek" is the round a fixture was played in). ESPN gives the US network
  (2024-25 on) and the crests, and data/nets.json keeps it once ESPN forgets. THE SUNDAY WINDOW
  MOVED: 16:00 UK to 2018-19, 16:30 from 2019-20 -- read per season, with the
  other time taken when a matchweek has nothing at the usual one (2016-18 used
  both). Saturday is 17:30 UK throughout. Upcoming only to the coming Sunday.

  MATCHWEEK 38 IS NEVER A WINDOW (his call 2026-10-09): all ten matches kick
  off together, so neither broadcaster has a game of its own that afternoon.

  NEITHER SLOT FALLS BACK (his calls 2026-10-09). A window is its own
  kickoff time or it is nothing: 17:30 UK on a Saturday, 16:30 on a Sunday
  (16:00 to 2018-19). A weekend whose schedule never reached that hour simply
  had no window, and inventing one out of whatever else was on that day --
  which is what a floor, a ceiling and a US-channel ranking were doing
  earlier the same day -- was the wrong answer.

  THE SATURDAY IS ALSO ALWAYS ONE MATCH: a matchweek split over two weekends
  -- 2019-20 MW26, 2023-24 MW21 -- takes the FIRST of its two 17:30 games.

  WHAT IT COSTS, since he asked before deciding: 66 weekends of 419 across
  the thirteen completed seasons, about five a year, have no Sunday at the
  hour. 58 of them had Sunday football at some other time and 8 had no Sunday
  fixture at all. On the Saturday side 54 matchweeks have no 17:30, but only
  two of those ever produced a card under the old fallback.

  THE RESULT IS A POPULATION WITH NO EXCEPTIONS IN IT: every NBC Saturday at
  17:30 UK and naming NBC, every Sky Sunday at 16:00 or 16:30, one card per
  slot per matchweek, and FIVE Eastern kickoff times in the whole set --
  11:00, 11:30, 12:00, 12:30 and 1:30 -- the last two being the weeks the two
  countries' clocks are out of step.

  AN NBC SATURDAY MUST SAY NBC (his call 2026-10-09, tightening 2026-10-06).
  It is not enough that nothing contradicts NBC -- a source has to name it,
  so an unknown channel is turned away too. Where the two sources disagree,
  NBC from EITHER is enough: Everton v Fulham on 26 October 2024 is USA
  Network to ESPN and NBC to the Premier League's own listing, and it is the
  only such disagreement in either season ESPN covers. Tightening this
  turned away nothing: all 296 surviving cards name NBC and not one of them
  was ever unknown.

  A Saturday whose only 17:30 games were on something other than NBC still
  has no NBC window -- MW30 of 2025-26, where both were, and MW32 and MW33 of
  2024-25.
- **Rivals** -- 281 results: Arsenal 203, Chelsea 78, opening on every year,
  newest first. Arsenal's rule is applied across ALL competitions.

Both draw a TWO-TEAM card (home line over away line, the winner washed), not
his one-opponent card. A shootout decides the winner, and the header says
"Pens 5-4".

## Suggested order

1. Confirm the OPEN items above with Kyle.
2. Verify ESPN league slugs and team ids; find the matchweek source.
3. Harvest Tottenham 2013-14 onward; build the Tottenham view to parity with
   Michigan football; publish.
4. Generate the Sheet CSVs; wire the Sheet in.
5. Rivals, then Premier League TV windows, then USMNT, then Atlanta United.
6. The daily build.

## Card shapes (Kyle, 2026-10-02)

The matchweek sits in BRACKETS and loses its bar: `[MW1] Sunday 9:00 AM`.
The channel is spelled out: USA is **USA Network**.

A LEAGUE match keeps the day up top and the rest below:

    [MW1] Sunday 9:00 AM
    4/12/2026 | USA Network

and when the card has something of its own to say, the date and network move
up beside a shortened day so the bottom line is his alone:

    [MW1] SUN 9:00 AM | 4/12/2026 | USA Network
    Son 12', Kane 64'

A CUP OR A EUROPEAN NIGHT names the round up top, so its day, date and network
already have a line to themselves -- and a SCORER LIST takes a FOURTH line:

    UCL SEMIFINALS (2ND LEG: 3-3 AGG)
    at Ajax  3  2
    WED 5/8/2019 | TNT 3:00pm
    Llorente 87', Moura 90'+5

A LONE LATE WINNER IS NOT WORTH THAT FOURTH LINE (2026-10-06): its date goes
up to the end of the header and the line below opens with the network --

    UEL GROUP STAGE | THU 11/5/2015
    Anderlecht  2  1
    ESPN3 3:05pm | Dembele 87'

A TV WINDOW keeps that shape, the window standing in for the day:

    [MW9] Sky Super Sunday 12:30pm
    10/26/2025 | USA Network

and his details take a third line below. Saturday's window already says NBC,
so its line below says the network only when it was somewhere else.

THE TV WINDOWS AND RIVALS CARDS put it all in the header instead, since they
have nothing below the two clubs: `[MW1] NBC Saturday 12:30pm | 8/22/2026`,
`[MW1] Sky Super Sunday 11:30am | 8/23/2026`. NO NETWORK on these -- naming it
too was what pushed 126 of the 748 onto a second line at 410px, and he would
rather lose the network than the one line (his call 2026-10-02). Saturday's
window still says NBC, since that is the window's name. The header is built as
separate fields, so where one does wrap it breaks between them and the bar
leads the line it continues onto.

`[MW1] Sky Sunday 11:30am | 8/23/2026`: the Sunday window is called SKY SUNDAY
(his call 2026-10-02). The filter's options must read exactly as windows.py
labels a match -- an option saying "Super Sunday" while the matches said "Sky
Super Sunday" found nothing, which is how he caught it.

THE DAY SPELLS ITSELF OUT WHEN NOTHING ELSE WAS ON (his call 2026-10-12), on
his own league cards and on the rivals' -- SUNDAY 9:00am rather than SUN. It
used to depend on how busy the card was, which said nothing about the match.

A card STANDS ALONE when no other match in England kicked off strictly inside
the hour either side. England means the PREMIER LEAGUE, THE FA CUP AND THE
LEAGUE CUP (he added the two cups while it was being built); Europe does not
count, and neither does the match itself. Rather more than half of his
non-window league cards stand alone, and rather more than half of the
rivals'.

The kickoffs live in data/slate.json, one entry per date, 583 of them, so the
build asks ESPN about a day once and every run after that reads it off disk.
Today and tomorrow are never stored, since a fixture can still move.

WHY ESPN AND NOT OPENFOOTBALL: openfootball carries only 205-244 of the 380
fixtures in most seasons, so a missing one would make a match look alone when
it was not. ESPN's scoreboard has the whole day.

THE WINDOW CARDS ARE LEFT ALONE (his call 2026-10-12): "Sky Sunday" and
"NBC Saturday" name the day themselves, and never show a bare one.

A HOLIDAY SHORTENS BEFORE ANYTHING MOVES (his call 2026-10-12). "New Year's
Day 2015" reads "NYD 2015" rather than send the network down a line, or the
day up to the header -- reduce first, move second, in both directions. Only
New Year's Day has a shorter name worth having; Boxing Day and Thanksgiving
keep theirs and fall through to the old fallbacks. It is what lets the 2015
card against Chelsea hold "[MW20] THURSDAY 12:30pm | NBCSN | NYD 2015" on one
line at 410px, the only card in 737 that the spelled-out day would have
pushed over.

THE BAR SITS BETWEEN THE TWO FIELDS on a two-team header, not against the
second one (his catch 2026-10-12). It rides inside the span it introduces, so
the flex gap fell entirely to its left -- 7.0px before and 3.2px after -- and
the rule written to even that up never matched, being aimed at a bar that was
a direct child of .sport. It is 3.0 and 3.2 now.

A HOME MATCH PLAYED SOMEWHERE ELSE WEARS A DAGGER (his call 2026-10-09), in
the bottom-left corner of the card, in the same gutter the attended star
uses; the ground is in the tooltip. The ASTERISK was ruled out because it is
already his, for a match he was at -- on the few cards that would carry both,
the star takes the top of the gutter and the dagger keeps the bottom.

It is 52 matches, and his memory of them was right to the season. A home
match counts when ESPN's venue is neither White Hart Lane nor Tottenham
Hotspur Stadium, so the rule needs no date range and will cover whatever
comes next:

  2016-17   4 of 27 home matches, EVERY ONE EUROPEAN -- 3 UCL group, 1 UEL
  2017-18  28 of 28, the whole season, every competition
  2018-19  20 of 27 -- 14 league, 4 UCL, 2 League Cup -- the last on
           2 March 2019 against Arsenal, before the new stadium opened
  2019-20   none

51 were at Wembley and one at STADIUM MK, the League Cup tie of September
2018, which Wembley could not hold that night. A neutral-ground match is a
separate thing and already says so in its header; only "H" matches are
daggered. The flag is set in build_match, which is Tottenham's alone, so the
other populations cannot pick it up from their own grounds.

HIS TEAM'S SCORE BOX ALWAYS COMES FIRST (his call 2026-10-05), home, away or
on neutral ground. The cards read home-then-away from 2026-09-21 until then.

THE HOME SIDE IS ON TOP AND THE SCORE READS HOME-AWAY (his call 2026-10-09),
on both views of the tab, because that is how football lists a result
everywhere else. These cards read away-over-home from 2026-10-02 until then.
The one exception is a COLLAPSED TWO-LEGGED TIE, which has no home side: it
keeps the order he set for it, the opponent on top with the aggregate they
won by, and the rival underneath, matching the two leg scores in its header.
This is a separate thing from the Tottenham tab's rule below, where his own
team's box comes first whoever was at home.

THE WINDOWS CARDS WEAR THE WINDOW'S COLOUR (his call 2026-10-09), the same
purple and blue as his own tab -- #c08cff for NBC Saturday, #00b4d8 for Sky
Sunday. They were the only one of the three populations whose headers stayed
grey, because windowOf() looked the window up by club and a windows card has
no club of his. It now reads m.window straight off the match.

NBC KEEPS THE LEFT COLUMN AND SKY THE RIGHT ONLY WHILE EVERY MATCHWEEK IS
WHOLE (his call 2026-10-09). Narrow the set with the Type or Team menu and
the pairing is gone, so the blanks the pinning would leave cost more than the
alignment is worth: the cards simply flow. The YEAR menu does not count, since
a season still arrives in NBC/Sky pairs. The list carries `pinned` beside
`two-up` while it holds, and a phone never has two columns to pin.

THE TYPE MENU ON TV WINDOWS (his call 2026-10-09) replaced the Window menu,
which offered only the two windows. It now asks what KIND of match it was,
in his order, with a bar between the two sorts of answer:

  Top Six      both clubs in the big six -- 196, and a fixture yet to be
               played counts, since it is a top-six tie either way
  Upsets       one of them beaten or held by anybody outside it -- 106.
               Tottenham is left out, as they are left out of the yellow.
  ------
  NBC Saturday  296
  Sky Sunday    359

The first two are the SAME TESTS that colour the scores -- isTopSix() and
isUpset(), which the card calls too -- so the menu and the card can never
disagree. The only Top Six cards without the blue are those two unplayed
fixtures, which have no score to colour.

FOUR MORE ON THE RIVALS TAB (his calls 2026-10-16):

  THE ELIMINATION FILTER TAKES DOMESTIC FINALS. An FA Cup or League Cup final
  they lost is the night they went out, whatever the trophy. 24 -> 29: ten
  domestic finals join the European knockouts.

  THE YEAR LEADS A CUP ROUND, as it leads a European knockout: "2026 League
  Cup Final", "2014 FA Cup Fifth Round". It is the calendar year of the match,
  not the season, since a cup round belongs to one year.

  A NEUTRAL GROUND READS IN THE HEADER, after the round: "2026 League Cup
  Final | Wembley", "2025-26 Champions League Final (4-3 Pen) | Budapest".
  ALL FOURTEEN of them are one-offs -- eleven finals, two Super Cups and a
  Wembley semifinal -- so a neutral ground also DROPS THE DATE AND TIME, as a
  domestic cup already did. Four fields is what pushed Budapest to two lines
  at 410px, and that is what pays for the ground.

  THE TWO OF THEM MEETING FILLS NOTHING. A card washed in Arsenal's red to
  mark a defeat of Chelsea's reads as though the colour were the point when
  both clubs are his rivals. The border still says which round it was.

  AND A FINAL THE TWO OF THEM CONTESTED IS DROPPED ALTOGETHER (his call
  2026-10-16): one of his rivals had to lose it, so it is nobody's bad
  result. The 2017 and 2020 FA Cup finals go; 241 -> 239. Rounds before the
  final stay, since a semifinal is still a night one of them went out.

  BEATEN BY A CLUB OUTSIDE THE TOP FLIGHT: the card is FILLED in the colour
  of whoever did it and wears NO BORDER (his call 2026-10-27). It outranks
  the round -- going out to a Championship side is the story whichever round
  it was -- and it is the one cup mark that is a fill without a ring.

  "THAT SEASON" IS THE WHOLE RULE, and he asked for it to be checked. Two of
  the six would be got wrong by any other reading: NOTTINGHAM FOREST knocked
  Arsenal out in January 2022 and were PROMOTED THAT MAY, so judging by today
  or by the following season misses it; SOUTHAMPTON beat them in April 2026
  having been in the Premier League the season BEFORE. rivals.py asks the
  table it already holds for that season, so the question answers itself. A
  control on winter ties confirmed the season field is not shifted.

  As of 28 October 2026, six: Bradford City 2015 (Chelsea), Sheffield
  Wednesday 2015, Forest 2018, Forest 2022, Southampton 2026 and Fleetwood
  Town. The list grows.
  LOSSES ONLY (his call 2026-10-27): a draw with a lower-league side is not
  the same story.

SETTLED PAST NINETY MINUTES UNDERLINES THE WINNER'S SCORE (his calls
  2026-10-27), the mark his own cards use: a shootout, or extra time without
  one. The header says "(5-3 Pen)" or "(ET)" as well; the
  underline is what tells you at a glance WHICH side took it.

  `aet` NOW REACHES THE RIVALS RECORDS TOO, by the same test harvest.py uses
  on his own: a goal in the 91st minute or later, stoppage time being carried
  as "added" rather than counted on. It found four the shootout mark could
  not -- Sunderland in the 2013 League Cup, PSG in 2015, Olympiacos in 2020
  and Liverpool in the 2024 final. A tie that finished level and went to
  penalties was already covered by `pens`, so the two together leave nothing
  past ninety minutes unmarked.

  EVERY BAR HAS ONE SPACE EACH SIDE (his catch 2026-10-16). The -4px that
  evens up the LEADING bar of a segment -- the one the flex gap pushes right
  -- was matching every bar in the header, so the one inside a final's own
  segment was pulled hard against the word before it: "FINAL| WEMBLEY". The
  rule now reads `>span>.msep:first-child`, and every bar measures 3.0-3.3px
  against 3.2px.

THE EPL/RIVALS TAB (his calls 2026-10-02): its Year menu reads seasons,
2026-27, as his own tab does; the Top Six AND TOTTENHAM wear capitals on the
cards; and the Team menu is grouped exactly as the Tottenham tab's, Tottenham
at the head of the Top Six. A TV Windows match names two clubs rather than an
opponent, so the English set reads both off the card.

HIS TOTTENHAM MARKS on the TV Windows cards, as Michigan's TV windows read:
a WHITE border on a Tottenham win or a draw with the Top Six, a DASHED GREY
one on a loss or a draw with anyone else, and a win over the Top Six FILLS
the card. ESPN paints Tottenham white, which washes out to a flat grey, so
the fill uses the navy. Cards without Spurs wear nothing.

SCORERS: every Tottenham goal, on a WIN OR A DRAW with the Top Six (65 cards).
Not on a loss. ARSENAL AND CHELSEA ARE NEVER IN BOLD -- a win of theirs is
washed like anyone's, but their name and score stay plain.

A BAD NIGHT FOR ARSENAL OR CHELSEA (his call 2026-10-09) borders the card in
the colour of the club that did it -- beaten by anyone, or held by anyone
outside the top six. Two exceptions: the two of them playing EACH OTHER wears
nothing, and a DRAW WITH THE TOP SIX is a point dropped by both. The colour is
brightened to a floor of 130, as the Tottenham cards' opponent borders are, so
Fulham's black still reads. A Tottenham mark outranks it: Spurs are marked
last and overwrite.

THE SCORES TAKE THE CFB RANKING COLOURS (his call 2026-10-09), the ones
games-history uses: TWO OF THE TOP SIX meeting reads light blue (#6ab4e3),
and one of them BEATEN OR HELD by anyone else reads the upset yellow
(#f8ee58; orange until 2026-12-29). Tottenham is left out of the yellow -- their own marks say it
already. Both scores on the card change, never one.
TOTTENHAM here means the whole BIG SIX, Spurs included, not the TOP_SIX
constant that leaves them out.

THE WEIGHT SAYS IT TOO (his call 2026-10-09):

  A BAD NIGHT FOR TOTTENHAM -- a loss, or a draw with anyone outside the top
  six, the same cards that take the dashed grey border -- greys BOTH scores
  and takes their weight off. It outranks the blue and the yellow, so its
  rule is written last. 50 cards.

  A GOOD NIGHT FOR ARSENAL OR CHELSEA -- a win of theirs, or a draw with the
  top six -- takes the weight off BOTH scores. Only their own line lost it
  before 2026-10-09; the opponent's stayed bold. 144 cards.

A SKY SUNDAY NAMES ITS US CHANNEL (his call 2026-10-15): "[MW18] SKY SUNDAY
11:30am | USA Network". It is the one thing the window's own name does not
say, and it varies -- NBCSN 184, USA Network 80, Peacock 45, NBC 34, and a
tail of NBC Sports Gold, PL Extra Time, CNBC and NBC Sports App. His own tab
has always printed it under the same match; this is the two tabs agreeing.

AN NBC SATURDAY DOES NOT, because his own rule says one of those named NBC or
it is no window of his, so printing it would say the same thing twice.

THE WINDOW ITSELF NEVER SHORTENS (his call 2026-10-15). "Sunday" without the
Sky is the one word worth keeping, so the window carries no data-short at all
now and the NETWORK gives way instead -- which is all that is needed: nine
cards of 359 wrap with the channel added, every one of them NBC Sports Gold
or NBC Sports App, and NET_SHORT clears all nine at 410px.

IT IS TRUE ON THE RIVALS TAB TOO (his call 2026-10-15): the window label
there carries no data-short either. It only ever bit on a Sky Sunday anyway,
since stripping "Sky " from "NBC Saturday" leaves it as it was.

ONE SKY SUNDAY HAD NO CHANNEL ANYWHERE -- Liverpool 1-1 Norwich City,
20 September 2015, in the three seasons before the Premier League's own
listing starts, and livesoccertv had nothing for it under either spelling of
either club. HE KNEW IT: USA Network. It is in windows.NET_FIX, keyed by the
card's own id rather than its date, since a date holds ten matches. All 360
Sky Sundays now name a channel.

THE DATE SITS AT THE FAR RIGHT of a windows header (his call 2026-10-09),
its last digit flush with the scores below it, and so wears no bar. It is the
only field outside the bar-separated run, which is why `twoCard` carries it in
`right` rather than in `segs`.

## European cards and two-legged ties (Kyle, 2026-10-06)

Europe reads SHORT, with no season and no colon: `UEL Group Stage`,
`UCL Round of 16 (1st Leg)`. Only a FINAL keeps a year, and a single one:
`2019 UCL Final | Madrid`.

HOW IT ENDED GOES AT THE END OF THE HEADER (2026-10-06), so nothing rides
beside the score boxes any more:

    FA Cup Quarterfinals (4-3 Pen)
    FA Cup Fifth Round (ET)
    UEL Round of 16 (2nd Leg: 3-3 agg, 4-3 Pen)
    2025 UEFA Super Cup (4-3 Pen) | Udine

A shootout always follows extra time, so ET is said only when there was no
shootout, and it reads LAST -- after a final's city, as the Super Cup shows.

HEADER COLOURS (2026-10-06): both domestic cups wear theirs only from the
SEMIFINALS, where the ties move to Wembley -- the FA Cup #d71921, the League
Cup #008f5e -- and read plain grey before that. Europe wears its colour
throughout: UCL #5b9bea, UEL #f68e1f, UECL #2fc27a, and the Super Cup a silver
of its own, #dcdce6. A TV WINDOW on his own cards wears the
Premier League's own palette (2026-10-08): Sky Sunday its cyan dropped to
#00b4d8 so the two read at the same weight, 6.7:1, and NBC
Saturday its purple LIFTED to #c08cff. #37003c is a background in that
palette, not ink -- at 13px on this card it is 1.0:1 against the card itself
and cannot be seen -- brighter than the plain grey a cup round reads in. A EUROPEAN FINAL spells its
competition out -- `2019 Champions League Final | Madrid` -- where every other
European night is short. A NIGHT INSIDE A TIE HE WON IS NOT A DEFEAT, so its score is not
italic either -- City 2019 stands upright at 3-4.

A TIE IS ONE RESULT, so the tie decides how each night reads, not the night's
own score. Three marks, set separately: the colour bar, the bold name, the
strike through it.

| tie   | leg | that night | bar | bold | struck |
|-------|-----|------------|-----|------|--------|
| won   | 1   | won        | yes | yes  | no     |
| won   | 1   | level      | yes | no   | no     |
| won   | 1   | lost       | no  | no   | **no** |
| won   | 2   | won        | yes | yes  | no     |
| won   | 2   | level/lost | yes | no   | no     |
| lost  | 1   | won        | yes | **no** | no   |
| lost  | 1   | level      | no  | no   | no     |
| lost  | 1   | lost       | no  | no   | yes    |
| lost  | 2   | won        | no  | no   | no     |
| lost  | 2   | level/lost | no  | no   | yes    |

A level first leg of a LOST tie settled nothing either way, so it reads plain
grey -- he did not rule on that one.

WHO WON THE TIE is worked out in two_legged(): the aggregate, then a shootout,
then away goals (Europe only, to 2020-21), and BOTH legs carry the answer. A
SHOOTOUT AFTER THE SECOND LEG settles the tie and not the match, so it is
never read while the match is built -- the 2019 League Cup semi was a 1-2
defeat on the night, 2-2 over the two, and Chelsea took it 4-2 on penalties.
That was the last tie whose outcome was unknown; all 25 are now settled.

## Highlights: his own two marks (Kyle, 2026-10-06)

The Highlights menu leads with his own two marks and follows with the late
goals the harvest found: SPECIAL, MEMORABLE, LATE WINNERS -- the equalizers
sit under the winners too, loose label and all (2026-10-06). A LATE GOAL
INSIDE A TIE counts only on the second leg of a tie he went through: it
settles nothing in a first leg, and nothing in a second leg he went out of.
A NETWORK menu sits beside them on his own tab, his six first, then a bar,
then the rest alphabetically.
Special is a WHITE border in his sheet OR a trophy won -- 9 nights, the
trophy being the 2025 Europa League. Memorable is any shade or border at all,
62. Every special night is memorable too. Both read live off the Border and
Shade columns, so colouring a row in the sheet is all it takes to add one.

TWO DATES ARE SPELLED OUT (2026-10-06): City away on `Feb 19, 2022`, and
every WIN on 21 September whatever the year -- `Sep 21, 2016`, `Sep 21,
2024`. Everything else stays 9/22/2013.

INK THAT VANISHES INTO A LIGHT BOX is darkened until it can be seen: his
European kits put #d9d9d9 on #ffffff, which reads at 1.4:1 and is simply not
there on a phone, and comes out around #a6a6a6. A DARK box is left alone --
Palace's red on blue and City's white on sky are his kits and his business.

## His Footer column asks for a line (Kyle, 2026-10-07)

THE FOOTER CELL IS THE WHOLE LINE. It is split on a BAR, and each part is
either an INSTRUCTION or WORDS OF HIS OWN:

    Scorers              the whole Tottenham list, on a card the Top Six rule
                         would not give one
    Late Winner          the goals from the 80th
    Late Equalizer       the same, read as a point saved
    anything else        printed exactly as written, WHERE HE WROTE IT:
                         before the instruction it leads the line, after it
                         it follows (2026-10-09)

So `Scorers | Clinched UCL` reads "Son 12', Kane 64' | Clinched UCL", and
`Midweek | Late Winner` reads "Midweek | Holtby 82'". An
instruction is never printed. A cell that is nothing BUT a colour word paints
the line instead of printing, as it always did; a longer phrase is words, and
words are printed. The Notes column still works and reads just before them.

Every match therefore keeps its scorer list and its late goals through the
harvest, under _scorers and _late, dropped before the file is written.

## The finish behind the name (Kyle, 2026-10-07)

A SEASON STILL BEING PLAYED SETTLES NOTHING, so it shows no finish at all --
only a CARET on the holder, the club that won it last season (Arsenal, in
2026-27), or in Europe the one that won the Champions League.

A EUROPEAN KNOCKOUT OR QUALIFYING TIE HE WON shows no finish either, as a
domestic cup does not: the club would only read back the round it just lost
to him. Both legs, since the tie is one result. A caret survives it.

A CLUB THAT DID NOT COME THROUGH A LEAGUE PHASE shows its PLACE in that
table rather than the words -- Qarabag 36th, Hoffenheim 27th, Elfsborg 26th
-- while one that did keeps its run: R16, QF, Playoff, Winner.

## The day itself (Kyle, 2026-10-09)

Two days LEAD THE LINE BELOW (moved there 2026-10-09), and the date goes with
them, dropping its three-letter day -- the holiday has already said which day
it was:

    UEL Group Stage MD5
    Thanksgiving | 11/27/2014 | ESPN3 3:05pm

    [MW18] Saturday 10:00am
    Boxing Day | 12/26/2014 | PL Extra Time

NEW YEAR'S DAY CARRIES ITS YEAR, and the name and the year together ARE the
date, so the date does not repeat:

    [MW18] Sunday 9:00am
    New Year's Day 2023 | Peacock

A HOLIDAY CARD WITH SOMETHING ELSE TO SAY sends its date and network up to
the header as any other busy card does, so the line is the day and his words:
"New Year's Day 2014 | Adebayor 34', Eriksen 66'". AND IF THE LINE STILL WILL
NOT HOLD THE DAY, the day goes up too -- one card does it, the 5-3 against
Chelsea on New Year's Day 2015, five scorers deep. "NYD 2015" would not have
saved it either: 361px of the 339 that line has. The header takes the full
name with room to spare.

THANKSGIVING is the fourth Thursday of November, which is why all six of his
fall in Europe -- Thursday is Europa League night. BOXING DAY is ten matches,
all Premier League. New Year's Day he looked at and did not want.

## The Rivals tab (Kyle, 2026-10-09)

It opens on ARSENAL, THIS SEASON, OLDEST FIRST. Only Tottenham is in
capitals; everyone else reads in proper case, and ESPN's dark Tottenham crest
is shown as a white silhouette.

THE HEADER (2026-10-09): the Premier League reads `[MW5] 9/19/2026 | SAT
10:00am`, the TV window standing in for the day where there was one and
keeping its colour. Europe reads `UCL Group Stage | 12/11/2013 | WED 2:45pm`.
A DOMESTIC CUP CARRIES THE ROUND AND NOTHING ELSE -- no date, no time. The
cups wear their colour from the FIRST round here.

AN ELIMINATION BUBBLE sits before Oldest/Newest First and isolates the
nights they went out of Europe: the collapsed ties and the one-off knockouts
they lost, 19 of them.

WHAT THE CARD WEARS: a cup semifinal takes the border, a final the border and
the fill. A European knockout they went OUT of is marked -- the Champions
League filled, the Europa and Conference bordered -- however the last leg
itself ended. A TOTTENHAM RESULT OUTRANKS ALL OF IT: a win fills the card in
his navy with a white border, a draw takes the border alone.

A EUROPEAN TIE THEY WENT OUT OF IS ONE CARD, the second leg, with the
AGGREGATE in the boxes and both legs in the header, the rival's score second
in each: `UCL Round of 16 (2-0, 1-1)`, `(1-0, 1-1 ET)`, `(1-0, 0-1; 4-3
pen)`. No date, no time -- neither night is the whole story, and no home
side either: the card reads OPPONENT FIRST, RIVAL SECOND, as the two leg
scores do. 22 of them.

EVERY TWO-LEGGED TIE IS ONE RESULT, in any competition: a tie they CAME
THROUGH shows nothing at all, and a tie they went OUT of shows one card. The
League Cup semifinals are in it too -- four of them. A tie is two matches
against the same club in the same round, which is why an FA Cup replay is
safe: ESPN's round carries " Replay". A EUROPEAN
KNOCKOUT NAMES ITS SEASON here -- `2024-25 UCL Quarterfinals` -- where a group
or league phase does not, the date beside it saying which season already.
And from 2024-25 BOTH clubs carry their LEAGUE-PHASE SEED in front of the
name: `14 PSV Eindhoven` against `3 Arsenal`.

THE GOAL THAT DID FOR THEM: the opponent's goals from the 80th, when the last
of them won the match or levelled it. 44 cards. The goals are read per match
and kept in data/rival-goals.json.
