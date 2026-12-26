import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Story } from '../src/story.ts'
import scenes from '../src/story.json' with { type: 'json' }

test('all 6,561 paths reach the intended ending and can be retraced', () => {
  const seen = new Set()
  const endings = ['final_brother','final_betray_brian','final_eat_donut']
  for (let route = 0; route < 3**8; route++) {
    const story = new Story(scenes)
    let choices = 0
    const path = []
    for (;;) {
      assert.ok(path.length < 210)
      const entry = story.entry
      seen.add(entry)
      path.push(entry)
      if (entry.branch) assert.equal(entry.branch,story.position.branch)
      if (entry.choices) {
        assert.equal(story.advance(), 'blocked')
        assert.equal(story.advance(Math.floor(route / 3**choices++) % 3), 'changed')
      } else if (story.advance() === 'ended') break
    }
    assert.equal(choices,8)
    assert.equal(story.scene.id,endings[Math.floor(route/3**7)])
    assert.ok(story.scene.end)
    while (path.length) {
      assert.equal(path.pop(),story.entry)
      story.back()
    }
  }
  assert.equal(seen.size,206)
})
