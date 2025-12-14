document.addEventListener('DOMContentLoaded', ()=> {
  const $ = s => document.querySelector(s);
  const $$ = s => document.querySelectorAll(s);

  async function fetchDevices(){
    try {
      const res = await fetch('/api/devices');
      if (!res.ok) throw new Error('Devices load failed');
      const data = await res.json();
      // page is server-rendered, but we keep this to support dynamic refresh if needed
      return data;
    } catch(e) { console.error(e); return []; }
  }

  async function fetchHistory(){
    try {
      const res = await fetch('/api/history');
      if (!res.ok) throw new Error('History error');
      const rows = await res.json();
      const box = document.getElementById('historyBox');
      if (!box) return;
      box.innerHTML = '';
      if (!rows.length) box.innerHTML = '<p class="muted">No checks yet.</p>';
      rows.slice(0,15).forEach(r => {
        const el = document.createElement('div');
        el.className = 'history-row';
        el.innerHTML = `<div class="h-left"><div class="h-ip">${r.ip}</div><div class="h-meta">${r.checked_at}</div></div><div class="h-right"><span class="badge ${r.status.toLowerCase()}">${r.status}</span></div>`;
        box.appendChild(el);
      });
    } catch(e){ console.error(e); }
  }

  let chart;
  async function updateStats(){
    try {
      const res = await fetch('/api/stats?limit=40');
      if (!res.ok) throw new Error('Stats error');
      const j = await res.json();
      const ctx = document.getElementById('liveChart');
      if (!ctx) return;
      if (!chart) {
        chart = new Chart(ctx.getContext('2d'), {
          type: 'doughnut',
          data: { labels: ['Online','Offline'], datasets: [{ data: [j.Online, j.Offline], backgroundColor:['#28a745','#dc3545'] }] },
          options: { plugins: { legend: { position:'bottom' } } }
        });
      } else {
        chart.data.datasets[0].data = [j.Online, j.Offline];
        chart.update();
      }
    } catch(e){ console.error(e); }
  }

  async function quickCheck(){
    const ip = document.getElementById('quickIp').value.trim();
    if (!ip) return alert('Enter IP');
    const btn = document.getElementById('quickCheckBtn');
    btn.disabled = true;
    try {
      const res = await fetch('/api/check', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ip})});
      const j = await res.json();
      document.getElementById('quickResult').innerHTML = `<div><strong>${j.ip}</strong> — <span class="badge ${j.status.toLowerCase()}">${j.status}</span></div>`;
      fetchHistory(); updateStats();
    } catch(e){ alert('Check failed'); console.error(e); }
    btn.disabled = false;
  }

  document.getElementById('quickCheckBtn')?.addEventListener('click', quickCheck);
  document.getElementById('refreshHistory')?.addEventListener('click', fetchHistory);

  // device form show/hide and prefill edit
  document.getElementById('showAdd')?.addEventListener('click', ()=> {
    document.getElementById('deviceForm').style.display = 'block';
  });
  document.getElementById('cancelForm')?.addEventListener('click', ()=> {
    document.getElementById('deviceForm').style.display = 'none';
  });

  window.prefillEdit = (id, name, ip, cat) => {
    document.getElementById('d_name').value = name;
    document.getElementById('d_ip').value = ip;
    document.getElementById('d_cat').value = cat || 'server';
    // to support edit we could send to a different endpoint; for simplicity use existing form - user will press Save and it creates new device
    // (For full edit via JS, app already has /api/devices/<id> PUT endpoint)
    // If you want, I can implement a full in-place edit modal later.
  };

  // start
  fetchHistory();
  updateStats();
  setInterval(updateStats, 8000);
});
