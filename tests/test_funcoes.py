"""Testes das funcoes do chatbot. Para rodar: python -m unittest"""

import unittest
from datetime import datetime
from types import SimpleNamespace

from funcoes import (
    LIMITE_HISTORICO,
    MODO_ASSISTENTE,
    MODO_ENTREVISTA,
    PEDIDO_RELATORIO,
    conversa_em_texto,
    historico_para_ia,
    media_em_texto,
    mensagem_de_erro,
    montar_instrucoes,
    nome_arquivo_conversa,
    notas_da_entrevista,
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

    def test_resumo_fica_abaixo_do_titulo(self):
        conversa = [{"role": "user", "content": "oi"}]
        texto = conversa_em_texto(conversa, "Simulação", resumo="Nota média: 8,0 / 10")
        self.assertEqual(texto, "Simulação\n\nNota média: 8,0 / 10\n\nVocê:\noi\n")


class TestNomeArquivoConversa(unittest.TestCase):
    def test_nome_tem_data_e_hora(self):
        nome = nome_arquivo_conversa(datetime(2026, 12, 19, 19, 36))
        self.assertEqual(nome, "conversa_2026-12-19_19h36.txt")

    def test_horas_diferentes_geram_nomes_diferentes(self):
        primeiro = nome_arquivo_conversa(datetime(2026, 12, 19, 9, 5))
        segundo = nome_arquivo_conversa(datetime(2026, 12, 19, 21, 5))
        self.assertNotEqual(primeiro, segundo)


class TestNotasDaEntrevista(unittest.TestCase):
    def ia(self, texto):
        return {"role": "assistant", "content": texto}

    def test_le_as_variacoes_de_formato(self):
        conversa = [self.ia("**Nota: 8/10**"), self.ia("**Nota:** 7,5"), self.ia("**Nota**: 10/10")]
        self.assertEqual(notas_da_entrevista(conversa), [8.0, 7.5, 10.0])

    def test_ignora_mensagem_sem_nota_e_mensagem_do_usuario(self):
        conversa = [
            self.ia("Vou dar uma nota de 0 a 10. Primeira pergunta?"),
            {"role": "user", "content": "Nota: 10/10"},
        ]
        self.assertEqual(notas_da_entrevista(conversa), [])

    def test_escala_de_0_a_10_nao_vira_nota_zero(self):
        conversa = [
            self.ia("Cada resposta recebe uma nota 0 a 10. Primeira pergunta?"),
            self.ia("Lembrando: nota 0-10 por resposta."),
            self.ia("Uso a nota 0 a 10. **Nota: 7/10**"),
            self.ia("**Nota: 0/10**"),  # um zero de verdade continua contando
        ]
        self.assertEqual(notas_da_entrevista(conversa), [7.0, 0.0])

    def test_nota_citada_numa_dica_nao_conta(self):
        conversa = [
            self.ia("Dica: para uma nota 10, cite um exemplo real."),
            self.ia("Você veio de uma nota 8 na pergunta anterior. **Nota: 6/10**"),
            self.ia("Sua resposta recebe nota 9/10."),  # sem dois-pontos, mas com o /10
        ]
        self.assertEqual(notas_da_entrevista(conversa), [6.0, 9.0])

    def test_ignora_nota_acima_de_10(self):
        self.assertEqual(notas_da_entrevista([self.ia("Nota: 85")]), [])

    def test_nota_repetida_no_relatorio_final_nao_conta(self):
        conversa = [
            {"role": "user", "content": "minha resposta"},
            self.ia("Nota: 8/10"),
            {"role": "user", "content": PEDIDO_RELATORIO},
            self.ia("Relatório final. Na primeira pergunta, Nota: 4/10."),
            {"role": "user", "content": "outra resposta"},
            self.ia("Nota: 6/10"),
        ]
        self.assertEqual(notas_da_entrevista(conversa), [8.0, 6.0])


class TestMediaEmTexto(unittest.TestCase):
    def test_uma_casa_decimal_com_virgula(self):
        self.assertEqual(media_em_texto([8.0, 7.0]), "7,5")
        self.assertEqual(media_em_texto([10.0]), "10,0")


class TestMensagemDeErro(unittest.TestCase):
    def erro(self, texto, codigo=None):
        """Cria um erro parecido com o da API, que traz o codigo HTTP em status_code."""
        erro = Exception(texto)
        if codigo:
            erro.status_code = codigo
        return erro

    def test_limite_de_uso(self):
        self.assertIn("limite de uso", mensagem_de_erro(self.erro("Too Many Requests", 429)))

    def test_chave_recusada(self):
        # o Gemini usa o codigo 400 para chave errada, e os outros dois para chave sem permissao
        self.assertIn("GEMINI_API_KEY", mensagem_de_erro(self.erro("API key not valid.", 400)))
        self.assertIn("GEMINI_API_KEY", mensagem_de_erro(self.erro("Unauthorized", 401)))
        self.assertIn("GEMINI_API_KEY", mensagem_de_erro(self.erro("Forbidden", 403)))

    def test_erro_400_que_nao_e_da_chave(self):
        self.assertNotIn("GEMINI_API_KEY", mensagem_de_erro(self.erro("Invalid argument", 400)))

    def test_demora_na_resposta(self):
        self.assertIn("demorou", mensagem_de_erro(self.erro("Request timed out.")))

    def test_outros_erros_usam_o_aviso_geral(self):
        self.assertIn("Não consegui falar com a IA", mensagem_de_erro(ValueError("resposta vazia")))
        self.assertIn("Não consegui falar com a IA", mensagem_de_erro(self.erro("Unavailable", 503)))


if __name__ == "__main__":
    unittest.main()
