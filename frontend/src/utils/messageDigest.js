// 长回复折叠 / 缩略：把一段很长的旁白压成几条要点，供对话者快速扫读
export const FOLD_MIN_LEN = 180 // 少于这个字数不提供折叠按钮
export const AUTO_FOLD_LEN = 460 // 超过这个字数，生成完成后自动折叠为缩略

// 去掉 Markdown 记号和空白后的纯文字，长度用来衡量「长不长」
export function plainOf(content) {
  return String(content || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/[*_`>#~|]/g, '')
    .replace(/\s+/g, '')
    .trim()
}

export function canFold(content) {
  return plainOf(content).length >= FOLD_MIN_LEN
}

function clip(text, max = 34) {
  const t = text.replace(/[*_`]/g, '').trim()
  if (t.length <= max) return t
  return t.slice(0, max - 1).replace(/[，、；：,;:\s]+$/, '') + '…'
}

// 抽取要点：名台词「…」> 旁白标签【…】> 内心吐槽（…）> 叙述首句；选项菜单不参与
export function digestOf(content, max = 4) {
  const raw = String(content || '').replace(/\r/g, '')
  const blocks = raw.split(/\n+/).map(s => s.trim()).filter(Boolean)
  const picked = []
  const countByKind = { quote: 0, label: 0, inner: 0, text: 0 }
  const quota = { quote: 2, label: 2, inner: 1, text: 2 }
  const perBlock = new Map()

  blocks.forEach((block, bi) => {
    const clean = block
      .replace(/^[#>\s]+/, '')
      .replace(/^\s*(?:[-*+]|\d+[.、)）])\s+/, '')
    // 选项 / 菜单 / 询问句：属于要玩家回答的东西，不算剧情要点
    if (/^\s*(?:\d+[.、)）]|[①-⑩]|[-*•])\s*/.test(block)) return
    if (/^(?:请选择|你打算|你要|是否|选项)/.test(clean)) return

    // 整段念白「…」/ 整段内心吐槽（…）不按句号拆开，整段算一条
    const wholeRoar = /^「[\s\S]*」[。！？!?…]*$/.test(clean)
    const wholeInner = /^（[\s\S]*）[。！？!?…]*$/.test(clean)
    const units = (wholeRoar || wholeInner)
      ? [clean]
      : (clean.match(/[^。！？!?…]+[。！？!?…]*/g) || [clean])

    units.forEach((rawUnit, si) => {
      const t = rawUnit.replace(/[*_`]/g, '').trim()
      const plain = plainOf(t)
      if (plain.length < 8) return

      let kind = 'text'
      let score = 1
      if (wholeRoar || /^「[^」]+」/.test(t) && plain.length >= 8 && /」[。！？!?…]*$/.test(t)) {
        kind = 'quote'
        score = 10
      } else if (/^【[^】]+】/.test(t)) {
        kind = 'label'
        score = 8
      } else if (wholeInner || /^（[^）]+）/.test(t)) {
        kind = 'inner'
        score = 6
      }
      if (kind === 'text' && si === 0) score += 1.2 // 叙述段的首句信息量最大
      if (kind === 'text' && bi === 0) score += 0.4

      picked.push({ t, plain, kind, score, bi, si })
    })
  })

  picked.sort((a, b) => b.score - a.score || a.bi - b.bi || a.si - b.si)

  const chosen = []
  for (const c of picked) {
    if (chosen.length >= max) break
    const used = perBlock.get(c.bi) || 0
    if (used >= 2) continue
    if (countByKind[c.kind] >= quota[c.kind]) continue
    const line = clip(c.t)
    if (chosen.some(x => x.line === line)) continue
    chosen.push({ ...c, line })
    perBlock.set(c.bi, used + 1)
    countByKind[c.kind] += 1
  }
  // 配额太紧导致条数不够，就放宽补齐
  if (chosen.length < Math.min(max, 2)) {
    for (const c of picked) {
      if (chosen.length >= max) break
      const line = clip(c.t)
      if (chosen.some(x => x.line === line)) continue
      chosen.push({ ...c, line })
    }
  }
  chosen.sort((a, b) => a.bi - b.bi || a.si - b.si)

  return {
    chars: plainOf(raw).length,
    paragraphs: blocks.length,
    bullets: chosen.map(p => p.line)
  }
}


// 文末的行动选项：引导语（「你可以：」「请选择」等）之后的编号条目
// 每条同时给出短标题（胶囊上显示）与完整正文（点击后直接作为玩家行动发出）
const CHOICE_MARKER = /^(?:你可以|你可以选择|请选择|请做出选择|你打算|你要|你的选择|接下来|行动选项|如何行动|现在，?你|轮到你)/
const NUMBERED_LINE = /^\s*(?:[-*]\s*)?(\d{1,2})[.、)）]\s+(.+?)\s*$/
// 这一类不是具体行动，点它应该让玩家自己写，而不是替玩家落笔
const FREE_CHOICE = /^(?:自由行动|自由发挥|自定义|自行行动|其他|任意行动)/

function cleanChoiceBody(raw) {
  return raw
    .replace(/[*_`]/g, '')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/^[「『](.+?)[」』](——|—)/, '$1$2')
    .trim()
}

export function choicesOf(content, limit = 4) {
  const lines = String(content || '').replace(/\r/g, '').split('\n').map(l => l.trim()).filter(Boolean)
  let start = -1
  for (let i = lines.length - 1; i >= 0; i--) {
    if (CHOICE_MARKER.test(lines[i]) && lines[i].length <= 24) { start = i; break }
  }
  let candidates = []
  if (start >= 0) {
    candidates = lines.slice(start + 1)
  } else {
    // 没有引导语：只认文末连续的编号块（至少两条）
    let j = lines.length - 1
    while (j >= 0 && !NUMBERED_LINE.test(lines[j])) j--
    const tail = []
    while (j >= 0 && NUMBERED_LINE.test(lines[j])) {
      tail.unshift(lines[j])
      j--
    }
    if (tail.length >= 2) candidates = tail
  }

  const opts = []
  const seen = new Set()
  for (const line of candidates) {
    const m = line.match(NUMBERED_LINE)
    if (!m) continue
    const body = cleanChoiceBody(m[2])
    if (plainOf(body).length < 2) continue
    let title = body.split(/——|—|：|:|。|（|\(/)[0].replace(/^[「『]|[」』]$/g, '').trim()
    if (!title) continue
    if (title.length > 16) title = title.slice(0, 15) + '…'
    if (seen.has(title)) continue
    seen.add(title)
    // 正文过长时截到 160 字，避免一条行动把输入记录撑爆；正常选项都在 100 字内
    const text = body.length > 160 ? body.slice(0, 159).replace(/[，、；：,;:\s]+$/, '') + '…' : body
    opts.push({ n: opts.length + 1, title, text, free: FREE_CHOICE.test(title) })
    if (opts.length >= limit) break
  }
  return opts
}

// 兼容旧调用：只要标题字符串数组
export function optionsOf(content, limit = 4) {
  return choicesOf(content, limit).map(o => o.title)
}
