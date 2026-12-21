// Simulated players for the benchmark harness.
//
// Safety: this only ever connects to 127.0.0.1, the test server that the
// harness itself started inside the same CI runner. There is deliberately no
// option for another host. Pointing many fake clients at someone else's
// server is an attack, and this tool is not for that.
//
// Each bot is a plain protocol client: it logs in (offline mode), confirms
// teleports, acknowledges chunk batches like a real client and answers keep
// alives. The server decides where the bots are (the BenchProbe plugin
// teleports them), so runs are repeatable.
//
// usage: node bots.js --count 8 --port 25565 --version 1.21.11
'use strict'

const mc = require('minecraft-protocol')

const HOST = '127.0.0.1' // never change this, see the note above

function arg (name, def) {
  const i = process.argv.indexOf('--' + name)
  return i > 0 && process.argv[i + 1] !== undefined ? process.argv[i + 1] : def
}

const count = Math.max(1, Math.min(64, parseInt(arg('count', '4'), 10)))
const port = parseInt(arg('port', '25565'), 10)
const version = arg('version', '1.21.11')
const delay = parseInt(arg('delay', '600'), 10)

const bots = []
let stopping = false

function log (msg) {
  process.stdout.write(msg + '\n')
}

function start (i) {
  const name = 'bot' + String(i).padStart(2, '0')
  // A client render distance of 32 means the server's view-distance decides how many chunks are sent,
  // like a player with a high render distance setting.
  const client = mc.createClient({
    host: HOST, port, username: name, version, auth: 'offline', hideErrors: true, clientSettings: { viewDistance: 32 }
  })
  const bot = { name, client, chunks: 0, joined: false }
  bots[i] = bot

  client.on('login', () => {
    bot.joined = true
    log('BOT-JOINED ' + name)
  })
  client.on('position', (p) => {
    client.write('teleport_confirm', { teleportId: p.teleportId })
    if (!bot.loaded) {
      bot.loaded = true
      try { client.write('player_loaded', {}) } catch (e) { /* older protocol */ }
    }
  })
  client.on('chunk_batch_finished', (p) => {
    bot.chunks += p.batchSize || 0
    // Same answer a vanilla client gives when it keeps up: up to 25 chunks per tick.
    client.write('chunk_batch_received', { chunksPerTick: 25.0 })
  })
  client.on('update_health', (p) => {
    if (p.health <= 0) {
      client.write('client_command', { actionId: 0 })
    }
  })
  client.on('kick_disconnect', (p) => log('BOT-KICKED ' + name + ' ' + JSON.stringify(p.reason).slice(0, 200)))
  client.on('disconnect', (p) => log('BOT-KICKED ' + name + ' ' + JSON.stringify(p.reason).slice(0, 200)))
  client.on('error', (e) => log('BOT-ERROR ' + name + ' ' + e.message))
  client.on('end', () => {
    if (!stopping) log('BOT-LEFT ' + name)
  })
}

for (let i = 0; i < count; i++) {
  setTimeout(() => start(i), i * delay)
}

setInterval(() => {
  const joined = bots.filter(b => b && b.joined).length
  const chunks = bots.reduce((s, b) => s + (b ? b.chunks : 0), 0)
  log('BOT-STATS joined=' + joined + ' chunks=' + chunks)
}, 10000)

function shutdown () {
  stopping = true
  for (const b of bots) {
    if (b) b.client.end('bench done')
  }
  setTimeout(() => process.exit(0), 500)
}
process.on('SIGTERM', shutdown)
process.on('SIGINT', shutdown)
process.stdin.on('end', shutdown)
process.stdin.resume()
