#=========================================================================================
# Universidade de Brasília (UnB)
# Disciplina: Computação para Engenharia (CPE) - Turma A
# Tema: Análise e previsão de probabilidades do Brasileirão Série A 2026.
# Projeto: FutLab - Análise e previsão de probabilidades do Brasileirão Série A 2026
# Aluno: João Lucas Barros Barroso
# Data: 25/11/2026
# Matrícula: 262017210
#=========================================================================================

# bibliotecas utilizadas
from flask import Flask, render_template, request
import requests
import os
import unicodedata# permite tratar acentos nos textos
from dotenv import load_dotenv

load_dotenv(override=True)#le o arquivo .env e sobrescreve variaveis ja existentes

app = Flask(__name__)

api_key = os.getenv("API_KEY")
BASE_URL = "https://futapi.p.rapidapi.com"

# quantidade de vagas em cada competicao
VAGAS_DIRETAS = 5
VAGAS_PRE_LIBERTADORES = 2
VAGAS_SUL_AMERICANA = 6
VAGAS_REBAIXAMENTO = 4

# limites das zonas da classificacao
limite_diretas = VAGAS_DIRETAS
limite_pre = limite_diretas + VAGAS_PRE_LIBERTADORES
limite_sula = limite_pre + VAGAS_SUL_AMERICANA
inicio_rebaixamento = 20 - VAGAS_REBAIXAMENTO + 1

# verifica se a chave da api foi carregada
if not api_key:
    raise SystemExit("Erro ao carregar a chave da API.")

# cabecalhos necessarios para acessar a api
headers = {
    "x-rapidapi-key": api_key,
    "x-rapidapi-host": "futapi.p.rapidapi.com"
}

# parametros da consulta da classificacao
params = {
    "venue": "all", # considera jogos em casa e fora
    "season": "2026"
}

# endereco da api responsavel pela classificacao
url = BASE_URL + "/v1/competitions/cp_F3fhFnoHJYOj/standings"

# 2 - consultar classificacao

def consultar_classificacao():

    try:
        resposta = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=15
        )

        if resposta.status_code == 200:
            dados = resposta.json()
            return dados["data"]["table"]

        # avisa que a API respondeu com erro
        print("Erro na conexão!")
        print("Status:", resposta.status_code)
        print("Resposta:", resposta.text)

    # erro de conexao, timeout, etc.    
    except requests.RequestException as erro:
        print("Erro ao consultar a API:", erro)

    # erro ao ler o JSON ou chave inexistente
    except (KeyError, ValueError) as erro:
        print("Erro ao interpretar os dados:", erro)

    return []

# deixa o nome minusculo e sem acentos para comparar

def normalizar_nome(nome):

    nome = unicodedata.normalize("NFD", nome.lower())# coloca em minusculo e separa letras dos acentos

    return "".join(
        c for c in nome
        if not unicodedata.combining(c)
    )

# 3 - funcoes matematicas

def calcular_probabilidades(vitorias, empates, derrotas):

    total = vitorias + empates + derrotas # total de jogos disputados

    if total == 0: # se ainda nao houve jogos
        return 1 / 3, 1 / 3, 1 / 3 # assume chances iguais para os tres resultados

    # fracao de jogos 
    prob_vitoria = vitorias / total
    prob_empate = empates / total
    prob_derrota = derrotas / total

    return prob_vitoria, prob_empate, prob_derrota

# calcula a chance de o time terminar com cada pontuacao
def distribuir_pontos(time):

    pontos = time["points"]
    restantes = 38 - time["played"]

    pv, pe, pd = calcular_probabilidades( # probabilidades de vitoria empate e derrota
        time["won"],
        time["drawn"],
        time["lost"]
    )

    distribuicao = {pontos: 1.0} # comeca com 100% de chance de ter os pontos atuais

    for i in range(restantes): # simula um jogo restante por vez

        nova_distribuicao = {}

        for pontuacao, chance in distribuicao.items(): # percorre cada pontuacao possivel ate agora

            for acrescimo, probabilidade in [(3, pv), (1, pe), (0, pd)]:

                total = pontuacao + acrescimo # nova pontuacao apos o jogo

                # atualiza a chance dessa pontuacao
                nova_distribuicao[total] = (
                    nova_distribuicao.get(total, 0) # chance ja acumulada, 0 se ainda nao existe
                    + chance * probabilidade
                )

        distribuicao = nova_distribuicao # passa para o proximo jogo com a nova distribuicao

    return distribuicao

# calcula a chance de o time terminar em cada posicao
def calcular_chances_posicoes(time, classificacao):

    # verifica se todos os clubes terminaram o campeonato. nesse caso, a posicao atual ja e a posicao definitiva
    if time["played"] == 38 and all(
        a["played"] == 38 for a in classificacao
    ):
        return {time["position"]: 1.0} # a posicao atual tem 100% de chance

    # distribuicao de pontos finais do time escolhido
    distribuicao_time = distribuir_pontos(time)

    # calcula a distribuicao de pontos dos adversario
    distribuicoes = {
        a["team"]["short_name"]: distribuir_pontos(a)
        for a in classificacao
    }

    chances_posicoes = {}

    # analisa cada pontuacao possivel do clube escolhido
    for pontos_time, chance_time in distribuicao_time.items():

        posicoes = {1: 1.0} # comeca com 100% de chance de estar em 1o lugar

        for adversario in classificacao:

            nome_adversario = adversario["team"]["short_name"]

            # se for o proprio ime, pula   
            if nome_adversario == time["team"]["short_name"]:
                continue

            # pontuacoes possiveis do adversario
            distribuicao_adversario = distribuicoes[nome_adversario]
            chance_ultrapassar = 0

            for pontos_adversario, chance in distribuicao_adversario.items():

                #adversario fez mais pontos ele fica a frente
                if pontos_adversario > pontos_time:
                    chance_ultrapassar += chance

                # empate em pontos considera 50% de chance de ficar na frente
                elif pontos_adversario == pontos_time:
                    chance_ultrapassar += chance * 0.5

            novas_posicoes = {}

            for posicao, chance in posicoes.items():

                # cenario em que o adversario NAO ultrapassa
                novas_posicoes[posicao] = (
                    novas_posicoes.get(posicao, 0)
                    + chance * (1 - chance_ultrapassar)
                )

                # cenario em que o adversario ultrapassa time cai 1 posicao
                novas_posicoes[posicao + 1] = (
                    novas_posicoes.get(posicao + 1, 0)
                    + chance * chance_ultrapassar 
                )

            posicoes = novas_posicoes # atualiza para considerar o proximo adversario

        # acumula as chances de cada posicao
        for posicao, chance in posicoes.items():

            
            chances_posicoes[posicao] = (
                chances_posicoes.get(posicao, 0)
                + chance * chance_time
            )

    return chances_posicoes

# 4 - analisar um time

def analisar_time(time_escolhido, classificacao=None):

    if not time_escolhido:
        return None

    # reutiliza a classificacao recebida ou consulta a da api
    if classificacao is None:
        classificacao = consultar_classificacao()

    time_escolhido = time_escolhido.strip()

    if not time_escolhido:
        return None

    for time in classificacao:

        nome = time["team"]["short_name"]

        if normalizar_nome(time_escolhido) in normalizar_nome(nome):

            # dados atuais do clube
            pontos = time["points"]
            posicao = time["position"]

            jogos_disputados = time["played"]
            vitorias = time["won"]
            empates = time["drawn"]
            derrotas = time["lost"]

            # frequencia de vitorias, empates e derrotas
            prob_vitoria, prob_empate, prob_derrota = calcular_probabilidades(
                vitorias, empates, derrotas
            )

            # calculos de pontuacao
            jogos_restantes = 38 - jogos_disputados
            pontos_maximos = pontos + (jogos_restantes * 3)

            media_pontos = (
                pontos / jogos_disputados
                if jogos_disputados > 0 else 0
            )

            aproveitamento = (
                (pontos / (jogos_disputados * 3)) * 100
                if jogos_disputados > 0 else 0
            )

            # projecao de pontuacao ao final do campeonato
            pontos_projetados = pontos + (media_pontos * jogos_restantes)

            pontuacoes_possiveis = []

            for v in range(jogos_restantes + 1):

                for e in range(jogos_restantes - v + 1):

                    pontuacao = pontos + (v * 3) + e
                    pontuacoes_possiveis.append(pontuacao)

            pontos_projetados = min(
                pontuacoes_possiveis,
                key=lambda p: abs(p - pontos_projetados)
            )

            # calcula as probabilidades de cada posicao
            chances_posicoes = calcular_chances_posicoes(
                time, classificacao
            )

            # probabilidade de titulo e classificacao
            chance_titulo = chances_posicoes.get(1, 0) * 100

            chance_direta = sum(
                chances_posicoes.get(p, 0)
                for p in range(1, limite_diretas + 1)
            ) * 100

            chance_pre = sum(
                chances_posicoes.get(p, 0)
                for p in range(limite_diretas + 1, limite_pre + 1)
            ) * 100

            chance_sula = sum(
                chances_posicoes.get(p, 0)
                for p in range(limite_pre + 1, limite_sula + 1)
            ) * 100

            chance_rebaixamento = sum(
                chances_posicoes.get(p, 0)
                for p in range(inicio_rebaixamento, 21)
            ) * 100

            # limites matematicos de posicao
            melhor_posicao = 1
            pior_posicao = 1

            for adversario in classificacao:

                if adversario["team"]["short_name"] == nome:
                    continue

                pontos_adversario = adversario["points"]
                restantes_adversario = 38 - adversario["played"]

                maximos_adversario = (
                    pontos_adversario + (restantes_adversario * 3)
                )

                if pontos_adversario > pontos_maximos:
                    melhor_posicao += 1

                if maximos_adversario >= pontos:
                    pior_posicao += 1

            # verifica se todos terminaram o campeonato
            # nesse caso, as posicoes sao definitivas
            if all(a["played"] == 38 for a in classificacao):
                melhor_posicao = pior_posicao = posicao

            # verifica a situacao atual do clube
            if posicao <= limite_diretas:
                situacao_atual = "Zona de Libertadores direta."

            elif posicao <= limite_pre:
                situacao_atual = "Zona de Pré-Libertadores."

            elif posicao <= limite_sula:
                situacao_atual = "Zona de Sul-Americana."

            elif posicao >= inicio_rebaixamento:
                situacao_atual = "Zona de rebaixamento."

            else:
                situacao_atual = "Fora das zonas de classificação e rebaixamento."

            # verifica a situacao na disputa pelo titulo
            if pior_posicao == 1:
                titulo = "Campeão matematicamente (100%)."

            elif melhor_posicao > 1:
                titulo = "Sem chances (0%)."

            else:
                titulo = f"{chance_titulo:.2f}% (estimativa)"

            # verifica a situacao na libertadores direta
            if pior_posicao <= limite_diretas:
                direta = "Classificação garantida (100%)."

            elif melhor_posicao > limite_diretas:
                direta = "Sem chances (0%)."

            else:
                direta = f"{chance_direta:.2f}% (estimativa)"

            # verifica a situacao na pre-libertadores
            if melhor_posicao > limite_pre or pior_posicao <= limite_diretas:
                pre_libertadores = "Sem chances (0%)."

            elif melhor_posicao > limite_diretas and pior_posicao <= limite_pre:
                pre_libertadores = "Classificação garantida (100%)."

            else:
                pre_libertadores = f"{chance_pre:.2f}% (estimativa)"

            # verifica a situacao na sul-americana
            if melhor_posicao > limite_sula or pior_posicao <= limite_pre:
                sul_americana = "Sem chances (0%)."

            elif melhor_posicao > limite_pre and pior_posicao <= limite_sula:
                sul_americana = "Classificação garantida (100%)."

            else:
                sul_americana = f"{chance_sula:.2f}% (estimativa)"

            # verifica a situacao do rebaixamento
            if melhor_posicao >= inicio_rebaixamento:
                rebaixamento = "Confirmado (100%)."

            elif pior_posicao < inicio_rebaixamento:
                rebaixamento = "Sem risco (0%)."

            else:
                rebaixamento = f"{chance_rebaixamento:.2f}% (estimativa)"

            # retorna os resultados para o flask
            return {
                "nome": nome,
                "posicao": posicao,
                "pontos": pontos,
                "jogos_disputados": jogos_disputados,
                "vitorias": vitorias,
                "empates": empates,
                "derrotas": derrotas,
                "jogos_restantes": jogos_restantes,
                "pontos_maximos": pontos_maximos,
                "media": round(media_pontos, 2),
                "aproveitamento": round(aproveitamento, 2),
                "pontos_projetados": pontos_projetados,
                "freq_vitoria": round(prob_vitoria * 100, 2),
                "freq_empate": round(prob_empate * 100, 2),
                "freq_derrota": round(prob_derrota * 100, 2),
                "melhor_posicao": melhor_posicao,
                "pior_posicao": pior_posicao,
                "situacao_atual": situacao_atual,
                "chances": {
                    "titulo": titulo,
                    "direta": direta,
                    "pre": pre_libertadores,
                    "sul": sul_americana,
                    "rebaixamento": rebaixamento,
                    "valor_titulo": chance_titulo,
                    "valor_direta": chance_direta,
                    "valor_pre": chance_pre,
                    "valor_sul": chance_sula,
                    "valor_rebaixamento": chance_rebaixamento
                }
            }

    return None

# 5 - prever proximo confronto

def prever_confronto(time_escolhido, classificacao=None):

    if not time_escolhido:
        return None

    # reutiliza a classificacao ja consultada
    if classificacao is None:
        classificacao = consultar_classificacao()

    url_partidas = BASE_URL + "/v1/competitions/cp_F3fhFnoHJYOj/matches"

    params_partidas = {
        "season": "2026",
        "status": "scheduled",
        "limit": 20
    }

    try:
        resposta = requests.get(
            url_partidas,
            headers=headers,
            params=params_partidas,
            timeout=15
        )

        if resposta.status_code != 200:
            print("Erro ao consultar partidas:", resposta.status_code)
            return None

        dados = resposta.json()
        partidas = dados.get("data", [])

    except (requests.RequestException, ValueError) as erro:
        print("Erro ao consultar partidas:", erro)
        return None

    # organiza as partidas pela data do confronto
    for partida in sorted(
        partidas,
        key=lambda p: p.get("kickoff_at") or ""
    ):

        mandante = partida["home_team"]["short_name"]
        visitante = partida["away_team"]["short_name"]

        # verifica se o clube escolhido participa da partida
        if (
            normalizar_nome(time_escolhido) in normalizar_nome(mandante)
            or normalizar_nome(time_escolhido) in normalizar_nome(visitante)
        ):

            dados_mandante = None
            dados_visitante = None

            # localiza os dados dos dois clubes na classificacao
            for time in classificacao:

                nome = time["team"]["short_name"]

                if nome == mandante:
                    dados_mandante = time

                elif nome == visitante:
                    dados_visitante = time

            if dados_mandante is None or dados_visitante is None:
                return None

            # calcula o desempenho do mandante
            fv_m, fe_m, fd_m = calcular_probabilidades(
                dados_mandante["won"],
                dados_mandante["drawn"],
                dados_mandante["lost"]
            )

            # calcula o desempenho do visitante
            fv_v, fe_v, fd_v = calcular_probabilidades(
                dados_visitante["won"],
                dados_visitante["drawn"],
                dados_visitante["lost"]
            )

            # estima as probabilidades do confronto
            chance_mandante = (fv_m + fd_v) / 2
            chance_empate = (fe_m + fe_v) / 2
            chance_visitante = (fv_v + fd_m) / 2

            return {
                "mandante": mandante,
                "visitante": visitante,
                "rodada": partida["round"],
                "prob_mandante": round(chance_mandante * 100, 2),
                "prob_empate": round(chance_empate * 100, 2),
                "prob_visitante": round(chance_visitante * 100, 2)
            }

    return None

@app.route("/")
def inicio():

    # consulta a classificacao uma unica vez
    classificacao = consultar_classificacao()

    # recebe os nomes enviados pelos formularios do site
    nome_time = request.args.get("time_analise", "").strip()
    nome_confronto = request.args.get("time_confronto", "").strip()

    # executa as analises utilizando a mesma classificacao
    analise = (
        analisar_time(nome_time, classificacao)
        if nome_time else None
    )

    confronto = (
        prever_confronto(nome_confronto, classificacao)
        if nome_confronto else None
    )

    # envia os resultados para a pagina html
    return render_template(
        "index.html",
        classificacao=classificacao,
        analise=analise,
        confronto=confronto,
        time_analise=nome_time,
        time_confronto=nome_confronto
    )

if __name__ == "__main__":
    app.run(debug=True)