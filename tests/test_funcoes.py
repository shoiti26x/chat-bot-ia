"""Testes das funcoes do chatbot. Para rodar: python -m unittest"""

import unittest
from datetime import datetime
from types import SimpleNamespace

from funcoes import (
    LIMITE_HISTORICO,
    MODO_ASSISTENTE,
    MODO_ENTREVISTA,
    conversa_em_texto,
    historico_para_ia,
    montar_instrucoes,
    nome_arquivo_conversa,
    pedacos_de_texto,
)


def pedaco(texto):
    """Cria um pedaco de resposta no mesmo formato que a API devolve."""
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto))])


class TestMontarInstrucoes(unittest.TestCase):
    def test_modo_assistente_usa_instrucao_geral(self):
        instrucao = montar_instrucoes(MODO_ASSISTENTE, None, None)
        self.assertIn("assistente", instrucao)
        self.assertNotIn("entrevistador", instrucao)

    def test_modo_entrevista_inclui_vaga_e_tipo(self):
        instrucao = montar_instrucoes(MODO_ENTREVISTA, "Estágio em IA", "Técnica")
        self.assertIn("entrevistador", instrucao)
        self.assertIn("Estágio em IA", instrucao)
        self.assertIn("Técnica", instrucao)

    def test_modo_entrevista_pede_nota(self):
        instrucao = montar_instrucoes(MODO_ENTREVISTA, "Qualquer vaga", "Mista")
        self.assertIn("Nota", instrucao)


class TestPedacosDeTexto(unittest.TestCase):
    def test_junta_so_os_textos(self):
        resposta = [pedaco("Olá"), pedaco(", tudo "), pedaco("bem?")]
        self.assertEqual("".join(pedacos_de_texto(resposta)), "Olá, tudo bem?")

    def test_pula_pedacos_vazios_e_sem_choices(self):
        resposta = [pedaco("Oi"), pedaco(None), pedaco(""), SimpleNamespace(choices=[]), pedaco("!")]
        self.assertEqual(list(pedacos_de_texto(resposta)), ["Oi", "!"])


class TestHistoricoParaIa(unittest.TestCase):
    def test_conversa_curta_vai_inteira(self):
        conversa = [{"role": "user", "content": "oi"}]
        self.assertEqual(historico_para_ia(conversa), conversa)

    def test_conversa_longa_e_cortada_no_limite(self):
        conversa = [{"role": "user", "content": str(i)} for i in range(50)]
        enviado = historico_para_ia(conversa)
        self.assertEqual(len(enviado), LIMITE_HISTORICO)
        self.assertEqual(enviado[-1]["content"], "49")

    def test_corte_comeca_numa_pergunta(self):
        # 15 trocas completas + a pergunta atual
        conversa = []
        for i in range(15):
            conversa.append({"role": "user", "content": f"pergunta {i}"})
            conversa.append({"role": "assistant", "content": f"resposta {i}"})
        conversa.append({"role": "user", "content": "pergunta atual"})
        enviado = historico_para_ia(conversa)
        self.assertEqual(enviado[0]["role"], "user")
        self.assertEqual(enviado[-1]["content"], "pergunta atual")


class TestConversaEmTexto(unittest.TestCase):
    def test_monta_texto_com_titulo_e_quem_falou(self):
        conversa = [
            {"role": "user", "content": "começar"},
            {"role": "assistant", "content": "Primeira pergunta?"},
        ]
        texto = conversa_em_texto(conversa, "Simulação de entrevista", "Entrevistador")
        self.assertEqual(
            texto,
            "Simulação de entrevista\n\nVocê:\ncomeçar\n\nEntrevistador:\nPrimeira pergunta?\n",
        )

    def test_nome_padrao_da_ia(self):
        texto = conversa_em_texto([{"role": "assistant", "content": "Oi"}], "Conversa")
        self.assertIn("IA:\nOi", texto)


if __name__ == "__main__":
    unittest.main()


class TestNomeArquivoConversa(unittest.TestCase):
    def test_nome_tem_data_e_hora(self):
        nome = nome_arquivo_conversa(datetime(2026, 12, 19, 19, 36))
        self.assertEqual(nome, "conversa_2026-12-19_19h36.txt")

    def test_horas_diferentes_geram_nomes_diferentes(self):
        primeiro = nome_arquivo_conversa(datetime(2026, 12, 19, 9, 5))
        segundo = nome_arquivo_conversa(datetime(2026, 12, 19, 21, 5))
        self.assertNotEqual(primeiro, segundo)
