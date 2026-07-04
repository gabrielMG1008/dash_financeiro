// ═══════════════════════════════════════════
//  COMPONENT — RESERVA DE EMERGÊNCIA
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

const fmtBRL = v => 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

let dadosReserva = null;

export async function fetchReserva() {
  if (dadosReserva) return dadosReserva;
  const res = await fetch(`${API}/investimentos/reserva-emergencia`);
  if (!res.ok)
    throw new Error(`HTTP ${res.status}`);
  dadosReserva = await res.json();
  return dadosReserva;
}

// ── Card principal no painel ─────────────────────────────
export async function carregarReservaEmergencia() {
  const container = document.getElementById('reserva-emergencia-card');
  if (!container) return;

  try {
    const d   = await fetchReserva();
    const pct = d.progresso_pct;
    const cor = pct >= 100 ? 'var(--positive)' : pct >= 60 ? 'var(--accent)' : 'var(--warn)';

    container.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;">
        <span style="font-family:'DM Mono',monospace;font-size:18px;font-weight:500;color:var(--text);">${fmtBRL(d.total_investido)}</span>
        <span style="font-size:11px;color:${cor};font-weight:600;">${pct}%</span>
      </div>
      <div style="background:var(--bg-card2);border-radius:4px;height:5px;overflow:hidden;margin-bottom:6px;">
        <div style="width:${pct}%;height:100%;background:${cor};border-radius:4px;transition:width 0.8s ease;"></div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:10px;color:var(--text-muted);">
        <span>Meta: ${fmtBRL(d.meta)} (${d.meses}x custo mensal)</span>
        <span>${d.atingida ? '✔ atingida' : 'faltam ' + fmtBRL(d.faltam)}</span>
      </div>
      <div style="margin-top:8px;display:grid;grid-template-columns:1fr 1fr;gap:6px;">
        <div style="background:var(--bg-card2);border-radius:6px;padding:6px 8px;">
          <div style="font-size:9px;color:var(--text-dim);text-transform:uppercase;margin-bottom:2px;">CDB</div>
          <div style="font-size:12px;color:var(--accent);">${fmtBRL(d.total_cdb)}</div>
        </div>
        <div style="background:var(--bg-card2);border-radius:6px;padding:6px 8px;">
          <div style="font-size:9px;color:var(--text-dim);text-transform:uppercase;margin-bottom:2px;">Tesouro</div>
          <div style="font-size:12px;color:var(--accent);">${fmtBRL(d.total_tesouro)}</div>
        </div>
      </div>`;

  } catch (e) {
    container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ── Aside: barra de progresso compacta ──────────────────
export async function carregarReservaAside() {
  const container = document.getElementById('reserva-emergencia-aside');
  if (!container) return;

  try {
    const d   = await fetchReserva();
    const pct = d.progresso_pct;
    const cor = pct >= 100 ? 'var(--positive)' : pct >= 60 ? 'var(--accent)' : 'var(--warn)';

    container.innerHTML = `
      <div style="font-size:11px;color:var(--text-muted);margin-bottom:4px;">
        Reserva de emergência
        <span style="float:right;color:${cor};font-weight:600;">${pct}%</span>
      </div>
      <div style="background:var(--bg-card2);border-radius:4px;height:5px;overflow:hidden;">
        <div style="width:${pct}%;height:100%;background:${cor};border-radius:4px;transition:width 0.8s ease;"></div>
      </div>
      <div style="font-size:10px;color:var(--text-dim);margin-top:4px;">
        ${fmtBRL(d.total_investido)} de ${fmtBRL(d.meta)}
      </div>`;

  } catch (e) {
    container.innerHTML = `<span style="color:var(--negative);font-size:10px;">erro</span>`;
  }
}