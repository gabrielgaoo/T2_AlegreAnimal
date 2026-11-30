"""Interface gráfica (Streamlit) do sistema AlegreAnimal.

Executar com:  streamlit run interface.py

Usa os mesmos dados e regras do main.py (versão de terminal). As duas versões
leem e gravam o mesmo dados.json, então podem ser usadas lado a lado.
"""

import calendar
import os
from datetime import date, datetime

import streamlit as st

import main
from main import HORARIOS, buscar_por_id, horarios_livres, proximo_id
from storage import carregar, salvar

PASTA = os.path.dirname(os.path.abspath(__file__))
IMAGEM_PETS = os.path.join(PASTA, "assets", "pets.png")

# Login fixo (a interface é um extra do trabalho, não há cadastro de usuários)
USUARIO = "admin"
SENHA = "admin"

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
         "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
DIAS_SEMANA = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]

st.set_page_config(page_title="AlegreAnimal - Sistema de Agendamento", page_icon="🐾", layout="wide")

# Relê o arquivo a cada interação para enxergar alterações feitas pelo terminal.
# Atualiza o dicionário do main.py "no lugar", porque as funções de lá
# (ex.: horarios_livres) usam essa mesma variável.
main.DADOS.clear()
main.DADOS.update(carregar())
DADOS = main.DADOS

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    .titulo-logo {font-size: 3.6rem !important; font-weight: 800; line-height: 1.1; margin: 0;}
    .titulo-logo span, .laranja {color: #E07A1F;}
    .subtitulo {font-size: 1.2rem !important; margin-top: .3rem;}
    .sublinhado {width: 230px; height: 4px; border-radius: 4px; background: #E07A1F; margin: .4rem 0 1rem;}
    [data-testid="stSidebar"] .titulo-logo {font-size: 2.1rem !important; color: #FFF3E6;}
    [data-testid="stSidebar"] .subtitulo {font-size: .85rem !important;}
    [data-testid="stSidebar"] .stButton button {justify-content: flex-start !important; padding-left: 1rem;}
    [data-testid="stSidebar"] .stButton button * {justify-content: flex-start !important; font-size: 1.02rem;}
    [class*="st-key-card"] {background: #FFF8F2;}
    .cabecalho {background: #F6E1CC; border-radius: .9rem; padding: 1rem 1.4rem; margin-bottom: 1rem;
                display: flex; justify-content: space-between; align-items: center;}
    .cabecalho h2 {margin: 0; padding: 0;}
    .data-hora {background: #6B3A1E; color: #FFF3E6; border-radius: .6rem; padding: .5rem 1rem; font-weight: 600;}
    .ag-item {line-height: 1.45;}
    .ag-item b {color: #6B3A1E;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------

def avisar(texto, tipo="sucesso"):
    # Guarda a mensagem para mostrar depois do st.rerun()
    st.session_state["aviso"] = (texto, tipo)


def mostrar_aviso():
    if "aviso" in st.session_state:
        texto, tipo = st.session_state.pop("aviso")
        if tipo == "sucesso":
            st.toast(texto, icon="✅")
        else:
            st.toast(texto, icon="⚠️")


def nome_de(lista, id_item):
    item = buscar_por_id(DADOS[lista], id_item)
    return item["nome"] if item else "(removido)"


def moeda(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def data_real(ag):
    return datetime.strptime(ag["data"], "%d/%m/%Y")


def agendamentos_ordenados(lista=None):
    lista = DADOS["agendamentos"] if lista is None else lista
    return sorted(lista, key=lambda ag: (data_real(ag), ag["horario"]))


def titulo_logo(subtitulo=True):
    html = '<div class="titulo-logo">Alegre<span>Animal</span></div>'
    if subtitulo:
        html += '<div class="subtitulo">Cuidado e bem-estar em primeiro lugar!</div><div class="sublinhado"></div>'
    st.markdown(html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Janelas de diálogo
# ---------------------------------------------------------------------------

@st.dialog("Confirmação")
def dialogo_confirmar(mensagem, acao, sucesso):
    st.write(mensagem)
    c1, c2 = st.columns(2)
    if c1.button("Sim, confirmar", type="primary", width="stretch"):
        acao()
        salvar(DADOS)
        avisar(sucesso)
        st.rerun()
    if c2.button("Voltar", width="stretch"):
        st.rerun()


@st.dialog("Novo cliente")
def dialogo_cliente():
    with st.form("form_cliente", border=False):
        nome = st.text_input("Nome *").strip()
        telefone = st.text_input("Telefone *").strip()
        email = st.text_input("E-mail").strip()
        enviar = st.form_submit_button("Cadastrar", type="primary", width="stretch")
    if not enviar:
        return
    if nome == "" or telefone == "":
        st.error("Nome e telefone são obrigatórios.")
        return
    for c in DADOS["clientes"]:
        if c["nome"].lower() == nome.lower() and c["telefone"] == telefone:
            st.error("Já existe um cliente com esse nome e telefone.")
            return
    cliente = {"id": proximo_id(DADOS["clientes"]), "nome": nome, "telefone": telefone, "email": email}
    DADOS["clientes"].append(cliente)
    salvar(DADOS)
    avisar(f"Cliente cadastrado! (código {cliente['id']})")
    st.rerun()


@st.dialog("Novo animal")
def dialogo_animal():
    if not DADOS["clientes"]:
        st.warning("Cadastre um cliente antes de cadastrar um animal.")
        return
    with st.form("form_animal", border=False):
        dono = st.selectbox("Dono *", DADOS["clientes"],
                            format_func=lambda c: f'{c["nome"]} (tel. {c["telefone"]})')
        nome = st.text_input("Nome do animal *").strip()
        especie = st.text_input("Espécie *", placeholder="cão, gato...").strip()
        enviar = st.form_submit_button("Cadastrar", type="primary", width="stretch")
    if not enviar:
        return
    if nome == "" or especie == "":
        st.error("Nome e espécie são obrigatórios.")
        return
    animal = {"id": proximo_id(DADOS["animais"]), "cliente_id": dono["id"], "nome": nome, "especie": especie}
    DADOS["animais"].append(animal)
    salvar(DADOS)
    avisar(f"Animal cadastrado! (código {animal['id']})")
    st.rerun()


@st.dialog("Novo serviço")
def dialogo_servico():
    with st.form("form_servico", border=False):
        nome = st.text_input("Nome do serviço *").strip()
        preco = st.number_input("Preço (R$) *", min_value=0.0, step=5.0, format="%.2f")
        enviar = st.form_submit_button("Cadastrar", type="primary", width="stretch")
    if not enviar:
        return
    if nome == "":
        st.error("O nome é obrigatório.")
        return
    if preco <= 0:
        st.error("O preço deve ser maior que zero.")
        return
    for s in DADOS["servicos"]:
        if s["nome"].lower() == nome.lower():
            st.error("Já existe um serviço com esse nome.")
            return
    servico = {"id": proximo_id(DADOS["servicos"]), "nome": nome, "preco": float(preco)}
    DADOS["servicos"].append(servico)
    salvar(DADOS)
    avisar(f"Serviço cadastrado! (código {servico['id']})")
    st.rerun()


@st.dialog("Novo agendamento")
def dialogo_agendamento(data_sugerida=None):
    # Sem st.form aqui: cada escolha atualiza a seguinte (animais do cliente, horários livres)
    if not DADOS["clientes"]:
        st.warning("Cadastre um cliente primeiro.")
        return
    if not DADOS["servicos"]:
        st.warning("Cadastre um serviço primeiro.")
        return

    cliente = st.selectbox("Cliente", DADOS["clientes"], format_func=lambda c: c["nome"])
    animais = [a for a in DADOS["animais"] if a["cliente_id"] == cliente["id"]]
    if not animais:
        st.warning(f"{cliente['nome']} ainda não tem animal cadastrado. Cadastre na página Animais.")
        return
    animal = st.selectbox("Animal", animais, format_func=lambda a: f'{a["nome"]} ({a["especie"]})')
    servico = st.selectbox("Serviço", DADOS["servicos"], format_func=lambda s: f'{s["nome"]} - {moeda(s["preco"])}')

    hoje = date.today()
    inicial = data_sugerida if data_sugerida and data_sugerida >= hoje else hoje
    dia = st.date_input("Data", value=inicial, min_value=hoje, format="DD/MM/YYYY")
    data_txt = dia.strftime("%d/%m/%Y")

    livres = horarios_livres(data_txt)
    if not livres:
        st.warning("Não há horários livres nessa data. Escolha outro dia.")
        return
    horario = st.pills("Horário (somente os livres)", livres, default=livres[0])

    if st.button("Confirmar agendamento", type="primary", width="stretch", disabled=horario is None):
        agendamento = {
            "id": proximo_id(DADOS["agendamentos"]),
            "cliente_id": cliente["id"],
            "animal_id": animal["id"],
            "servico_id": servico["id"],
            "data": data_txt,
            "horario": horario,
        }
        DADOS["agendamentos"].append(agendamento)
        salvar(DADOS)
        st.session_state["dia_selecionado"] = dia
        avisar(f'Agendado: {animal["nome"]} - {servico["nome"]} em {data_txt} às {horario}')
        st.rerun()


def pedir_cancelamento(ag):
    texto = (f'Cancelar o agendamento de **{nome_de("animais", ag["animal_id"])}** '
             f'({nome_de("servicos", ag["servico_id"])}) em {ag["data"]} às {ag["horario"]}?')
    dialogo_confirmar(texto, lambda: DADOS["agendamentos"].remove(ag),
                      "Agendamento cancelado. O horário voltou a ficar livre.")


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def tela_login():
    st.write("")
    st.write("")
    esquerda, direita = st.columns([1.2, 1], gap="large", vertical_alignment="center")
    with esquerda:
        titulo_logo()
        st.image(IMAGEM_PETS, width=480)
    with direita:
        with st.container(border=True, key="card_login"):
            st.markdown("## 🐾 Login")
            st.caption("Acesse sua conta para continuar")
            with st.form("login", border=False):
                usuario = st.text_input("Usuário", placeholder="Usuário", label_visibility="collapsed")
                senha = st.text_input("Senha", placeholder="Senha", type="password", label_visibility="collapsed")
                entrar = st.form_submit_button("Entrar", type="primary", icon=":material/login:", width="stretch")
            if entrar:
                if usuario.strip() == USUARIO and senha == SENHA:
                    st.session_state["logado"] = True
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")
            st.caption("Acesso padrão: usuário **admin**, senha **admin**")
        st.markdown('<p style="text-align:right; font-style:italic">AlegreAnimal - Sempre ao lado do seu pet! ♡</p>',
                    unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Página: Agendamentos (calendário)
# ---------------------------------------------------------------------------

def pagina_agendamentos():
    agora = datetime.now()
    st.markdown(
        f"""<div class="cabecalho">
              <div><h2>🐾 Olá, {USUARIO.capitalize()}!</h2>
              Bem-vindo ao sistema de agendamento da <b>AlegreAnimal</b>.</div>
              <div class="data-hora">📅 {agora.day} de {MESES[agora.month - 1]} de {agora.year} &nbsp; 🕑 {agora:%H:%M}</div>
            </div>""",
        unsafe_allow_html=True,
    )

    hoje = date.today()
    st.session_state.setdefault("mes", (hoje.year, hoje.month))
    st.session_state.setdefault("dia_selecionado", hoje)
    ano, mes = st.session_state["mes"]
    selecionado = st.session_state["dia_selecionado"]

    # Quantos agendamentos existem em cada dia (para marcar o calendário)
    por_dia = {}
    for ag in DADOS["agendamentos"]:
        d = data_real(ag).date()
        por_dia[d] = por_dia.get(d, 0) + 1

    col_cal, col_lado = st.columns([2.1, 1], gap="medium")

    with col_cal, st.container(border=True, key="card_calendario"):
        c1, c2, c3, c4 = st.columns([3.4, 0.5, 1.6, 0.5], vertical_alignment="center")
        c1.markdown("##### 📅 Calendário de Agendamentos")
        if c2.button("", icon=":material/chevron_left:", key="mes_ant"):
            st.session_state["mes"] = (ano - 1, 12) if mes == 1 else (ano, mes - 1)
            st.rerun()
        c3.markdown(f"<div style='text-align:center; font-weight:700'>{MESES[mes - 1]} de {ano}</div>",
                    unsafe_allow_html=True)
        if c4.button("", icon=":material/chevron_right:", key="mes_prox"):
            st.session_state["mes"] = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
            st.rerun()

        cols = st.columns(7)
        for i, nome in enumerate(DIAS_SEMANA):
            cols[i].markdown(f"<div style='text-align:center; font-weight:700'>{nome}</div>", unsafe_allow_html=True)

        # Botões do Streamlit não aceitam HTML, então o "selo" com a quantidade
        # de agendamentos é desenhado por CSS (::after) no botão de cada dia.
        # Cada botão tem a classe st-key-<key>, aqui st-key-d2026-11-30.
        estilo = ["""
            [class*="st-key-d20"] button, [class*="st-key-x20"] button {min-height: 2.9rem;}
            [class*="st-key-d20"] button {position: relative; overflow: visible;
                                          font-weight: 600; transition: transform .12s;}
            [class*="st-key-d20"] button:hover:not(:disabled) {transform: translateY(-2px);}
            [class*="st-key-d20"] button::after {
                position: absolute; top: -8px; right: -8px; z-index: 2;
                min-width: 23px; height: 23px; padding: 0 5px; box-sizing: border-box;
                border-radius: 999px; background: linear-gradient(180deg, #F25C54, #D32F2F);
                color: #fff; font-size: .75rem; font-weight: 700; line-height: 19px; text-align: center;
                border: 2px solid #FFF8F2; box-shadow: 0 2px 5px rgba(160, 30, 30, .35);
            }
        """]

        # firstweekday=6: semana começando no domingo
        for semana in calendar.Calendar(firstweekday=6).monthdatescalendar(ano, mes):
            cols = st.columns(7)
            for i, d in enumerate(semana):
                if d.month != mes:
                    cols[i].button(str(d.day), key=f"x{d}", disabled=True, width="stretch")
                    continue
                qtd = por_dia.get(d, 0)
                if qtd:
                    selo = str(qtd) if qtd < 10 else "9+"
                    estilo.append(f'.st-key-d{d} button::after {{content: "{selo}";}}')
                if d == hoje:
                    # Hoje: contorno laranja, mesmo quando não está selecionado
                    estilo.append(f".st-key-d{d} button {{box-shadow: 0 0 0 2px #E07A1F;}}")
                tipo = "primary" if d == selecionado else "secondary"
                ajuda = f"{qtd} agendamento(s)" if qtd else None
                if cols[i].button(str(d.day), key=f"d{d}", type=tipo, width="stretch", help=ajuda):
                    st.session_state["dia_selecionado"] = d
                    st.rerun()
        st.markdown(f"<style>{''.join(estilo)}</style>", unsafe_allow_html=True)

    with col_lado:
        with st.container(border=True, key="card_proximos"):
            st.markdown("##### 🐾 Próximos Agendamentos")
            agora_txt = (hoje, agora.strftime("%H:%M"))
            futuros = [ag for ag in agendamentos_ordenados()
                       if (data_real(ag).date(), ag["horario"]) >= agora_txt]
            if not futuros:
                st.caption("Nenhum agendamento futuro.")
            for ag in futuros[:3]:
                st.markdown(
                    f"""<div class="ag-item"><b>{ag["data"]} às {ag["horario"]}</b><br>
                    Cliente: {nome_de("clientes", ag["cliente_id"])}<br>
                    Pet: {nome_de("animais", ag["animal_id"])}<br>
                    Serviço: {nome_de("servicos", ag["servico_id"])}</div>""",
                    unsafe_allow_html=True,
                )
                st.divider()
            if len(futuros) > 3:
                st.caption(f"e mais {len(futuros) - 3} agendamento(s)...")
        if st.button("Novo Agendamento", type="primary", icon=":material/event:", width="stretch"):
            dialogo_agendamento(selecionado)

    # Detalhe do dia selecionado (equivale ao "Consultar por data" do terminal)
    data_txt = selecionado.strftime("%d/%m/%Y")
    with st.container(border=True, key="card_dia"):
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown(f"##### 🕑 Agenda de {data_txt}")
        if selecionado >= hoje and c2.button("Agendar neste dia", icon=":material/add:", width="stretch"):
            dialogo_agendamento(selecionado)

        do_dia = {ag["horario"]: ag for ag in DADOS["agendamentos"] if ag["data"] == data_txt}
        for h in HORARIOS:
            ag = do_dia.get(h)
            c1, c2 = st.columns([5, 1], vertical_alignment="center")
            if ag is None:
                c1.markdown(f"**{h}** &nbsp; <span style='color:#2E8B57'>livre</span>", unsafe_allow_html=True)
                continue
            c1.markdown(
                f'**{h}** &nbsp; 🐾 **{nome_de("animais", ag["animal_id"])}** '
                f'({nome_de("clientes", ag["cliente_id"])}) — {nome_de("servicos", ag["servico_id"])}'
            )
            if c2.button("Cancelar", key=f"cancelar{ag['id']}", icon=":material/close:", width="stretch"):
                pedir_cancelamento(ag)

    # Lista completa (equivale ao "Consultar agendamentos" do terminal)
    with st.expander(f"Todos os agendamentos ({len(DADOS['agendamentos'])})"):
        if not DADOS["agendamentos"]:
            st.caption("Nenhum agendamento cadastrado.")
        else:
            st.dataframe(
                [{
                    "Código": ag["id"],
                    "Data": ag["data"],
                    "Horário": ag["horario"],
                    "Animal": nome_de("animais", ag["animal_id"]),
                    "Cliente": nome_de("clientes", ag["cliente_id"]),
                    "Serviço": nome_de("servicos", ag["servico_id"]),
                } for ag in agendamentos_ordenados()],
                hide_index=True, width="stretch",
            )


# ---------------------------------------------------------------------------
# Páginas de cadastro (tabela + botões)
# ---------------------------------------------------------------------------

def tabela_selecionavel(linhas, chave):
    # Mostra a tabela e devolve o "Código" da linha clicada (ou None)
    if not linhas:
        return None
    evento = st.dataframe(linhas, hide_index=True, width="stretch", key=chave,
                          on_select="rerun", selection_mode="single-row")
    escolhidas = evento.selection.rows
    return linhas[escolhidas[0]]["Código"] if escolhidas else None


def cabecalho_pagina(titulo, rotulo_botao, dialogo):
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.markdown(f"## {titulo}")
    if c2.button(rotulo_botao, type="primary", icon=":material/add:", width="stretch"):
        dialogo()


def pagina_clientes():
    cabecalho_pagina("🐾 Clientes", "Cadastrar Cliente", dialogo_cliente)
    termo = st.text_input("Pesquisar por nome", placeholder="Digite parte do nome...",
                          icon=":material/search:").strip().lower()
    clientes = [c for c in DADOS["clientes"] if termo in c["nome"].lower()]

    if not DADOS["clientes"]:
        st.info("Nenhum cliente cadastrado.")
        return
    if not clientes:
        st.info("Nenhum cliente encontrado.")
        return

    linhas = []
    for c in clientes:
        animais = [f'{a["nome"]} ({a["especie"]})' for a in DADOS["animais"] if a["cliente_id"] == c["id"]]
        linhas.append({"Código": c["id"], "Nome": c["nome"], "Telefone": c["telefone"],
                       "E-mail": c["email"] or "-", "Animais": ", ".join(animais) or "-"})
    st.caption(f"{len(linhas)} cliente(s). Clique em uma linha para selecionar.")
    cliente_id = tabela_selecionavel(linhas, "tab_clientes")

    if st.button("Excluir cliente selecionado", icon=":material/delete:", disabled=cliente_id is None):
        cliente = buscar_por_id(DADOS["clientes"], cliente_id)
        if any(ag["cliente_id"] == cliente_id for ag in DADOS["agendamentos"]):
            st.error("Este cliente possui agendamentos. Cancele os agendamentos antes de excluí-lo.")
            return
        qtd = sum(1 for a in DADOS["animais"] if a["cliente_id"] == cliente_id)
        texto = f"Excluir **{cliente['nome']}**"
        if qtd:
            texto += f" e seus {qtd} animal(is)"

        def excluir():
            # Os animais pertencem ao cliente, então saem junto com ele
            DADOS["animais"] = [a for a in DADOS["animais"] if a["cliente_id"] != cliente_id]
            DADOS["clientes"].remove(cliente)

        dialogo_confirmar(texto + "?", excluir, "Cliente excluído.")


def pagina_animais():
    cabecalho_pagina("🐶 Animais", "Cadastrar Animal", dialogo_animal)
    if not DADOS["animais"]:
        st.info("Nenhum animal cadastrado.")
        return
    linhas = [{"Código": a["id"], "Nome": a["nome"], "Espécie": a["especie"],
               "Dono": nome_de("clientes", a["cliente_id"])} for a in DADOS["animais"]]
    st.caption("Clique em uma linha para selecionar.")
    animal_id = tabela_selecionavel(linhas, "tab_animais")

    if st.button("Excluir animal selecionado", icon=":material/delete:", disabled=animal_id is None):
        if any(ag["animal_id"] == animal_id for ag in DADOS["agendamentos"]):
            st.error("Este animal possui agendamentos. Cancele os agendamentos antes de excluí-lo.")
            return
        animal = buscar_por_id(DADOS["animais"], animal_id)
        dialogo_confirmar(f"Excluir **{animal['nome']}**?", lambda: DADOS["animais"].remove(animal),
                          "Animal excluído.")


def pagina_servicos():
    cabecalho_pagina("✂️ Serviços", "Cadastrar Serviço", dialogo_servico)
    if not DADOS["servicos"]:
        st.info("Nenhum serviço cadastrado.")
        return
    linhas = [{"Código": s["id"], "Serviço": s["nome"], "Preço": moeda(s["preco"])} for s in DADOS["servicos"]]
    st.caption("Clique em uma linha para selecionar.")
    servico_id = tabela_selecionavel(linhas, "tab_servicos")

    if st.button("Excluir serviço selecionado", icon=":material/delete:", disabled=servico_id is None):
        if any(ag["servico_id"] == servico_id for ag in DADOS["agendamentos"]):
            st.error("Este serviço está em agendamentos existentes. Cancele-os antes de excluir o serviço.")
            return
        servico = buscar_por_id(DADOS["servicos"], servico_id)
        dialogo_confirmar(f"Excluir o serviço **{servico['nome']}**?",
                          lambda: DADOS["servicos"].remove(servico), "Serviço excluído.")


# ---------------------------------------------------------------------------
# Estrutura principal
# ---------------------------------------------------------------------------

PAGINAS = {
    "Agendamentos": (":material/calendar_month:", pagina_agendamentos),
    "Clientes": (":material/group:", pagina_clientes),
    "Animais": (":material/pets:", pagina_animais),
    "Serviços": (":material/content_cut:", pagina_servicos),
}


def barra_lateral():
    st.session_state.setdefault("pagina", "Agendamentos")
    with st.sidebar:
        titulo_logo()
        for nome, (icone, _) in PAGINAS.items():
            tipo = "primary" if st.session_state["pagina"] == nome else "tertiary"
            if st.button(nome, icon=icone, type=tipo, width="stretch", key=f"menu_{nome}"):
                st.session_state["pagina"] = nome
                st.rerun()
        st.write("")
        st.image(IMAGEM_PETS, width="stretch")
        if st.button("Sair", icon=":material/logout:", type="tertiary"):
            st.session_state.clear()
            st.rerun()


mostrar_aviso()
if not st.session_state.get("logado"):
    tela_login()
else:
    barra_lateral()
    PAGINAS[st.session_state["pagina"]][1]()
