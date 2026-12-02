# FutLab

## Sobre o projeto

O FutLab é uma aplicação desenvolvida em Python para análise do Campeonato Brasileiro Série A 2026.

### Funcionalidades
- Consulta da classificação.
- Análise individual dos clubes.
- Cálculo de probabilidades de vitória, empate e derrota.
- Projeção de pontuação.
- Estimativa de chances de título, classificação e rebaixamento.
- Previsão do próximo confronto.

## Requisitos

- Python 3.12.
- Git.
- Conexão com a internet.
- Chave de acesso à API RapidAPI.

Bibliotecas utilizadas: Flask 3.1.3, Requests 2.34.2 e python-dotenv 1.2.4.

## Instalação

Clone o repositório:

```bash
git clone https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
cd SEU_REPOSITORIO
```

Instale as dependências:

```bash
py -m pip install -r requirements.txt
```

## Configuração da API

Crie um arquivo `.env` na pasta principal e adicione sua chave:

```env
API_KEY=sua_chave_aqui
```

Não publique esse arquivo no GitHub.

## Execução

Inicie o sistema:

```bash
py futlab.py
```

Acesse pelo navegador:

http://127.0.0.1:5000

Na página inicial, é possível consultar a classificação, analisar clubes e visualizar previsões de confrontos.

## Ambiente de teste

- Sistema operacional: Windows 11.
- Python: 3.12.
- Arquivo principal: `futlab.py`.
- Interface: Flask, HTML e CSS.

## Exemplo de uso

1. Inicie o servidor.
2. Acesse o endereço local.
3. Consulte a classificação.
4. Escolha um clube para análise.
5. Consulte a previsão do próximo confronto.