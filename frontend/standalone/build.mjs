// Run from frontend with: node standalone/build.mjs
import {build} from 'vite'
import vue from '@vitejs/plugin-vue'
import {writeFile, mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
const path = rel => fileURLToPath(new URL(rel, import.meta.url))
const result = await build({
  configFile:false,root:path('../'),plugins:[vue()],
  define:{'process.env.NODE_ENV':'"production"'},
  build:{write:false,lib:{entry:path('main.js'),formats:['iife'],name:'KnowCheck',fileName:'demo',cssFileName:'demo'},cssCodeSplit:false}
})
const files = [result].flat().flatMap(b=>b.output)
const js = files.find(f=>f.type==='chunk').code.replaceAll('</script', '<\\/script')
const css = files.find(f=>f.fileName.endsWith('.css')).source
const html = `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'">
<title>真懂了吗？ · KnowCheck 独立演示</title><style>${css}</style></head>
<body><div id="app"></div><noscript>请在启用 JavaScript 的浏览器中打开本文件。</noscript><script>${js}</script></body></html>`
await mkdir(path('../../docs/preview/'),{recursive:true})
await writeFile(path('../../docs/preview/KnowCheck-Demo.html'),html)
