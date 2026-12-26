import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import scenes from '../src/story.json' with {type:'json'}
const browser = await chromium.launch({ channel:'chrome', args:['--enable-unsafe-swiftshader'] })
try {
  const page = await browser.newPage({viewport:{width:960,height:540}})
  page.setDefaultTimeout(10000)
  page.on('console',m=>{ if(['warning','error'].includes(m.type())) console.log(m.text().slice(0,200)) })
  page.on('pageerror',console.error)
  await page.addInitScript(()=>{
    window.events = []
    window.ads = []
    window.languageReads = 0
    window.handlers = {}
    window.YaGames = { init: async()=>({
      adv:{showFullscreenAdv({callbacks}){
        ads.push(callbacks)
        handlers.game_api_pause()
      }},
      environment:{i18n:{get lang(){window.languageReads++;return 'en'}}},
      features:{LoadingAPI:{ready:()=>events.push('ready')},GameplayAPI:{start:()=>events.push('start'),stop:()=>events.push('stop')}},
      on:(event,fn)=>handlers[event]=fn
    }) }
    window.sounds = []
    window.Audio = class extends Audio { constructor(){super();sounds.push(this)} }
  })
  if (!process.env.PREVIEW_URL) await page.route('http://127.0.0.1:4173/**', route => {
    const path = decodeURIComponent(new URL(route.request().url()).pathname)
    return route.fulfill({ path: 'dist' + (path === '/' ? '/index.html' : path) })
  })
  await page.goto(process.env.PREVIEW_URL || 'http://127.0.0.1:4173/')
  await page.waitForSelector('#play')
  const capture = async name => {
    await page.waitForTimeout(450)
    await page.screenshot({path:'.test/'+name+'.jpg'})
  }
  await capture('menu')
  for (const [width,height] of [[1480,774],[1605,772],[1920,1080],[740,360],[390,844]]) {
    await page.setViewportSize({width,height})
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
    if(width===1605 || width===740) await page.screenshot({path:'.test/menu-3.0.6-'+width+'.png'})
    if (width===1480) {
      await page.hover('#play')
      await page.screenshot({path:'.test/menu-reference.png',clip:{x:0,y:0,width:680,height:699}})
    }
  }
  await page.setViewportSize({width:960,height:540})
  assert.deepEqual(await page.evaluate(()=>[languageReads,document.documentElement.lang,sounds[0].paused]),[1,'ru',true])
  await page.click('#menu',{position:{x:4,y:4}})
  await page.waitForFunction(()=>sounds[0].currentTime > 0)
  await page.click('#play')
  await page.click('#line')
  await capture('scene')
  for (const [width,height] of [[960,540],[740,360],[390,844]]) {
    await page.setViewportSize({width,height})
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
  await page.setViewportSize({width:960,height:540})
  await page.click('#settings')
  await capture('pause')
  await page.click('#resume')
  await page.evaluate(()=>handlers.game_api_pause())
  assert.ok(await page.evaluate(()=>sounds.every(s=>s.paused)))
  await page.evaluate(()=>handlers.game_api_resume())
  assert.deepEqual(await page.evaluate(()=>events),['ready','start','stop','start','stop','start'])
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
  assert.equal(await page.evaluate(()=>ads.length),0)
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
    assert.equal(await page.evaluate(()=>ads.length),route)
    await page.evaluate(route=>{
      const video=document.querySelector('video')
      if (route===1) document.querySelector('#skip').click()
      video.dispatchEvent(new Event('ended'))
      video.dispatchEvent(new Event('ended'))
    },route)
    assert.equal(await page.evaluate(()=>ads.length),route+1)
    assert.ok(await page.evaluate(()=>sounds.every(s=>s.paused)&&document.querySelector('video').paused))
    await page.evaluate(route=>{
      if(route===2) ads[route].onError('simulated no fill')
      ads[route].onClose(route===0)
      handlers.game_api_resume()
    },route)
    await page.waitForSelector('#play')
    assert.equal(await page.evaluate(()=>ads.length),route+1)
    console.log('Ending',route+1,'passed')
  }
  console.log('Chrome smoke test passed')
} finally { await browser.close() }



