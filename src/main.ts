import { Application, Assets, Sprite, type Texture } from 'pixi.js'
import { Story } from './story'
import scenes from './story.json'
import { connect, showEndingAd } from './platform'
import './style.css'

const get = <T extends HTMLElement = HTMLElement>(q: string) => document.querySelector<T>(q)!
const app = new Application()
const background = new Sprite()
const status = get('#status')
const video = get<HTMLVideoElement>('video')
const volume = get<HTMLInputElement>('input')
const music = new Audio()
const voice = new Audio()
const effect = new Audio()
const channels = [music, voice, effect, video]
music.loop = true
let story = new Story(scenes)
let sdk: Awaited<ReturnType<typeof connect>>
type Screen = 'menu' | 'game' | 'pause' | 'film'
let screen: Screen = 'menu'
let platformPaused = false
let playing = false
let loading = true
let currentImage = ''
let frame = 0
let letters = 0
let elapsed = 0
let lastTime = 0
type Film = 'car' | 'endingCredits' | 'menuCredits'
let currentFilm: Film = 'menuCredits'
let interacted = false
const suspended = () => platformPaused || document.hidden
const active = () => !suspended() && screen !== 'pause' && !loading

function updateVolume() {
  const level = Number(volume.value) / 100
  for (const channel of channels) channel.volume = channel === music ? level * .15 : level
}
function play(channel: HTMLMediaElement) {
  // The game iframe loads behind Yandex's Play now overlay.
  if (channel === music && screen === 'menu' && !interacted) return
  channel.play().catch(error => {
    if (error.name !== 'AbortError') console.warn('Playback unavailable', error)
  })
}
function stop(channel: HTMLMediaElement) {
  channel.pause()
  channel.removeAttribute('src')
  channel.load()
}
function sound(channel: HTMLAudioElement, path?: string) {
  if (!path) return stop(channel)
  channel.src = './' + path
  if (active()) play(channel)
}
function sync() {
  const game = active() && screen === 'game'
  if (game !== playing) {
    playing = game
    if (playing) sdk?.features.GameplayAPI?.start()
    else sdk?.features.GameplayAPI?.stop()
  }
  for (const channel of channels) {
    if (!active()) channel.pause()
    else if (channel.getAttribute('src') && channel.paused && !channel.ended) play(channel)
  }
  lastTime = performance.now()
  cancelAnimationFrame(frame)
  if (game) type()
  document.querySelector('main')!.inert = suspended() || loading
}
function show(next: Screen) {
  screen = next
  for (const section of document.querySelectorAll('section')) section.hidden = section.id !== next
  status.hidden = true
  loading = false
  sync()
}
async function setImage(path: string) {
  if (currentImage === path) return
  loading = true
  get('main').inert = true
  const previous = currentImage
  const texture = await Assets.load<Texture>('./' + path)
  background.texture = texture
  background.width = 1920
  background.height = 1080
  app.render()
  currentImage = path
  if (previous) void Assets.unload('./' + previous)
  app.canvas.animate([{opacity:.25},{opacity:1}], {duration:280})
}
async function menu() {
  channels.forEach(stop)
  await setImage('menu_assets/menu_bg.png')
  sound(music, 'audio_ogg/menu_soundtrack.ogg')
  show('menu')
}
function type() {
  const text = story.entry.text ?? ''
  if (letters >= text.length) return
  const now = performance.now()
  elapsed += now - lastTime
  lastTime = now
  letters = Math.min(text.length, Math.floor(elapsed / 50))
  get('#line span').textContent = text.slice(0, letters)
  if (letters < text.length) frame = requestAnimationFrame(type)
}
async function renderLine(newScene: boolean) {
  cancelAnimationFrame(frame)
  stop(voice)
  stop(effect)
  await setImage(story.scene.background)
  const { speaker, choices, sfx, voice: speech } = story.entry
  get('#line').hidden = !!choices
  get('#choices').hidden = !choices
  get('#frame').classList.toggle('choosing', !!choices)
  get('#next').hidden = !!choices
  get<HTMLButtonElement>('#back').disabled = !story.history.length
  get('#choices').replaceChildren(...(choices ?? []).map((choice,i) => {
    const button = document.createElement('button')
    button.textContent = choice.text
    button.onclick = () => move(i)
    return button
  }))
  get('#line strong').textContent = speaker ?? 'Декстер Морган'
  get('#line span').textContent = ''
  letters = elapsed = 0
  sound(voice, speech)
  sound(effect, sfx ?? (newScene ? story.scene.sfx : undefined))
  show('game')
}
function move(choice?: number, back = false) {
  if (!active() || screen !== 'game') return
  const previous = story.position.scene
  if (back) {
    if (!story.history.length) return
    story.back()
  } else {
    const result = story.advance(choice)
    if (result === 'blocked') return
    if (result === 'ended') return film(story.scene.id === 'final_brother' ? 'car' : 'endingCredits')
  }
  renderLine(previous !== story.position.scene).catch(fail)
}
function film(kind: Film) {
  channels.forEach(stop)
  currentFilm = kind
  video.src = kind === 'car' ? './car_ending.mp4' : './credits.mp4'
  show('film')
}
async function skip() {
  if (screen !== 'film' || !active()) return
  if (currentFilm === 'car') return film('endingCredits')
  // Lock both the skip button and the ended event before the SDK can pause us.
  loading = true
  sync()
  get('#skip').hidden = true
  if (currentFilm === 'endingCredits') await showEndingAd(sdk)
  await menu().catch(fail)
  get('#skip').hidden = false
}
function pause() {
  if (loading || suspended()) return
  if (screen === 'game') show('pause')
  else if (screen === 'pause') show('game')
}
function fail(error: unknown) {
  console.error(error)
  loading = true
  sync()
  status.textContent = 'Ошибка загрузки. Обновите страницу.'
  status.hidden = false
}
get('#play').onclick = () => {
  story = new Story(scenes)
  sound(music, 'audio_ogg/game_soundtrack.ogg')
  renderLine(true).catch(fail)
}
get('#credits').onclick = () => film('menuCredits')
get('#skip').onclick = video.onended = skip
video.onclick = () => { if (video.paused && active()) play(video) }
get('#home').onclick = () => menu().catch(fail)
get('#settings').onclick = get('#resume').onclick = pause
get('#back').onclick = () => move(undefined, true)
get('#next').onclick = () => move()
get('#line').onclick = () => {
  const text = story.entry.text ?? ''
  if (letters >= text.length) return move()
  letters = text.length
  get('#line span').textContent = text
}
volume.oninput = updateVolume
document.oncontextmenu = e => e.preventDefault()
document.onvisibilitychange = sync
function unlockMenuAudio() {
  interacted = true
  if (screen === 'menu' && active() && music.paused) play(music)
}
document.addEventListener('pointerup', unlockMenuAudio)
document.addEventListener('keydown', unlockMenuAudio)
document.onkeydown = e => {
  if (loading || suspended() || e.repeat) return
  if (e.key === 'Escape') return screen === 'film' ? skip() : pause()
  if (screen !== 'game') return
  if (e.key === 'ArrowLeft') move(undefined, true)
  if (e.key === 'ArrowRight') move()
  if (/^[123]$/.test(e.key) && story.entry.choices) move(Number(e.key)-1)
  if (e.key === ' ' && !story.entry.choices) {
    e.preventDefault()
    get('#line').click()
  }
}

async function start() {
  updateVolume()
  const platform = connect(value => { platformPaused = value; sync() })
  await app.init({width:1920,height:1080,autoStart:false, preference:'webgl'})
  get('main').prepend(app.canvas)
  app.stage.addChild(background)
  const [platformSdk] = await Promise.all([
    platform, document.fonts.load('36px Caslon'), document.fonts.load('48px Ride'),
    ...Array.from(document.images, img => img.decode())
  ])
  sdk = platformSdk
  await menu()
  sdk?.features.LoadingAPI.ready()
}
start().catch(fail)
