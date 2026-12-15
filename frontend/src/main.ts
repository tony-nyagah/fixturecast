import 'bulma/css/bulma.min.css'

const list = document.querySelector('#leagues')!
const status = document.querySelector('[role=status]')!
const retry = document.querySelector('button')!

async function loadLeagues() {
  retry.hidden = true
  status.textContent = 'Loading leagues…'
  try {
    const response = await fetch('/api/leagues')
    if (!response.ok) throw new Error(response.statusText)
    const leagues: Record<string, string> = await response.json()
    list.replaceChildren(...Object.values(leagues).map(name => {
      const item = document.createElement('li')
      item.className = 'tag is-medium is-primary is-light'
      item.textContent = name
      return item
    }))
    status.textContent = 'The fixture feed is not connected yet.'
  } catch {
    status.textContent = 'Could not load leagues. Check that the API is running.'
    retry.hidden = false
  }
}

retry.addEventListener('click', loadLeagues)
void loadLeagues()
