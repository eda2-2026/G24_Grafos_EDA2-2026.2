# AcheiUnB

![GitHub Repo stars](https://img.shields.io/github/stars/unb-mds/2024-2-AcheiUnB?style=social)
![GitHub contributors](https://img.shields.io/github/contributors/unb-mds/2024-2-AcheiUnB)
![Python](https://img.shields.io/badge/Python-3.12.9-blue)
![Django](https://img.shields.io/badge/Django-5.1.4-green)
![Vue.js](https://img.shields.io/badge/Vue.js-3.5.12-brightgreen)
![Docker](https://img.shields.io/badge/Docker-27.2.0-blue)
![GitHub](https://img.shields.io/github/license/unb-mds/2024-2-AcheiUnB)
![GitHub closed issues](https://img.shields.io/github/issues-closed/unb-mds/2024-2-AcheiUnB)
![GitHub closed PRs](https://img.shields.io/github/issues-pr-closed/unb-mds/2024-2-AcheiUnB)

AcheiUnB é um projeto desenvolvido para facilitar a vida dos estudantes da Universidade de Brasília (UnB) na busca e recuperação de itens perdidos. A plataforma permite que os alunos registrem e encontrem objetos, facilitando o contato entre quem perdeu e encontrou o item. O objetivo é reduzir a dependência de grupos de mensagens e proporcionar um sistema mais organizado e acessível para achados e perdidos.


## 📝 Sumário

- [AcheiUnB](#acheiunb)
  - [📝 Sumário](#-sumário)
  - [👥 Equipe](#-equipe)
  - [✨ Início](#-início)
    - [📋 Pré-requisitos](#-pré-requisitos)
    - [💾 Execução](#-execução)
    - [⚙️ Fluxo do Front-End](#️-fluxo-do-front-end)
    - [🖱️ Acesso aos Serviços](#️-acesso-aos-serviços)
    - [✅ Autenticação com o Microsoft MSAL](#-autenticação-com-o-microsoft-msal)
      - [Observações do Docker](#observações-do-docker)
    - [📚 Documentação](#-documentação)
  - [📎 Extra](#-extra)
    - [Story Map e Activity Flow](#story-map-e-activity-flow)
    - [Arquitetura](#arquitetura)
    - [Protótipo](#protótipo)

## 👥 Equipe

| [![Ana Elisa Ramos](https://avatars.githubusercontent.com/u/78448515?v=4)](https://github.com/anaelisaramos) | [![Davi Camilo Menezes](https://avatars.githubusercontent.com/u/144080784?v=4)](https://github.com/DaviCamilo23) | [![Euller Júlio da Silva](https://avatars.githubusercontent.com/u/125329742?v=4)](https://github.com/potatoyz908) | [![Leonardo Ramiro Alves de Oliveira](https://avatars.githubusercontent.com/u/144712954?v=4)](https://github.com/leoramiroo) |
|-------------------------------------------------------------|-----------------------------------------------------------|-----------------------------------------------------------|-----------------------------------------------------------|
| Ana Elisa Marques | Davi Camilo Menezes | Euller Júlio da Silva | Leonardo Ramiro Alves de Oliveira |

| [![Pedro Everton de Paula](https://avatars.githubusercontent.com/u/117595816?v=4)](https://github.com/pedroeverton217) | [![Pedro Henrique Martins Silva](https://avatars.githubusercontent.com/u/142694744?v=4)](https://github.com/314dro) | [![Tiago Antunes Balieiro](https://avatars.githubusercontent.com/u/143669941?v=4)](https://github.com/TiagoBalieiro) | 
|-------------------------------------------------------------|-----------------------------------------------------------|-----------------------------------------------------------|
| Pedro Everton de Paula | Pedro Henrique Martins Silva | Tiago Antunes Balieiro |


## ✨ Início

Clone o repositório do projeto usando o seguinte comando:

```bash
git clone https://github.com/unb-mds/2024-2-AcheiUnB.git
```

### 📋 Pré-requisitos

Use Python 3.12 e Node.js com npm. Docker Compose é opcional para a execução com PostgreSQL e Redis.

### 💾 Execução

Na raiz do AcheiUnB, copie os modelos de configuração:

```bash
cp -n .env.example .env
cp -n web/.env.example web/.env.local
```

Preencha `DJANGO_SECRET_KEY` e `TEST_USER_PASSWORD` no `.env` com valores aleatórios distintos. O exemplo usa SQLite e executa as tarefas do Celery no próprio processo do Django.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r API/requirements.txt
.venv/bin/python API/manage.py migrate
.venv/bin/python API/manage.py seed_test_user
.venv/bin/python API/manage.py runserver
```

### ⚙️ Fluxo do Front-End

Em outro terminal, a partir da raiz do AcheiUnB:

```bash
npm --prefix web ci
npm --prefix web run dev
```

Para testar o chat em tempo real, inicie o Socket.IO em um terceiro terminal:

```bash
npm --prefix API/websocket-server ci
FRONTEND_URL=http://localhost:5173 node API/websocket-server/index.js
```

### 🖱️ Acesso aos Serviços

| Serviço | URL |
|---------|-----|
| Frontend | http://localhost:5173/static/dist/ |
| Backend | http://localhost:8000 |
| Chat | http://localhost:4000 |

Na tela inicial, selecione **Entrar com a conta de avaliação**. Use o nome em `TEST_USER_USERNAME` e a senha em `TEST_USER_PASSWORD`. Execute `seed_test_user` novamente após trocar a senha. Para desabilitar esse acesso, defina `TEST_USER_LOGIN_ENABLED=false` no backend e `VITE_TEST_USER_LOGIN_ENABLED=false` no frontend e reinicie os serviços.

### ✅ Autenticação com o Microsoft MSAL

Preencha `MICROSOFT_CLIENT_ID` e `MICROSOFT_CLIENT_SECRET` no `.env`. No Microsoft Entra, configure o registro para aceitar contas organizacionais de qualquer diretório e contas pessoais da Microsoft. Cadastre a URI de redirecionamento do tipo **Web** com o valor exato de `MICROSOFT_REDIRECT_URI`. A conta de avaliação funciona com as credenciais locais.

#### Observações do Docker

Para usar Docker Compose, configure o PostgreSQL e o Redis em `API/.env`, com `DB_HOST=db`. Mantenha as credenciais de avaliação e o endereço do Vite no `.env` da raiz do AcheiUnB. O serviço `web` lê esse arquivo, aplica as migrações e cria a conta quando `TEST_USER_LOGIN_ENABLED=true`.

Execute `docker compose up --build` de dentro de `API/` e inicie o frontend separadamente. Se o Docker já estiver rodando, use `docker compose up -d --no-deps --force-recreate web` para carregar as alterações do `.env` no backend.

## 📚 Documentação

Acesse a documentação completa do projeto [aqui](https://unb-mds.github.io/2024-2-AcheiUnB/).

## 📎 Extra

### Story Map e Activity Flow

Para acessar o Story Map e Activity Flow, [clique aqui](https://miro.com/app/board/uXjVLKTcaY4=/?share_link_id=775702257830).

### Arquitetura

A descrição da arquitetura do projeto pode ser encontrada [aqui](https://www.figma.com/board/ai5E0akKD2yDr9FfnW9k4l/Prot%C3%B3tipo-de-Arquitetura?node-id=0-1&t=19ErTsypFap1Nvl9-1).

### Protótipo

O protótipo da plataforma está disponível [aqui](https://www.figma.com/proto/balBSne5eGu1mDpKqEW7ey/Prot%C3%B3tipo-AcheiUnb?node-id=510-209&node-type=canvas&t=otBLAgrQGhcfPYhL-1&scaling=scale-down&content-scaling=fixed&page-id=510%3A207&starting-point-node-id=510%3A1728).

---

AcheiUnB é um software livre, disponível sob a licença MIT.
