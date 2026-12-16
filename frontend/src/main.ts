import 'bulma/css/bulma.min.css'
import './style.css'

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
const league = document.querySelector<HTMLSelectElement>('#league')!
const sort = document.querySelector<HTMLSelectElement>('#sort')!
const list = document.querySelector('#matches')!
const stamp = document.querySelector('#stamp')!
const time = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Africa/Nairobi', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
})
const peak = (m: Match) => Math.max(...m.probabilities)

function element(tag: string, text: string) {
  const node = document.createElement(tag)
  node.textContent = text
  return node
}

function show(data: Forecast, names: Record<string, string>) {
  stamp.textContent = data.model + ' · Generated ' + time.format(new Date(data.generated)) + ' EAT'
  for (const [id, name] of Object.entries(names)) league.add(new Option(name, id))
  function render() {
    const matches = data.matches.filter(m => (!league.value || league.value === m.league)
      && Date.parse(m.kickoff) > Date.now())
    if (sort.value) matches.sort((a, b) => peak(b) - peak(a))
    document.querySelector('#count')!.textContent = matches.length + ' matches'
    list.replaceChildren()
    if (!matches.length) list.append(element('p', 'No upcoming matches in this snapshot for this selection.'))
    for (const m of matches) {
      const row = document.createElement('article')
      const title = document.createElement('div')
      title.append(element('small', time.format(new Date(m.kickoff)) + ' · ' + names[m.league]),
        element('h2', m.home + ' vs ' + m.away))
      row.append(title)
      m.probabilities.forEach((p, i) => {
        const cell = document.createElement('div')
        cell.append(element('small', ['Home', 'Draw', 'Away'][i]), element('b', (100 * p).toFixed(1) + '%'))
        if (p === peak(m)) cell.className = 'pick'
        row.append(cell)
      })
      list.append(row)
    }
  }
  league.onchange = sort.onchange = render
  render()
  setInterval(render, 60000)
}

async function get(path: string) {
  const result = await fetch('/api/' + path)
  if (!result.ok) throw new Error(path)
  return result.json()
}
Promise.all([get('predictions'), get('leagues')])
  .then(([data, names]) => show(data, names))
  .catch(() => { stamp.textContent = 'Could not load forecasts. Check the API and reload.' })
