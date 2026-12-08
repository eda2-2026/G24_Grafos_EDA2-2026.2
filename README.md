# AcheiUnB — Localização e correspondência de itens com grafos

**Universidade de Brasília (UnB) · Estruturas de Dados e Algoritmos 2 · 2026.2 · Grupo 24**

![Python](https://img.shields.io/badge/Python-3.13-blue) ![Django](https://img.shields.io/badge/Django-Backend-green) ![Vue](https://img.shields.io/badge/Vue.js-Frontend-42b883) ![BFS](https://img.shields.io/badge/Algoritmo-BFS-blueviolet)

## Integrantes

| Integrante | Matrícula |
| --- | --- |
| Leonardo Ramiro Alves de Oliveira | 221031336 |
| Pedro Henrique Martins Silva | 231029270 |

## Apresentação

O AcheiUnB é uma plataforma de achados e perdidos da Universidade de Brasília. Este trabalho estende o [projeto original](https://github.com/unb-mds/2024-2-AcheiUnB) com uma modelagem em grafos do Campus Darcy Ribeiro, permitindo registrar a localização de objetos em um mapa e considerar a proximidade entre locais na identificação de possíveis correspondências (matches).

O objetivo acadêmico é aplicar conceitos de grafos e busca em largura (Breadth-First Search — BFS) a um problema real, preservando o fluxo original de localização por lista no Campus Gama.

## Vídeo de apresentação

[Assista à apresentação do Grupo 24 no YouTube](https://youtu.be/06o8AcnWPJ0?si=QjjWFwYMCc-0foMY).

## Funcionalidades

- Seleção do campus durante o cadastro de itens perdidos e encontrados.
- Mapa interativo do Campus Darcy Ribeiro e associação da coordenada a um vértice.
- Identificação de locais próximos por BFS, com distância em número de arestas.
- Match de itens considerando categoria, estado (perdido/encontrado), localização e similaridade do código de características.
- Preservação da seleção de locais cadastrados no Campus Gama.
- Preparação de dados de notificação de possíveis matches, incluindo informações de proximidade.

## Modelagem do grafo

O Campus Darcy Ribeiro é representado por um grafo não direcionado e não ponderado, G = (V, E), com 20 vértices e 34 arestas no catálogo. Os vértices representam pontos de referência, como ICC, Biblioteca Central, Restaurante Universitário e Reitoria. As arestas representam relações de vizinhança estabelecidas no catálogo, e não necessariamente rotas reais de pedestres.

A estrutura utiliza um dicionário de vértices e conjuntos de vizinhos (listas de adjacência). Cada aresta é inserida nos dois sentidos. Isso evita vizinhos duplicados e permite representar também vértices isolados.

### Busca em largura (BFS)

A BFS utiliza uma fila FIFO (`collections.deque`), um dicionário de distâncias e um dicionário de predecessores. A origem recebe distância zero. Cada vizinho ainda não visitado recebe a distância do vértice atual mais um e é inserido na fila. A busca pode ser limitada por profundidade.

```python
distances = {start: 0}
predecessors = {start: None}
queue = deque([start])

while queue:
    current = queue.popleft()
    if max_depth is not None and distances[current] >= max_depth:
        continue
    for neighbor in self.adjacency[current]:
        if neighbor not in distances:
            distances[neighbor] = distances[current] + 1
            predecessors[neighbor] = current
            queue.append(neighbor)
```

O algoritmo encontra distâncias mínimas em número de arestas em grafos não ponderados. Também é utilizado para identificar componentes conexos, realizando uma busca a partir de cada vértice ainda não visitado.

| Operação | Complexidade |
| --- | --- |
| Construção da adjacência | O(V + E) |
| BFS completa | O(V + E) no tempo; O(V) de espaço auxiliar |
| Busca do vértice geograficamente mais próximo | O(V) |
| Ordenação de k vértices alcançados | O(k log k) |

### Distância geográfica e distância no grafo

A fórmula de Haversine utiliza `a = sin²(Δφ/2) + cos(φ₁)cos(φ₂)sin²(Δλ/2)` e `d = 2R asin(√a)`, com ângulos em radianos e raio terrestre aproximado de 6.371.000 m.

A fórmula de Haversine calcula a distância geográfica aproximada entre a coordenada selecionada no mapa e os vértices do catálogo. Ela é utilizada para identificar o vértice inicial da busca. A BFS, por sua vez, calcula a distância topológica em arestas, não em metros.

Exemplo de relações existentes no catálogo (recorte ilustrativo, não o grafo completo):

```mermaid
graph LR
    A[ICC Norte] --- B[ICC Centro]
    B --- C[ICC Sul]
    A --- D[Biblioteca Central]
    B --- D
    C --- E[Reitoria]
    D --- E
    B --- F[Restaurante Universitário]
```

## Fluxo de localização

```mermaid
flowchart TD
    A[Cadastro de item] --> B{Campus}
    B -->|Darcy Ribeiro| C[Selecionar coordenada no mapa]
    C --> D[Identificar vértice mais próximo por Haversine]
    D --> E[BFS: sugerir vértices próximos]
    E --> F[Selecionar localização e salvar item]
    B -->|Gama| G[Selecionar local cadastrado na lista]
    G --> F
    F --> H[Buscar possíveis matches]
```

No Darcy, o item pode armazenar `campus`, `latitude`, `longitude` e `graph_node_id`. No Gama, a localização permanece associada ao registro tradicional de `Location`.

## Match por proximidade

O algoritmo seleciona candidatos da mesma categoria e de estado oposto ao item de referência. No Darcy, a BFS determina os vértices alcançáveis em até dois saltos por padrão. Candidatos fora dessa vizinhança ou de outro campus são descartados. Em seguida, a distância de Hamming entre os códigos de características é utilizada como filtro (limite padrão de dois caracteres diferentes).

A distância de Hamming é o número de posições diferentes entre os códigos de características, calculada com `sum(c1 != c2 for c1, c2 in zip(barcode1, barcode2))`.

Os candidatos são ordenados pela distância no grafo, pela distância de Hamming e pelo identificador do item, nessa ordem. No Gama, a comparação exige o mesmo local cadastrado. Há ainda compatibilidade com registros antigos sem campus definido.

| Distância no grafo | Rótulo gerado |
| --- | --- |
| 0 arestas | item no mesmo ponto do mapa |
| 1 aresta | Item bem perto no mapa |
| 2 arestas (limite padrão) | Item que pode ser o seu |

## Arquitetura e implementação

- Backend: Python, Django e Django REST Framework.
- Frontend: Vue.js, Vite e bibliotecas de mapas Leaflet/MapLibre.
- Persistência: SQLite para avaliação local; PostgreSQL como alternativa.
- Tarefas e notificações: Celery, com Redis opcional no ambiente local.

| Arquivo (dentro de `2024-2-AcheiUnB/`) | Responsabilidade |
| --- | --- |
| [`API/users/campus_graph.py`](2024-2-AcheiUnB/API/users/campus_graph.py) | Catálogo, adjacência, BFS, componentes conexos e Haversine |
| [`API/users/views.py`](2024-2-AcheiUnB/API/users/views.py) | API do grafo e cadastro de itens |
| [`API/users/models.py`](2024-2-AcheiUnB/API/users/models.py) | Persistência de localização |
| [`API/users/serializers.py`](2024-2-AcheiUnB/API/users/serializers.py) | Validação e serialização dos dados |
| [`API/users/match.py`](2024-2-AcheiUnB/API/users/match.py) | Correspondência por proximidade e características |
| [`API/users/tasks.py`](2024-2-AcheiUnB/API/users/tasks.py) | Processamento de tarefas e notificações |
| [`web/src/components/`](2024-2-AcheiUnB/web/src/components/) | Interface e formulários de localização |

### API do grafo

```http
GET /api/campus-graph/?campus=darcy
GET /api/campus-graph/?campus=darcy&latitude=-15.7632&longitude=-47.8700&max_depth=2
```

O endpoint retorna os dados do campus, vértices, limites geográficos e número de componentes. Quando recebe coordenadas válidas, também retorna `nearest_node`, `nearby_nodes` e `max_depth`. A profundidade aceita valores inteiros de 0 a 4. A exposição de arestas é controlada por `CAMPUS_GRAPH_SHOW_EDGES`.

## Como executar localmente

### Pré-requisitos

- Git, Node.js (20 ou superior) e npm.
- [uv](https://docs.astral.sh/uv/getting-started/installation/) para gerenciar o Python.
- Python 3.13 (revisão mais recente disponível pelo uv). Python 3.12 também é a versão de referência original e continua sendo usado pelo Dockerfile. Django 5.1.4 e psycopg2-binary 2.9.10 suportam Python 3.13; versões posteriores não foram validadas para este conjunto de dependências.
- Docker Compose opcional para PostgreSQL e Redis.

No Arch Linux, instale o uv com `sudo pacman -S uv`. Em outras distribuições ou no Windows, consulte as instruções oficiais de instalação do uv.

### Clonar o repositório

```bash
git clone https://github.com/eda2-2026/G24_Grafos_EDA2-2026.2.git
cd G24_Grafos_EDA2-2026.2/2024-2-AcheiUnB
```

Execute os comandos seguintes na pasta que contém `API/` e `web/`, inclusive ao abrir novos terminais.

### Linux

```bash
uv python install 3.13
uv venv --clear --python 3.13 .venv
uv pip install --python .venv/bin/python -r API/requirements.txt
cp -n .env.example .env
cp -n web/.env.example web/.env.local
.venv/bin/python -c 'import secrets; print("DJANGO_SECRET_KEY=" + secrets.token_urlsafe(50)); print("TEST_USER_PASSWORD=" + secrets.token_urlsafe(24))'
```

Copie os dois valores gerados para o `.env` antes de continuar. O parâmetro `--clear` recria somente o ambiente virtual `.venv` existente.

```bash
npm --prefix web ci
npm --prefix web run build
.venv/bin/python API/manage.py migrate
.venv/bin/python API/manage.py seed_test_user
.venv/bin/python API/manage.py runserver
```

### Windows (PowerShell)

```powershell
uv python install 3.13
uv venv --clear --python 3.13 .venv
uv pip install --python .venv/Scripts/python.exe -r API/requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path web/.env.local)) { Copy-Item web/.env.example web/.env.local }
.venv/Scripts/python.exe -c 'import secrets; print("DJANGO_SECRET_KEY=" + secrets.token_urlsafe(50)); print("TEST_USER_PASSWORD=" + secrets.token_urlsafe(24))'
```

Copie os valores gerados para o `.env` antes de executar:

```powershell
npm --prefix web ci
npm --prefix web run build
.venv/Scripts/python.exe API/manage.py migrate
.venv/Scripts/python.exe API/manage.py seed_test_user
.venv/Scripts/python.exe API/manage.py runserver
```

### Configuração local

O `.env` deve conter valores fortes e distintos para `DJANGO_SECRET_KEY` e `TEST_USER_PASSWORD`. Não versione esse arquivo. Mantenha `DB_NAME` vazio ou ausente para utilizar SQLite. O ambiente local executa tarefas Celery no próprio processo do Django por padrão.

A conta de avaliação usa `TEST_USER_USERNAME` (por padrão, `professor_eda2`) e a senha definida no `.env`. Execute `seed_test_user` novamente após trocar a senha. Mantenha `TEST_USER_LOGIN_ENABLED=true` e `VITE_TEST_USER_LOGIN_ENABLED=true` para habilitar a conta de avaliação.

O arquivo `web/.env.local` deve conter:

```dotenv
VITE_API_URL=http://localhost:8000/api
VITE_WS_URL=http://localhost:4000
VITE_TEST_USER_LOGIN_ENABLED=true
```

Para visualizar as arestas do grafo, acrescente `CAMPUS_GRAPH_SHOW_EDGES=true` ao `.env` e reinicie o backend.

### Frontend

Em outro terminal, na pasta `2024-2-AcheiUnB`:

```bash
npm --prefix web run dev
```

### Chat em tempo real (opcional)

Linux:

```bash
npm --prefix API/websocket-server ci
FRONTEND_URL=http://localhost:5173 node API/websocket-server/index.js
```

Windows (PowerShell):

```powershell
npm --prefix API/websocket-server ci
$env:FRONTEND_URL = "http://localhost:5173"
node API/websocket-server/index.js
```

### Acesso aos serviços

| Serviço | URL |
| --- | --- |
| Frontend | http://localhost:5173/static/dist/ |
| Backend | http://localhost:8000 |
| Swagger | http://localhost:8000/swagger/ |
| Redoc | http://localhost:8000/redoc/ |
| Chat | http://localhost:4000 |

Na tela inicial, selecione **Entrar com a conta de avaliação**. Para desabilitar esse acesso, altere as duas variáveis de habilitação para `false` e reinicie os serviços.

### Microsoft MSAL e Docker (opcionais)

Para autenticação Microsoft, configure `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET` e a URI `MICROSOFT_REDIRECT_URI` no `.env` e registre a URI Web correspondente no Microsoft Entra. A conta de avaliação não depende dessas credenciais.

Para Docker Compose, configure PostgreSQL e Redis em `API/.env`, com `DB_HOST=db`. Preserve as configurações de avaliação e do frontend no `.env` da raiz do AcheiUnB. Execute `docker compose up --build` dentro de `API/` e inicie o frontend separadamente. Consulte o [README original](2024-2-AcheiUnB/README.md) para detalhes adicionais.

## Demonstração visual

### Tela de login

Interface inicial do AcheiUnB, com autenticação Microsoft e opção de conta de avaliação.

![Tela de login](<img width="1316" height="666" alt="01-tela-login" src="https://github.com/user-attachments/assets/4027390b-4a77-44d2-af65-829a04e2c2cc" />
)

### Ponto mostrado no local

Cadastro de item encontrado no Campus Darcy Ribeiro, com coordenada marcada e vértices de referência no mapa.

![Ponto mostrado no mapa](<img width="1316" height="666" alt="02-ponto-local" src="https://github.com/user-attachments/assets/49d80b87-6b96-4de5-91fe-9ed43f3c8784" />
)

### Match por proximidade

Exemplo de notificação registrada em uma execução anterior, exibindo um item encontrado no BSAN a uma conexão de distância no grafo. A captura é ilustrativa de uma execução anterior e não comprova o funcionamento do template de e-mail na versão atualmente entregue.

![Exemplo de match por proximidade](<img width="675" height="529" alt="03-match" src="https://github.com/user-attachments/assets/fae464b1-315e-48a8-b072-3fe3be610365" />
)

## Testes e limitações conhecidas

A partir da pasta `2024-2-AcheiUnB`:

```powershell
.venv\Scripts\python.exe API/manage.py check
.venv\Scripts\python.exe -m pytest API/users/tests/test_campus_graph.py
.venv\Scripts\python.exe -m pytest API/users/tests
```

No Linux, utilize os mesmos comandos substituindo `.venv\Scripts\python.exe` por `.venv/bin/python`.

Resultados reportados na validação local do commit `31895c0`:

| Verificação | Resultado |
| --- | --- |
| Testes do grafo | 20 aprovados de 20 |
| Suíte `users` | 124 aprovados, 4 reprovados; 3 subtestes aprovados |
| Django system check | Nenhum problema identificado |

As quatro falhas estão relacionadas a expectativas de assinatura de função e rótulos de proximidade nos testes de match e tasks. O template `match_notification.html` possui um bloco condicional inválido, que impede a renderização do e-mail de match. Essas limitações permanecem na versão entregue; não representam uma validação bem-sucedida do envio de notificações.

O grafo usa relações de vizinhança predefinidas e não calcula rotas reais, distâncias de caminhada ou tempo de deslocamento.

## Referências e licença

- [Projeto original AcheiUnB](https://github.com/unb-mds/2024-2-AcheiUnB)
- [Branch de origem da funcionalidade](https://github.com/unb-mds/2024-2-AcheiUnB/tree/feat/maps)
- [Documentação original](https://unb-mds.github.io/2024-2-AcheiUnB/)
- Cormen et al. *Introduction to Algorithms*. MIT Press.

O projeto original é distribuído sob a [licença MIT](2024-2-AcheiUnB/LICENSE).
