// ═══════════════════════════════════════════
//  APP — ENTRY POINT
// ═══════════════════════════════════════════

// ── Pessoal ──────────────────────────────
import { carregarResumo } from './paginas/pessoal/components/resumoCards.js';
import { carregarHistorico } from './paginas/pessoal/components/historicoChart.js';
import { carregarAcumulado } from './paginas/pessoal/components/acumuladoChart.js';
import { carregarAnalise } from './paginas/pessoal/pages/dashboards.js';
import { switchTab } from './paginas/pessoal/components/sidebar.js';
import { mostrarGrafico, mostrarRelatorio, fecharModal } from './paginas/pessoal/components/modalGrafico.js';

// ── Investimentos ─────────────────────────
import { carregarTudoInvest } from './paginas/investimento/pages/investimentos.js';
import { carregarBolaDeNeveAside, abrirModalBolaDeNeve, fecharModalBolaDeNeve } from './paginas/investimento/components/bolaDeNeveModal.js';
import { abrirModalAportes, abrirModalDesempenho, abrirModalReserva } from './paginas/investimento/components/investModais.js';
import { abrirModalComparativo, abrirModalRisco } from './paginas/investimento/components/comparativoRisco.js';
import { abrirSimuladorInvest, abrirSimuladorCompra } from './paginas/simulador/simuladores.js';
import { carregarReservaEmergencia, carregarReservaAside } from './paginas/investimento/components/reservaEmergencia.js';

// ── Central de Inteligência ────────────
import { carregarTudoCentral } from './paginas/central/pages/central.js';
import { iniciarResumoFalado } from './paginas/central/components/resumoFalado.js';

// ── Metas ──────────────────────────────────
import { carregarTudoMetas } from './paginas/metas/pages/metas.js';
// metas.js já expõe abrirModalObjetivos, fecharModalObjetivos, metasCriarObjetivo,
// metasDefinirFoco, metasConcluir e metasDeletar diretamente no window.

Chart.register(ChartZoom);

// ═══════════════════════════════════════════
//  INICIALIZAÇÃO
// ═══════════════════════════════════════════
window.addEventListener('DOMContentLoaded', () => {
  const hoje = new Date();
  const mesAtual = hoje.toISOString().slice(0, 7);

  document.getElementById('mes-input').value = mesAtual;
  document.getElementById('mes-input-invest').value = mesAtual;

  const upEl = document.getElementById('last-update');
  if (upEl) {
    upEl.textContent = hoje.toLocaleString('pt-BR', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit'
    });
  }

  switchTab('central');
});

function carregarTudo() {
  carregarResumo();
  carregarHistorico();
  carregarAcumulado();
  carregarAnalise();
}

window.fecharModal = () => {
  fecharModal();
  const container = document.getElementById('invest-modal-conteudo');
  if (container) container.remove();
  const tabela = document.getElementById('bola-neve-tabela');
  if (tabela) tabela.remove();
  document.getElementById('graficoCanvas').style.display = 'block';
};

// Expõe funções para chamada via HTML (onclick, etc.)
window.switchTab                 = switchTab;
window.mostrarGrafico             = mostrarGrafico;
window.mostrarRelatorio           = mostrarRelatorio;
window.fecharModal                = fecharModal;
window.carregarTudo               = carregarTudo;
window.carregarTudoInvest         = carregarTudoInvest;
window.carregarTudoMetas          = carregarTudoMetas;
window.carregarTudoCentral        = carregarTudoCentral;
window.centralVerResumo           = iniciarResumoFalado;
window.verExtratos                = () => alert('Módulo de extratos — em breve.');
window.abrirModalBolaDeNeve        = abrirModalBolaDeNeve;
window.fecharModalBolaDeNeve       = fecharModalBolaDeNeve;
window.abrirModalAportes           = abrirModalAportes;
window.abrirModalDesempenho        = abrirModalDesempenho;
window.abrirModalReserva           = abrirModalReserva;
window.abrirModalComparativo       = abrirModalComparativo;
window.abrirModalRisco             = abrirModalRisco;
window.abrirSimuladorInvest        = abrirSimuladorInvest;
window.abrirSimuladorCompra        = abrirSimuladorCompra;
window.carregarBolaDeNeveAside     = carregarBolaDeNeveAside;
window.carregarReservaAside        = carregarReservaAside;
window.carregarReservaEmergencia   = carregarReservaEmergencia;