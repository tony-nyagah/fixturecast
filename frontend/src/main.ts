import 'bulma/css/bulma.min.css'
import './style.css'
import { shirt } from "./shirts"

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
  timeZone: 'Africa/Nairobi', weekday: 'short', day: 'numeric', month: 'short',
})
const time = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Africa/Nairobi', hour: '2-digit', minute: '2-digit',
})
const aliases: Record<string, string> = {
  'Man United': 'Manchester United', 'Man City': 'Manchester City',
  'Sociedad': 'Real Sociedad', 'Ath Bilbao': 'Athletic Bilbao', 'Ath Madrid': 'Atlético Madrid',
  'Ein Frankfurt': 'Eintracht Frankfurt', 'Inter': 'Inter Milan', 'Milan': 'AC Milan',
  "Nott'm Forest": 'Nottingham Forest', "M'gladbach": 'Mönchengladbach', 'Paris SG': 'Paris Saint-Germain',
}
const nameOf = (club: string) => aliases[club] ?? club
const peak = (m: Match) => Math.max(...m.probabilities)
const percent = (p: number) => (p * 100).toFixed(1) + '%'
const clean = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text = '', cls = '') {
  const node = document.createElement(tag)
  node.textContent = text
  node.className = cls
  return node
}

function row(m: Match, competition: string) {
  const teams = [nameOf(m.home), nameOf(m.away)]
  const best = peak(m)
  const index = m.probabilities.indexOf(best)
  const tied = m.probabilities.filter(p => percent(p) === percent(best)).length > 1
  const side = index === 0 ? 0 : 1
  const title = el('div', '', 'prediction')
  if (tied || index === 1) {
    title.append(el('strong', tied ? 'Too close to call' : 'Draw'), el('small', teams.join(' vs ')))
  } else {
    const pick = el('strong', teams[side])
    pick.append(el('span', ' to win'))
    title.append(pick, el('small', 'vs ' + teams[1 - side]))
  }
  const match = el('details')
  const summary = el('summary')
  const fixture = el('div', '', 'fixture')
  fixture.append(tied || index === 1 ? el('span', '=', 'equal') : shirt(side ? m.away : m.home), title)
  const chance = el('div', '', 'chance')
  const track = el('div', '', 'track')
  const fill = el('div')
  fill.style.width = percent(best)
  track.append(fill)
  chance.append(el('b', percent(best)), track)
  const when = el('div', '', 'when')
  const start = new Date(m.kickoff)
  when.append(el('b', date.format(start) + ' · ' + time.format(start)), el('small', competition))
  summary.append(fixture, chance, when, el('i'))
  const breakdown = el('div', '', 'breakdown')
  const labels = [teams[0] + ' win', 'Draw', teams[1] + ' win']
  labels.forEach((label, i) => {
    const item = el('div', '', i === index && !tied ? 'favoured' : '')
    item.append(el('span', label), el('b', percent(m.probabilities[i])))
    breakdown.append(item)
  })
  breakdown.append(el('small', teams[0] + ' host ' + teams[1] + '. A draw means both teams finish level.'))
  match.append(summary, breakdown)
  return match
}

function show(data: Forecast, names: Record<string, string>, archive = false) {
  const generated = new Date(data.generated)
  stamp.textContent = 'Generated ' + date.format(generated) + ' ' + generated.getFullYear()
    + ' · ' + time.format(generated) + ' EAT'
  for (const [id, name] of Object.entries(names)) league.add(new Option(name, id))
  const rows = data.matches.map(m => ({m, node: row(m, names[m.league])}))
  function render() {
    const query = clean(search.value)
    const matches = rows.filter(({m}) => (!league.value || league.value === m.league)
      && (archive || Date.parse(m.kickoff) > Date.now())
      && [m.home, m.away, nameOf(m.home), nameOf(m.away)].some(t => clean(t).includes(query)))
    matches.sort(({m:a}, {m:b}) => sort.value === 'top' ? peak(b) - peak(a) : Date.parse(a.kickoff) - Date.parse(b.kickoff))
    document.querySelector('#count')!.textContent = matches.length + (matches.length === 1 ? ' match' : ' matches')
    list.replaceChildren(...matches.map(r => r.node))
    if (!matches.length) {
      list.append(el('p', query ? 'No matching teams. Try another name or league.' : 'No matches available for this selection.'))
    }
  }
  league.onchange = sort.onchange = search.oninput = render
  render()
  if (!archive) {
    const times = data.matches.map(m => Date.parse(m.kickoff))
    let previous = Date.now()
    setInterval(() => {
      const now = Date.now()
      if (times.some(t => t > previous && t <= now)) render()
      previous = now
    }, 60000)
  }
}

async function get(path: string) {
  const result = await fetch('/api/' + path)
  if (!result.ok) throw new Error(path)
  return result.json()
}
const snapshot = document.querySelector('#snapshot')
if (snapshot) {
  const {data, names} = JSON.parse(snapshot.textContent!)
  show(data, names, true)
} else {
  Promise.all([get('predictions'), get('leagues')])
    .then(([data, names]) => show(data, names))
    .catch(() => { stamp.textContent = 'Could not load forecasts. Check the API and reload.' })
}
