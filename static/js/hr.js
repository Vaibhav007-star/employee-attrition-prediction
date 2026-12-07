import { Attrition3DSpace } from '/static/js/hr3d.js';

let space3d = null;

async function init() {
  space3d = new Attrition3DSpace(
    document.getElementById('hr3d'),
    (msg) => { document.getElementById('hover3d').textContent = msg; }
  );

  const [m, emps] = await Promise.all([
    fetch('/api/metrics').then((r) => r.json()),
    fetch('/api/employees').then((r) => r.json()),
  ]);

  document.getElementById('kpiEmp').textContent = m.total_employees.toLocaleString();
  document.getElementById('kpiRate').textContent = `${(m.attrition_rate * 100).toFixed(1)}%`;
  document.getElementById('kpiAuc').textContent = m.roc_auc.toFixed(4);
  document.getElementById('kpiRec').textContent = `Recall ${(m.recall * 100).toFixed(1)}%`;
  document.getElementById('kpiOt').textContent = `${((m.overtime_rates?.Yes || 0) * 100).toFixed(1)}%`;
  document.getElementById('kpiNoOt').textContent = `vs ${((m.overtime_rates?.No || 0) * 100).toFixed(1)}% without OT`;

  space3d.renderEmployees(emps);

  const roles = m.role_rates || {};
  new Chart(document.getElementById('roleChart'), {
    type: 'bar',
    data: {
      labels: Object.keys(roles),
      datasets: [{ data: Object.values(roles).map((v) => Math.round(v * 1000) / 10), backgroundColor: '#f43f5e', borderRadius: 5 }],
    },
    options: {
      responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { color: '#94a3b8' }, grid: { color: 'rgba(148,163,184,0.1)' } }, x: { ticks: { color: '#94a3b8' }, grid: { display: false } } },
    },
  });

  document.getElementById('simForm').addEventListener('submit', (e) => { e.preventDefault(); runSim(); });
  document.getElementById('themeBtn').addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme');
    document.documentElement.setAttribute('data-theme', cur === 'dark' ? 'light' : 'dark');
  });

  await runSim();
}

async function runSim() {
  const payload = {
    Age: Number(document.getElementById('age').value),
    MonthlyIncome: Number(document.getElementById('inc').value),
    YearsAtCompany: Number(document.getElementById('yrs').value),
    JobSatisfaction: Number(document.getElementById('sat').value),
    WorkLifeBalance: Number(document.getElementById('wlb').value),
    OverTime: document.getElementById('ot').value,
  };
  const res = await fetch('/api/simulate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }).then((r) => r.json());

  document.getElementById('riskOut').innerHTML = `
    <div style="font-size:12px;color:var(--text-muted)">Predicted Attrition Probability</div>
    <div style="font-size:28px;font-weight:700;font-family:var(--font-mono);color:var(--rose)">${(res.attrition_probability * 100).toFixed(1)}% (${res.risk_band})</div>
  `;
}

init();
