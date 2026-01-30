function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
  return null;
}

function formatDate(ts) {
  try {
    return new Date(ts).toLocaleString();
  } catch (e) {
    return '';
  }
}

function computeBackoffMs(attempts) {
  const base = 2000;
  const max = 300000;
  const factor = Math.pow(2, Math.max(0, attempts));
  return Math.min(max, base * factor);
}

function formatStatus(item) {
  const attempts = Number(item.attempts || 0);
  const lastError = item.lastError || '';
  const nextRetryAt = Number(item.nextRetryAt || 0);

  if (!lastError) return attempts ? `Aguardando (${attempts})` : 'Pendente';
  if (nextRetryAt && nextRetryAt > Date.now()) {
    return `${lastError} · tenta novamente ${formatDate(nextRetryAt)} (${attempts})`;
  }
  return `${lastError} (${attempts})`;
}

async function renderPendenciasPage() {
  const tbody = document.getElementById('pending-list');
  const empty = document.getElementById('pending-empty');
  if (!tbody || !empty) return;

  const items = await queueList();
  tbody.innerHTML = '';

  if (!items.length) {
    empty.style.display = '';
    return;
  }

  empty.style.display = 'none';

  for (const item of items) {
    const tr = document.createElement('tr');

    const tdType = document.createElement('td');
    tdType.textContent = item.action === 'salvar_nota' ? 'Nota' : 'Observação';

    const tdAluno = document.createElement('td');
    tdAluno.textContent = `#${item.alunoId}`;

    const tdDetails = document.createElement('td');
    if (item.action === 'salvar_nota') {
      tdDetails.textContent = `${item.disciplina} · B${item.bimestre} · ${item.valor}`;
    } else {
      tdDetails.textContent = (item.texto || '').slice(0, 80);
    }

    const tdDate = document.createElement('td');
    tdDate.textContent = formatDate(item.createdAt);

    const tdStatus = document.createElement('td');
    tdStatus.textContent = formatStatus(item);

    tr.appendChild(tdType);
    tr.appendChild(tdAluno);
    tr.appendChild(tdDetails);
    tr.appendChild(tdDate);
    tr.appendChild(tdStatus);
    tbody.appendChild(tr);
  }
}

function setupPendenciasActions() {
  const btnSync = document.getElementById('sync-now');
  const btnClear = document.getElementById('clear-queue');
  const tbody = document.getElementById('pending-list');
  if (!btnSync || !btnClear || !tbody) return;

  btnSync.addEventListener('click', async () => {
    await queueResetRetries();
    await flushQueue();
    await updateQueueBadge();
    await renderPendenciasPage();
    showAlert('Sincronização solicitada.', 'info');
  });

  btnClear.addEventListener('click', async () => {
    await queueClear();
    await updateQueueBadge();
    await renderPendenciasPage();
    showAlert('Pendências removidas.', 'warning');
  });
}

function showAlert(message, type) {
  const container = document.querySelector('main.container');
  if (!container) return;
  const div = document.createElement('div');
  div.className = `alert alert-${type}`;
  div.textContent = message;
  container.prepend(div);
  setTimeout(() => div.remove(), 5000);
}

function setConnectionBadge(isOnline) {
  const badge = document.getElementById('offline-status');
  if (!badge) return;

  if (isOnline) {
    badge.textContent = 'Online';
    badge.className = 'badge text-bg-success align-self-center me-2';
  } else {
    badge.textContent = 'Offline';
    badge.className = 'badge text-bg-danger align-self-center me-2';
  }
}

async function isActuallyOnline() {
  if (!navigator.onLine) return false;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 8000);
  try {
    const res = await fetch(`/__ping__/?_=${Date.now()}`, {
      method: 'GET',
      cache: 'no-store',
      credentials: 'same-origin',
      signal: controller.signal
    });
    if (!res) return false;
    if (res.ok) return true;
    if (res.status === 401 || res.status === 403) return true;
    return false;
  } catch (e) {
    return false;
  } finally {
    clearTimeout(timeoutId);
  }
}

let __connFailures = 0;

async function updateConnectionBadge() {
  const pingOk = await isActuallyOnline();
  if (pingOk) {
    __connFailures = 0;
    setConnectionBadge(true);
    return;
  }

  if (!navigator.onLine) {
    __connFailures = 0;
    setConnectionBadge(false);
    return;
  }

  __connFailures += 1;
  if (__connFailures >= 4) {
    setConnectionBadge(false);
    return;
  }

  if (navigator.onLine) {
    setConnectionBadge(true);
  }
}

async function updateQueueBadge() {
  const badge = document.getElementById('offline-queue');
  if (!badge) return;
  const items = await queueList();
  const count = items.length;
  badge.textContent = `${count} pendente(s)`;
  badge.style.display = count > 0 ? '' : 'none';
}

function openDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open('boletimfacil', 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains('queue')) {
        db.createObjectStore('queue', { keyPath: 'id', autoIncrement: true });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function queueAdd(item) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('queue', 'readwrite');
    tx.objectStore('queue').add(item);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function queuePut(item) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('queue', 'readwrite');
    tx.objectStore('queue').put(item);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function queueResetRetries() {
  const items = await queueList();
  for (const item of items) {
    await queuePut({
      ...item,
      nextRetryAt: 0
    });
  }
}

async function queueList() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('queue', 'readonly');
    const req = tx.objectStore('queue').getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

async function queueDelete(id) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('queue', 'readwrite');
    tx.objectStore('queue').delete(id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function queueClear() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('queue', 'readwrite');
    tx.objectStore('queue').clear();
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function flushQueue() {
  if (!(await isActuallyOnline())) return;

  const items = await queueList();
  if (!items.length) return;

  let sawAuthIssue = false;
  let didSyncSomething = false;
  const syncedAlunoIds = new Set();

  const csrf = getCookie('csrftoken');
  for (const item of items) {
    try {
      const nextRetryAt = Number(item.nextRetryAt || 0);
      if (nextRetryAt && nextRetryAt > Date.now()) continue;

      const params = new URLSearchParams();
      params.set('action', item.action);
      if (item.action === 'salvar_nota') {
        params.set('disciplina', item.disciplina);
        params.set('bimestre', String(item.bimestre));
        params.set('valor', String(item.valor));
      }
      if (item.action === 'salvar_observacao') {
        params.set('texto', item.texto);
      }

      const res = await fetch(`/alunos/${item.alunoId}/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
          ...(csrf ? { 'X-CSRFToken': csrf } : {})
        },
        credentials: 'same-origin',
        body: params.toString(),
        redirect: 'follow'
      });

      if (res.redirected && res.url && res.url.includes('/login')) {
        sawAuthIssue = true;
        const attempts = Number(item.attempts || 0) + 1;
        const backoff = computeBackoffMs(attempts);
        await queuePut({
          ...item,
          attempts,
          lastError: 'Precisa fazer login',
          nextRetryAt: Date.now() + backoff
        });
        continue;
      }

      if (res.status === 401 || res.status === 403) {
        sawAuthIssue = true;
        const attempts = Number(item.attempts || 0) + 1;
        const backoff = computeBackoffMs(attempts);
        await queuePut({
          ...item,
          attempts,
          lastError: 'Precisa fazer login',
          nextRetryAt: Date.now() + backoff
        });
        continue;
      }

      if (!res.ok) {
        const attempts = Number(item.attempts || 0) + 1;
        const backoff = computeBackoffMs(attempts);
        await queuePut({
          ...item,
          attempts,
          lastError: `Erro ${res.status}`,
          nextRetryAt: Date.now() + backoff
        });
        continue;
      }
      await queueDelete(item.id);
      syncedAlunoIds.add(Number(item.alunoId));
      didSyncSomething = true;
      await updateQueueBadge();
    } catch (e) {
      const attempts = Number(item.attempts || 0) + 1;
      const backoff = computeBackoffMs(attempts);
      await queuePut({
        ...item,
        attempts,
        lastError: 'Sem conexão',
        nextRetryAt: Date.now() + backoff
      });
      return;
    }
  }

  if (sawAuthIssue) {
    showAlert('Para sincronizar pendências, faça login novamente.', 'warning');
  }

  const currentAlunoId = Number(document.body?.dataset?.alunoId || 0);
  if (didSyncSomething && currentAlunoId && syncedAlunoIds.has(currentAlunoId)) {
    location.reload();
  }
}

function setupAlunoOfflineForms() {
  const alunoId = document.body?.dataset?.alunoId;
  if (!alunoId) return;

  const forms = document.querySelectorAll('form');
  for (const form of forms) {
    const actionInput = form.querySelector('input[name="action"]');
    if (!actionInput) continue;

    form.addEventListener('submit', async (ev) => {
      if (navigator.onLine) return;

      const action = actionInput.value;
      if (action !== 'salvar_nota' && action !== 'salvar_observacao') return;

      ev.preventDefault();

      if (action === 'salvar_nota') {
        const disciplina = form.querySelector('[name="disciplina"]')?.value || '';
        const bimestre = form.querySelector('[name="bimestre"]')?.value || '';
        const valor = form.querySelector('[name="valor"]')?.value || '';
        await queueAdd({
          action,
          alunoId: Number(alunoId),
          disciplina,
          bimestre,
          valor,
          attempts: 0,
          lastError: '',
          nextRetryAt: 0,
          createdAt: Date.now()
        });
        await updateQueueBadge();
        showAlert('Sem internet: nota salva localmente. Será sincronizada quando a conexão voltar.', 'info');
        form.reset();
        return;
      }

      if (action === 'salvar_observacao') {
        const texto = form.querySelector('[name="texto"]')?.value || '';
        if (!texto.trim()) {
          showAlert('Digite uma observação antes de salvar.', 'warning');
          return;
        }
        await queueAdd({
          action,
          alunoId: Number(alunoId),
          texto,
          attempts: 0,
          lastError: '',
          nextRetryAt: 0,
          createdAt: Date.now()
        });
        await updateQueueBadge();
        showAlert('Sem internet: observação salva localmente. Será sincronizada quando a conexão voltar.', 'info');
        form.reset();
        return;
      }
    });
  }
}

window.addEventListener('online', () => {
  updateConnectionBadge();
  flushQueue().then(() => {
    updateQueueBadge();
    renderPendenciasPage();
    showAlert('Conexão restabelecida: sincronização iniciada.', 'success');
  });
});

window.addEventListener('offline', () => {
  updateConnectionBadge();
});

window.addEventListener('load', () => {
  updateConnectionBadge();
  setupAlunoOfflineForms();
  updateQueueBadge();
  renderPendenciasPage();
  setupPendenciasActions();
  setInterval(() => flushQueue(), 8000);
  setInterval(() => updateQueueBadge(), 8000);
  setInterval(() => updateConnectionBadge(), 8000);
});
