let currentState = null;
let currentThreadId = null;

function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function formatInlineMd(raw) {
  let s = escapeHtml(raw);
  s = s.replace(/`([^`]+)`/g, '<code>$1</code>');
  s = s.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/\*(.+?)\*/g, '<em>$1</em>');
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+|\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  return s;
}

function isTableSeparator(line) {
  const t = line.trim();
  return t.includes('|') && /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$/.test(t);
}

function splitTableRow(line) {
  let t = line.trim();
  if (t.startsWith('|')) t = t.slice(1);
  if (t.endsWith('|')) t = t.slice(0, -1);
  return t.split('|').map(c => c.trim());
}

function formatSimpleMarkdown(text) {
  const lines = String(text ?? '').replace(/\r\n/g, '\n').split('\n');
  const out = [];
  let i = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (!trimmed) { i++; continue; }

    if (trimmed.startsWith('```')) {
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(escapeHtml(lines[i]));
        i++;
      }
      i++;
      out.push(`<pre><code>${codeLines.join('\n')}</code></pre>`);
      continue;
    }

    if (trimmed.includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const headers = splitTableRow(lines[i]);
      i += 2;
      const bodyRows = [];
      while (i < lines.length && lines[i].trim().includes('|') && lines[i].trim() !== '') {
        bodyRows.push(splitTableRow(lines[i]));
        i++;
      }
      out.push(
        `<table><thead><tr>${headers.map(h => `<th>${formatInlineMd(h)}</th>`).join('')}</tr></thead>` +
        `<tbody>${bodyRows.map(r => `<tr>${r.map(c => `<td>${formatInlineMd(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`
      );
      continue;
    }

    const hMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (hMatch) {
      out.push(`<h${hMatch[1].length}>${formatInlineMd(hMatch[2])}</h${hMatch[1].length}>`);
      i++;
      continue;
    }

    if (/^[-*•]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        items.push(`<li>${formatInlineMd(lines[i].trim().replace(/^[-*•]\s+/, ''))}</li>`);
        i++;
      }
      out.push(`<ul>${items.join('')}</ul>`);
      continue;
    }

    if (/^\d+\.\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(`<li>${formatInlineMd(lines[i].trim().replace(/^\d+\.\s+/, ''))}</li>`);
        i++;
      }
      out.push(`<ol>${items.join('')}</ol>`);
      continue;
    }

    if (trimmed.startsWith('>')) {
      const quotes = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quotes.push(formatInlineMd(lines[i].trim().replace(/^>\s?/, '')));
        i++;
      }
      out.push(`<blockquote>${quotes.join('<br/>')}</blockquote>`);
      continue;
    }

    const para = [];
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !lines[i].trim().startsWith('```') &&
      !lines[i].trim().startsWith('>') &&
      !/^(#{1,4})\s+/.test(lines[i].trim()) &&
      !/^[-*•]\s+/.test(lines[i].trim()) &&
      !/^\d+\.\s+/.test(lines[i].trim()) &&
      !(lines[i].trim().includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1]))
    ) {
      para.push(formatInlineMd(lines[i]));
      i++;
    }
    out.push(`<p>${para.join('<br/>')}</p>`);
  }

  return `<div class="md-content">${out.join('')}</div>`;
}

function switchTab(tab) {
  const tabs = ['chat', 'katalog', 'tower'];
  for (const t of tabs) {
    document.getElementById(`view-${t}`).classList.toggle('hidden', t !== tab);
    const btn = document.getElementById(`btn-tab-${t}`);
    if (t === tab) {
      btn.className = 'px-4 py-1.5 text-xs font-semibold rounded-full bg-white text-zinc-900 shadow-sm transition flex items-center gap-1.5';
    } else {
      btn.className = 'px-4 py-1.5 text-xs font-medium rounded-full text-zinc-600 hover:text-zinc-900 transition flex items-center gap-1.5';
    }
  }
}

function fillPrompt(text) {
  switchTab('chat');
  const input = document.getElementById('chat-input');
  input.value = text;
  input.focus();
}

async function fetchMeta() {
  const res = await fetch('/api/meta');
  const data = await res.json();
  document.getElementById('meta-model').textContent = data.model;
}

async function refreshState() {
  const res = await fetch('/api/state');
  currentState = await res.json();
  renderMembers();
  renderBooks();
  renderRoomsAndBookings();
  renderApprovals();
}

function renderMembers() {
  const select = document.getElementById('member-select');
  const prev = select.value || '2301001';
  select.innerHTML = currentState.members
    .map(m => `<option value="${m.nim}">${escapeHtml(m.name)} (${m.nim})</option>`)
    .join('');
  select.value = currentState.members.some(m => m.nim === prev) ? prev : currentState.members[0]?.nim;
  select.onchange = () => {
    currentThreadId = null;
    updateMemberPill();
  };
  updateMemberPill();
}

function updateMemberPill() {
  const nim = document.getElementById('member-select').value;
  const m = currentState.members.find(x => x.nim === nim);
  if (!m) return;
  document.getElementById('member-status-pill').innerHTML = m.fine_amount > 0
    ? `<span class="px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 font-medium border border-amber-200/70">Denda Rp${m.fine_amount.toLocaleString('id-ID')}</span>`
    : `<span class="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 font-medium">Aktif</span>`;
}

function renderBooks() {
  document.getElementById('catalog-fault-indicator').classList.toggle('hidden', !currentState.catalog_fault);
  const tbody = document.getElementById('books-tbody');
  if (currentState.catalog_fault) {
    tbody.innerHTML = `<tr><td colspan="4" class="px-5 py-8 text-center text-red-600 text-xs">API katalog sedang tidak tersedia.</td></tr>`;
    return;
  }
  tbody.innerHTML = currentState.books
    .map(b => {
      const ok = b.available_copies > 0;
      return `
        <tr onclick="fillPrompt('Tolong cek dan pinjamkan buku ${escapeHtml(b.title.replace(/'/g, ''))} (${b.book_id}).')" class="hover:bg-zinc-50/80 cursor-pointer transition">
          <td class="px-5 py-3.5 font-mono text-xs text-zinc-500">${b.book_id}</td>
          <td class="px-5 py-3.5">
            <div class="font-medium text-zinc-900">${escapeHtml(b.title)}</div>
            <div class="text-xs text-zinc-400 mt-0.5">${escapeHtml(b.author)}</div>
          </td>
          <td class="px-5 py-3.5 font-mono text-xs text-zinc-500">${escapeHtml(b.shelf_code)}</td>
          <td class="px-5 py-3.5 text-right whitespace-nowrap">
            <span class="inline-flex items-center gap-1.5 text-xs font-medium ${ok ? 'text-emerald-700' : 'text-red-600'}">
              <span class="w-1.5 h-1.5 rounded-full ${ok ? 'bg-emerald-500' : 'bg-red-500'}"></span>
              ${ok ? `${b.available_copies} tersedia` : 'Habis'}
            </span>
          </td>
        </tr>`;
    })
    .join('');
}

function renderRoomsAndBookings() {
  document.getElementById('rooms-grid').innerHTML = currentState.rooms
    .map(r => `
      <button onclick="fillPrompt('Cek ketersediaan ${escapeHtml(r.name)} (${r.room_id}) besok.')"
        class="text-left bg-white rounded-2xl border border-zinc-200/80 p-4 hover:border-uhn-600/40 transition">
        <div class="flex items-center justify-between text-xs text-zinc-400 font-mono">
          <span>${r.room_id}</span>
          <span>${r.capacity} org</span>
        </div>
        <div class="font-semibold text-sm text-zinc-900 mt-1.5">${escapeHtml(r.name)}</div>
        <div class="text-xs text-zinc-500 mt-0.5">${escapeHtml(r.floor)}</div>
      </button>`)
    .join('');

  const tbody = document.getElementById('bookings-tbody');
  if (!currentState.bookings.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="px-5 py-6 text-center text-zinc-400 text-xs">Belum ada jadwal terpakai.</td></tr>`;
    return;
  }
  tbody.innerHTML = currentState.bookings
    .map(bk => {
      const pdf = bk.pdf_filename
        ? `<a href="/pdfs/${bk.pdf_filename}" target="_blank" class="text-xs font-medium text-uhn-700 hover:underline">PDF</a>`
        : `<span class="text-zinc-300">—</span>`;
      return `
        <tr class="hover:bg-zinc-50/80">
          <td class="px-5 py-3 font-medium text-zinc-900">${escapeHtml(bk.room_name)}</td>
          <td class="px-5 py-3 font-mono text-xs text-zinc-600">${bk.booking_date} · ${String(bk.start_hour).padStart(2,'0')}:00–${String(bk.end_hour).padStart(2,'0')}:00</td>
          <td class="px-5 py-3 text-zinc-600">${escapeHtml(bk.member_name)}</td>
          <td class="px-5 py-3 text-right">${pdf}</td>
        </tr>`;
    })
    .join('');
}

function renderApprovals() {
  const pending = currentState.approvals.filter(a => a.status === 'PENDING');
  const badge = document.getElementById('pending-badge');
  badge.textContent = pending.length;
  badge.classList.toggle('hidden', pending.length === 0);

  const container = document.getElementById('approvals-list');
  if (!currentState.approvals.length) {
    container.innerHTML = `<p class="text-xs text-zinc-400 py-2">Tidak ada antrian.</p>`;
    return;
  }
  container.innerHTML = currentState.approvals
    .map(a => {
      const isPending = a.status === 'PENDING';
      const pill = isPending
        ? `<span class="text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-50 text-amber-700">Menunggu</span>`
        : a.status === 'APPROVED'
          ? `<span class="text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700">Disetujui</span>`
          : `<span class="text-[11px] font-medium px-2 py-0.5 rounded-full bg-red-50 text-red-700">Ditolak</span>`;
      const actions = isPending
        ? `<div class="flex gap-2 mt-3">
             <button onclick="decideApproval('${a.approval_id}', true)" class="px-3.5 py-1.5 rounded-full bg-zinc-900 hover:bg-zinc-800 text-white text-xs font-medium transition">Setujui</button>
             <button onclick="decideApproval('${a.approval_id}', false)" class="px-3.5 py-1.5 rounded-full bg-zinc-100 hover:bg-zinc-200 text-zinc-700 text-xs font-medium transition">Tolak</button>
           </div>`
        : '';
      return `
        <div class="py-3.5 first:pt-1 last:pb-1">
          <div class="flex items-center justify-between gap-2">
            <span class="font-medium text-zinc-900 text-sm">${escapeHtml(a.summary)}</span>
            ${pill}
          </div>
          <p class="text-xs text-zinc-500 mt-1">${escapeHtml(a.reason)}</p>
          ${actions}
        </div>`;
    })
    .join('');
}

function stepIcon(status) {
  if (status === 'error') {
    return `<svg class="w-4 h-4 text-red-500 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M15 9l-6 6M9 9l6 6"/></svg>`;
  }
  if (status === 'warn') {
    return `<svg class="w-4 h-4 text-amber-500 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/></svg>`;
  }
  if (status === 'running') {
    return `<svg class="w-4 h-4 text-uhn-700 animate-spin shrink-0" viewBox="0 0 24 24" fill="none"><circle class="opacity-20" cx="12" cy="12" r="9" stroke="currentColor" stroke-width="2.5"/><path class="opacity-90" fill="currentColor" d="M12 3a9 9 0 0 1 9 9h-2.5A6.5 6.5 0 0 0 12 5.5V3z"/></svg>`;
  }
  return `<svg class="w-4 h-4 text-emerald-600 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.3 2.3 4.7-4.8"/></svg>`;
}

function buildStepsChecklistHtml(steps, activeLabel = null) {
  const rows = steps.map(s => {
    const dur = s.duration_ms != null ? `<span class="ml-auto font-mono text-[10px] text-zinc-400 tabular-nums">${s.duration_ms} ms</span>` : '';
    const textCls = s.status === 'error' ? 'text-red-700' : s.status === 'warn' ? 'text-amber-800' : 'text-zinc-600';
    return `<li class="flex items-center gap-2.5 py-0.5 text-[12px] ${textCls}">
      ${stepIcon(s.status)}
      <span class="truncate">${escapeHtml(s.title)}</span>
      ${dur}
    </li>`;
  });
  if (activeLabel) {
    rows.push(`<li class="flex items-center gap-2.5 py-0.5 text-[12px] text-uhn-700 font-medium">
      ${stepIcon('running')}
      <span>${escapeHtml(activeLabel)}</span>
    </li>`);
  }
  return `<ul class="space-y-1">${rows.join('')}</ul>`;
}

function renderTrace(trace) {
  if (!trace) return;
  document.getElementById('m-latency').textContent = `${Math.round(trace.total_latency_ms)} ms`;
  document.getElementById('m-tokens').textContent = trace.total_tokens.toLocaleString('id-ID');
  document.getElementById('m-tools').textContent = trace.tool_calls;
  document.getElementById('m-retries').textContent = trace.retries;

  document.getElementById('trace-timeline').innerHTML = trace.steps
    .map(s => {
      const detailStr = typeof s.detail === 'string' ? s.detail : JSON.stringify(s.detail, null, 2);
      return `
        <details class="rounded-xl border border-zinc-200/80 px-3.5 py-2.5 bg-zinc-50/40">
          <summary class="flex items-center gap-2.5 cursor-pointer list-none">
            ${stepIcon(s.status)}
            <span class="font-medium text-zinc-800">${escapeHtml(s.title)}</span>
            <span class="ml-auto text-[10px] font-mono text-zinc-400">${s.duration_ms != null ? `${s.duration_ms} ms` : ''}</span>
          </summary>
          <pre class="mt-2 p-2.5 rounded-lg bg-white border border-zinc-100 text-[11px] text-zinc-600 whitespace-pre-wrap break-words max-h-48 overflow-y-auto">${escapeHtml(detailStr)}</pre>
        </details>`;
    })
    .join('');
}

async function sendMessage(e) {
  e.preventDefault();
  const input = document.getElementById('chat-input');
  const btn = document.getElementById('send-btn');
  const msg = input.value.trim();
  const nim = document.getElementById('member-select').value;
  if (!msg) return;

  const welcome = document.getElementById('welcome-state');
  if (welcome) welcome.remove();

  const chatLog = document.getElementById('chat-log');
  chatLog.innerHTML += `
    <div class="flex justify-end">
      <div class="max-w-[82%] bg-zinc-900 text-white rounded-2xl rounded-br-sm px-4 py-2.5 text-sm leading-relaxed">${escapeHtml(msg)}</div>
    </div>`;

  const uid = Date.now();
  const stepsId = `agent-steps-${uid}`;
  const bodyId = `agent-body-${uid}`;
  const summaryId = `agent-sum-${uid}`;
  const detailsId = `agent-det-${uid}`;

  chatLog.innerHTML += `
    <div class="space-y-2.5 max-w-full">
      <details id="${detailsId}" open class="rounded-2xl bg-white border border-zinc-200/80 px-4 py-2.5">
        <summary id="${summaryId}" class="cursor-pointer text-[11px] font-medium text-zinc-500 select-none">
          Memproses...
        </summary>
        <div id="${stepsId}" class="mt-2 pt-2 border-t border-zinc-100">
          ${buildStepsChecklistHtml([], 'Memulai...')}
        </div>
      </details>
      <div id="${bodyId}" class="hidden px-1 text-sm"></div>
    </div>`;
  window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });

  input.value = '';
  btn.disabled = true;

  const collectedSteps = [];
  let finalData = null;

  try {
    const res = await fetch('/api/agent/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nim, message: msg, thread_id: currentThreadId }),
    });
    if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split('\n\n');
      buffer = parts.pop() || '';

      for (const part of parts) {
        const line = part.trim();
        if (!line.startsWith('data:')) continue;
        const payload = JSON.parse(line.slice(5).trim());
        const stepsEl = document.getElementById(stepsId);
        const sumEl = document.getElementById(summaryId);

        if (payload.type === 'step') {
          collectedSteps.push(payload.step);
          stepsEl.innerHTML = buildStepsChecklistHtml(collectedSteps, 'Memproses...');
          sumEl.textContent = `${collectedSteps.length} langkah · berjalan`;
          window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
        } else if (payload.type === 'status') {
          stepsEl.innerHTML = buildStepsChecklistHtml(collectedSteps, payload.label);
        } else if (payload.type === 'final') {
          finalData = payload.data;
        }
      }
    }

    if (finalData) {
      currentThreadId = finalData.thread_id;
      const steps = finalData.trace?.steps || collectedSteps;
      document.getElementById(stepsId).innerHTML = buildStepsChecklistHtml(steps);
      document.getElementById(summaryId).textContent = `${steps.length} langkah · ${(finalData.trace?.total_latency_ms / 1000).toFixed(1)} dtk`;

      let extras = '';
      if (finalData.pdf_urls && finalData.pdf_urls.length) {
        extras += `<div class="mt-3 flex flex-wrap gap-2">` + finalData.pdf_urls
          .map(u => `<a href="${u}" target="_blank" class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-uhn-700 hover:bg-uhn-800 text-white text-xs font-medium transition">Unduh PDF Bukti</a>`)
          .join('') + `</div>`;
      }
      if (finalData.pending_approval) {
        extras += `<div class="mt-3 inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-amber-50 border border-amber-200 text-xs text-amber-800">
          Menunggu izin pustakawan
          <button onclick="switchTab('tower')" class="underline font-semibold">Buka</button>
        </div>`;
      }

      const bodyEl = document.getElementById(bodyId);
      bodyEl.innerHTML = `${formatSimpleMarkdown(finalData.answer || 'Selesai.')}${extras}`;
      bodyEl.classList.remove('hidden');

      renderTrace(finalData.trace);
      await refreshState();
    }
  } catch (err) {
    document.getElementById(stepsId).innerHTML = buildStepsChecklistHtml(collectedSteps);
    const bodyEl = document.getElementById(bodyId);
    bodyEl.innerHTML = `<div class="text-xs text-red-600">Gagal menghubungi server: ${escapeHtml(err)}</div>`;
    bodyEl.classList.remove('hidden');
  } finally {
    btn.disabled = false;
    window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
  }
}

async function decideApproval(id, approved) {
  await fetch(`/api/approvals/${id}/decision`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ approved, note: approved ? 'Disetujui' : 'Ditolak' }),
  });
  await refreshState();
}

async function resetDemo() {
  await fetch('/api/reset-demo', { method: 'POST' });
  currentThreadId = null;
  location.reload();
}

(async () => {
  await fetchMeta();
  await refreshState();
})();
