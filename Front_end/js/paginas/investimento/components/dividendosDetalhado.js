// ═══════════════════════════════════════════
//  COMPONENT — DIVIDENDOS DETALHADO
//  Tabela: FII | pagamentos | total recebido
//  + detalhes de cada crédito identificado
// ═══════════════════════════════════════════
import { fetchDividendosPorTicker, fetchDividendosIdentificados } from '../services/investService.js';

const fmtBRL = v => v != null
  ? 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  : '—';

export async function carregarDividendosDetalhado() {
  const container = document.getElementById('dividendos-detalhado');
  if (!container) return;

  container.innerHTML = '<div class="loading"><span class="spinner"></span>identificando dividendos…</div>';

  try {
    const [resumo, detalhes] = await Promise.all([
      fetchDividendosPorTicker(),
      fetchDividendosIdentificados()
    ]);

    const identificados = detalhes.filter(d => d.ticker !== '?');
    const naoAtribuidos = detalhes.filter(d => d.ticker === '?');

    // ── Tabela resumo por ticker ──
    const linhasResumo = resumo.map(d => `
      <tr>
        <td><strong style="color:var(--accent)">${d.ticker}</strong></td>
        <td style="color:var(--text-muted)">${d.n_pagamentos}x</td>
        <td style="color:var(--positive)">${fmtBRL(d.total_recebido)}</td>
      </tr>
    `).join('');

    // ── Tabela detalhes ──
    const linhasDetalhes = identificados.map(d => `
      <tr>
        <td><strong style="color:var(--accent)">${d.ticker}</strong></td>
        <td style="color:var(--text-muted)">${d.data_credito}</td>
        <td>${fmtBRL(d.valor_recebido)}</td>
        <td style="color:var(--text-muted);font-size:10px;">${fmtBRL(d.provento_esperado)}</td>
        <td style="color:var(--text-muted);font-size:10px;">${d.div_por_cota != null ? 'R$ ' + Number(d.div_por_cota).toFixed(4) : '—'}</td>
        <td style="color:var(--text-muted);font-size:10px;">${d.cotas_estimadas ?? '—'}</td>
      </tr>
    `).join('');

    const linhasNaoAtrib = naoAtribuidos.map(d => `
      <tr>
        <td style="color:var(--text-dim)">?</td>
        <td style="color:var(--text-muted)">${d.data_credito}</td>
        <td style="color:var(--text-dim)">${fmtBRL(d.valor_recebido)}</td>
        <td colspan="3" style="color:var(--text-dim);font-size:10px;">não identificado</td>
      </tr>
    `).join('');

    container.innerHTML = `
      <div style="display:grid; grid-template-columns:1fr 2fr; gap:16px;">

        <!-- Resumo por ticker -->
        <div>
          <div style="font-size:10px;color:var(--text-dim);text-transform:uppercase;letter-spacing:0.08em;margin-bottom:8px;">Por ativo</div>
          <table style="width:100%;border-collapse:collapse;font-size:12px;">
            <thead>
              <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.06em;">
                <th style="padding:6px;text-align:left;">Ativo</th>
                <th style="padding:6px;text-align:left;">Pagtos</th>
                <th style="padding:6px;text-align:left;">Total</th>
              </tr>
            </thead>
            <tbody>${linhasResumo}</tbody>
          </table>
        </div>

        <!-- Detalhes por crédito -->
        <div>
          <div style="font-size:10px;color:var(--text-dim);text-transform:uppercase;letter-spacing:0.08em;margin-bottom:8px;">Histórico de créditos</div>
          <table style="width:100%;border-collapse:collapse;font-size:11px;">
            <thead>
              <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.06em;">
                <th style="padding:6px;text-align:left;">Ativo</th>
                <th style="padding:6px;text-align:left;">Data</th>
                <th style="padding:6px;text-align:left;">Recebido</th>
                <th style="padding:6px;text-align:left;">Esperado</th>
                <th style="padding:6px;text-align:left;">Div/cota</th>
                <th style="padding:6px;text-align:left;">Cotas</th>
              </tr>
            </thead>
            <tbody>
              ${linhasDetalhes}
              ${linhasNaoAtrib}
            </tbody>
          </table>
        </div>

      </div>`;

  } catch (e) {
    container.innerHTML = `<div class="error-state">Erro ao carregar dividendos: ${e.message}</div>`;
  }
}