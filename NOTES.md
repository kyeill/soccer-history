# Soccer History — how it works

Live: https://kyeill.github.io/soccer-history/ · repo: kyeill/soccer-history

Four tabs: **Tottenham**, **EPL/Rivals** (TV Windows and Rivals), **USMNT**,
**Atlanta**. `harvest.py` writes `output/games.json`, `site.py` builds `docs/`,
and GitHub Pages serves `docs/` from `main`. A GitHub Actions job rebuilds it
every day at 6am Eastern.

## The pieces

| file | what it does |
| --- | --- |
| `harvest.py` | Tottenham 2013-14 on, plus the shared helpers (ESPN fetch + cache, stage names, matchweeks, standings, his Google Sheet) |
| `others.py` | USMNT from 2010 and Atlanta United from 2017 |
| `rivals.py` | Arsenal's and Chelsea's bad results |
| `windows.py` | the two Premier League TV windows |
| `tv.py` | US networks for Premier League matches |
| `crests.py` | how light each club's crest is (`data/crests.json`), so the page can tell where one vanishes |
| `site.py` | builds `docs/` (CSS, HTML shell, icons, service worker) |
| `art/` | the app icon: `icon.svg` and the PNGs `site.py` copies into `docs/` |
| `app.js` | the whole page |
| `sheet_csv.py` | writes `sheet/*.csv`, the files he imports as Sheet tabs |

`data/` is committed and holds what is slow to rebuild and never changes: goal
lists, opponent finishes, team details, the USMNT chain, TV listings, crest lightness.
`cache/` is raw ESPN answers and is NOT committed (Actions caches it).

## The look (his calls, 2026-12-29)

His Deep Winter palette, the Charcoal theme, the same as games-history:
`#121414` page, `#1c1f20` cards, light blue `#6ab4e3`, and yellow `#f8ee58` for
upsets. The selected tab's underline is white and the chosen EPL/Rivals view is
Tottenham's official navy `#132257` (both 2026-12-30). Google Sans, with Roboto Slab for the title. Its
digits run wider than Source Sans 3's did and its default 1 is narrow (hence
`tabular-nums` on `body`), so the sizes in `site.CSS` are smaller
than they look; check 375, 412 and 1280px before raising one.

The icon is a rewind arrow around a soccer ball (his pick of two, a pair with
games-history's football), white on the same navy `#132257` since 2026-12-30 (it
was yellow on teal). To keep it adaptive on Android, the manifest lists
`any` and `maskable` as separate entries and the browser tab uses its own
`favicon-32.png`. Files shown uncropped have rounded corners (no pointy squares);
`maskable-*` and `icon-180` stay full squares for the phone to crop. A new
drawing means exporting all six PNGs again.

On a touch screen a sideways swipe moves between the four tabs (2026-12-30), not
between TV Windows and Rivals; `swipeTabs` in `app.js` says what counts as one.

## True colours (his calls 2026-12-30, not to be undone)

A win wears the club's real colour, as on games-history, instead of a muted
wash. He picked every part of this from a mockup of real cards. "Wash" in class
names (`mwash`, `--winwash`) now means that colour.

| card | an ordinary win | a filled card |
| --- | --- | --- |
| one team (Tottenham, USMNT, Atlanta) | the card fades from the opponent's colour, straight across | the whole card, into the club's second colour at the bottom right |
| two teams (EPL/Rivals) | the winner's line fades | the same |

- **A filled card runs into the club's SECOND colour** (his call 2026-12-31, from
  games-history's College tab), tilted 150 degrees so it arrives from the bottom
  right corner. It replaced a solid card. `fitFades()` in `app.js` starts the fade
  later on any card whose text would run into it, so no text changes colour.
  `FADE` there and `.row.mwash` in `site.py` must agree.
- **The second colours are typed, in `SECOND` in `app.js`**, not ESPN's: its
  alternate is the current away shirt (Arsenal navy, Bournemouth lilac). They
  follow the pairing in his Sheet's score boxes for the club's home kit, or the
  club's own colours where he has none, then his own picks (below). A club not
  listed takes ESPN's, and one too close to its card shows no corner (West Brom's navy).
- **Only a win fills on the one-team cards.** A draw he shaded, or one with a solid
  border, gets a softer fade than a win: half the colour, over half the distance
  (`wsoft`; his pick 2026-12-31 from four on real cards, after a day of plain dark).
  The border counted from later that day (his call), so a draw needs no `x` in
  Shade as well; Shade alone still works. The opponent's name on these is white, as
  on a win, not grey (his call 2027-01-01). A dashed border is a defeat and gives no
  colour, and neither does Shade on a loss. The EPL/Rivals cards are not part of this.
- **His leg rules outrank that.** A draw or loss inside a tie he won wears the full
  win's fade, shaded or not: Sheffield United 2015, Fiorentina 2016, Frankfurt 2025
  and the 4-3 loss at Manchester City. The fade there marks the tie.
- **Yellow and other light clubs are true yellow with dark type** on a filled
  card. An ordinary win of theirs fades from dark gold, because dark type cannot
  follow a fade down to the card. Plain darkening turned yellow olive, so
  `golden()` moves the hue first.
- **Tottenham is white with navy type.** Its winning line never fades; a filled
  card ends in the navy.
- **HE PICKED THE CLUBS' COLOURS ONE BY ONE** (2026-12-31, on the Club Colors page,
  202 clubs: 36 reviewed, and 26 more wear a suggestion of mine he left as shown). In
  `app.js`: `CLUB_CARD` (beats ESPN and `COLOUR_FIX`), `CLUB_BORDER`, `CLUB_CREST` and
  the corners in `SECOND`. Not to be undone. Manchester United are RED with gold since
  then (gold until that night), Manchester City sky blue, Ajax black, Liverpool's corner
  and border teal. His rules: the college ones, except that the border to avoid is WHITE
  (Tottenham's), and yellow is fine.
- **Crests that vanish get a thin white outline.** ESPN has no on-colour crests
  for soccer clubs (only for MLS), and all-white ones turn shields and flags into
  blank shapes. Liverpool, Forest, Juventus and Swansea have a good white version
  and use it.
- **Solid borders are 2px, dashed ones 1px.** A club's border ("Opponent" in his
  Sheet, and a bad night for Arsenal or Chelsea on TV Windows) is a lighter shade of
  its own card (`ringFor`; his call 2026-12-31 on games-history), unless he picked one.

**Brought over from games-history on 2026-12-31** ("update with any style changes"),
all his picks there:

- **A special win fills its HEADER, not its border.** A colour he typed in Border on a
  win (White, UEL) is a band across the top, and the border goes back to the opponent.
  A final won has the competition's band and bold type (`.hb`, `.trophy`).
- **A win has a border only where his Sheet says so**, finals included, so the USMNT
  finals have the band alone. Losses and dashed frames are unchanged, and so is a
  coloured border on a loss (the 4-3 at Manchester City keeps its white one).
- **Corners start at 74% and end at 84%; an ordinary win is dark by 64%.** The draws'
  fade stayed at 42%: he picked that one here. Corners still start later where text
  would run into them, which is every filled TV Windows card (the lower score).
- **A TV window's header colour is exact** (`--mq`), readable or not, the way he wanted
  his Marquee headers. Sky blue on Arsenal or Sunderland red is the weakest, 1.9:1. White only on a card
  of nearly the same colour, dark type on a light card.
- **No text wraps to an extra row** (`fitLines`): spacing closes, then type shrinks, to
  10px. At 360px one card still takes two lines, the 4-0 at Aston Villa in 2024. Every
  one-team card is the same height. Measure a wrap without the PADDING: a band has some.
- **Not brought over**, having no match here: his school colours and logos, the split
  band, the early-season band, the ranked-rival fade, and the Sheet's Header column.
  EPL/Rivals has no bands, as College has none.

What to know before touching it:

- **ESPN's colours are often wrong at full strength**: pure white, black or pure
  blue. The corrections are in `harvest.COLOUR_FIX`, most read off the club's own
  crest. A new club that looks wrong goes there, or in `CLUB_CARD`, which needs no
  harvest. A white club with no entry wears its second colour.
- **Set `color` on the coloured element**, not only the `--ink` variable: an
  inherited colour is already computed on `body`.
- `crests.py` runs in the daily build for new clubs only, and a miss never fails
  it: the crest is just drawn plain. `python crests.py --all` measures all again.
- Checked over every card, all years, at 1280, 412 and 375px: no text on a colour
  under 4.5:1. Run that again after a change, and measure a filled card against
  the tilted fade, not a flat colour. Two kinds fall short: the exact window headers
  above, and a few at 4.4:1, which `fitFades` allows so as not to shrink a corner.
- **To rebuild locally without old data**, pull, copy `docs/games.json` to
  `output/`, then run `python site.py`. A new `COLOUR_FIX` entry reaches the page
  only through a harvest.

## Traps already paid for

- **A header that is one field cannot wrap, so it widens the page instead**
  (fixed 2026-12-31). The 2025-26 Champions League Final made the Rivals tab
  slide sideways 4px at 375px with All Years on. `trimHeads()` looked only for a
  header that got taller; it now also looks for one that is too wide, and shortens
  it ("UCL Final"). Keep `minmax(0,1fr)` on `#list` and `.row.two`: with a plain
  `1fr` the card grows to fit and nothing measures as too wide.

- **Matchweeks come from openfootball, not ESPN** (ESPN has none) and not from
  the Fantasy Premier League API, which renumbers a postponed match into the
  gameweek it was played in. openfootball has three line layouts across the
  years, and its round headings read either "Matchday 5" or "Regular Season - 5".
- **The Sunday TV window moved**: 16:00 UK to 2018-19, 16:30 from 2019-20.
  Saturday has been 17:30 UK throughout. The windows are defined by UK kickoff
  time so the clock-change weeks are not lost.
- **US networks**, in three layers (`tv.py`): ESPN from 2024-25; the Premier
  League's own service (footballapi.pulselive.com) for league matches from
  2016-17; and livesoccertv's daily schedule pages for everything else,
  including 2013-16 and the older cup and European nights. livesoccertv
  refuses a plain fetcher, needs a browser User-Agent, and writes a channel a
  dozen ways ("Fox Sports 2 USA", "NBCSN (United States)"), so names are
  cleaned and looked up in a table; radio, carriers and club sites are
  dropped. Its rows carry `class="matchrow"` OR an empty class, so rows are
  found by `data-ko`. NEVER cache a failed page as "no TV" -- that silently
  blanked 657 matches on the first run.
- **Shootouts**: read `shootoutScore` from the match summary. ESPN's text note
  is missing on some matches (Chelsea's 2013 Super Cup) and names Spurs
  inconsistently ("Spurs win 8-7 on penalties").
- **ESPN marks no match neutral**, not even finals. Neutral is decided here:
  finals, FA Cup semi-finals, the Super Cup, and every USMNT tournament match.
- **ESPN's team schedule is incomplete for national teams** — whole rounds are
  missing (2015-16 qualifiers, the 2021 Nations League final), and its core API
  drops the same ones. `others.py` chains back through match summaries instead.
- **A few summaries list every goal twice** (Barnsley 2017, West Ham 2018), and
  Rennes 2021 was awarded 3-0 without being played.
- **An unknown Google Sheet tab returns the FIRST tab**, so a tab is accepted
  only when its dates match that team's matches — comparing bodies breaks now
  that Tottenham is the first tab.
- **`output/` must not go stale**: if the daily build has run since your last
  local harvest, re-harvest before building, or a build will overwrite fresh
  data with old.

## livesoccertv names clubs its own way (2026-10-05)

Its day pages carried a US channel for 38 Tottenham cup and European nights
that were reading as "no TV", under a name the harvest did not recognise:
their Sheriff is our Sheriff Tiraspol, their CSKA Moskva our CSKA Moscow,
their Crvena Zvezda our Red Star Belgrade, their Ajax our Ajax Amsterdam,
their Skendija 79 our KF Shkendija. Matching both club names will always lose
that race, so lstv_find falls back to ONE side: a club plays at most one
senior match a day, so a row whose home is ours or whose away is ours names
the match, as long as exactly one row does. A youth side keeps its U19 and so
never matches.

TWO TRAPS while fixing it:
- A STORED ANSWER THAT CLEANED TO NOTHING was never recomputed. Three FA Cup
  ties held ["FOX Deportes"] from an earlier run, which his hidden list drops,
  so the card stayed blank even after "FOX Network" was taught to the channel
  table. Entries whose clean() is empty have to be dropped, not just the
  empty ones.
- A DAY PAGE THAT FAILED TO FETCH stays missing, since nothing is stored for
  it. 2015-12-10 had been missing since the first run and came down on the
  first retry.

71 -> 33 (95.3% of his 704 played matches carry a network). What is left is
his own doing or genuinely nothing: 15 list only a channel he removed (beIN,
FOX Deportes, FOX Soccer Plus, TUDN, Univision), 8 carry no US channel at
all, 8 only a carrier or a regional network, 2 only SiriusXM radio.

## A blank header used to hide every column after it (2026-10-06)

load_sheet read only the block BEFORE the first headerless column, so working
columns he keeps in the middle of his sheet would have hidden his kit colours
to their right. Every column is read by its NAME now and a headerless one is
skipped; where a name repeats, the leftmost wins. 10 marked rows became 135.

## The two clocks are already handled -- do not "fix" them (2026-10-09)

A window is chosen on the UK clock and only then converted to Eastern, which
is the whole point of reading UK times (his call 2026-09-21). So the few weeks
each year when the two countries' clocks are out of step need no special case
at all: the match is found, and the card simply reads an hour later.

  NBC Saturday  286 cards at 12:30 ET and  11 at 1:30pm -- same 17:30 UK
  Sky Sunday    208 cards at 11:30am and   15 at 12:30pm -- same 16:30 UK
                123 cards at 11:00am and   13 at 12:00pm -- same 16:00 UK

All 39 of the late ones fall in the two annual gaps and nowhere else: 8-23
March (the US springs forward on the second Sunday, the UK on the last) and
25 October - 6 November (the UK falls back on the last Sunday of October, the
US on the first of November). Nothing has ever been lost to this.

WHAT LOOKS LIKE CLOCK DRIFT AND IS NOT: a kickoff that simply moved. The five
windows missing from 2025-26 were at 15:30, 15:30, 17:30, 16:30 and 17:30 UK,
and on every one of those days the OTHER matches were at textbook times --
14:00, 15:00, 12:30 -- so no date was ever stored in the wrong zone. A whole
day shifts together or not at all; that is the test to run before believing a
timezone bug.


## openfootball has the matchweek; ESPN has the result (2026-10-12)

The TV Windows population is built from openfootball because it is the only
source with the official MATCHWEEK and the UK kickoff time, which is what
picks a window. Its RESULTS are another matter: on 12 October 2026 its
2026-27 file still had no score past 20 September, so the weekend's two cards
sat on the site blank while the Tottenham tab -- which reads ESPN -- had
Manchester United 1-1 Tottenham the same evening.

So a fixture whose kickoff has passed and which openfootball has no score for
now takes ESPN's, and only when ESPN calls it STATUS_FULL_TIME. openfootball
stays the authority wherever it does have the result, and a finished season
never needs this.

WHAT IS NOT WRONG, before anyone goes looking: the gap between MW5 on
20 September and MW6 on 10 October is real. ESPN has no Premier League match
on either weekend in between. And openfootball listing one fixture for most
of the later matchweeks is just a fixture list that is not published yet, not
data that has gone missing.


## The windows read the league's kickoffs under openfootball's matchweek (2026-12-03)

He asked why MW14 was not a Sky Sunday. It was -- Tottenham v Arsenal, Sunday
6 December, 16:30 -- and the card was missing, along with every window from
MW10 on. openfootball publishes a kickoff TIME only once the broadcasters
confirm one, and a matchweek it has not got yet sits in its file as a
provisional ten-match "Sat 15:00" block. The rules then correctly find no
17:30 Saturday and no 16:30 Sunday and emit nothing, so nothing wrong was
published -- the cards were simply absent, and had been since 1 November.

SO EACH SOURCE NOW DOES WHAT IT IS AUTHORITATIVE ABOUT. The kickoff comes
from the Premier League's own schedule, which has all 380 a season with real
UK times. The matchweek stays openfootball's, joined on the home/away pair:
the league's "gameweek" is the round a fixture was PLAYED in, and the two
disagree 234 times across fourteen seasons wherever a fixture was rearranged
(the 2026-10-29 audit settled that openfootball is the right one, and this
is why 2013-14 needs no exception -- the feed runs that season to gameweek
40, but its kickoffs are fine).

IT RECOVERED 27 CARDS, 660 -> 673 after the horizon: 18 of this season from
MW10 on, 6 in 2019-20 and 3 in 2025-26.

The 2019-20 six were MY bug, not openfootball's. windows.parse() read the
year off the month -- July meant pre-season -- and 2019-20 ran into July 2020
because of Covid, so 48 restart fixtures came out a year early, with the
wrong weekday, and MW33/35/37 lost their windows. Now August opens a season.

The 2025-26 three were openfootball's: Liverpool v Arsenal MW3 and Liverpool
v Manchester United MW8 sat in its file at Sunday 15:30, and Liverpool v
Fulham MW32 at Saturday 16:30 -- BST written as UTC, an hour early, every
one. THESE WERE THREE OF THE SIX HE ASKED ABOUT ON 2026-10-09 and was told
were legitimately absent under the no-fallback rule. They were not. His other
three were right: MW20 and MW37 have no 16:30 Sunday at all, and MW30 had two
17:30 Saturdays with NBC on neither.


## A tie in a window slot goes to the channel (2026-12-03)

The Saturday rule said "exactly 17:30, and the first one if a matchweek has
two" -- but when both kick off on the SAME day "first" was undefined, and it
fell through to whatever order the fixture list printed. openfootball and the
league's schedule order a tied pair oppositely, so the switch above would
have moved cards for no reason.

SATURDAY, HIS CALL: the one NBC ITSELF showed, never NBCSN, and no card when
NBC showed neither. It happens twice in fourteen seasons. 2019-20 MW20 had
Norwich v Tottenham on NBC against West Ham v Leicester on NBC Sports Gold,
so the old ordering was right by luck; 2025-26 MW30 had Arsenal v Everton on
USA Network against Chelsea v Newcastle on NBCSN, so that weekend has none.

SUNDAY, ALSO HIS CALL: the match that went out on the BEST US channel, ranked
by tv.LSTV_ORDER, which is already his preference order. It happens 24 times
(MW38 aside) and settles 21: one match goes out on NBC, NBCSN, USA Network or
CNBC and the rest are on NBC Sports Gold or nothing. It CORRECTED SIX CARDS
that had been showing the overflow game instead of the Super Sunday one --
2017-18 MW37, 2018-19 MW3 and MW12, 2019-20 MW6, MW10 and MW14.

HE ASKED FOR THE UK CHANNEL INSTEAD, which is what a window actually means --
Sky picked one. It is not reachable. The Premier League's broadcasting feed
answers with US broadcasters whatever country you ask it for: GBR, FRA, DEU
and AUS all come back "country": "United States", and so does the call with
no account header. livesoccertv geolocates its schedule pages -- every one
cached here has channel links ending -usa/. The US channel is a faithful
mirror of the UK pick anyway, which is WHY the ranking works: NBC carried
whichever match Sky had chosen on a real network and pushed the rest onto
NBC Sports Gold. 2019-20 MW10 is the clean case -- Liverpool v Tottenham on
NBC, Arsenal v Crystal Palace and Norwich v Manchester United both on Gold.

THE THREE IT CANNOT SETTLE are in windows.SKY_FIX: 2014-15 MW5, 2015-16 MW33
and 2015-16 MW37, where the only match with any channel listed is on the
overflow feed and the one Sky had has nothing in any source. HE NAMED THEM
from knowing the games -- Manchester City v Chelsea, Tottenham v Manchester
United, Manchester City v Arsenal. They are not read off anything, which is
why they are written down rather than inferred.


## What a source deletes has to be kept (2026-12-03)

ESPN drops a match's broadcast from its scoreboard once the match is a few
weeks old, and the league's own US listing stopped being populated after
2024-25. So for a recent season the only record of what showed a match is the
one taken while it was fresh -- and the NBC Saturday gate turns a card away
without it. Tottenham v Crystal Palace on 31 October 2026 went out on NBC, was
on the site, and vanished from a rebuild a month later on a machine whose
cache did not happen to hold it.

It is kept in data/nets.json now, which is committed, the way tv.json and
sheet-cache already keep every other derived fact a source later loses: a live
answer wins and is written back, the stored one stands in. Seeded from the 660
cards the daily build had already published.

TWO WERE UNRECOVERABLE and he settled them the same day: MW10's Nottingham
Forest v Manchester City WAS on NBC and is now in NET_FIX; MW12's Ipswich v
Aston Villa was NOT, so it is not a card and needs no entry. MW11's Newcastle
v Arsenal was never an unknown -- livesoccertv has it on USA Network, so it is
correctly not an NBC Saturday.


## The league labels the season in progress differently (2026-12-03)

tv.season_id() looked for "2026/27". A finished season reads that, but the one
IN PROGRESS reads "English Premier League Season 2026/2027", so the current
season had no id at all, every year, until the label settled after the season
ended -- which meant tv.networks() could never answer for it. Nothing on a
card was missing, because ESPN carries the networks from 2024-25 on, so it
went unseen. Both spellings are accepted now, exact match first.


## A collapsed row group is invisible to gviz (2026-10-20)

games-history caught this on 2026-09-14; it reached this repo on 2026-10-20,
when his Tottenham tab read FORTY rows of 709 and the daily build published a
site stripped of every Footer, shade, border and kit he has ever written. He
had folded the old seasons away in the browser. Nothing was edited and
nothing was lost at his end -- gviz simply does not export a collapsed group.

THE FIX IS THE ONE games-history SETTLED ON (2026-10-19), mirrored here. Every
tab is remembered row by row in data/sheet-cache, and each build merges: a
date the LIVE read returns wins, and a date only the cache has stands in. So
he can work with the old seasons folded and the current one open, and the
daily build still picks up what he fills in.


## A row he re-dates still finds its match (2026-12-07)

The date is how a Sheet row finds its card, and in a season still being
scheduled the date MOVES. Six of his 2026-27 rows had drifted by 2026-12-07,
four carrying colours he had just written (the Arsenal derby among them).
Nothing said so; the cards simply read plain.

So `apply_marks` places a row by date first, then, for anything the date
cannot place, by Year + Opponent + Comp (`sheet_key`), which his Sheet spells
out and a kickoff move does not touch. The sheet-cache remembers those names
too, so a collapsed row can still be found by name. Whatever neither pass
places is printed by the build.

Two follow-on traps, both handled in `harvest.py`:

- **A re-dated row leaves its old copy in the cache**, because the cache never
  forgets. Where the same Year|Opponent|Comp already reached a card, the
  leftover is counted, not warned about, or every date he corrects would nag
  for ever.
- **Two rows on one date.** He corrected three rows and typed the year as 26,
  landing them on three 2025-26 matches. The row written last used to win the
  date outright, which took West Ham's colours off one card and Burnley's off
  another. Now the FIRST row keeps the date and the rest go to the name pass.
  They are held outside the cache: a doubled date is a mistake to correct, not
  state to remember.

  an edit needs the row OPEN THROUGH A BUILD, not merely while he types
  a new row in an open group is live from the first build that sees it
  a collapsed row keeps whatever it last said

THE CACHE CANNOT FORGET. A deleted row and a collapsed row are both simply
absent, so a deleted row stands in for ever. To retire one, BLANK ITS CELLS --
an edit, which wins. To drop it for real: expand everything and run
`python harvest.py --resnap`.

THE FLOORS ARE THE BACKSTOP, not the mechanism: Tottenham 600, USMNT 120,
Atlanta 45, well under the real counts. They catch a read that fails even
with the cache merged in, and abort rather than publish an empty site.

THE FLOOR COUNTS ROWS SEEN, NOT ROWS MARKED -- the first version of it
counted marked rows and aborted on the USMNT tab, which has 140 rows and no
annotations at all because he has not started on it. Every dated row is
cached, blank ones included; only the marked ones reach a card.

THE CACHE WAS SEEDED from the games.json of the last good build (19 October,
08:39), since his rows were collapsed at the time and a live read could not
have done it. 710 rows, carrying 207 Footers, 137 shades, 90 borders and 705
colour sets. `say` and `say_pre` were left out on purpose: they are worked
out FROM the footer during the build and were never cells of his.


## Extra time needs TWO sources, and the guard it sits in matters (2026-10-27)

He asked for the extra-time mark to be spot-checked, the same test having
been written twice -- once in harvest.py for his own cards and once in
rivals.py. Checking it against its own rule would have proved nothing, so all
194 knockouts on the two tabs were checked against ESPN'S OWN full-time
STATUS instead. Three things came out of it:

THE AUDIT'S FIRST RUN WAS ITSELF WRONG. It read STATUS_FINAL_PEN as "not
extra time" and reported nine Tottenham disagreements that were not. A
penalty shootout is past ninety minutes; the test had to say so.

ESPN'S STATUS IS NOT ENOUGH ON ITS OWN. It files the 2013 League Cup
quarterfinal against Sunderland as STATUS_FULL_TIME, and its own goal list
has the winner in the 118th minute. The goal list stays the first word.

NOR IS THE GOAL LIST. Chelsea against Real Madrid in 2022 had no goal list
stored at all -- an ESPN failure on some earlier run, left unread by design
rather than remembered as goalless -- so nothing marked a tie that went to
extra time. Both are asked now, and either is enough.

AND THE FLAG WAS IN THE WRONG PLACE. Set from the status, it first went
inside `if m["result"] in ("D", "L")`, the guard that looks for the
OPPONENT'S late goals. Chelsea WON that second leg 3-2 and went out on
aggregate, so the guard skipped it. Extra time is a fact about the match, not
about how it went for them.

Afterwards: Tottenham 129 knockouts, 0 disagreements; the rivals' 65, one --
the Sunderland tie, where ESPN is the one that is wrong.


## Everything, checked against an outside source (2026-10-28)

He asked for the whole archive to be audited the way the extra-time mark was.
Four checks, against sources the build does not use for the thing being
checked. ONE REAL ERROR in 1,297 league cards, and three false alarms that
were all the audit's own fault -- worth recording, because the same shapes
will come back.

SCORES: every Premier League card, on all three tabs, against the Premier
League's own fixtures feed -- 1,297 with a result, matched by (season, home,
away) so no date or timezone could confuse it. EVERY NAME MATCHED and NOT ONE
SCORE DISAGREED. That is the strongest guarantee this archive has.

KICKOFFS: one disagreed of 1,297. Tottenham v Southampton, 8 May 2016, which
ESPN files 90 minutes late at 15:00 BST; openfootball and the league both say
13:30. The card read 10:00am Eastern and now reads 8:30. It is in
harvest.KICKOFF_FIX, keyed by event id.

MATCHWEEKS: 42 disagreed, and OURS ARE RIGHT. The league's own "gameweek"
counts the round AS PLAYED -- 2013-14 runs to FORTY, and its weeks hold
anywhere from 3 to 17 fixtures. openfootball's matchday is the round a
fixture BELONGS to: 380 fixtures, 38 matchdays, exactly ten in each. This is
why BRIEF.md calls openfootball the only source with the official matchweek.
It also closes the one 2025-26 disagreement left hanging on 2026-10-12: with
the fixtures keyed properly there is none.

WHO WENT THROUGH: all 25 of his second legs and all 22 collapsed rival ties,
against whether they actually played a later round. Nothing contradicted.

THE TWO TV SOURCES: 41 Premier League cards where ESPN and the league's
listing both speak. No clash.

THE THREE FALSE ALARMS, all mine:

  the first run read STATUS_FINAL_PEN as "not extra time" and cried wolf on
  nine Tottenham knockouts. A shootout is past ninety minutes.

  the tie check ranked "Group Stage" below a qualifying round, so Tottenham
  reaching the 2021-22 Conference League GROUP STAGE from the playoff round
  looked like a side that had gone out.

  the TV check asked the PREMIER LEAGUE'S listing about League Cup, FA Cup
  and Europa League ties and found six "clashes". harvest only ever asks it
  about PL matches -- the gate is `if code == "PL"` -- and everything else
  goes to livesoccertv. Restricted properly: no clash at all.

THE LESSON, twice over now: when an audit disagrees with the data, suspect
the audit first. Three of the four alarms here were the checker, not the
checked.


## A tidying pass (2026-10-29)

DEAD CODE, found by counting every definition's uses rather than by reading:
app.js `DAYS` (superseded by DAY_FULL), harvest `ORDINAL` (left behind when
the round names moved), windows `espn_ids` (replaced by the ids collect()
builds as it goes). Three of eighty-odd definitions -- the rest all earn
their place.

STALE DELIVERABLES: six one-off CSVs in sheet/ from early October, referenced
by nothing and long since acted on -- tv-all, tv-all-2, low-contrast, no-tv,
scorer-lines, footer-gaps. 211 KB. The three that sheet_csv.py REGENERATES
every build stay, as does tottenham-recovered.csv, which is a pasteable copy
of his own Sheet work and the only backup of it outside data/sheet-cache.

VOLATILE COUNTS were the real documentation problem, not prose length. A
count that changes every time a match is played is wrong without LOOKING
wrong: BRIEF.md still said 655 windows cards (660), 296 NBC Saturdays (298),
359 Sky Sundays (362). Those are gone or dated now, and the file says so at
the top. Counts of things that cannot change stay.

NOT TOUCHED, deliberately: the long comments. They carry the WHY -- which of
his calls, on what date, and what went wrong before -- and that is the part
that cannot be recovered from the code. Length is not bloat when it is the
only record of a decision.
