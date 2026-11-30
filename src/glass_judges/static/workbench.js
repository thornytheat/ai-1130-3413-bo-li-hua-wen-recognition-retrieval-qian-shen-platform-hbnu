const labels = {"joined": "通过", "missing-tile": "缺图块", "not-adjacent": "不相邻", "edge-mismatch": "边线不符", "ready": "窗口合格", "too-short": "共同时间不足", "no-senior-paddler": "缺高等级划手", "paddler-already-paired": "划手已占艇位", "no-boat": "暂无艇位", "guide-limit": "超出带教容量", "advantage-not-established": "净胜未超要求", "evidence-incomplete": "证据不足", "fits": "可携运", "oversize": "超限", "missing-evidence": "缺有效规则", "conflict": "证据冲突", "dimensions-needed": "待补尺寸", "label-visible": "来源未遮蔽 · 不计入净胜", "missing-pattern": "缺纹样证据 · 不计入净胜", "rerun": "补测重记 · 不重复计分"};
const stages = ["pair_verdict"];
const element = (id) => document.getElementById(id);
const context = (text) => { element('context').textContent = text; };
function line(target, value) {
  const row = document.createElement('li');
  row.textContent = value;
  element(target).append(row);
  return row;
}
function metric(...values) {
  values.forEach((value, index) => { element(`metric${index}`).textContent = value; });
}
async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
function paint(report) {
  const {result} = report;
  const h = result.handoff;
  function at(name) {
    const row = report.stages.find((stage) => stage.stage === name && stages.includes(name));
    if (!row) throw new Error(`缺少核验阶段 ${name}`);
    return row.data;
  }
  element('inspection').replaceChildren();
  element('evidence').replaceChildren();
  element('decision').textContent = result.decision === 'sign-inspection' ? '签发交接单' : '退回复评';
  element('decision').dataset.code = result.decision;
  const nets = Object.entries(h.win_advantage).map(([version, net]) => `${version} 净胜 ${net}`).join(' · ');
  metric(h.form_id, nets || '—', new Set(h.era_evidence.map((era) => era.era)).size);
  context(`批号 ${h.form_id}`);
  for (const era of h.era_evidence) line('inspection', `${era.era} 年代 · 基准 ${era.baseline_version} · 查验 ${era.reviewed} 页 · 退化 ${era.losses} 页`);
  for (const row of at('pair_verdict').verdicts.filter((row) => row.misidentified)) line('evidence', `${row.comparison} · 金标 ${row.reference} · 候选 ${row.candidate}`);
  for (const row of h.unblinded) line('evidence', `${row.comparison} · ${labels[row.reason] ?? row.reason}`);
  for (const row of h.reruns) line('evidence', `${row.comparison} · ${labels[row.reason] ?? row.reason}`);
  for (const flag of result.flags) line('evidence', labels[flag] ?? flag);
  if (!element('evidence').children.length) line('evidence', '本单据无可列出的记录');
}
async function calculate() {
  const mode = element('scenario').value;
  const route = '/api/scenarios/' + mode;
  element('source').href = route;
  element('run').disabled = true;
  element('scenario').disabled = true;
  element('status').textContent = '正在核验';
  try {
    const packet = await request(route);
    const report = await request('/api/run', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(packet.values)});
    paint(report);
    element('status').textContent = `核验凭据 ${report.receipt_sha256.slice(0,20)}`;
  } catch (error) {
    delete element('decision').dataset.code;
    element('decision').textContent = '核验失败';
    element('inspection').replaceChildren();
    element('evidence').replaceChildren();
    metric('—', '—', '—');
    context('');
    element('status').textContent = error.message;
  } finally {
    element('run').disabled = false;
    element('scenario').disabled = false;
  }
}
element('run').addEventListener('click', calculate);
element('print')?.addEventListener('click', () => window.print());
calculate();
