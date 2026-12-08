# AcheiUnB — Localização e correspondência de itens com grafos

- **Universidade:** Universidade de Brasília — UnB
- **Disciplina:** Estruturas de Dados e Algoritmos 2
- **Semestre:** 2026.2
- **Grupo:** 24

> Trabalho acadêmico de EDA2 desenvolvido sobre o projeto AcheiUnB. O README original do sistema permanece preservado em [`2024-2-AcheiUnB/README.md`](2024-2-AcheiUnB/README.md).

## Apresentação do projeto

O AcheiUnB é uma aplicação web para registro e busca de objetos perdidos e encontrados no campus da Universidade de Brasília. O sistema permite que estudantes cadastrem itens, consultem ocorrências, conversem por chat e recebam notificações de possíveis correspondências.

Este trabalho acrescenta ao AcheiUnB uma camada de localização baseada em grafos. No Campus Darcy Ribeiro, o usuário pode marcar um ponto no mapa; o sistema associa esse ponto ao vértice mais próximo de um grafo que representa locais do campus e usa busca em largura (BFS) para medir proximidade topológica entre itens. No Campus Gama, o fluxo tradicional por lista de locais cadastrados é preservado.

### Base original e contribuição do Grupo 24

| Escopo | Descrição |
|---|---|
| Projeto original | AcheiUnB, aplicação de achados e perdidos com Django, Django REST Framework e Vue.js, disponível em [unb-mds/2024-2-AcheiUnB](https://github.com/unb-mds/2024-2-AcheiUnB). |
| Contribuição acadêmica | Catálogo do grafo do Campus Darcy Ribeiro, algoritmos de BFS, componentes conexos e Haversine, API do grafo, campos de localização no modelo `Item`, regras de validação, correspondência por proximidade no grafo, integração do mapa no frontend e testes. |
| Funcionalidades originais preservadas | Cadastro e consulta de itens, categorias, locais, cores, marcas, autenticação, chat, denúncias, suporte e notificações por e-mail. |

## Integrantes

| Integrante | Matrícula |
|---|---|
| Leonardo Ramiro Alves de Oliveira | 221031336 |
| Pedro Henrique Martins Silva | 231029270 |

## Vídeo de apresentação

> Link do vídeo será disponibilizado posteriormente.

<!-- Insira aqui o link do vídeo de apresentação do Grupo 24. -->

## Problema e motivação

O fluxo original de achados e perdidos depende de uma lista fixa de locais do campus. Essa abordagem é simples, mas não expressa bem a proximidade entre pontos: dois itens cadastrados em locais diferentes podem estar a poucos metros um do outro, enquanto a comparação por nome do local os trata como completamente distintos.

Para reduzir essa limitação, o Grupo 24 modelou locais do Campus Darcy Ribeiro como vértices de um grafo não direcionado e não ponderado. A partir de um ponto marcado no mapa, o sistema identifica o vértice mais próximo por distância geográfica e calcula a distância topológica em número de arestas. Assim, a busca de correspondências pode considerar não apenas o ponto exato, mas também locais vizinhos dentro de um limite de saltos.

## Objetivos

### Objetivo geral

Incorporar ao AcheiUnB um mecanismo de localização e correspondência de itens baseado em grafo, utilizando mapas, BFS e distância geográfica para melhorar a busca por objetos perdidos no Campus Darcy Ribeiro.

### Objetivos específicos

- Modelar um grafo não direcionado e não ponderado com locais do Campus Darcy Ribeiro.
- Representar o grafo por listas de adjacência utilizando conjuntos de vizinhos.
- Implementar BFS com fila FIFO, distâncias em arestas e predecessores.
- Identificar componentes conexos e calcular o vértice geograficamente mais próximo com a fórmula de Haversine.
- Expor o grafo e a vizinhança de uma coordenada por uma API REST.
- Adicionar campos de campus, latitude, longitude e nó do grafo ao modelo `Item`.
- Validar a coerência entre campus, coordenadas e nó do grafo no serializer.
- Utilizar proximidade no grafo e distância de Hamming para ordenar possíveis correspondências.
- Preservar o fluxo tradicional de localização do Campus Gama.
- Integrar a seleção de local ao mapa no frontend Vue.js.

## Funcionalidades implementadas

- Catálogo do Campus Darcy Ribeiro com **20 vértices** e **34 arestas**.
- Grafo não direcionado e não ponderado, com metadados de centro e limites geográficos.
- Lista de adjacência representada por dicionário de conjuntos.
- BFS com fila FIFO, distâncias, predecessores e profundidade máxima opcional.
- Cálculo de componentes conexos.
- Identificação do vértice mais próximo por coordenadas usando Haversine.
- Endpoint `GET /api/campus-graph/` com dados do grafo, campus disponíveis e vizinhança de uma coordenada.
- Visualização opcional das arestas por configuração de ambiente.
- Campos `campus`, `latitude`, `longitude` e `graph_node_id` no modelo `Item`.
- Migration `0013_item_map_location.py` para os novos campos.
- Validação de localização no `ItemSerializer` para os fluxos Darcy e Gama.
- Correspondência de itens por proximidade no grafo, distância de Hamming e identificador.
- Tarefa assíncrona para busca e notificação de correspondências.
- Componente `CampusLocationMap.vue` com Leaflet, MapLibre e seleção de pontos no mapa.
- Formulários de item perdido e encontrado com escolha de campus e mapa do Darcy.
- Testes do grafo, da API, da correspondência e dos sinais.

## Modelagem do grafo

O grafo é definido como `G = (V, E)`, em que:

- `V` é o conjunto de vértices, cada um representando um local do Campus Darcy Ribeiro;
- `E` é o conjunto de arestas, representando conexões de proximidade entre locais;
- o grafo é **não direcionado**: uma aresta `(u, v)` também implica `(v, u)`;
- o grafo é **não ponderado**: não há peso numérico associado às arestas.

O catálogo atual possui **20 vértices e 34 arestas**, armazenados em `CAMPUS_CATALOG["darcy"]` no arquivo `users/campus_graph.py`. O grafo do Darcy é conexo: todos os 20 vértices pertencem a um único componente conexo.

Cada vértice possui:

- `name`: nome legível do local;
- `latitude`: latitude em graus decimais;
- `longitude`: longitude em graus decimais.

O catálogo também define `center` e `bounds`, usados pela API e pelo mapa para centralizar e limitar a área do campus.

### Vértices do catálogo

| Identificador | Local |
|---|---|
| `icc_north` | ICC Norte |
| `icc_center` | ICC Centro |
| `icc_south` | ICC Sul |
| `bce` | Biblioteca Central — BCE |
| `rectory` | Reitoria |
| `ru` | Restaurante Universitário — RU |
| `ft` | Faculdade de Tecnologia — FT |
| `bsan` | Bloco de Salas de Aula Norte — BSAN |
| `bsas` | Bloco de Salas de Aula Sul — BSAS |
| `pat_pjc` | Pavilhões PAT/PJC |
| `fd` | Faculdade de Direito — FD |
| `iq` | Instituto de Química — IQ |
| `ib` | Instituto de Ciências Biológicas — IB |
| `fs` | Faculdade de Saúde — FS |
| `fef` | Faculdade de Educação Física — FEF |
| `co` | Centro Olímpico — CO |
| `deposito` | Depósito de Materiais |
| `beijodromo` | Memorial Darcy Ribeiro — Beijódromo |
| `estacionamento_sul` | Estacionamento Sul — ICC Sul |
| `estacionamento_norte` | Estacionamento Norte — ICC Norte |

As arestas completas estão em `CAMPUS_CATALOG["darcy"]["edges"]`. Elas representam conexões de proximidade definidas no catálogo, não um caminho viário calculado automaticamente.

## Representação por listas de adjacência utilizando conjuntos de vizinhos

A classe `CampusGraph` armazena os vértices, as arestas e uma lista de adjacência em que cada vértice aponta para um conjunto de vizinhos:

```python
self.adjacency = {node_id: set() for node_id in self.nodes}

for source, target in self.edges:
    self.adjacency[source].add(target)
    self.adjacency[target].add(source)
```

O uso de `set` traz duas propriedades importantes:

- arestas duplicadas são naturalmente deduplicadas;
- vértices sem arestas permanecem no dicionário com um conjunto vazio, preservando nós isolados.

Antes de inserir uma aresta, o construtor verifica se os dois extremos existem. Caso contrário, levanta `ValueError`. A função `get_campus_graph(campus_id)` cria uma cópia profunda do catálogo, evitando que alterações no grafo em memória modifiquem o catálogo original.

## Busca em largura (BFS)

A BFS é implementada no método `CampusGraph.breadth_first_search(start, max_depth=None)`. Ela retorna dois dicionários:

- `distances`: distância em número de arestas da origem até cada vértice alcançado;
- `predecessors`: vértice anterior no caminho mínimo encontrado.

A fila é uma `collections.deque`, com remoção pela esquerda (`popleft`) e inserção pela direita (`append`), garantindo comportamento FIFO.

```text
BFS(origem, max_depth):
    distâncias[origem] = 0
    predecessores[origem] = None
    fila = deque([origem])

    enquanto fila não estiver vazia:
        atual = fila.popleft()
        se max_depth foi atingido para atual:
            continue
        para cada vizinho de atual:
            se vizinho ainda não foi visitado:
                distâncias[vizinho] = distâncias[atual] + 1
                predecessores[vizinho] = atual
                fila.append(vizinho)

    retornar distâncias, predecessores
```

Se a origem não existir, o método levanta `KeyError`. O parâmetro `max_depth` limita a expansão: com `max_depth=0`, apenas a origem é retornada; com `max_depth=1`, a origem e seus vizinhos diretos são retornados.

> **Importante:** a distância calculada pela BFS corresponde ao **número de arestas** percorridas no grafo, e não à distância física em metros. A distância geográfica é usada separadamente, apenas para associar uma coordenada ao vértice mais próximo.

O método `nearby_nodes(start, max_depth=2)` usa a BFS e ordena os vértices por distância e, em caso de empate, por identificador. O resultado inclui `id`, `name`, `latitude`, `longitude` e `hops`.

## Análise de complexidade temporal e espacial

Considere `V` o número de vértices, `E` o número de arestas e `L` o número de posições comparadas no barcode. No catálogo atual, `V = 20` e `E = 34`.

| Operação | Tempo | Espaço auxiliar |
|---|---|---|
| Construção da lista de adjacência | `O(V + E)` | `O(V + E)` |
| BFS a partir de uma origem | `O(V + E)` | `O(V)` |
| Componentes conexos | `O(V + E)` | `O(V)` |
| Vértice mais próximo por Haversine | `O(V)` | `O(1)` |
| `nearby_nodes` | `O(V + E + V log V)` | `O(V)` |
| Serialização sem arestas | `O(V)` | `O(V)` |
| Serialização com arestas | `O(V + E)` | `O(V + E)` |
| Distância de Hamming | `O(L)` | `O(1)` |
| Filtragem e ordenação de candidatos | `O(C + M log M)` | `O(M)` |

Nas linhas de candidatos, `C` é o número de itens candidatos analisados e `M` é o número de matches encontrados. Como o barcode é formado por quatro códigos de dois caracteres, `L = 8` em uma comparação normal; portanto, o custo de Hamming é constante na prática.

A BFS mantém dicionários de distâncias e predecessores e uma fila com até `O(V)` elementos. A lista de adjacência ocupa `O(V + E)` espaço.

## Componentes conexos

O método `connected_components()` percorre os vértices em ordem determinística e executa uma BFS para cada vértice ainda não visitado. O resultado é uma lista de componentes, cada componente representado pela lista ordenada de seus identificadores.

Para o catálogo do Darcy, o resultado é um único componente com os 20 vértices. A função `serialize()` expõe essa informação no campo `components_count`.

O algoritmo é útil para verificar se o catálogo permanece conectado quando novos vértices ou arestas forem adicionados.

## Fórmula de Haversine

A função `_haversine_distance` calcula a distância geográfica aproximada entre duas coordenadas sobre a superfície da Terra. A fórmula utilizada é:

```text
a = sin²(Δφ / 2) + cos(φ₁) · cos(φ₂) · sin²(Δλ / 2)
d = 2R · asin(√a)
```

Em que:

- `φ₁` e `φ₂` são as latitudes em radianos;
- `Δφ` é a diferença entre as latitudes;
- `Δλ` é a diferença entre as longitudes;
- `R = 6 371 000 m` é o raio aproximado da Terra;
- `a` é limitado a 1 antes da raiz quadrada para evitar erro numérico.

O método `nearest_node(latitude, longitude)` testa todos os vértices e retorna o identificador do vértice com a menor distância Haversine. Essa escolha é usada para converter um clique no mapa em um `graph_node_id`.

A Haversine **não** define o peso das arestas e **não** substitui a BFS. Ela apenas resolve o problema de “qual vértice do grafo está mais próximo desta coordenada?”. A proximidade entre dois itens no grafo continua sendo medida em saltos BFS.

## Distância de Hamming

A distância de Hamming entre duas strings de mesmo comprimento é o número de posições em que os caracteres diferem:

```python
def hamming_distance(barcode1: str, barcode2: str) -> int:
    return sum(c1 != c2 for c1, c2 in zip(barcode1, barcode2))
```

No AcheiUnB, o `barcode` é montado a partir de quatro códigos de dois caracteres:

```text
categoria (2) + localização (2) + cor (2) + marca (2)
```

Na prática, isso produz uma string de 8 posições; o campo do modelo admite até 10 caracteres. Itens sem determinada característica usam `"00"` como código padrão.

A distância de Hamming mede a diferença de características cadastradas, enquanto a BFS mede proximidade topológica no mapa. As duas métricas são usadas em conjunto na ordenação dos matches.

## Match de itens por proximidade no grafo

A busca de correspondências é implementada em `users/match.py`. O fluxo principal é:

1. O item alvo é criado ou atualizado em `ItemViewSet`.
2. `schedule_match_task` agenda `find_and_notify_matches_task` via Celery com atraso de 10 segundos.
3. `get_potential_matches` busca itens do status oposto na mesma categoria e pré-carrega as imagens.
4. Se o item alvo estiver no Darcy com `graph_node_id` válido, `_graph_distances` executa BFS com profundidade padrão de **2 saltos**.
5. Candidatos do Darcy precisam estar no alcance da BFS; candidatos de outro campus são descartados.
6. Para itens do Gama, a compatibilidade é exata pela localização tradicional.
7. Para itens antigos sem campus, a compatibilidade também usa a localização tradicional.
8. A distância de Hamming é calculada para cada candidato e limitada por `max_distance` (padrão `2`).
9. Os matches são ordenados por distância no grafo, distância de Hamming e identificador do item.
10. Os matches são salvos e uma notificação é disparada por `send_match_notification.delay`.

A ordenação usa a chave:

```python
(location_distance, barcode_distance, item.id)
```

Isso prioriza itens no mesmo ponto ou em pontos vizinhos do grafo; em seguida, itens com barcode mais parecido; por fim, o identificador garante uma ordem determinística.

`generate_match_data` monta os dados exibidos na notificação. Para itens do Darcy com nó de grafo, o nome do local é obtido do catálogo e a quantidade de saltos é incluída em `location_hops`, com um rótulo textual correspondente.

> A renderização do template de notificação possui uma limitação conhecida, documentada na seção de testes e limitações. O fluxo de cálculo dos matches não depende dessa renderização.

## Diferenças entre os fluxos Darcy Ribeiro e Gama

| Aspecto | Campus Darcy Ribeiro | Campus Gama |
|---|---|---|
| Localização | Mapa interativo com latitude, longitude e nó do grafo | Lista tradicional de locais cadastrados |
| Campo `campus` | `"darcy"` | `"gama"` |
| Coordenadas | Obrigatórias na validação do campus | Proibidas |
| `graph_node_id` | Obrigatório e validado contra o catálogo | Proibido |
| `location` tradicional | Limpo pelo serializer no fluxo Darcy | Obrigatório |
| Proximidade | BFS no grafo, com profundidade padrão de 2 saltos | Mesmo `location_id` |
| Catálogo do grafo | Disponível | Não disponível |
| API do grafo | `GET /api/campus-graph/` aceita `campus=darcy` | Retorna erro 400 para `campus=gama` |
| Frontend | `CampusLocationMap.vue` com Leaflet e MapLibre | Select de locais cadastrados |

Itens antigos sem `campus` continuam compatíveis entre si pela localização tradicional, preservando dados já existentes.

## Diagramas Mermaid

### Arquitetura geral

```mermaid
flowchart LR
    U[Usuário] --> FE[Frontend Vue.js]
    FE --> MAP[Leaflet + MapLibre]
    FE -->|GET /api/campus-graph/| API[CampusGraphView]
    FE -->|CRUD /api/items/| ITEMS[ItemViewSet]
    API --> GRAPH[campus_graph.py]
    GRAPH --> BFS[BFS]
    GRAPH --> HAV[Haversine]
    ITEMS --> SER[ItemSerializer]
    SER --> DB[(Banco de dados)]
    ITEMS --> TASK[Tarefa Celery]
    TASK --> MATCH[match.py]
    MATCH --> GRAPH
    MATCH --> HAM[Hamming]
    MATCH --> EMAIL[Notificação por e-mail]
```

### Fluxo da BFS

```mermaid
flowchart TD
    A[Origem s] --> B[distância de s = 0<br/>predecessor de s = None]
    B --> C[Fila FIFO com s]
    C --> D{Fila vazia?}
    D -- Não --> E[Remover u da frente]
    E --> F{Profundidade máxima atingida?}
    F -- Sim --> D
    F -- Não --> G[Percorrer vizinhos de u]
    G --> H{Vizinho v já visitado?}
    H -- Não --> I[distância de v = distância de u + 1<br/>predecessor de v = u<br/>enfileirar v]
    I --> G
    H -- Sim --> G
    G --> D
    D -- Sim --> J[Retornar distâncias e predecessores]
```

### Fluxo de correspondência

```mermaid
flowchart TD
    A[Item criado ou atualizado] --> B[Tarefa Celery após 10 segundos]
    B --> C[Buscar candidatos do status oposto]
    C --> D{Item alvo no Darcy com graph_node_id?}
    D -- Sim --> E[BFS a partir do nó do grafo]
    E --> F[Candidatos do Darcy dentro do limite de saltos]
    D -- Não --> G[Gama ou item legado: mesma localização]
    F --> H[Filtrar por distância de Hamming]
    G --> H
    H --> I[Ordenar por saltos, Hamming e id]
    I --> J[Salvar matches e disparar notificação]
```

## Arquitetura e tecnologias

| Camada | Tecnologias e responsabilidades |
|---|---|
| Backend | Python, Django 5.1.4, Django REST Framework, autenticação JWT em cookie, `django-filter`, `drf-yasg` |
| Grafo | `users/campus_graph.py`, catálogo em memória, BFS, componentes conexos e Haversine |
| Correspondência | `users/match.py`, Hamming, BFS e ordenação de candidatos |
| Tarefas assíncronas | Celery, Redis (quando configurado), tarefas de match, imagens e e-mails |
| Banco | SQLite por padrão em desenvolvimento; PostgreSQL opcional via Docker Compose |
| Frontend | Vue.js 3.5, Vite 5, Vue Router, Axios, Leaflet 1.9, MapLibre GL e plugin MapLibre para Leaflet |
| Mapas | Camadas Leaflet/MapLibre, estilo configurável por `VITE_MAP_STYLE_URL`, links para OpenStreetMap |
| Documentação da API | Swagger, Redoc e esquema OpenAPI em `/swagger/`, `/redoc/` e `/swagger.json` |

O frontend usa Leaflet para o mapa, controle de camadas e marcadores, e MapLibre GL por meio de `@maplibre/maplibre-gl-leaflet` para o mapa base vetorial. O estilo padrão é o OpenFreeMap Liberty, configurável por variável de ambiente.

## Principais arquivos implementados

| Arquivo | Responsabilidade |
|---|---|
| `2024-2-AcheiUnB/API/users/campus_graph.py` | Catálogo do Darcy, classe `CampusGraph`, BFS, componentes, Haversine, serialização e opções de campus |
| `2024-2-AcheiUnB/API/users/models.py` | Campos `campus`, `latitude`, `longitude` e `graph_node_id` no modelo `Item` |
| `2024-2-AcheiUnB/API/users/migrations/0013_item_map_location.py` | Migration dos quatro campos de localização |
| `2024-2-AcheiUnB/API/users/serializers.py` | Validação dos fluxos Darcy/Gama e exposição dos campos de localização |
| `2024-2-AcheiUnB/API/users/views.py` | `CampusGraphView` e agendamento da tarefa de match |
| `2024-2-AcheiUnB/API/users/urls.py` | Rota `campus-graph/` e rotas de itens |
| `2024-2-AcheiUnB/API/users/match.py` | Correspondência por BFS, localização, Hamming e ordenação |
| `2024-2-AcheiUnB/API/users/tasks.py` | Tarefas Celery de match, imagens e notificações |
| `2024-2-AcheiUnB/API/users/templates/emails/match_notification.html` | Template HTML da notificação de matches |
| `2024-2-AcheiUnB/API/users/tests/test_campus_graph.py` | Testes do catálogo, BFS, Haversine, componentes e API do grafo |
| `2024-2-AcheiUnB/API/users/tests/test_task.py` | Testes de correspondência e notificações |
| `2024-2-AcheiUnB/API/users/tests/test_signals.py` | Testes de sinais de perfil, boas-vindas e imagens |
| `2024-2-AcheiUnB/web/src/components/CampusLocationMap.vue` | Mapa interativo, seleção de coordenada, geolocalização e nós próximos |
| `2024-2-AcheiUnB/web/src/components/Form-Lost.vue` | Formulário de item perdido com escolha de campus |
| `2024-2-AcheiUnB/web/src/components/Form-Found.vue` | Formulário de item encontrado com escolha de campus |
| `2024-2-AcheiUnB/API/AcheiUnB/settings.py` | Configuração `CAMPUS_GRAPH_SHOW_EDGES` |

## Documentação da API

A base local da API é `http://localhost:8000/api/`. A documentação interativa está disponível em `http://localhost:8000/swagger/` e `http://localhost:8000/redoc/`.

### GET /api/campus-graph/

Retorna o grafo do campus e, opcionalmente, a vizinhança de uma coordenada. A permissão é `IsAuthenticatedOrReadOnly`: leitura pública, sem métodos de escrita.

| Parâmetro | Obrigatório | Descrição |
|---|---|---|
| `campus` | Não | Identificador do campus. Padrão: `darcy`. Atualmente apenas `darcy` possui grafo. |
| `latitude` | Não | Latitude em graus decimais. Deve ser informada junto com `longitude`. |
| `longitude` | Não | Longitude em graus decimais. Deve ser informada junto com `latitude`. |
| `max_depth` | Não | Profundidade da BFS, inteiro entre `0` e `4`. Padrão: `2`. |

Campos principais da resposta:

| Campo | Descrição |
|---|---|
| `campus` | Identificador, nome e descrição do campus. |
| `center` | Latitude e longitude do centro do mapa. |
| `bounds` | Limites sul, oeste, norte e leste do campus. |
| `nodes` | Lista de vértices com `id`, `name`, `latitude`, `longitude` e `neighbors`. |
| `edges` | Lista de arestas no formato `[origem, destino]`, quando a visualização está ativa. |
| `edges_visible` | Indica se arestas e vizinhos foram incluídos. |
| `components_count` | Quantidade de componentes conexos. |
| `campuses` | Opções de campus disponíveis para o seletor. |
| `nearest_node` | Vértice mais próximo, presente quando latitude e longitude são enviadas. |
| `nearby_nodes` | Vértices alcançáveis pela BFS, ordenados por saltos e identificador. |
| `max_depth` | Profundidade usada no cálculo de vizinhança. |

Exemplo em PowerShell:

```powershell
$response = Invoke-RestMethod "http://localhost:8000/api/campus-graph/?latitude=-15.7632&longitude=-47.87&max_depth=2"
$response.nearest_node
$response.nearby_nodes
```

Quando `CAMPUS_GRAPH_SHOW_EDGES=true`, a resposta inclui `edges`, preenche `neighbors` em cada nó e retorna `edges_visible: true`. Com o valor padrão `false`, as listas ficam vazias para reduzir o tamanho da resposta.

Erros de consulta retornam `400` com o campo `detail`, entre eles:

- campus diferente de `darcy` ou inexistente;
- latitude sem longitude, ou vice-versa;
- coordenadas não numéricas;
- `max_depth` fora do intervalo de 0 a 4;
- coordenadas fora dos limites do campus.

### Endpoints complementares

| Método e rota | Finalidade |
|---|---|
| `GET /api/campus-graph/` | Grafo do campus e vizinhança de coordenadas |
| `GET, POST /api/items/` | Listagem e criação de itens |
| `GET, PUT, PATCH, DELETE /api/items/{id}/` | Consulta e edição de um item |
| `GET /api/items/found/` | Itens encontrados |
| `GET /api/items/lost/` | Itens perdidos |
| `GET /api/items/found/my-items/` | Itens encontrados do usuário autenticado |
| `GET /api/items/lost/my-items/` | Itens perdidos do usuário autenticado |
| `GET, POST /api/items/{item_id}/images/` | Imagens de um item |
| `GET, POST /api/categories/` | Categorias |
| `GET, POST /api/locations/` | Locais tradicionais |
| `GET, POST /api/colors/` | Cores |
| `GET, POST /api/brands/` | Marcas |
| `GET /swagger/` | Documentação Swagger |
| `GET /redoc/` | Documentação Redoc |

Os endpoints de itens e de apoio usam os ViewSets existentes do projeto. Consulte o Swagger para parâmetros de filtro, paginação e autenticação de cada operação.

## Instruções completas para execução local

As instruções abaixo priorizam **Windows PowerShell**. Execute os comandos a partir da pasta `2024-2-AcheiUnB`, salvo indicação contrária.

### Pré-requisitos

- Git;
- Python 3.12 ou superior (o projeto declara Python 3.12.9; a última validação local foi executada com Python 3.13.17);
- Node.js 18 ou superior com npm (recomendado Node.js 20+);
- Docker Compose opcional, apenas para o fluxo com PostgreSQL e Redis.

### 1. Clonar o repositório

```powershell
git clone https://github.com/eda2-2026/G24_Grafos_EDA2-2026.2.git
Set-Location G24_Grafos_EDA2-2026.2\2024-2-AcheiUnB
```

### 2. Criar o ambiente virtual e instalar dependências

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r API\requirements.txt
```

Caso a ativação do ambiente seja bloqueada pela política do PowerShell, use o interpretador diretamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r API\requirements.txt
```

### 3. Configurar variáveis de ambiente

```powershell
Copy-Item .env.example .env
Copy-Item web\.env.example web\.env.local
```

Edite `2024-2-AcheiUnB\.env` e defina valores locais fortes. Não utilize credenciais reais e não faça commit desse arquivo.

```dotenv
DJANGO_SECRET_KEY=coloque-um-valor-aleatorio-forte
TEST_USER_LOGIN_ENABLED=true
TEST_USER_USERNAME=professor_eda2
TEST_USER_EMAIL=professor.eda2@example.test
TEST_USER_PASSWORD=coloque-uma-senha-forte-local
CAMPUS_GRAPH_SHOW_EDGES=true
```

As variáveis da Microsoft e do Cloudinary são opcionais para o fluxo local de mapa. O backend usa SQLite em `API/.local.sqlite3` quando `DB_NAME` não está definido.

O arquivo `web\.env.local` deve conter a URL da API local:

```dotenv
VITE_API_URL=http://localhost:8000/api
VITE_WS_URL=http://localhost:4000
VITE_TEST_USER_LOGIN_ENABLED=true
```

Opcionalmente, defina `VITE_MAP_STYLE_URL` para trocar o estilo do mapa base. Sem essa variável, o componente usa o estilo Liberty do OpenFreeMap.

### 4. Gerar o build inicial do frontend

O template tag do Django lê o manifest do Vite em `API/AcheiUnB/static/dist/.vite/manifest.json` ao carregar a aplicação. Por isso, gere o build ao menos uma vez antes de iniciar o backend:

```powershell
npm --prefix web ci
npm --prefix web run build
```

Os artefatos são gravados em `API/AcheiUnB/static/dist/`, que é ignorado pelo Git.

### 5. Aplicar migrations e criar a conta de avaliação

```powershell
python API\manage.py migrate
python API\manage.py seed_test_user
```

O comando `seed_test_user` usa `TEST_USER_USERNAME`, `TEST_USER_EMAIL` e `TEST_USER_PASSWORD` do `.env`. Se a senha for alterada, execute o comando novamente.

### 6. Iniciar o backend

```powershell
python API\manage.py runserver
```

O backend fica disponível em `http://localhost:8000`.

### 7. Iniciar o frontend em desenvolvimento

Em outro terminal, a partir de `2024-2-AcheiUnB`:

```powershell
npm --prefix web run dev
```

O frontend de desenvolvimento fica disponível em `http://localhost:5173/static/dist/`.

### 8. Chat em tempo real (opcional)

Em um terceiro terminal:

```powershell
npm --prefix API\websocket-server ci
$env:FRONTEND_URL = "http://localhost:5173/static/dist/"
node API\websocket-server\index.js
```

O servidor de chat usa a porta `4000` por padrão.

### 9. Endereços locais

| Serviço | URL |
|---|---|
| Frontend | `http://localhost:5173/static/dist/` |
| Backend | `http://localhost:8000/` |
| Swagger | `http://localhost:8000/swagger/` |
| Redoc | `http://localhost:8000/redoc/` |
| Chat | `http://localhost:4000` |

Na tela inicial, use a opção de conta de avaliação com o usuário e a senha definidos no `.env`.

### 10. Ativar a visualização das arestas

No `.env` do backend, defina:

```dotenv
CAMPUS_GRAPH_SHOW_EDGES=true
```

Reinicie o `runserver`. A API passará a retornar `edges`, `neighbors` e `edges_visible: true`, e o mapa poderá desenhar as conexões do grafo. Com `false` ou sem a variável, as arestas permanecem ocultas.

### 11. Executar testes e verificações

A partir de `2024-2-AcheiUnB`:

```powershell
python -m pytest API\users\tests\test_campus_graph.py -q
python -m pytest API\users\tests -q
python API\manage.py check
```

O arquivo `pytest.ini` define `DJANGO_SETTINGS_MODULE=AcheiUnB.settings` e `pythonpath=API`. Os testes usam um banco de testes isolado, criado pelo pytest-django.

## Demonstração visual

As capturas serão adicionadas posteriormente em `docs/imagens/`. As referências abaixo estão comentadas para evitar imagens quebradas.

#### Tela inicial do AcheiUnB

> Captura de tela será adicionada posteriormente.

<!-- ![Tela inicial](docs/imagens/01-tela-inicial.png) -->

#### Mapa interativo do Campus Darcy Ribeiro

> Captura de tela será adicionada posteriormente.

<!-- ![Mapa do Darcy](docs/imagens/02-mapa-darcy.png) -->

#### Visualização do grafo e busca em largura

> Captura de tela será adicionada posteriormente.

<!-- ![Grafo e BFS](docs/imagens/03-grafo-bfs.png) -->

#### Fluxo de localização do Campus Gama

> Captura de tela será adicionada posteriormente.

<!-- ![Campus Gama](docs/imagens/04-campus-gama.png) -->

#### Match por proximidade no grafo

> Captura de tela será adicionada posteriormente.

<!-- ![Match por proximidade](docs/imagens/05-match-proximidade.png) -->

## Testes e limitações conhecidas

### Resultados da última validação

| Verificação | Resultado |
|---|---|
| Testes específicos do grafo (`test_campus_graph.py`) | **20 de 20 aprovados** |
| Suíte completa da app `users` | **124 aprovados, 4 reprovados** |
| Subtests | **3 aprovados** |
| Django system check | **Nenhum problema identificado** |

As quatro falhas conhecidas são:

- **2 falhas em `test_match.py`**: os testes esperam chamadas a `get_potential_matches` sem o parâmetro `max_location_hops`, mas a implementação migrada passa esse parâmetro.
- **2 falhas em `test_task.py`**: os testes esperam os rótulos `"1 ligação de distância no grafo"` e `"2 ligações de distância no grafo"`, enquanto `match.py` gera, respectivamente, `"Item bem perto no mapa"` e `"Item que pode ser o seu"`.

### Limitações conhecidas

- O template `users/templates/emails/match_notification.html` contém um `{% endif %}` sem bloco `{% if %}` correspondente na linha 57, além de um `</strong>` órfão. Ao renderizar o template, o Django levanta `TemplateSyntaxError`. O envio de e-mail de match, portanto, não conclui a renderização enquanto esse problema existir. O cálculo dos matches não depende da renderização do template.
- A BFS mede distância em arestas, não em metros. Dois locais podem ser geograficamente próximos e estar a vários saltos no grafo, ou vice-versa, pois o grafo representa conexões cadastradas, não um mapa viário contínuo.
- A lista de adjacência usa `set`, cuja ordem de iteração não é garantida. As distâncias mínimas da BFS são determinísticas, mas o predecessor escolhido em caso de empate pode variar entre execuções.
- O mapa e o grafo estão disponíveis apenas para o Campus Darcy Ribeiro. O Campus Gama permanece no fluxo tradicional de locais cadastrados.
- As capturas de tela e o vídeo de apresentação ainda são espaços reservados.

## Referências e licença

### Projeto original e branch de origem

- AcheiUnB — projeto original: <https://github.com/unb-mds/2024-2-AcheiUnB>
- Branch de origem da funcionalidade: <https://github.com/unb-mds/2024-2-AcheiUnB/tree/feat/maps>
- Licença MIT do projeto original: [`2024-2-AcheiUnB/LICENSE`](2024-2-AcheiUnB/LICENSE)

O AcheiUnB é um software livre distribuído sob a licença MIT, Copyright (c) 2024 MDS. Os créditos do projeto original são preservados. As funcionalidades de grafo, localização e correspondência descritas neste README correspondem à contribuição acadêmica do Grupo 24 para a disciplina EDA2 de 2026.2.

### Referências técnicas

- CORMEN, T. H.; LEISERSON, C. E.; RIVEST, R. L.; STEIN, C. *Algoritmos: Teoria e Prática*. 3. ed. Rio de Janeiro: Elsevier, 2012.
- HAMMING, R. W. Error detecting and error correcting codes. *Bell System Technical Journal*, v. 29, n. 2, p. 147–160, 1950.
- SINNOTT, R. W. Virtues of the Haversine. *Sky and Telescope*, v. 68, n. 2, p. 159, 1984.
- Django Documentation: <https://docs.djangoproject.com/>
- Django REST Framework: <https://www.django-rest-framework.org/>
- Leaflet: <https://leafletjs.com/>
- MapLibre GL JS: <https://maplibre.org/>
- OpenStreetMap: <https://www.openstreetmap.org/>
- OpenFreeMap: <https://openfreemap.org/>
