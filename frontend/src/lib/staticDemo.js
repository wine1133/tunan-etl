import snapshot from './staticSnapshot.json'

const STATE_KEY = 'tunan-static-demo-state-v2'
const USER_KEY = 'xm-user'
const CJK_RE = /[\u4e00-\u9fff]+/g
const WORD_RE = /[a-zA-Z0-9_]+/g

function bodyOf(options = {}) {
  if (!options.body) return {}
  if (typeof options.body === 'string') {
    try { return JSON.parse(options.body) } catch { return {} }
  }
  return options.body
}

function nowIso() {
  return new Date().toISOString()
}

function freshState() {
  return {
    custom_docs: [],
    custom_details: {},
    deleted_doc_ids: [],
    qa_sessions: [],
    custom_tasks: [],
    custom_users: [],
    next_doc_id: 1000,
    next_session_id: 1,
    next_task_id: 1000,
  }
}

let state = null

function loadState() {
  if (state) return state
  try {
    const saved = JSON.parse(localStorage.getItem(STATE_KEY) || 'null')
    state = saved && typeof saved === 'object' ? { ...freshState(), ...saved } : freshState()
  } catch {
    state = freshState()
  }
  return state
}

function saveState() {
  localStorage.setItem(STATE_KEY, JSON.stringify(state))
}

function clone(value) {
  return JSON.parse(JSON.stringify(value))
}

function tokenize(text = '') {
  const lower = String(text).toLowerCase()
  const tokens = []
  for (const chunk of lower.match(CJK_RE) || []) {
    if (chunk.length === 1) tokens.push(chunk)
    else {
      for (let i = 0; i < chunk.length - 1; i += 1) tokens.push(chunk.slice(i, i + 2))
      if (chunk.length >= 3) for (let i = 0; i < chunk.length - 2; i += 1) tokens.push(chunk.slice(i, i + 3))
    }
  }
  tokens.push(...(lower.match(WORD_RE) || []))
  return tokens
}

function currentUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || '{}')
  } catch {
    return {}
  }
}

function visibleDocs() {
  const deleted = new Set(loadState().deleted_doc_ids.map(String))
  return [...snapshot.documents, ...state.custom_docs].filter((doc) => !deleted.has(String(doc.id)))
}

function detailFor(id) {
  const key = String(id)
  if (state.deleted_doc_ids.map(String).includes(key)) return null
  return state.custom_details[key] || snapshot.document_details[key] || null
}

function allChunks() {
  const chunks = []
  for (const doc of visibleDocs()) {
    const detail = detailFor(doc.id)
    if (!detail) continue
    const pageByElement = new Map((detail.elements || []).map((el) => [String(el.id), el.page_no || 1]))
    for (const chunk of detail.chunks || []) {
      chunks.push({
        id: chunk.id,
        document_id: doc.id,
        document_name: doc.name,
        title: chunk.title || '正文',
        content: chunk.content || '',
        page_no: pageByElement.get(String(chunk.element_id)) || 1,
        chunk_type: chunk.chunk_type || 'text',
      })
    }
  }
  return chunks
}

function scoreText(question, text) {
  const q = new Set(tokenize(question))
  const t = new Set(tokenize(text))
  let overlap = 0
  for (const token of q) if (t.has(token)) overlap += token.length >= 2 ? 1 : 0.3
  const clean = question.replace(/[？?，,。.!！；;\s]/g, '')
  let phrase = 0
  for (let i = 0; i < clean.length - 1; i += 1) if (text.includes(clean.slice(i, i + 2))) phrase += 0.2
  return overlap / Math.max(1, q.size) + phrase
}

function retrieve(question, limit = 5) {
  const chunks = allChunks()
  const scored = chunks.map((chunk) => ({
    ...chunk,
    score: Math.min(0.98, 0.25 + scoreText(question, `${chunk.document_name} ${chunk.title} ${chunk.content}`) * 0.32),
  })).sort((a, b) => b.score - a.score)
  const picked = []
  const perDoc = {}
  for (const item of scored) {
    if ((perDoc[item.document_id] || 0) >= 2 && picked.length < limit) continue
    picked.push(item)
    perDoc[item.document_id] = (perDoc[item.document_id] || 0) + 1
    if (picked.length >= limit) break
  }
  for (const item of scored) {
    if (picked.length >= limit) break
    if (!picked.includes(item)) picked.push(item)
  }
  return picked.map((item, index) => ({ ...item, code: `E${index + 1}`, score: Number(item.score.toFixed(3)) }))
}

function graphNodes() {
  return snapshot.graph.nodes || []
}

function graphLinks() {
  return snapshot.graph.links || []
}

function nodeMap() {
  return new Map(graphNodes().map((node) => [String(node.id), node]))
}

function relatedRelations(question, limit = 5) {
  const nodes = graphNodes()
  const matchedIds = new Set(nodes.filter((node) => question.includes(node.name) || node.name.includes(question)).map((node) => String(node.id)))
  if (!matchedIds.size) {
    const qTokens = new Set(tokenize(question))
    for (const node of nodes) {
      let overlap = 0
      for (const token of tokenize(node.name)) if (qTokens.has(token)) overlap += 1
      if (overlap >= 2) matchedIds.add(String(node.id))
    }
  }
  const nMap = nodeMap()
  return graphLinks().filter((link) => matchedIds.has(String(link.source)) || matchedIds.has(String(link.target))).slice(0, limit).map((link) => ({
    id: link.id,
    source: nMap.get(String(link.source))?.name || '实体',
    target: nMap.get(String(link.target))?.name || '实体',
    relation_type: link.type,
    evidence: link.evidence,
    confidence: link.confidence,
  }))
}

function extractAnswer(question, refs, relations) {
  if (!refs.length) return '当前内置资料中没有检索到足够证据。你可以换一种更具体的问法，或上传新的资料。'
  const qTokens = new Set(tokenize(question))
  const sentences = []
  for (const ref of refs) {
    for (const sentence of (ref.content || '').split(/[。！？；;\n]+/).map((item) => item.trim()).filter(Boolean)) {
      const tokens = new Set(tokenize(sentence))
      let overlap = 0
      for (const token of qTokens) if (tokens.has(token)) overlap += 1
      sentences.push({ text: sentence, overlap, score: ref.score, code: ref.code })
    }
  }
  sentences.sort((a, b) => (b.overlap * 2 + b.score) - (a.overlap * 2 + a.score))
  const chosen = []
  const seen = new Set()
  for (const item of sentences) {
    if (seen.has(item.text)) continue
    seen.add(item.text)
    chosen.push(item)
    if (chosen.length >= 3) break
  }
  const lines = chosen.map((item) => `- ${item.text.replace(/\|/g, ' ')} [${item.code}]`)
  let answer = `**结论：** ${chosen[0]?.text || '请参考下列证据'} [${chosen[0]?.code || refs[0].code}]\n\n**依据：**\n${lines.join('\n')}`
  if (relations.length) {
    const rel = relations.slice(0, 2).map((item) => `“${item.source} → ${item.target}（${item.relation_type}）”`).join('、')
    answer += `\n\n**关系线索：** 图谱中存在 ${rel}，可作为继续排查的顺序参考。`
  }
  answer += '\n\n> 当前为 GitHub Pages 静态演示：回答由浏览器在本地检索内置资料生成。'
  return answer
}

function makeResearchReport(task, refs, relations) {
  const findings = refs.slice(0, 5).map((item) => `- **${item.document_name} · ${item.title}**：${item.content.replace(/\s+/g, ' ').slice(0, 170)}… [${item.code}]`).join('\n')
  const relationLines = relations.slice(0, 5).map((item) => `- **${item.source} → ${item.target}**：${item.relation_type}。${item.evidence.slice(0, 110)}`).join('\n')
  return `# ${task.title}\n\n## 执行摘要\n\n围绕“${task.question}”，静态演示 Agent 在内置资料中检索了 ${refs.length} 条证据，并沿知识图谱展开 ${relations.length} 条关系线索。以下结论均可通过 E 编号回查原文。\n\n## 关键发现\n\n${findings || '- 当前资料证据不足。'}\n\n## 关系与机制线索\n\n${relationLines || '- 本次未命中稳定关系线索。'}\n\n## 行动建议\n\n1. 先核对证据中的设备型号、工况和适用阈值。\n2. 涉及停机、断电、带压或旋转部件的操作，执行现场安全规程。\n3. 将报告与点检记录、报警记录交叉核验后再做维修或采购决定。\n\n## 证据边界\n\n本报告由 GitHub Pages 静态演示版在浏览器本地生成，不替代厂家最终文件、现场检测结论和安全负责人审批。\n\n## 参考资料\n\n${refs.map((item) => `- [${item.code}] 《${item.document_name}》第 ${item.page_no} 页 · ${item.title}`).join('\n')}`
}

function makeEvent(id, type, title, detail, createdAt) {
  return { id, task_id: 0, event_type: type, title, detail, created_at: createdAt }
}

function advanceTask(task) {
  const elapsed = (Date.now() - Number(task._created_ms || Date.now())) / 1000
  const created = task.created_at || nowIso()
  if (!task._refs) {
    task._refs = retrieve(task.question, 6)
    task._relations = relatedRelations(task.question, 6)
  }
  const events = task.events || []
  const pushEvent = (key, type, title, detail) => {
    if (!events.some((item) => item._key === key)) {
      events.push({ ...makeEvent(events.length + 1, type, title, detail, nowIso()), _key: key })
    }
  }
  pushEvent('plan', 'plan', '已冻结研究范围与 Skill', `${task.skill_name || '证据链核验'}：使用内置资料与本地图谱`)
  task.events = events
  task.evidence = task.evidence || []
  if (elapsed >= 0.7) {
    pushEvent('evidence', 'evidence', '证据已登记', `召回 ${task._refs.length} 条证据，生成 E 编号`)
    if (!task.evidence.length) {
      task.evidence = task._refs.map((item, index) => ({ id: index + 1, code: item.code, title: item.title, quote: item.content, page_no: item.page_no }))
    }
  }
  if (elapsed >= 1.8) {
    pushEvent('graph', 'graph', '图谱关系已核验', `命中 ${task._relations.length} 条可回查关系`)
  }
  if (elapsed >= 3.0) {
    pushEvent('validated', 'validated', '引用与支撑关系校验完成', '所有引用均能在内置证据台账中回查')
    task.status = '已完成'
    task.progress = 100
    task.report_md = makeResearchReport(task, task._refs, task._relations)
    task.artifacts = [
      { id: 1, kind: 'report', name: 'research-report.md', content: task.report_md, created_at: nowIso() },
      { id: 2, kind: 'evidence', name: 'evidence.json', content: JSON.stringify({ task_id: task.id, evidence: task._refs }, null, 2), created_at: nowIso() },
    ]
    task.finished_at = task.finished_at || nowIso()
    pushEvent('completed', 'completed', '研究交付完成', 'Markdown 报告与 evidence.json 已保存')
  } else if (elapsed >= 1.8) {
    task.status = '运行中'
    task.progress = 72
  } else if (elapsed >= 0.7) {
    task.status = '运行中'
    task.progress = 44
  } else {
    task.status = '运行中'
    task.progress = 12
  }
  task.updated_at = nowIso()
  return task
}

function sessionSummary(session) {
  return {
    id: session.id,
    user_id: 1,
    title: session.title,
    created_at: session.created_at,
    updated_at: session.updated_at,
    message_count: session.messages?.length || 0,
  }
}

function publicTask(task) {
  const copy = clone(task)
  copy.document_ids = copy.document_ids || []
  delete copy.report_md
  delete copy._refs
  delete copy._relations
  delete copy._created_ms
  copy.events = (copy.events || []).map(({ _key, ...item }) => item)
  return copy
}

function fullTask(task) {
  const copy = clone(task)
  copy.document_ids = copy.document_ids || []
  delete copy._refs
  delete copy._relations
  delete copy._created_ms
  copy.events = (copy.events || []).map(({ _key, ...item }) => item)
  return copy
}

function searchGraph(q) {
  const nodes = graphNodes()
  const links = graphLinks()
  const matched = nodes.filter((node) => node.name.includes(q) || q.includes(node.name) || (node.description || '').includes(q)).slice(0, 8)
  const ids = new Set(matched.map((node) => String(node.id)))
  for (const link of links) {
    if (ids.has(String(link.source))) ids.add(String(link.target))
    if (ids.has(String(link.target))) ids.add(String(link.source))
  }
  const degree = new Map()
  for (const link of links) {
    degree.set(String(link.source), (degree.get(String(link.source)) || 0) + 1)
    degree.set(String(link.target), (degree.get(String(link.target)) || 0) + 1)
  }
  return {
    matched: matched.map((node) => node.name),
    entities: nodes.filter((node) => ids.has(String(node.id))).map((node) => ({ ...node, degree: degree.get(String(node.id)) || 0 })).sort((a, b) => b.degree - a.degree),
    relations: links.filter((link) => ids.has(String(link.source)) && ids.has(String(link.target))),
  }
}

function findPath(sourceId, targetId) {
  const nodes = nodeMap()
  const links = graphLinks()
  const start = String(sourceId)
  const goal = String(targetId)
  if (!nodes.has(start) || !nodes.has(goal)) return { exists: false, path: [], links: [] }
  const adjacency = new Map()
  for (const link of links) {
    const a = String(link.source)
    const b = String(link.target)
    if (!adjacency.has(a)) adjacency.set(a, [])
    if (!adjacency.has(b)) adjacency.set(b, [])
    adjacency.get(a).push({ id: b, link })
    adjacency.get(b).push({ id: a, link })
  }
  const queue = [start]
  const parent = new Map([[start, null]])
  while (queue.length) {
    const current = queue.shift()
    if (current === goal) break
    for (const edge of adjacency.get(current) || []) {
      if (!parent.has(edge.id)) {
        parent.set(edge.id, { prev: current, link: edge.link })
        queue.push(edge.id)
      }
    }
  }
  if (!parent.has(goal)) return { exists: false, path: [], links: [] }
  const ids = []
  let cursor = goal
  while (cursor !== null) { ids.unshift(cursor); cursor = parent.get(cursor)?.prev ?? null }
  const path = ids.map((id) => ({ id, name: nodes.get(id).name, category: nodes.get(id).category }))
  const pathLinks = []
  for (let i = 1; i < ids.length; i += 1) {
    const edge = parent.get(ids[i]).link
    const from = nodes.get(ids[i - 1])
    const to = nodes.get(ids[i])
    pathLinks.push({ source: ids[i - 1], target: ids[i], type: edge.type, evidence: edge.evidence })
  }
  return { exists: true, path, links: pathLinks }
}

function addAnswerToSession(session, question, answer, refs, relations) {
  const created = nowIso()
  session.messages.push({ id: session.messages.length + 1, session_id: session.id, role: 'user', content: question, metadata: {}, created_at: created })
  session.messages.push({
    id: session.messages.length + 2,
    session_id: session.id,
    role: 'assistant',
    content: answer,
    metadata: { source: 'static-local', tokens: 0, references: refs.length, relations },
    references: refs.map((item) => ({ ...item, quote: item.content })),
    created_at: nowIso(),
  })
  session.title = session.title === '新对话' ? question.slice(0, 24) : session.title
  session.updated_at = nowIso()
}

function buildUploadDetail(doc, kbName, text) {
  const source = (text || `《${doc.name}》是静态演示中上传的资料。`) .trim()
  const content = source.slice(0, 600) || `《${doc.name}》静态演示资料`
  const created = nowIso()
  return {
    ...doc,
    kb_name: kbName,
    summary: content.slice(0, 180),
    elements: [{ id: doc.id * 100 + 1, document_id: doc.id, element_type: 'text', title: doc.name, content, page_no: 1, created_at: created }],
    chunks: [{ id: doc.id * 100 + 1, document_id: doc.id, element_id: doc.id * 100 + 1, title: doc.name, content, chunk_type: 'text', token_count: tokenize(content).length }],
    tasks: [
      { id: 1, document_id: doc.id, stage: '解析', status: '成功', message: '已读取静态演示文本', created_at: created },
      { id: 2, document_id: doc.id, stage: '抽取', status: '成功', message: '静态演示版完成本地切分', created_at: created },
    ],
  }
}

export async function staticApi(path, options = {}) {
  loadState()
  const method = (options.method || 'GET').toUpperCase()
  const url = new URL(path, 'https://static.local')
  const pathname = url.pathname
  const params = url.searchParams

  if (pathname === '/api/health') return { status: 'healthy', time: nowIso(), llm: { enabled: false, provider: '静态模式', model: 'local-demo', mode: '浏览器本地检索' } }
  if (pathname === '/api/auth/me') return currentUser()

  if (pathname === '/api/auth/login' && method === 'POST') {
    const body = bodyOf(options)
    const builtin = [
      { id: 1, username: 'admin', password: 'admin123', nickname: '系统管理员', role: 'ADMIN' },
      { id: 2, username: 'researcher', password: 'research123', nickname: '设备研究员', role: 'USER' },
    ]
    const found = [...builtin, ...state.custom_users].find((user) => user.username === body.username && user.password === body.password)
    if (!found) throw new Error('账号或密码不正确（静态演示请使用演示账号）')
    return { id: found.id, username: found.username, nickname: found.nickname, role: found.role, created_at: nowIso(), token: `static-demo-${found.role.toLowerCase()}-${found.id}` }
  }

  if (pathname === '/api/auth/register' && method === 'POST') {
    const body = bodyOf(options)
    if ([...snapshot.users, ...state.custom_users].some((user) => user.username === body.username)) throw new Error('该账号已存在')
    const user = { id: 100 + state.custom_users.length, username: body.username, password: body.password, nickname: body.nickname || body.username, role: 'USER', status: 'ACTIVE', created_at: nowIso() }
    state.custom_users.push(user)
    saveState()
    return { id: user.id, username: user.username }
  }

  if (pathname === '/api/overview') {
    const data = clone(snapshot.overview)
    data.llm = { enabled: false, provider: '静态演示', model: 'local-demo', mode: '浏览器本地检索' }
    return data
  }

  if (pathname === '/api/knowledge-bases') {
    const docs = visibleDocs()
    return clone(snapshot.knowledge_bases).map((kb) => {
      const kbDocs = docs.filter((doc) => doc.kb_id === kb.id)
      return { ...kb, document_count: kbDocs.length, chunk_count: kbDocs.reduce((sum, doc) => sum + (detailFor(doc.id)?.chunks?.length || 0), 0) }
    })
  }

  if (pathname === '/api/knowledge-bases' && method === 'POST') {
    const body = bodyOf(options)
    return { id: Date.now(), name: body.name }
  }

  if (pathname === '/api/documents' && method === 'GET') {
    const kbId = Number(params.get('kb_id') || 0)
    return clone(visibleDocs().filter((doc) => !kbId || Number(doc.kb_id) === kbId))
  }

  if (pathname === '/api/documents/upload' && method === 'POST') {
    const form = options.body
    const file = form.get('file')
    const kbId = Number(form.get('kb_id') || 1)
    const customName = String(form.get('name') || '').trim()
    const name = customName || (file?.name || '新资料').replace(/\.[^.]+$/, '')
    const kb = snapshot.knowledge_bases.find((item) => Number(item.id) === kbId) || snapshot.knowledge_bases[0]
    let text = ''
    if (file && /(^text\/)|(json|markdown|csv)/.test(file.type || '') || /\.(txt|md|csv|json)$/i.test(file?.name || '')) {
      try { text = await file.text() } catch { text = '' }
    }
    const id = state.next_doc_id++
    const created = nowIso()
    const doc = { id, kb_id: kbId, kb_name: kb?.name || '设备运维知识库', name, filename: file?.name || `${name}.md`, file_type: (file?.name || 'md').split('.').pop().toUpperCase(), size: file?.size || 0, pages: 1, process_stage: '已完成', progress: 100, summary: '', element_count: 1, chunk_count: 1, created_at: created, updated_at: created }
    const detail = buildUploadDetail(doc, doc.kb_name, text)
    doc.summary = detail.summary
    state.custom_docs.push(doc)
    state.custom_details[String(id)] = detail
    saveState()
    return clone(doc)
  }

  let match = pathname.match(/^\/api\/documents\/(\d+)$/)
  if (match && method === 'GET') {
    const detail = detailFor(match[1])
    if (!detail) throw new Error('文档不存在')
    return clone(detail)
  }
  if (match && method === 'DELETE') {
    const id = String(match[1])
    const doc = visibleDocs().find((item) => String(item.id) === id)
    if (!doc) throw new Error('文档不存在')
    if (state.custom_details[id]) {
      delete state.custom_details[id]
      state.custom_docs = state.custom_docs.filter((item) => String(item.id) !== id)
    } else {
      state.deleted_doc_ids.push(id)
    }
    saveState()
    return { id: Number(id) }
  }
  match = pathname.match(/^\/api\/documents\/(\d+)\/process$/)
  if (match && method === 'POST') {
    const detail = detailFor(match[1])
    if (!detail) throw new Error('文档不存在')
    detail.process_stage = '已完成'
    detail.progress = 100
    detail.updated_at = nowIso()
    const doc = visibleDocs().find((item) => String(item.id) === String(match[1]))
    if (doc) { doc.process_stage = '已完成'; doc.progress = 100; doc.updated_at = nowIso() }
    if (state.custom_details[String(match[1])]) state.custom_details[String(match[1])] = detail
    saveState()
    return clone(doc || detail)
  }

  if (pathname === '/api/graph') return clone(snapshot.graph)
  if (pathname === '/api/graph/query') return searchGraph(params.get('q') || '')
  if (pathname === '/api/graph/path') return findPath(params.get('source_id'), params.get('target_id'))
  if (pathname === '/api/graph/entities') {
    const q = params.get('q') || ''
    return graphNodes().filter((node) => !q || node.name.includes(q) || (node.description || '').includes(q)).slice(0, 20)
  }

  if (pathname === '/api/qa/sessions' && method === 'GET') return state.qa_sessions.map(sessionSummary).sort((a, b) => String(b.updated_at).localeCompare(String(a.updated_at)))
  if (pathname === '/api/qa/sessions' && method === 'POST') {
    const session = { id: state.next_session_id++, title: '新对话', created_at: nowIso(), updated_at: nowIso(), messages: [] }
    state.qa_sessions.unshift(session)
    saveState()
    return sessionSummary(session)
  }
  match = pathname.match(/^\/api\/qa\/sessions\/(\d+)\/messages$/)
  if (match && method === 'GET') {
    const session = state.qa_sessions.find((item) => String(item.id) === String(match[1]))
    if (!session) throw new Error('对话不存在')
    return { session: sessionSummary(session), messages: clone(session.messages) }
  }

  if (pathname === '/api/demo/ask' && method === 'POST') {
    const body = bodyOf(options)
    const refs = retrieve(body.question, 4)
    const relations = relatedRelations(body.question, 4)
    const answer = extractAnswer(body.question, refs, relations)
    return { answer, references: refs.map(({ id, code, document_name, title, content, page_no, score }) => ({ id, code, document_name, title, content, page_no, score })), relations, source: 'static-local' }
  }

  if (pathname === '/api/image-search' && method === 'POST') {
    const form = options.body
    const hint = String(form.get('hint') || '')
    const file = form.get('file')
    const filename = file?.name || 'query-image'
    const refs = retrieve(`${hint} ${filename.replace(/[_-]/g, ' ')}`, 5)
    return { query: { filename, hint, size: file?.size || 0 }, reflections: refs.map((item) => item.code), matches: refs, note: '当前为 GitHub Pages 静态演示：系统根据文件名与图片线索在浏览器内检索内置资料。' }
  }

  if (pathname === '/api/research/tasks' && method === 'GET') {
    const active = state.custom_tasks.map((task) => { advanceTask(task); return publicTask(task) })
    const samples = clone(snapshot.research_tasks)
    return [...active.reverse(), ...samples]
  }
  if (pathname === '/api/research/tasks' && method === 'POST') {
    const body = bodyOf(options)
    const user = currentUser()
    const created = nowIso()
    const task = {
      id: state.next_task_id++,
      user_id: user.id || 1,
      title: body.title,
      question: body.question,
      document_ids: body.document_ids || [],
      report_format: body.report_format || 'deep',
      status: '排队中',
      progress: 0,
      skill_name: /采购|选型|哪款/.test(body.question) ? '采购决策简报' : /对比|比较|区别/.test(body.question) ? '多维对比评估' : '证据链核验',
      report_md: '',
      events: [],
      evidence: [],
      artifacts: [],
      created_at: created,
      updated_at: created,
      finished_at: null,
      owner_name: user.nickname || user.username || '研究员',
      owner_username: user.username || 'researcher',
      _created_ms: Date.now(),
    }
    state.custom_tasks.push(task)
    saveState()
    return { id: task.id, status: task.status }
  }
  match = pathname.match(/^\/api\/research\/tasks\/(\d+)$/)
  if (match && method === 'GET') {
    const custom = state.custom_tasks.find((task) => String(task.id) === String(match[1]))
    if (custom) {
      advanceTask(custom)
      saveState()
      return fullTask(custom)
    }
    const sample = snapshot.research_details[String(match[1])]
    if (!sample) throw new Error('研究任务不存在')
    return clone(sample)
  }

  if (pathname === '/api/admin/summary') {
    const data = clone(snapshot.admin_summary)
    data.llm = { enabled: false, provider: '静态演示', model: 'local-demo', mode: '浏览器本地检索' }
    data.counts.documents = visibleDocs().length
    data.counts.research_tasks = snapshot.research_tasks.length + state.custom_tasks.length
    return data
  }
  if (pathname === '/api/admin/users') return clone(snapshot.users)

  throw new Error(`静态演示版暂不支持该接口：${pathname}`)
}

export async function staticStream(path, body, handlers = {}) {
  if (path !== '/api/qa/ask') throw new Error('不支持的流式接口')
  loadState()
  const question = String(body.question || '').trim()
  let session = body.session_id ? state.qa_sessions.find((item) => String(item.id) === String(body.session_id)) : null
  if (!session) {
    session = { id: state.next_session_id++, title: '新对话', created_at: nowIso(), updated_at: nowIso(), messages: [] }
    state.qa_sessions.unshift(session)
  }
  const refs = retrieve(question, 6)
  const relations = relatedRelations(question, 6)
  const answer = extractAnswer(question, refs, relations)
  handlers.meta?.({ session_id: session.id })
  handlers.status?.({ text: '正在浏览器本地检索内置资料…' })
  handlers.references?.({ items: refs, relations })
  handlers.status?.({ text: '正在核验证据编号并组织答案…' })
  for (let i = 0; i < answer.length; i += 18) {
    handlers.delta?.({ text: answer.slice(i, i + 18) })
    await new Promise((resolve) => setTimeout(resolve, 12))
  }
  addAnswerToSession(session, question, answer, refs, relations)
  saveState()
  handlers.done?.({ message_id: session.messages.length, answer, source: 'static-local' })
}
