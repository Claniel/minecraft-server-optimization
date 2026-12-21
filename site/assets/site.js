// Menu, search, copy buttons and table wrapping. No trackers, no network calls
// except the small search index on this site.
(function () {
  'use strict'
  const prefix = document.body.dataset.prefix || ''

  // Mobile menu
  const menu = document.querySelector('.menu')
  const sidebar = document.getElementById('sidebar')
  if (menu && sidebar) {
    menu.addEventListener('click', () => {
      const open = sidebar.classList.toggle('open')
      menu.setAttribute('aria-expanded', String(open))
    })
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && sidebar.classList.contains('open')) {
        sidebar.classList.remove('open')
        menu.setAttribute('aria-expanded', 'false')
        menu.focus()
      }
    })
  }

  // Wide tables scroll sideways instead of breaking the layout
  document.querySelectorAll('article table').forEach((t) => {
    if (t.parentElement.classList.contains('table-wrap')) return
    const wrap = document.createElement('div')
    wrap.className = 'table-wrap'
    t.parentNode.insertBefore(wrap, t)
    wrap.appendChild(t)
  })

  // Copy buttons on code blocks (also used by the config helper and the JVM calculator)
  function addCopyButton (pre) {
    const b = document.createElement('button')
    b.type = 'button'
    b.className = 'copy'
    b.textContent = 'Copy'
    b.addEventListener('click', async () => {
      const text = pre.querySelector('code') ? pre.querySelector('code').innerText : pre.innerText
      try {
        await navigator.clipboard.writeText(text)
        b.textContent = 'Copied'
      } catch (e) {
        b.textContent = 'Select and copy'
      }
      setTimeout(() => { b.textContent = 'Copy' }, 1600)
    })
    pre.appendChild(b)
  }
  window.addCopyButton = addCopyButton
  document.querySelectorAll('article pre').forEach(addCopyButton)

  // Search over page titles and headings
  const q = document.getElementById('q')
  const list = document.getElementById('results')
  let index = null
  let sel = -1
  async function load () {
    if (index) return index
    try {
      const r = await fetch(prefix + '/assets/search.json')
      index = await r.json()
    } catch (e) {
      index = []
    }
    return index
  }
  function slugify (s) {
    return s.toLowerCase().replace(/[^\w\s-]/g, '').trim().replace(/[\s]+/g, '-')
  }
  function render (items) {
    list.innerHTML = ''
    sel = -1
    if (!items.length) {
      const li = document.createElement('li')
      li.className = 'empty'
      li.textContent = 'Nothing found. Try a setting name like view-distance.'
      list.appendChild(li)
    }
    items.slice(0, 10).forEach((it) => {
      const li = document.createElement('li')
      const a = document.createElement('a')
      a.href = it.href
      a.textContent = it.label
      const small = document.createElement('small')
      small.textContent = it.page
      a.appendChild(small)
      li.appendChild(a)
      list.appendChild(li)
    })
    list.hidden = false
  }
  async function search () {
    const term = q.value.trim().toLowerCase()
    if (term.length < 2) { list.hidden = true; return }
    const words = term.split(/\s+/)
    const data = await load()
    const hits = []
    data.forEach((p) => {
      const pageText = (p.t + ' ' + p.d).toLowerCase()
      if (words.every((w) => pageText.includes(w))) hits.push({ score: 3, label: p.t, page: p.d.slice(0, 80), href: p.u })
      p.h.forEach((h) => {
        if (words.every((w) => h.toLowerCase().includes(w))) {
          hits.push({ score: 2, label: h, page: p.t, href: p.u + '#' + slugify(h) })
        }
      })
    })
    hits.sort((a, b) => b.score - a.score)
    render(hits)
  }
  if (q && list) {
    q.addEventListener('input', search)
    q.addEventListener('focus', load)
    q.addEventListener('keydown', (e) => {
      const links = list.querySelectorAll('a')
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault()
        if (!links.length) return
        sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length
        links.forEach((l, i) => l.setAttribute('aria-selected', String(i === sel)))
      } else if (e.key === 'Enter' && links.length) {
        e.preventDefault()
        window.location.href = links[Math.max(sel, 0)].href
      } else if (e.key === 'Escape') {
        list.hidden = true
      }
    })
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.search')) list.hidden = true
    })
    document.addEventListener('keydown', (e) => {
      if (e.key === '/' && document.activeElement.tagName !== 'INPUT' && document.activeElement.tagName !== 'TEXTAREA') {
        e.preventDefault()
        q.focus()
      }
    })
  }

  // Highlight the current section in "On this page"
  const tocLinks = document.querySelectorAll('.toc a')
  if (tocLinks.length && 'IntersectionObserver' in window) {
    const map = new Map()
    tocLinks.forEach((a) => {
      const el = document.getElementById(decodeURIComponent(a.hash.slice(1)))
      if (el) map.set(el, a)
    })
    const obs = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) {
          tocLinks.forEach((l) => l.classList.remove('here'))
          map.get(en.target).classList.add('here')
        }
      })
    }, { rootMargin: '0px 0px -70% 0px' })
    map.forEach((_, el) => obs.observe(el))
  }
})()
