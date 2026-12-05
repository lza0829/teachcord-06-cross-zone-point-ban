import React, { useCallback, useEffect, useState } from 'react'

const PAGES = ["教索屏", "录点链", "回放轨", "急停栓", "围栏区", "关节态", "传感册", "教索核"]
const LIST_MAP = {
  录点链: '录点链',
  回放轨: '回放轨',
  急停栓: '急停栓',
  围栏区: '围栏区',
  关节态: '关节态',
  传感册: '传感册',
  教索核: null,
  教索屏: null,
}
const 速阈页 = new Set(['围栏区', '关节态'])

async function api(path, opts) {
  const r = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

function 回执文案(path, r) {
  if (!r || typeof r !== 'object') return String(r)
  if (path.includes('区速移动')) {
    if (r.ok) return `区内移动已放行。速阈号 ${r.速阈号}，已用 ${r.已用速} / 上限 ${r.上限}。`
    return `未成：${r.错码}。速阈号 ${r.速阈号 ?? '—'}，已用 ${r.已用速 ?? '—'} / 上限 ${r.上限 ?? '—'}。`
  }
  if (path.includes('区速降速')) {
    if (r.ok) return `已降速。速阈号 ${r.速阈号}，已用速回翻至 ${r.已用速} / 上限 ${r.上限}。`
    return `未成：${r.错码}。`
  }
  if (r.ok === false) return `未成：${r.错码 || '未知原因'}`
  if (path.includes('清场归零')) return `已清场。急停${r.急停 || '松'}，围栏 ${r.围栏 ?? '—'} 区开着。`
  if (path.includes('灌一撮录点')) {
    const rows = r.行 || []
    const list = rows.map((x) => `${x.点号}（序 ${x.序}）`).join('、')
    return `已灌录点 ${rows.length} 条${list ? '：' + list : '。'}`
  }
  if (path.includes('开回放')) return `已开回放。轨号 ${r.轨号 || '—'}，进度序 ${r.进度序 ?? '—'}。`
  if (path.includes('扳急停')) return `急停已扳。打断回放轨 ${r.打断轨 ?? 0} 条。`
  if (path.includes('松急停')) return `急停已松。`
  if (path.includes('半截录点')) return r.半截脏 ? '已打半截录点脏标，教索核会未齐。' : '半截录点已执行。'
  if (path.includes('区速移动')) {
    if (r.ok) return `区内移动已放行。速阈号 ${r.速阈号}，已用 ${r.已用速} / 上限 ${r.上限}。`
    return `未成：${r.错码}。速阈号 ${r.速阈号 ?? '—'}，已用 ${r.已用速 ?? '—'} / 上限 ${r.上限 ?? '—'}。`
  }
  if (path.includes('区速降速')) {
    if (r.ok) return `已降速。速阈号 ${r.速阈号}，已用速回翻至 ${r.已用速} / 上限 ${r.上限}。`
    return `未成：${r.错码}。`
  }
  return '操作完成。'
}

export default function App() {
  const [page, setPage] = useState('教索屏')
  const [概, set概] = useState(null)
  const [rows, setRows] = useState([])
  const [核, set核] = useState(null)
  const [msg, setMsg] = useState('')

  const refresh = useCallback(async () => {
    const g = await api('/api/情概况')
    set概(g)
    if (page === '教索核') {
      set核(await api('/api/教索核'))
      setRows([])
    } else if (LIST_MAP[page]) {
      setRows(await api('/api/列表/' + LIST_MAP[page]))
      set核(null)
    } else {
      setRows([])
      set核(null)
    }
  }, [page])

  useEffect(() => { refresh().catch((e) => setMsg(String(e))) }, [refresh])

  async function act(path, body) {
    setMsg('')
    try {
      const r = await api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined })
      setMsg(回执文案(path, r))
      await refresh()
    } catch (e) {
      setMsg(`失败：${e.message || String(e)}`)
    }
  }

  const cols = rows[0] ? Object.keys(rows[0]) : []
  const 速阈头 = rows[0] ? { 区号: rows[0].区号, 臂号: rows[0].臂号 } : { 区号: '区甲', 臂号: '臂甲' }

  return (
    <div className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">机器人示教控制</p>
          <h1>教索</h1>
          <p className="lede">录点成链，回放受急停与围栏约束。</p>
        </div>
        <div className="stats">
          <div><b>{概?.录点活 ?? '—'}</b><span>录点活</span></div>
          <div><b>{概?.回放中 ?? '—'}</b><span>回放中</span></div>
          <div className={概?.急停态 === '扳' ? 'danger' : ''}><b>{概?.急停态 ?? '—'}</b><span>急停</span></div>
        </div>
      </header>

      <main className="panel">
        {page === '教索屏' && (
          <section>
            <h2>教索屏</h2>
            <div className="actions">
              <button onClick={() => act('/api/清场归零')}>清场归零</button>
              <button onClick={() => act('/api/灌一撮录点', { 条数: 3 })}>灌一撮录点</button>
              <button onClick={() => act('/api/开回放')}>开回放</button>
              <button className="warn" onClick={() => act('/api/扳急停')}>扳急停</button>
              <button onClick={() => act('/api/松急停')}>松急停</button>
              <button onClick={() => act('/api/半截录点')}>半截录点</button>
            </div>
            <p className="hint">先清场灌点，再开回放；急停扳起后回放须停。</p>
          </section>
        )}

        {page === '教索核' && 核 && (
          <section>
            <h2>教索核</h2>
            <p className={核.核对位 === '通过' ? 'ok' : 'bad'}>核对位：{核.核对位}</p>
            <table>
              <tbody>
                {Object.entries(核).filter(([k]) => k !== '速阈列').map(([k, v]) => (
                  <tr key={k}><th>{k}</th><td>{String(v)}</td></tr>
                ))}
              </tbody>
            </table>
            <h3 className="sub">速阈列（区号、臂号、速阈号、有无、已用速、上限）</h3>
            <table>
              <thead>
                <tr>
                  <th>区号</th><th>臂号</th><th>速阈号</th><th>速阈证有无</th><th>已用速</th><th>上限</th>
                </tr>
              </thead>
              <tbody>
                {(核.速阈列 || []).map((r, i) => (
                  <tr key={i}>
                    <td>{r.区号}</td>
                    <td>{r.臂号}</td>
                    <td>{r.速阈号 ?? '—'}</td>
                    <td className={r.速阈证有无 ? 'ok' : 'bad'}>{r.速阈证有无 ? '有' : '无'}</td>
                    <td>{r.已用速}</td>
                    <td>{r.上限}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {LIST_MAP[page] && (
          <section>
            <h2>{page}</h2>
            <div className="actions">
              {page === '录点链' && <button onClick={() => act('/api/灌一撮录点', { 条数: 3 })}>灌一撮录点</button>}
              {page === '回放轨' && <button onClick={() => act('/api/开回放')}>开回放</button>}
              {page === '急停栓' && (
                <>
                  <button className="warn" onClick={() => act('/api/扳急停')}>扳急停</button>
                  <button onClick={() => act('/api/松急停')}>松急停</button>
                </>
              )}
              {速阈页.has(page) && (
                <>
                  <button className="speed-move" onClick={() => act('/api/区速移动', { ...速阈头, 速: 20 })}>区内移动 +20</button>
                  <button className="speed-drop" onClick={() => act('/api/区速降速', { ...速阈头, 至速: 10 })}>降速至 10</button>
                </>
              )}
            </div>
            <table>
              <thead>
                <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
              </thead>
              <tbody>
                {rows.map((row, i) => (
                  <tr key={i}>
                    {cols.map((c) => <td key={c}>{String(row[c])}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {msg && <p className="msg">{msg}</p>}
      </main>

      <nav className="dock">
        {PAGES.map((p) => (
          <button key={p} className={page === p ? 'on' : ''} onClick={() => setPage(p)}>{p}</button>
        ))}
      </nav>
    </div>
  )
}
