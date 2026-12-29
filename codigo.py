from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
from openai import OpenAI

from funcoes import (
    MODELO,
    MODO_ASSISTENTE,
    MODO_ENTREVISTA,
    PEDIDO_RELATORIO,
    TIPOS_ENTREVISTA,
    conversa_em_texto,
    historico_para_ia,
    media_em_texto,
    montar_instrucoes,
    nome_arquivo_conversa,
    notas_da_entrevista,
    pedacos_de_texto,
)


def pedir_relatorio():
    """Roda quando o botao do relatorio e clicado, antes de a pagina ser montada de novo."""
    st.session_state["pediu_relatorio"] = True


# configurar a aba do navegador (titulo e icone)
st.set_page_config(page_title="Chatbot de IA", page_icon="🤖")


# sem a chave da API o chatbot nao funciona: avisa como configurar em vez de quebrar
try:
    tem_chave = "GEMINI_API_KEY" in st.secrets
except Exception:
    # em algumas versoes do Streamlit, ler st.secrets sem o arquivo de segredos da erro
    tem_chave = False

if not tem_chave:
    st.error(
        "Chave da API não encontrada. Crie o arquivo `.streamlit/secrets.toml` "
        'com a linha `GEMINI_API_KEY = "sua-chave-aqui"` e rode o app de novo.'
    )
    st.stop()

modelo_ia = OpenAI(
    api_key=st.secrets["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai",
    timeout=90,      # espera no maximo 90 segundos pela resposta da IA
    max_retries=0,   # se der erro, avisa na hora em vez de tentar de novo
)


# criar historico de mensagens
if "lista_mensagens" not in st.session_state:
    st.session_state.lista_mensagens = []

# barra lateral com as configuracoes
with st.sidebar:
    st.header("Configurações")
    modo = st.radio("Modo", [MODO_ASSISTENTE, MODO_ENTREVISTA])

    # vaga e tipo so aparecem no simulador de entrevista
    vaga = None
    tipo = None
    if modo == MODO_ENTREVISTA:
        vaga_digitada = st.text_input("Vaga", placeholder="Ex.: Estágio em desenvolvimento")
        vaga = vaga_digitada.strip() or "uma vaga de estágio"
        tipo = st.radio("Tipo de entrevista", TIPOS_ENTREVISTA)

    if st.button("Nova conversa"):
        st.session_state["lista_mensagens"] = []

# se o usuario trocar o modo, a vaga ou o tipo, comeca uma conversa nova
configuracao_atual = (modo, vaga, tipo)
if st.session_state.get("configuracao") != configuracao_atual:
    st.session_state["configuracao"] = configuracao_atual
    st.session_state["lista_mensagens"] = []


# textos e icones que mudam conforme o modo
if modo == MODO_ASSISTENTE:
    subtitulo = "Converse com uma IA sobre qualquer assunto."
    boas_vindas = (
        "Olá! Sou o seu assistente de IA. Pode me perguntar qualquer coisa. "
        "Para treinar para uma entrevista, troque o modo na barra lateral."
    )
    campo_texto = "Escreva sua mensagem aqui"
    avatar_ia = "🤖"
    nome_ia = "IA"
    titulo_conversa = "Conversa com o assistente de IA"
else:
    subtitulo = "Treine para entrevistas de emprego com uma IA que pergunta, corrige e dá nota."
    boas_vindas = (
        f"Olá! Vou ser seu entrevistador para **{vaga}**, em uma entrevista **{tipo}**. "
        "Para mudar a vaga, use a barra lateral. Quando estiver pronto, escreva **começar**."
    )
    campo_texto = "Escreva sua resposta aqui"
    avatar_ia = "🧑‍💼"
    nome_ia = "Entrevistador"
    titulo_conversa = f"Simulação de entrevista: {vaga} ({tipo})"

AVATARES = {
    "user": "🙋",
    "assistant": avatar_ia,
}


st.title("🤖 Chatbot de IA")
st.caption(subtitulo)

# limite de caracteres por mensagem, para evitar perguntas gigantes (lentas e caras)
mensagem_usuario = st.chat_input(campo_texto, max_chars=2000)

# o botao do relatorio final funciona como se o usuario tivesse escrito o pedido no chat
# o pop le o aviso e ja apaga, para o relatorio nao ser pedido de novo na proxima mensagem
pediu_relatorio = st.session_state.pop("pediu_relatorio", False)
if pediu_relatorio:
    mensagem_usuario = PEDIDO_RELATORIO


# mensagem de boas-vindas enquanto a conversa estiver vazia
if not st.session_state["lista_mensagens"] and not mensagem_usuario:
    st.chat_message("assistant", avatar=AVATARES["assistant"]).write(boas_vindas)


# mostrar historico de mensagens
for mensagem in st.session_state["lista_mensagens"]:
    quem_enviou = mensagem["role"]
    texto_mensagem = mensagem["content"]

    st.chat_message(quem_enviou, avatar=AVATARES[quem_enviou]).write(texto_mensagem)


if mensagem_usuario:

    # exibir a mensagem do usuario na tela e guardar no historico
    st.chat_message("user", avatar=AVATARES["user"]).write(mensagem_usuario)

    mensagem1 = {
        "role": "user",
        "content": mensagem_usuario
    }

    st.session_state["lista_mensagens"].append(mensagem1)


    # pegar a resposta da IA em streaming e mostrar no chat conforme ela chega
    instrucoes = {"role": "system", "content": montar_instrucoes(modo, vaga, tipo)}

    # o relatorio precisa da entrevista inteira; nas outras mensagens vao so as mais recentes
    if pediu_relatorio:
        historico = st.session_state["lista_mensagens"]
    else:
        historico = historico_para_ia(st.session_state["lista_mensagens"])

    try:
        with st.chat_message("assistant", avatar=AVATARES["assistant"]):
            # mostra "Pensando..." enquanto a IA nao comeca a responder
            with st.spinner("Pensando..."):
                resposta_ia = modelo_ia.chat.completions.create(
                    messages=[instrucoes] + historico,
                    model=MODELO,
                    stream=True
                )

            resposta_modelo = st.write_stream(pedacos_de_texto(resposta_ia))

        # as vezes a API responde sem nenhum texto: trata como erro para nao guardar uma mensagem vazia
        if not resposta_modelo:
            raise ValueError("a IA devolveu uma resposta vazia")
    except Exception as erro:
        # tira a mensagem do usuario do historico para ele poder tentar de novo
        st.session_state["lista_mensagens"].pop()
        st.error("Não consegui falar com a IA agora. Tente de novo em alguns segundos.")
        st.caption(f"Detalhe do erro: {erro}")
    else:
        # deu tudo certo: guarda a resposta no historico
        mensagem2 = {
            "role": "assistant",
            "content": resposta_modelo
        }

        st.session_state["lista_mensagens"].append(mensagem2)


# nota media do simulador (fica no fim para ja contar a ultima resposta)
resumo_conversa = ""
if modo == MODO_ENTREVISTA:
    notas = notas_da_entrevista(st.session_state["lista_mensagens"])
    if notas:
        media = media_em_texto(notas)
        resumo_conversa = f"Nota média: {media} / 10 (respostas avaliadas: {len(notas)})"
        st.sidebar.metric("Nota média", f"{media} / 10")
        st.sidebar.caption(f"Respostas avaliadas: {len(notas)}")
        st.sidebar.button("Gerar relatório final", on_click=pedir_relatorio)


# botao para baixar a conversa em .txt (fica no fim para ja incluir a ultima resposta)
if st.session_state["lista_mensagens"]:
    st.sidebar.download_button(
        "Baixar conversa",
        data=conversa_em_texto(st.session_state["lista_mensagens"], titulo_conversa, nome_ia, resumo_conversa),
        file_name=nome_arquivo_conversa(datetime.now(ZoneInfo("America/Sao_Paulo"))),  # hora do Brasil, mesmo rodando num servidor de fora
        mime="text/plain",
    )
