export interface Choice { text: string; branch?: string; next_scene?: string }
interface Entry {
  speaker?: string
  text?: string
  choices?: Choice[]
  branch?: string
  voice?: string
  sfx?: string
}
export interface Scene {
  id: string
  background: string
  sfx?: string
  end?: boolean
  dialogues: Entry[]
}
type Position = { scene: number; line: number; branch?: string }

export class Story {
  scenes: Scene[]
  history: Position[] = []
  position: Position = { scene: 0, line: 0 }

  constructor(scenes: Scene[]) { this.scenes = scenes }
  get scene() { return this.scenes[this.position.scene] }
  get entry() { return this.scene.dialogues[this.position.line] }

  back() {
    this.position = this.history.pop() ?? this.position
  }

  advance(index?: number): 'changed' | 'blocked' | 'ended' {
    const choices = this.entry.choices
    const choice = index === undefined ? undefined : choices?.[index]
    if (choices && !choice) return 'blocked'
    const next = { ...this.position }
    if (choice?.next_scene) {
      // Consecutive scenes share IDs. Jump to the first, then advance by position.
      next.scene = this.scenes.findIndex(s => s.id === choice.next_scene)
      next.line = 0
      next.branch = undefined
    } else {
      if (choice) next.branch = choice.branch
      const lines = this.scene.dialogues
      do { next.line++ }
      while (lines[next.line]?.branch && lines[next.line].branch !== next.branch)
      if (next.line >= lines.length) {
        if (this.scene.end || next.scene + 1 === this.scenes.length) return 'ended'
        next.scene++
        next.line = 0
        next.branch = undefined
      }
    }
    this.history.push(this.position)
    this.position = next
    return 'changed'
  }
}
