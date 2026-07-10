# ═══════════════════════════════════════════
#  METAS — Models
# ═══════════════════════════════════════════
from dataclasses import dataclass, field
from typing import Optional
import uuid


@dataclass
class Objetivo:
    nome:          str
    custo:         float
    painel:        str            # 'pessoal' | 'investimentos' | 'negocios'
    id:            str  = field(default_factory=lambda: str(uuid.uuid4())[:8])
    em_foco:       bool = False
    concluido:     bool = False
    data_conclusao: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id":             self.id,
            "nome":           self.nome,
            "custo":          self.custo,
            "painel":         self.painel,
            "em_foco":        self.em_foco,
            "concluido":      self.concluido,
            "data_conclusao": self.data_conclusao,
        }

    @staticmethod
    def from_dict(d: dict) -> "Objetivo":
        return Objetivo(
            id             = d.get("id", str(uuid.uuid4())[:8]),
            nome           = d["nome"],
            custo          = float(d["custo"]),
            painel         = d.get("painel", "pessoal"),
            em_foco        = d.get("em_foco", False),
            concluido      = d.get("concluido", False),
            data_conclusao = d.get("data_conclusao"),
        )