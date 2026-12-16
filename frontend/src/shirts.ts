// Illustrative club colours. These are not the kits for a specific match.
const designs: Record<string, string> = {
  'c91438 fff sleeves': 'Arsenal',
  '183c8c b01d43 stripes': 'Barcelona|Levante|Bologna|Genoa|Cagliari',
  'e22140 fff': 'Bayern Munich|Liverpool|Mainz|Freiburg|Man United|Monza|Nott\'m Forest|Union Berlin',
  '161829 1971dd stripes': 'Inter|Atalanta',
  '2066cf fff stripes': 'Brighton|Sociedad|Espanol|La Coruna|Alaves|Malaga',
  'fff 172336 stripes': 'Juventus|Newcastle|Udinese',
  'fff ce1f31 stripes': 'Ath Bilbao|Ath Madrid|Brentford|Sunderland',
  '171e26 d32236 stripes': 'Milan|Bournemouth',
  '171e26 df1638': 'Leverkusen|Ein Frankfurt',
  'fbd326 232732': 'Dortmund|Frosinone|Villarreal',
  'ffc528 c7152c stripes': 'Lecce',
  'fff 142741': 'Real Madrid|Leeds|Tottenham|Fulham|Valencia|Hamburg|Elversberg|Parma',
  'fff d82d38': 'Sevilla|Stuttgart|FC Koln|RB Leipzig|Vallecano|Augsburg',
  '164ec0 fff': 'Chelsea|Everton|Ipswich|Schalke 04|Como|Getafe|Hoffenheim',
  '78c8f5 fff': 'Man City|Coventry|Lazio|Celta|Napoli',
  '7d1b3b 88c7ef sleeves': 'Aston Villa',
  '881331 ffbe41': 'Roma|Torino',
  '00825b fff': 'Werder Bremen|Betis|Santander|Elche',
  '5834a5 fff': 'Fiorentina',
  '1554ab d52334 stripes': 'Crystal Palace',
  '131b20 179762 stripes': 'Sassuolo',
  'ec9917 192230 stripes': 'Hull',
}
const palette = new Map(Object.entries(designs).flatMap(([style, names]) =>
  names.split('|').map(name => [name, style] as const)))

export function shirt(team: string) {
  const [base, accent, style] = (palette.get(team) ?? '285454 fff').split(' ')
  const node = document.createElement('span')
  node.className = 'shirt'
  node.setAttribute('aria-hidden', 'true')
  const trim = style === 'stripes' ? 'M13 8h4v32h-4zM22 10h4v30h-4zM31 8h4v32h-4z'
    : style === 'sleeves' ? 'M12 7 4 12 1 23l9 3 3-6zm24 0 8 5 3 11-9 3-3-6z' : ''
  node.innerHTML = `<svg viewBox="0 0 48 48" fill="#${base}">
    <path d="M17 5Q24 11 31 5L44 11 47 23 38 26 36 21V42H12V21L10 26 1 23 4 11Z" stroke="#172824" stroke-opacity=".24"/>
    <path d="${trim}" fill="#${accent}"/>
    <path d="M17 5Q24 17 31 5M2 21l9 3m26 0 9-3" stroke="#${accent}" stroke-width="2" fill="none"/>
    <path d="M12 41h24M13 9l-1 12m23-12 1 12" stroke="#172824" opacity=".18"/>
    <path d="M28 15h5v4l-2.5 2-2.5-2Z" fill="#${accent}" stroke="#16272a" stroke-width=".5"/>
  </svg>`
  return node
}
