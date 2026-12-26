import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { parse } from 'yaml'

const story = parse(readFileSync('src/dialogues.yml','utf8'))
const files = new Set(readdirSync('public',{recursive:true}).map(f => f.replaceAll('\\','/')))
function check(file) {
  if (!files.has(file)) throw Error('Missing asset: '+file)
}
function audio(item) {
  for (const key of ['voice','sfx']) {
    if (!item[key]) continue
    item[key] = item[key].replace(/^(voices|sfx)_assets\//,'audio_ogg/').replace(/\.wav$/,'.ogg')
    check(item[key])
  }
}
for (const scene of story) {
  check(scene.background)
  audio(scene)
  for (const entry of scene.dialogues) {
    audio(entry)
    for (const choice of entry.choices ?? []) {
      if (choice.next_scene && !story.some(s => s.id === choice.next_scene)) throw Error(choice.next_scene)
    }
  }
}
for (const f of ['audio_ogg/menu_soundtrack.ogg','audio_ogg/game_soundtrack.ogg','credits.mp4','car_ending.mp4']) check(f)
writeFileSync('src/story.json',JSON.stringify(story,null,2)+'\n')
