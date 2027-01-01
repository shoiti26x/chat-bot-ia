"""Constantes e funcoes do chatbot que nao dependem da interface do Streamlit.

Ficam separadas do codigo.py para poderem ser testadas sem abrir o app.
"""

import re

# modos de uso do chatbot
MODO_ASSISTENTE = "Assistente geral"
MODO_ENTREVISTA = "Simulador de entrevista"

# tipos de entrevista do simulador
TIPOS_ENTREVISTA = ["Mista", "Técnica", "Comportamental (RH)"]

# quantas mensagens do historico vao para a IA a cada pergunta
# conversas longas ficam lentas e caras, entao mandamos so as mais recentes:
# as 10 ultimas trocas (pergunta + resposta) mais a pergunta atual = 21
LIMITE_HISTORICO = 21

# mensagem enviada quando o usuario clica no botao "Gerar relatório final" do simulador
PEDIDO_RELATORIO = (
    "Quero encerrar a entrevista. Monte o relatório final com base em todas as minhas respostas: "
    "um resumo do meu desempenho, os meus pontos fortes, os pontos a melhorar e o que estudar "
    "antes da próxima entrevista. Não faça uma nova pergunta."
)

# como encontrar a nota no texto da IA, dividido em partes para ficar mais facil de ler
PADRAO_NOTA = (
    r"\bnota"
    r"(?=[\s*]*:|[\s*]*\d+(?:[.,]\d+)?\s*/\s*10\b)"  # so continua se tiver ":" ou "/10" na nota
    r"[\s*:]*"                                       # espacos, dois-pontos e o ** do negrito
    r"(?!0\s*(?:a|-|–)\s*10\b)"                      # recusa o "0" que e so o comeco da escala de 0 a 10
    r"(\d+(?:[.,]\d+)?)"                             # o numero da nota, com ou sem casa decimal
)

# modelo de IA usado nas respostas
MODELO = "gemini-flash-lite-latest"


def montar_instrucoes(modo, vaga, tipo):
    """Monta a mensagem de sistema, que define como a IA se comporta.

    No modo assistente, devolve uma instrucao geral. No simulador, devolve as
    regras da entrevista para a vaga e o tipo de entrevista escolhidos.
    """
    if modo == MODO_ASSISTENTE:
        return (
            "Você é um assistente simpático e direto, que responde sempre em português do Brasil. "
            "Explique as coisas de forma simples, com exemplos quando ajudar, "
            "e diga quando não souber algo em vez de inventar."
        )

    return (
        "Você é um entrevistador experiente, conduzindo uma entrevista de emprego "
        f"para a vaga: {vaga}. Tipo de entrevista: {tipo}.\n\n"
        "Regras:\n"
        "- Adapte as perguntas à vaga. Na entrevista técnica, pergunte sobre os conhecimentos "
        "da área. Na comportamental, pergunte sobre experiências, trabalho em equipe e motivação. "
        "Na mista, alterne entre os dois tipos.\n"
        "- Faça uma pergunta por vez e espere a resposta do candidato.\n"
        "- Depois de cada resposta, dê uma nota de 0 a 10 no formato **Nota: 8/10**, "
        "diga o que ficou bom, "
        "o que faltou e mostre uma resposta modelo curta. Em seguida, faça a próxima pergunta.\n"
        "- Aumente a dificuldade aos poucos, conforme o candidato for bem.\n"
        "- Se o candidato pedir uma dica, dê uma pista sem entregar a resposta.\n"
        "- Responda sempre em português do Brasil, em tom profissional e encorajador."
    )


def pedacos_de_texto(resposta_ia):
    """Gerador que entrega so o texto de cada pedaco da resposta, conforme ele chega.

    Pula os pedacos sem texto, que a API as vezes manda so com informacao tecnica.
    """
    for pedaco in resposta_ia:
        if pedaco.choices and pedaco.choices[0].delta.content:
            yield pedaco.choices[0].delta.content


def mensagem_de_erro(erro):
    """Escolhe o aviso para o usuario conforme o motivo do erro, para ele saber o que fazer.

    Os erros da API trazem o codigo HTTP em status_code. Os outros (como demora na resposta)
    nao tem esse codigo, por isso o getattr devolve None em vez de quebrar.
    """
    codigo = getattr(erro, "status_code", None)
    texto = str(erro).lower()

    if codigo == 429:
        return "O limite de uso da API foi atingido. Espere um pouco e tente de novo."
    # o Gemini responde 400 quando a chave esta errada, mas esse codigo tambem serve para outros erros
    if codigo in (401, 403) or (codigo == 400 and "api key" in texto):
        return "A chave da API foi recusada. Confira a `GEMINI_API_KEY` no arquivo `.streamlit/secrets.toml`."
    if "timed out" in texto:
        return "A IA demorou demais para responder. Tente de novo em alguns segundos."
    return "Não consegui falar com a IA agora. Tente de novo em alguns segundos."


def historico_para_ia(lista_mensagens, limite=LIMITE_HISTORICO):
    """Devolve so as mensagens mais recentes, que sao as enviadas para a IA.

    A conversa inteira continua guardada na tela: so o que vai para a API e cortado.
    """
    return lista_mensagens[-limite:]


def conversa_em_texto(lista_mensagens, titulo, nome_ia="IA", resumo=""):
    """Monta a conversa em texto simples, para o usuario baixar e guardar.

    Cada mensagem vira um bloco com quem falou e o que disse, separado por uma linha em branco.
    O resumo, se tiver, fica logo abaixo do titulo (ex.: a nota media do simulador).
    """
    nomes = {"user": "Você", "assistant": nome_ia}
    blocos = [titulo]
    if resumo:
        blocos.append(resumo)
    for mensagem in lista_mensagens:
        blocos.append(f"{nomes[mensagem['role']]}:\n{mensagem['content']}")
    return "\n\n".join(blocos) + "\n"


def nome_arquivo_conversa(data_hora):
    """Monta o nome do arquivo da conversa com a data e a hora, por exemplo conversa_2026-12-19_19h36.txt.

    Assim cada conversa baixada tem um nome diferente e uma nao substitui a outra na pasta.
    """
    return data_hora.strftime("conversa_%Y-%m-%d_%Hh%M.txt")


def notas_da_entrevista(lista_mensagens):
    """Devolve as notas que a IA deu no simulador, na ordem em que apareceram.

    Procura "Nota: 8/10" nas mensagens da IA e aceita variacoes, como "**Nota:** 7,5".
    So vale com dois-pontos ("Nota: 8") ou com o "/10" ("nota 8/10"): assim uma dica como
    "para uma nota 10, cite um exemplo" nao entra na media como se fosse uma avaliacao.
    Conta no maximo uma nota por mensagem, porque a IA avalia uma resposta por vez.
    Nao conta a escala ("nota 0 a 10" ou "nota 0-10"), que a IA cita ao explicar as regras.
    Pula o relatorio final, que pode repetir notas que ja foram contadas.
    """
    notas = []
    ultima_do_usuario = None
    for mensagem in lista_mensagens:
        if mensagem["role"] != "assistant":
            ultima_do_usuario = mensagem["content"]
            continue
        if ultima_do_usuario == PEDIDO_RELATORIO:
            continue
        achado = re.search(PADRAO_NOTA, mensagem["content"], re.IGNORECASE)
        if achado:
            nota = float(achado.group(1).replace(",", "."))
            if nota <= 10:
                notas.append(nota)
    return notas


def media_em_texto(notas):
    """Media das notas com uma casa decimal e virgula, por exemplo "7,5"."""
    return f"{sum(notas) / len(notas):.1f}".replace(".", ",")
