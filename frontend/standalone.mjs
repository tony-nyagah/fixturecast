// Inline the production assets and a fallback feed for browsers opened from disk.
import { readFileSync, writeFileSync } from 'node:fs'
const read = (path) => readFileSync(path, 'utf8')
const fallback = JSON.stringify(JSON.parse(read(process.argv[2]))).replaceAll(
  '<',
  '\\u003c',
)
const html = read('dist/index.html')
  .replace(
    /<link rel="stylesheet"[^>]*href="(\/assets\/[^"]+)"[^>]*>/,
    (_, path) => '<style>' + read('dist' + path) + '</style>',
  )
  .replace(
    /<script type="module"[^>]*src="(\/assets\/[^"]+)"[^>]*><\/script>/,
    (_, path) =>
      '<script type="application/json" id="cloud">' +
      fallback +
      '</script><script type="module">' +
      read('dist' + path) +
      '</script>',
  )
if (!html.includes('id="cloud"') || html.includes('href="/assets/'))
  throw Error('Could not inline build assets')
writeFileSync(process.argv[3], html)
