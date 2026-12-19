import fs from 'node:fs'
import crypto from 'node:crypto'
const keys = fs.readdirSync('public', {recursive:true}).filter(k=>fs.statSync('public/'+k).isFile()).map(k=>k.replaceAll('\\','/')).sort()
const hashes = Object.fromEntries(keys.map(k=>[k,crypto.createHash('sha256').update(fs.readFileSync('public/'+k)).digest('hex')]))
fs.writeFileSync('reports/public-sha256.json',JSON.stringify(hashes,null,2))
