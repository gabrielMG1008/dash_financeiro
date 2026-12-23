// ═══════════════════════════════════════════
//  PAGE — INVESTIMENTOS
// ═══════════════════════════════════════════
import { carregarResumoInvest }    from '../components/resumoCards.js';
import { carregarCarteira }        from '../components/carteiraPie.js';
import { carregarHistoricoAportes } from '../components/historicoChart.js';
//import { carregarDividendos }      from '../components/dividendosChart.js';
import { carregarCarteiraDetalhada } from '../components/carteiraDetalhada.js';
import { carregarDividendosDetalhado } from '../components/dividendosDetalhado.js';
import { carregarDividendosEvolucao } from '../components/dividendosEvolucaoChart.js';
import { carregarBolaDeNeveAside } from '../components/bolaDeNeveModal.js';
import { carregarReservaEmergencia, carregarReservaAside } from '../components/reservaEmergencia.js';
import { carregarComparativo, carregarRisco, carregarRendaFixa } from '../components/comparativoRisco.js';

export function carregarTudoInvest() {
  carregarResumoInvest();
  carregarCarteira();
  carregarHistoricoAportes();
  //carregarDividendos();
  carregarCarteiraDetalhada();
  carregarDividendosDetalhado();
  carregarDividendosEvolucao();
  carregarReservaEmergencia(); 
  carregarComparativo();
  carregarRisco();
  carregarRendaFixa();
}