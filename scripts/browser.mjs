import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import scenes from '../src/story.json' with {type:'json'}
const browser = await chromium.launch({ channel:'chrome', args:['--enable-unsafe-swiftshader'] })
try {
  const host = await browser.newPage({viewport:{width:960,height:540}})
  host.setDefaultTimeout(15000)
  const errors = []
  host.on('pageerror', e => errors.push(e.message))
  host.on('response', r => { if (r.status() >= 400) errors.push(r.url()) })
  await host.addInitScript(()=>{
    window.sounds = []
    window.Audio = class extends Audio { constructor(){super();sounds.push(this)} }
  })
  const base = 'https://game.test/uploads/123/'
  if (!process.env.PREVIEW_URL) await host.route('**/*', route => {
    const url = route.request().url()
    if (!url.startsWith(base)) {
      errors.push(url)
      return route.abort()
    }
    const file = decodeURIComponent(new URL(url).pathname.slice(new URL(base).pathname.length))
    if (file.includes('..') || file.includes('\\')) return route.abort()
    return route.fulfill({ path: 'dist/' + file })
  })
  await host.setContent('<iframe style="position:fixed;inset:0;width:100%;height:100%;border:0" allow="autoplay; fullscreen"></iframe>')
  const page = host.frames()[1]
  await page.goto(process.env.PREVIEW_URL || base+'index.html')
  await page.waitForSelector('#play')
  const capture = async name => {
    await host.waitForTimeout(450)
    await host.screenshot({path:'.test/'+name+'.jpg'})
  }
  await capture('menu')
  for (const [width,height] of [[1480,774],[1605,772],[1920,1080],[740,360],[390,844]]) {
    await host.setViewportSize({width,height})
    const main = await page.locator('main').boundingBox()
    const buttons = page.locator('#menu button')
    assert.equal(await buttons.count(),2)
    for (const [i,y] of [0.2375,0.3275].entries()) {
      const box = await buttons.nth(i).boundingBox()
      assert.ok(Math.abs(box.x-main.x-main.width*.0225)<1)
      assert.ok(Math.abs(box.y-main.y-y*main.width)<1)
      assert.ok(Math.abs(box.width-main.width*.335)<1)
      assert.ok(Math.abs(box.height-main.width*.065)<1)
      await buttons.nth(i).hover()
      const art = await buttons.nth(i).locator('img').boundingBox()
      assert.ok(art.x>main.x && art.x+art.width<main.x+main.width)
      assert.ok(art.y>main.y && art.y+art.height<main.y+main.height)
    }
    if(width===1605 || width===740) await host.screenshot({path:'.test/menu-3.0.6-'+width+'.png'})
    if (width===1480) {
      await page.hover('#play')
      await host.screenshot({path:'.test/menu-reference.png',clip:{x:0,y:0,width:680,height:699}})
    }
  }
  await host.setViewportSize({width:960,height:540})
  assert.deepEqual(await page.evaluate(()=>[document.documentElement.lang,sounds[0].paused]),['ru',true])
  await page.click('#menu',{position:{x:4,y:4}})
  await page.waitForFunction(()=>sounds[0].currentTime > 0)
  await page.click('#play')
  await page.click('#line')
  await capture('scene')
  for (const [width,height] of [[960,540],[740,360],[390,844]]) {
    await host.setViewportSize({width,height})
    const clipped = await page.evaluate(lines=>{
      const span = document.querySelector('#line span')
      const frame = document.querySelector('#frame')
      const original = span.textContent
      const overflow = lines.filter(text=>{
        span.textContent = text
        return span.getBoundingClientRect().bottom > frame.getBoundingClientRect().bottom - 2
      })
      span.textContent = original
      return overflow.length
    },scenes.flatMap(s=>s.dialogues.map(l=>l.text).filter(Boolean)))
    console.log(width,'clipped lines',clipped)
    assert.equal(clipped,0)
  }
  await host.setViewportSize({width:960,height:540})
  await page.click('#settings')
  await capture('pause')
  assert.ok(await page.evaluate(()=>sounds.every(s=>s.paused)))
  await page.click('#resume')
  await page.waitForFunction(()=>!sounds[0].paused)
  for(let i=0;i<16;i++) await page.click('main:not([inert]) #next')
  await capture('choices')
  await page.click('#choices button')
  await page.waitForFunction(()=>sounds[1].currentTime > 0)
  await page.click('#back')
  await page.waitForSelector('#choices button')
  await page.click('#settings')
  await page.click('#home')
  await page.click('#credits')
  await page.waitForFunction(()=>document.querySelector('video').currentTime > 0)
  await page.click('#skip')
  await page.waitForSelector('#play')
  for (let route=0;route<3;route++) {
    await page.click('#play')
    await page.waitForSelector('#game')
    await page.evaluate(async route=>{
      const $ = selector=>document.querySelector(selector)
      let choice=0
      for(let step=0;step<220 && $('#film').hidden;step++) {
        while ($('main').inert) await new Promise(resolve=>requestAnimationFrame(resolve))
        if (!$('#film').hidden) break
        if ($('#choices').hidden) $('#next').click()
        else $('#choices').children[++choice===8 ? route : 0].click()
        await Promise.resolve()
      }
      if (choice!==8) throw Error('Missing choices')
    },route)
    await page.waitForSelector('#film')
    if(route===0){
      assert.match(await page.getAttribute('video','src'),/car_ending/)
      await page.click('#skip')
    }
    assert.match(await page.getAttribute('video','src'),/credits/)
    await page.evaluate(route=>{
      const video=document.querySelector('video')
      if (route===1) document.querySelector('#skip').click()
      video.dispatchEvent(new Event('ended'))
      video.dispatchEvent(new Event('ended'))
    },route)
    await page.waitForSelector('#play')
    assert.ok(await page.evaluate(()=>document.querySelector('video').paused))
    console.log('Ending',route+1,'passed')
  }
  assert.deepEqual(errors, [])
  console.log('Chrome smoke test passed')
} finally { await browser.close() }
