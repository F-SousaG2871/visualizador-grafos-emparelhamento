import dash
import copy
from dash import html, dcc, Input, Output, State, ctx
import dash_cytoscape as cyto
import networkx as nx
import io
import base64

# =============================================================================
# 1. ALGORITMO DE EMPARELHAMENTO MÁXIMO (SEU CÓDIGO INTEGRADO)
# =============================================================================
class EmparelhamentoMaximo:
    @staticmethod
    def emparelhamento_maximo_nao_orientado(G):
        if G is None or G.number_of_nodes() == 0:
            return set()
        grafo = G.copy()
        emparelhamento = set()
        vertices_cobertos = set()
        
        while grafo.number_of_edges() > 0:
            vertices_nao_cobertos = [v for v in grafo.nodes() if v not in vertices_cobertos]
            if not vertices_nao_cobertos:
                break
            graus = {v: grafo.degree(v) for v in vertices_nao_cobertos}
            if not graus:
                break
                
            vertice = min(graus, key=graus.get)
            vizinhos = list(grafo.neighbors(vertice))
            vizinhos_disponiveis = [v for v in vizinhos if v not in vertices_cobertos]
            
            if vizinhos_disponiveis:
                vizinho = min(vizinhos_disponiveis, key=lambda x: grafo.degree(x))
                u, v = str(vertice), str(vizinho)
                aresta = (u, v) if u < v else (v, u)
                emparelhamento.add(aresta)
                
                vertices_cobertos.add(vertice)
                vertices_cobertos.add(vizinho)
                arestas_remover = list(grafo.edges(vertice)) + list(grafo.edges(vizinho))
                grafo.remove_edges_from(arestas_remover)
            else:
                grafo.remove_node(vertice)
        return emparelhamento

    @staticmethod
    def emparelhamento_maximo_bipartido(G):
        if G is None or G.number_of_nodes() == 0:
            return set()
        try:
            if not nx.is_bipartite(G):
                return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G)
            particao = nx.bipartite.sets(G)
        except:
            return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G)
            
        U = [str(u) for u in particao[0]]
        emparelhamento = {}
        emparelhamento_rev = {}
        grafo_dict = {str(u): [str(v) for v in G.neighbors(u)] for u in G.nodes()}
        
        def busca_caminho_aumentante(u, visitados):
            for v in grafo_dict.get(u, []):
                if v not in visitados:
                    visitados.add(v)
                    if v not in emparelhamento_rev or busca_caminho_aumentante(emparelhamento_rev[v], visitados):
                        emparelhamento[u] = v
                        emparelhamento_rev[v] = u
                        return True
            return False
            
        for u in U:
            busca_caminho_aumentante(u, set())
            
        resultado = set()
        for u, v in emparelhamento.items():
            resultado.add((u, v) if u < v else (v, u))
        return resultado

    @staticmethod
    def calcular_emparelhamento(G, orientado=False):
        if G is None or G.number_of_nodes() == 0:
            return set()
        if orientado:
            G_no = nx.Graph(G)
            return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G_no)
        else:
            return EmparelhamentoMaximo.emparelhamento_maximo_bipartido(G)

# =============================================================================
# 2. CONFIGURAÇÃO DO DASH E LAYOUT
# =============================================================================
app = dash.Dash(__name__)

stylesheet = [
    {
        'selector': 'node',
        'style': {
            'label': 'data(label)',
            'background-color': '#0074D9',
            'color': '#fff',
            'text-valign': 'center',
            'text-halign': 'center',
            'font-size': '14px',
            'width': '40px',
            'height': '40px'
        }
    },
    {
        'selector': 'edge',
        'style': {
            'label': 'data(weight)',
            'line-color': '#999',
            'target-arrow-color': '#999',
            'width': '3px',
            'font-size': '12px',
            'curve-style': 'bezier'
        }
    },
    {'selector': '.matched', 'style': {'line-color': '#FF4136', 'target-arrow-color': '#FF4136', 'width': '6px'}},
    {'selector': '.bfs_dfs', 'style': {'background-color': '#2ECC40', 'line-color': '#2ECC40'}}
]

app.layout = html.Div([
    html.H1("Visualizador de Grafos - Emparelhamento Máximo", style={'textAlign': 'center', 'fontFamily': 'sans-serif'}),
    
    html.Div([
        # Painel de Controle Esquerdo
        html.Div([
            html.H3("Configurações do Grafo"),
            html.Label("Tipo de Grafo:"),
            dcc.RadioItems(id='radio-orientado', options=[{'label': 'Não Orientado', 'value': 'N'}, {'label': 'Orientado', 'value': 'S'}], value='N'),
            html.Br(),
            dcc.RadioItems(id='radio-peso', options=[{'label': 'Sem Peso', 'value': 'N'}, {'label': 'Ponderado', 'value': 'S'}], value='N'),
            
            html.Hr(),
            html.H3("Modos de Interação"),
            dcc.RadioItems(
                id='radio-modo-clique', 
                options=[
                    {'label': '🔎 Mover / Selecionar', 'value': 'mover'},
                    {'label': '🔗 Conectar Arestas (Clique em 2 nós)', 'value': 'add_aresta'}
                ], 
                value='mover',
                style={'marginBottom': '10px'}
            ),
            html.Button('🟢 Inserir Novo Vértice Rápido', id='btn-add-vertice-rapido', n_clicks=0, style={'width': '100%', 'backgroundColor': '#2ECC40', 'color': 'white', 'fontWeight': 'bold'}),
            
            html.Hr(),
            html.H3("Editor de Elementos (Manual)"),
            dcc.Input(id='input-node', placeholder='Nome do Vértice', type='text', style={'width': '100%'}),
            html.Button('Adicionar/Remover Vértice', id='btn-node', n_clicks=0, style={'width': '100%', 'marginTop': '5px'}),
            
            html.Br(), html.Br(),
            dcc.Input(id='input-edge-u', placeholder='Origem', type='text', style={'width': '45%'}),
            dcc.Input(id='input-edge-v', placeholder='Destino', type='text', style={'width': '45%', 'float': 'right'}),
            dcc.Input(id='input-edge-w', placeholder='Peso (opcional)', type='text', style={'width': '100%', 'marginTop': '5px'}),
            html.Button('Adicionar/Remover Aresta', id='btn-edge', n_clicks=0, style={'width': '100%', 'marginTop': '5px'}),
            
            html.Hr(),
            html.H3("Arquivos"),
            dcc.Upload(id='upload-grafo', children=html.Button('Abrir Arquivo (.txt)', style={'width': '100%'})),
            html.Button('Salvar Arquivo (.txt)', id='btn-salvar', n_clicks=0, style={'width': '100%', 'marginTop': '5px'}),
            dcc.Download(id='download-grafo-txt'),
            
            html.Hr(),
            html.H3("Executar Algoritmos"),
            html.Button('Calcular Emparelhamento Máximo', id='btn-run-emparelhamento', n_clicks=0, style={'width': '100%', 'backgroundColor': '#FF4136', 'color':'white'}),
            html.Br(), html.Br(),
            dcc.Input(id='input-root-busca', placeholder='Vértice Inicial da Busca', type='text', style={'width': '100%'}),
            html.Button('Executar BFS', id='btn-bfs', n_clicks=0, style={'width': '48%'}),
            html.Button('Executar DFS', id='btn-dfs', n_clicks=0, style={'width': '48%', 'float': 'right'}),
            html.Button('Limpar Destaques', id='btn-limpar', n_clicks=0, style={'width': '100%', 'marginTop': '5px'}),
        ], style={'width': '25%', 'float': 'left', 'padding': '10px', 'backgroundColor': '#f9f9f9', 'borderRadius': '5px'}),
        
        # Painel de Visualização Direito
        html.Div([
            html.Div(id='painel-info', style={'padding': '10px', 'backgroundColor': '#eef', 'marginBottom': '10px', 'fontWeight': 'bold'}),
            cyto.Cytoscape(
                id='cytoscape-grafo',
                layout={'name': 'cose'}, # Voltamos ao COSE para organizar os nós automaticamente na criação rápida
                style={'width': '100%', 'height': '550px', 'border': '1px solid #ccc', 'backgroundColor': '#fafafa'},
                elements=[],
                stylesheet=stylesheet,
                zoom=1,
                minZoom=0.2,
                maxZoom=5
            ),
            html.P("Dica: Use o botão verde para fazer brotar vértices. Mude para o modo 'Conectar Arestas' e clique sequencialmente em dois nós para ligá-los.", style={'fontSize': '12px', 'color': '#666'})
        ], style={'width': '70%', 'float': 'right', 'padding': '10px'})
    ]),
    
    # Armazenamentos internos em formato JSON simples
    dcc.Store(id='store-grafo', data={'nodes': [], 'edges': []}),
    dcc.Store(id='store-aresta-temporaria', data=None) 
])

# =============================================================================
# 3. INTERAÇÕES E CALLBACKS (LÓGICA DO SISTEMA)
# =============================================================================

@app.callback(
    Output('store-grafo', 'data'),
    Output('upload-grafo', 'contents'),
    Output('store-aresta-temporaria', 'data'),
    Input('btn-node', 'n_clicks'),
    Input('btn-edge', 'n_clicks'),
    Input('btn-add-vertice-rapido', 'n_clicks'),
    Input('upload-grafo', 'contents'),
    Input('cytoscape-grafo', 'tapNodeData'),
    State('radio-modo-clique', 'value'),
    State('input-node', 'value'),
    State('input-edge-u', 'value'),
    State('input-edge-v', 'value'),
    State('input-edge-w', 'value'),
    State('store-grafo', 'data'),
    State('store-aresta-temporaria', 'data'),
    prevent_initial_call=False
)
def gerenciar_estrutura(n_node, n_edge, n_rapido, upload_contents, tap_node_data, modo_clique, node_val, edge_u, edge_v, edge_w, data, aresta_temp):
    trigger = ctx.triggered_id
    
    if not data:
        data = {'nodes': [], 'edges': []}
        
    # 1. Processar Upload de Arquivo TXT
    if trigger == 'upload-grafo' and upload_contents:
        content_type, content_string = upload_contents.split(',')
        decoded = base64.b64decode(content_string).decode('utf-8')
        linhas = [l.strip() for l in decoded.strip().split('\n') if l.strip()]
        
        novo_data = {'nodes': [], 'edges': []}
        if linhas:
            try:
                num_v, num_e = map(int, linhas[0].split())
            except:
                pass 
            
            vertices_detectados = set()
            for linha in linhas[1:]:
                partes = linha.split()
                if len(partes) >= 2:
                    u, v = partes[0], partes[1]
                    w = partes[2] if len(partes) >= 3 else ""
                    vertices_detectados.add(u)
                    vertices_detectados.add(v)
                    novo_data['edges'].append({'u': u, 'v': v, 'w': w})
                    
            for v in vertices_detectados:
                novo_data['nodes'].append({'id': v, 'label': v})
        return novo_data, None, None

    # 2. Inserir Novo Vértice Rápido (Botão Verde Altamente Estável)
    if trigger == 'btn-add-vertice-rapido':
        existentes = [int(n['id']) for n in data['nodes'] if n['id'].isdigit()]
        proximo_id = str(max(existentes) + 1 if existentes else 1)
        data['nodes'].append({'id': proximo_id, 'label': proximo_id})
        return data, dash.no_update, None

    # 3. Modo Interativo: Adicionar Aresta Clicando em Dois Vértices Sequencialmente
    if trigger == 'cytoscape-grafo' and modo_clique == 'add_aresta' and tap_node_data:
        node_clicado = str(tap_node_data['id'])
        
        if aresta_temp is None:
            return data, dash.no_update, node_clicado
        
        elif aresta_temp != node_clicado:
            u, v = aresta_temp, node_clicado
            
            borda_existe = False
            for e in data['edges']:
                if (e['u'] == u and e['v'] == v) or (e['u'] == v and e['v'] == u):
                    borda_existe = True
                    break
            
            if not borda_existe:
                data['edges'].append({'u': u, 'v': v, 'w': str(edge_w or "").strip()})
                
            return data, dash.no_update, None 
        
        else:
            return data, dash.no_update, None

    # 4. Adicionar ou Deletar Vértice pelo Menu Manual
    if trigger == 'btn-node' and node_val:
        node_val = str(node_val).strip()
        existentes = [n['id'] for n in data['nodes']]
        if node_val in existentes:
            data['nodes'] = [n for n in data['nodes'] if n['id'] != node_val]
            data['edges'] = [e for e in data['edges'] if e['u'] != node_val and e['v'] != node_val]
        else:
            data['nodes'].append({'id': node_val, 'label': node_val})
        return data, dash.no_update, None
            
    # 5. Adicionar ou Deletar Aresta pelo Menu Manual
    if trigger == 'btn-edge' and edge_u and edge_v:
        u, v, w = str(edge_u).strip(), str(edge_v).strip(), str(edge_w or "").strip()
        
        existentes = [n['id'] for n in data['nodes']]
        if u not in existentes: data['nodes'].append({'id': u, 'label': u})
        if v not in existentes: data['nodes'].append({'id': v, 'label': v})
        
        borda_existe = False
        for e in data['edges']:
            if (e['u'] == u and e['v'] == v):
                data['edges'].remove(e)
                borda_existe = True
                break
        if not borda_existe:
            data['edges'].append({'u': u, 'v': v, 'w': w})
            
        return data, dash.no_update, None
            
    return data, dash.no_update, aresta_temp


@app.callback(
    Output('cytoscape-grafo', 'elements'),
    Output('painel-info', 'children'),
    Output('cytoscape-grafo', 'stylesheet'),
    Input('store-grafo', 'data'),
    Input('radio-orientado', 'value'),
    Input('radio-peso', 'value'),
    Input('btn-run-emparelhamento', 'n_clicks'),
    Input('btn-bfs', 'n_clicks'),
    Input('btn-dfs', 'n_clicks'),
    Input('btn-limpar', 'n_clicks'),
    State('input-root-busca', 'value'),
    State('store-aresta-temporaria', 'data'),
    prevent_initial_call=False
)
def atualizar_tela(data, orientado, ponderado, n_emp, n_bfs, n_dfs, n_limpar, root_busca, aresta_temp):
    trigger = ctx.triggered_id
    
    is_directed = (orientado == 'S')
    is_weighted = (ponderado == 'S')
    
    G = nx.DiGraph() if is_directed else nx.Graph()
    
    for n in data['nodes']:
        G.add_node(n['id'])
    for e in data['edges']:
        if is_weighted and e['w'] != "":
            G.add_edge(e['u'], e['v'], weight=e['w'])
        else:
            G.add_edge(e['u'], e['v'], weight="")

    estilo_atualizado = copy.deepcopy(stylesheet)
    if is_directed:
        estilo_atualizado[1]['style']['target-arrow-shape'] = 'triangle'
    else:
        estilo_atualizado[1]['style']['target-arrow-shape'] = 'none'

    arestas_destacadas = set()
    nos_destacados = set()

    if trigger == 'btn-run-emparelhamento':
        arestas_destacadas = EmparelhamentoMaximo.calcular_emparelhamento(G, orientado=is_directed)

    elif trigger in ['btn-bfs', 'btn-dfs'] and root_busca:
        root_busca = str(root_busca).strip()
        if G.has_node(root_busca):
            if trigger == 'btn-bfs':
                arestas_busca = list(nx.bfs_edges(G, source=root_busca))
            else:
                arestas_busca = list(nx.dfs_edges(G, source=root_busca))
                
            nos_destacados.add(root_busca)
            for u, v in arestas_busca:
                nos_destacados.add(u)
                nos_destacados.add(v)
                arestas_destacadas.add((u, v) if is_directed else (u, v) if u < v else (v, u))

    elements = []
    for n in data['nodes']:
        classe = 'bfs_dfs' if n['id'] in nos_destacados else ''
        node_element = {'data': {'id': n['id'], 'label': n['label']}, 'classes': classe}
        if 'position' in n:
            node_element['position'] = n['position']
            
        elements.append(node_element)
        
    for e in data['edges']:
        u, v = e['u'], e['v']
        edge_id = f"{u}-{v}"
        
        is_match = False
        if is_directed:
            if (u, v) in arestas_destacadas: is_match = True
        else:
            key = (u, v) if u < v else (v, u)
            if key in arestas_destacadas: is_match = True
            
        classe = 'matched' if (is_match and trigger == 'btn-run-emparelhamento') else 'bfs_dfs' if is_match else ''
        label_peso = e['w'] if is_weighted else ""
        
        elements.append({'data': {'id': edge_id, 'source': u, 'target': v, 'weight': label_peso}, 'classes': classe})

    txt_orientado = "Orientado (DiGraph)" if is_directed else "Não Orientado (Graph)"
    txt_ponderado = "Ponderado" if is_weighted else "Sem Peso"
    
    info_texto = f"Vértices: {G.number_of_nodes()} | Arestas: {G.number_of_edges()} | Tipo: {txt_orientado} | Propriedade: {txt_ponderado}"
    
    if aresta_temp:
        info_texto += f" | 📍 Origem fixada em: {aresta_temp}. Clique no próximo nó de destino!"
        
    if trigger == 'btn-run-emparelhamento':
        info_texto += f" | 🔴 Tamanho do Emparelhamento Máximo: {len(arestas_destacadas)}"

    return elements, info_texto, estilo_atualizado


@app.callback(
    Output('download-grafo-txt', 'data'),
    Input('btn-salvar', 'n_clicks'),
    State('store-grafo', 'data'),
    prevent_initial_call=True
)
def exportar_arquivo_txt(n_clicks, data):
    if not data:
        return dash.no_update
        
    num_v = len(data['nodes'])
    num_e = len(data['edges'])
    
    conteudo = f"{num_v} {num_e}\n"
    for e in data['edges']:
        if e['w'] != "":
            conteudo += f"{e['u']} {e['v']} {e['w']}\n"
        else:
            conteudo += f"{e['u']} {e['v']}\n"
            
    return dcc.send_string(conteudo, "grafo_salvo.txt")


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
