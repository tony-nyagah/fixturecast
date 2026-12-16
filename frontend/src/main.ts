import 'bulma/css/bulma.min.css'
import './style.css'
import { shirt } from './shirts'
import backtest from './backtest.json'

interface Match {
  league: string
  home: string
  away: string
  kickoff: string
  probabilities: number[]
}
interface Forecast {
  generated: string
  model: string
  matches: Match[]
}
const select = (id: string) => document.querySelector<HTMLSelectElement>(id)!
const league = select('#league')
const sort = select('#sort')
const search = document.querySelector<HTMLInputElement>('#search')!
const list = document.querySelector('#matches')!
const stamp = document.querySelector('#stamp')!
const date = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Africa/Nairobi',
  weekday: 'short',
  day: 'numeric',
  month: 'short',
})
const time = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Africa/Nairobi',
  hour: '2-digit',
  minute: '2-digit',
})
const aliases: Record<string, string> = {
  'Man United': 'Manchester United',
  'Man City': 'Manchester City',
  Sociedad: 'Real Sociedad',
  'Ath Bilbao': 'Athletic Bilbao',
  'Ath Madrid': 'Atlético Madrid',
  'Ein Frankfurt': 'Eintracht Frankfurt',
  Inter: 'Inter Milan',
  Milan: 'AC Milan',
  "Nott'm Forest": 'Nottingham Forest',
  "M'gladbach": 'Mönchengladbach',
  'Paris SG': 'Paris Saint-Germain',
}
const nameOf = (club: string) => aliases[club] ?? club
const peak = (m: Match) => Math.max(...m.probabilities)
const percent = (p: number) => (100 * p).toFixed(1) + '%'
const clean = (s: string) =>
  s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  text = '',
  cls = '',
) {
  const node = document.createElement(tag)
  node.textContent = text
  node.className = cls
  return node
}

type Result = Match & { score: string; correct: boolean }
type Names = Record<string, string>
const bands = ['Uncertain', 'Slight favourite', 'Favourite', 'Strong favourite']
const ranges = ['Under 50%', '50–59%', '60–69%', '70% or more']
const bandOf = (m: Match) => [0.5, 0.6, 0.7].filter((t) => peak(m) >= t).length
const labels = (m: Match) => [nameOf(m.home), 'Draw', nameOf(m.away)]
const bestIndex = (m: Match) => m.probabilities.indexOf(peak(m))
const day = select('#day')
const band = select('#band')
const filters = document.querySelector<HTMLElement>('#filters')!
const guide = document.querySelector('#guide')!
const theme = document.querySelector<HTMLButtonElement>('#theme')!
const nav = document.querySelectorAll<HTMLButtonElement>('nav button')
const title = document.querySelector('h1')!
const dayKey = (s: string) =>
  new Intl.DateTimeFormat('sv-SE', { timeZone: 'Africa/Nairobi' }).format(
    new Date(s),
  )

function setDark(dark: boolean) {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  theme.setAttribute('aria-pressed', String(dark))
}
setDark(matchMedia('(prefers-color-scheme: dark)').matches)
theme.onclick = () => setDark(document.documentElement.dataset.theme !== 'dark')

function bar(p: number) {
  const track = el('span', '', 'track')
  const fill = el('span')
  fill.style.width = percent(p)
  track.append(fill)
  return track
}

function prediction(m: Match, names: Names) {
  const card = el('article')
  const start = new Date(m.kickoff)
  const meta = el('div', '', 'meta')
  meta.append(
    el('b', date.format(start)),
    el('span', time.format(start)),
    el('small', names[m.league]),
  )
  const level = bandOf(m)
  const index = bestIndex(m)
  const namesList = labels(m)
  const pick = el('div', '', 'pick')
  const headline = el('div', '', 'headline')
  const uncertain = level === 0
  const gap = peak(m) - [...m.probabilities].sort((a, b) => b - a)[1]
  const headlineText = uncertain
    ? gap < 0.05
      ? 'Too close to call'
      : 'No clear favourite'
    : index === 1
      ? 'Draw'
      : namesList[index] + ' to win'
  const subtitle =
    uncertain || index === 1
      ? namesList[0] + ' vs ' + namesList[2]
      : 'vs ' + namesList[2 - index]
  headline.append(
    el('small', bands[level], 'rating l' + level),
    el('h3', headlineText),
    el('span', subtitle),
  )
  pick.append(
    uncertain || index === 1
      ? el('span', uncertain ? '?' : '=', 'neutral')
      : shirt(index === 0 ? m.home : m.away),
    headline,
  )
  const odds = el('div', '', 'odds')
  namesList.forEach((name, i) => {
    const line = el('div', '', !uncertain && index === i ? 'leading' : '')
    line.append(
      el('span', name),
      bar(m.probabilities[i]),
      el('b', percent(m.probabilities[i])),
    )
    odds.append(line)
  })
  card.append(meta, pick, odds)
  return card
}

function result(m: Result, names: Names) {
  const row = el('article', '', 'result')
  const fixture = el('div', '', 'final')
  fixture.append(
    el('small', date.format(new Date(m.kickoff)) + ' · ' + names[m.league]),
    el(
      'h3',
      nameOf(m.home) + '  ' + m.score.replace('-', '–') + '  ' + nameOf(m.away),
    ),
  )
  const guess = el('div')
  guess.append(
    el('small', 'Original pick'),
    el('b', labels(m)[bestIndex(m)] + ' · ' + percent(peak(m))),
  )
  row.append(
    fixture,
    guess,
    el('b', m.correct ? '✓ Correct' : '× Incorrect', m.correct ? 'yes' : 'no'),
  )
  return row
}

function empty(heading: string, detail: string) {
  const block = el('div', '', 'empty')
  block.append(el('h3', heading), el('p', detail))
  list.append(block)
}

type Stat = (typeof backtest.rows)[number]
function panel(
  title: string,
  stats: Stat[],
  label: (k: string) => string,
  compare = false,
) {
  const box = el('section', '', 'panel')
  box.append(el('h3', title))
  for (const s of stats) {
    const line = el('div', '', 'metric')
    const caption = el('div')
    caption.append(
      el('b', label(s.name)),
      el(
        'small',
        s.hits +
          ' of ' +
          s.total +
          ' correct' +
          (compare ? ' · ' + percent(s.mean) + ' predicted' : ''),
      ),
    )
    line.append(
      caption,
      bar(s.hits / s.total),
      el('strong', percent(s.hits / s.total)),
    )
    box.append(line)
  }
  return box
}

function performance(results: Result[], names: Names, failed: boolean) {
  const groups = (key: string) => backtest.rows.filter((r) => r.group === key)
  const live = results.length > 0
  if (live) {
    const hits = results.filter((m) => m.correct).length
    const recent = results.filter(
      (m) => Date.parse(m.kickoff) >= Date.now() - 30 * 86400000,
    )
    list.append(
      el('h2', 'Saved predictions'),
      el(
        'p',
        hits +
          ' correct · ' +
          (results.length - hits) +
          ' incorrect · ' +
          percent(hits / results.length) +
          ' accuracy',
      ),
    )
    const grid = el('div', '', 'grid')
    function stats(group: (m: Result) => string) {
      const totals = new Map<string, Stat>()
      for (const m of results) {
        const name = group(m)
        const s = totals.get(name) ?? {
          name,
          total: 0,
          hits: 0,
          mean: 0,
          group: 'saved',
        }
        s.mean = (s.mean * s.total + peak(m)) / (s.total + 1)
        s.hits += Number(m.correct)
        s.total++
        totals.set(name, s)
      }
      return [...totals.values()].sort((a, b) => a.name.localeCompare(b.name))
    }
    list.append(
      el(
        'p',
        'Last 30 days · ' +
          (recent.length
            ? percent(recent.filter((m) => m.correct).length / recent.length) +
              ' from ' +
              recent.length +
              ' matches'
            : 'No scored matches'),
      ),
    )
    grid.append(
      panel(
        'By league',
        stats((m) => m.league),
        (k) => names[k],
      ),
      panel(
        'By predicted chance',
        stats((m) => String(bandOf(m))),
        (k) => ranges[+k],
        true,
      ),
    )
    list.append(grid)
  } else
    empty(
      failed ? 'Results unavailable' : 'No scored predictions yet',
      failed
        ? 'Reload to try again.'
        : 'Accuracy will appear here when final scores are available.',
    )
  const grid = el('div', '', 'grid')
  list.append(
    el('h2', 'Historical backtest'),
    el(
      'p',
      '4,209 past matches through ' +
        backtest.through +
        '. The bars show how often the top pick was correct. These matches are separate from saved predictions.',
    ),
  )
  grid.append(
    panel('Accuracy by league', groups('league'), (k) => names[k]),
    panel(
      'Accuracy by predicted chance',
      groups('band'),
      (k) => ranges[+k],
      true,
    ),
    panel(
      'Accuracy by season',
      groups('season'),
      (k) => k + '–' + String(+k + 1).slice(-2),
    ),
    panel(
      'Model comparison',
      groups('model').sort((a, b) => b.hits - a.hits),
      (k) => (k === 'DC correction' ? 'Poisson + Dixon-Coles' : k),
    ),
  )
  list.append(grid)
}

type Board = {
  results: Result[]
  upcoming: number
  pending: number
  next: Match | null
}
function show(
  data: Forecast,
  names: Names,
  results: Result[] | null,
  archive = false,
  board?: Board,
) {
  let generated = new Date(data.generated)
  let saved = results ?? []
  let view = 'predictions'
  for (const [id, name] of Object.entries(names))
    league.add(new Option(name, id))
  bands.forEach((label, i) =>
    band.add(new Option(label + ' · ' + ranges[i], String(i))),
  )
  function dates() {
    day.length = 1
    const days = new Set(
      (view === 'results' ? saved : data.matches).map((m) => dayKey(m.kickoff)),
    )
    for (const key of [...days].sort())
      day.add(new Option(date.format(new Date(key)), key))
  }
  function render() {
    list.replaceChildren()
    guide.replaceChildren()
    const upcoming = view === 'predictions'
    filters.hidden = view === 'performance' || (!upcoming && !saved.length)
    sort.hidden = !upcoming
    title.textContent = upcoming
      ? 'Match predictions'
      : view === 'results'
        ? 'Match results'
        : 'Performance'
    stamp.textContent = upcoming
      ? 'Generated ' +
        date.format(generated) +
        ' ' +
        generated.getFullYear() +
        ' · ' +
        time.format(generated) +
        ' EAT'
      : view === 'results'
        ? board
          ? saved.length +
            ' scored · ' +
            board.pending +
            ' awaiting scores · ' +
            board.upcoming +
            ' upcoming'
          : 'Full-time scores and original picks'
        : 'Based on the first forecast saved for each match'
    if (view === 'performance')
      return performance(saved, names, results === null)
    if (
      !upcoming &&
      !saved.length &&
      board?.next &&
      Date.parse(board.next.kickoff) > Date.now() &&
      !board.pending
    ) {
      const m = board.next
      const start = new Date(m.kickoff)
      return empty(
        'First kickoff · ' +
          date.format(start) +
          ' at ' +
          time.format(start) +
          ' EAT',
        nameOf(m.home) +
          ' vs ' +
          nameOf(m.away) +
          '. Accuracy will appear after the final score is published and imported.',
      )
    }
    if (!upcoming && !saved.length)
      return empty(
        results === null ? 'Results unavailable' : 'Waiting for final scores',
        results === null
          ? 'Reload to try again.'
          : 'Completed matches will show the score, the original pick and whether it was correct.',
      )
    const query = clean(search.value)
    const rows = (upcoming ? data.matches : saved).filter(
      (m) =>
        (!upcoming || archive || Date.parse(m.kickoff) > Date.now()) &&
        (!league.value || m.league === league.value) &&
        (!day.value || dayKey(m.kickoff) === day.value) &&
        (!band.value || String(bandOf(m)) === band.value) &&
        [m.home, m.away, nameOf(m.home), nameOf(m.away)].some((t) =>
          clean(t).includes(query),
        ),
    )
    guide.append(
      el('b', rows.length + (rows.length === 1 ? ' match' : ' matches')),
    )
    if (league.value || day.value || band.value || query) {
      const reset = el('button', 'Clear filters')
      reset.onclick = () => {
        search.value = league.value = day.value = band.value = ''
        render()
      }
      guide.append(reset)
    }
    if (!rows.length)
      return empty(
        'No matches to show',
        'Try a different team, date or league, or check for a newer forecast.',
      )
    if (!upcoming) {
      for (const m of rows) list.append(result(m as Result, names))
      return
    }
    const byTime = sort.value === 'time'
    rows.sort((a, b) =>
      byTime
        ? Date.parse(a.kickoff) - Date.parse(b.kickoff)
        : peak(b) - peak(a),
    )
    let previous = ''
    for (const m of rows) {
      const group = byTime
        ? date.format(new Date(m.kickoff))
        : bandOf(m)
          ? 'Favourites'
          : 'Uncertain matches'
      if (previous !== group) {
        const heading = el('h2', group, 'group')
        if (!byTime)
          heading.append(
            el(
              'span',
              bandOf(m)
                ? 'At least 50% for one outcome'
                : 'Every outcome is below 50%',
            ),
          )
        list.append(heading)
        previous = group
      }
      list.append(prediction(m, names))
    }
  }
  nav.forEach(
    (button) =>
      (button.onclick = () => {
        if (view === button.dataset.view) return
        view = button.dataset.view!
        nav.forEach((b) =>
          b.setAttribute('aria-current', b === button ? 'page' : 'false'),
        )
        search.value = league.value = band.value = ''
        dates()
        render()
      }),
  )
  day.onchange =
    band.onchange =
    league.onchange =
    sort.onchange =
    search.oninput =
      render
  dates()
  render()
  if (archive) return

  const warning = el('p', '', 'refresh-warning')
  warning.setAttribute('role', 'status')
  warning.hidden = true
  filters.before(warning)
  let busy = false
  async function refresh() {
    if (busy || document.hidden) return
    busy = true
    try {
      const remote = cloud ? await fetchCloud() : null
      const [nextData, nextBoard] = remote
        ? [remote.predictions, remote.scoreboard]
        : await Promise.all([get('predictions'), get('scoreboard')])
      const selectedDay = day.value
      data = nextData
      board = nextBoard
      saved = results = nextBoard.results
      generated = new Date(data.generated)
      dates()
      if (
        Array.from(day.options).some((option) => option.value === selectedDay)
      )
        day.value = selectedDay
      warning.hidden = true
    } catch {
      warning.textContent =
        'Showing the last available data. Reconnecting automatically…'
      warning.hidden = false
    } finally {
      busy = false
      render()
    }
  }
  if (cloud) void refresh()
  setInterval(refresh, 60000)
  document.addEventListener('visibilitychange', refresh)
}

async function get(path: string) {
  const response = await fetch('/api/' + path, {
    cache: 'no-store',
    signal: AbortSignal.timeout(15000),
  })
  if (!response.ok) throw new Error(path)
  return response.json()
}
const cloud = document.querySelector('#cloud')
async function fetchCloud() {
  const response = await fetch(
    'https://raw.githubusercontent.com/tony-nyagah/fixturecast/fixturecast-data/latest.json',
    {
      cache: 'no-store',
      signal: AbortSignal.timeout(15000),
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
    },
  )
  if (!response.ok) throw new Error('Feed unavailable')
  const feed = await response.json()
  if (
    !Array.isArray(feed.predictions?.matches) ||
    !Array.isArray(feed.scoreboard?.results)
  )
    throw new Error('Incomplete feed')
  return feed
}
const snapshot = document.querySelector('#snapshot')
if (cloud) {
  const initial = JSON.parse(cloud.textContent!)
  show(
    initial.predictions,
    initial.leagues,
    initial.scoreboard.results,
    false,
    initial.scoreboard,
  )
} else if (snapshot) {
  const { data, names, results } = JSON.parse(snapshot.textContent!)
  show(data, names, results, true)
} else {
  async function connect() {
    try {
      const [data, names, board] = await Promise.all([
        get('predictions'),
        get('leagues'),
        get('scoreboard').catch(() => null),
      ])
      show(data, names, board?.results ?? null, false, board)
    } catch {
      stamp.textContent =
        'Could not connect to the API. Retrying automatically…'
      setTimeout(connect, 15000)
    }
  }
  void connect()
}
