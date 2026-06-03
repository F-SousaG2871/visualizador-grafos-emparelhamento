import networkx as nx
import copy

class EmparelhamentoMaximo:
    """
    Implementação de algoritmos para emparelhamento máximo em grafos.
    """
    
    @staticmethod
    def emparelhamento_maximo_nao_orientado(G):
        """
        Encontra o emparelhamento máximo em grafo não orientado usando algoritmo guloso melhorado.
        
        Para grafos gerais, usa heurística gulosa que prioriza vértices de menor grau.
        Retorna o conjunto de arestas do emparelhamento.
        
        Args:
            G: Grafo do networkx (Graph)
            
        Returns:
            set: Conjunto de arestas do emparelhamento máximo
        """
        if G is None or G.number_of_nodes() == 0:
            return set()
        
        # Cria uma cópia do grafo original
        grafo = copy.deepcopy(G)
        
        # Conjunto para armazenar o emparelhamento
        emparelhamento = set()
        
        # Vértices já cobertos pelo emparelhamento
        vertices_cobertos = set()
        
        # Enquanto houver arestas no grafo
        while grafo.number_of_edges() > 0:
            # Encontra o vértice de menor grau (heurística para melhor emparelhamento)
            if grafo.number_of_nodes() > 0:
                # Seleciona vértice não coberto de menor grau
                vertices_nao_cobertos = [v for v in grafo.nodes() if v not in vertices_cobertos]
                
                if not vertices_nao_cobertos:
                    break
                
                # Calcula grau dos vértices não cobertos
                graus = {v: grafo.degree(v) for v in vertices_nao_cobertos}
                
                if not graus:
                    break
                    
                vertice = min(graus, key=graus.get)
                
                # Pega vizinhos do vértice
                vizinhos = list(grafo.neighbors(vertice))
                vizinhos_disponiveis = [v for v in vizinhos if v not in vertices_cobertos]
                
                if vizinhos_disponiveis:
                    # Escolhe o vizinho de menor grau
                    vizinho = min(vizinhos_disponiveis, key=lambda x: grafo.degree(x))
                    
                    # Adiciona ao emparelhamento (garante ordem consistente)
                    if str(vertice) < str(vizinho):
                        aresta = (vertice, vizinho)
                    else:
                        aresta = (vizinho, vertice)
                    emparelhamento.add(aresta)
                    
                    # Marca vértices como cobertos
                    vertices_cobertos.add(vertice)
                    vertices_cobertos.add(vizinho)
                    
                    # Remove arestas incidentes aos vértices cobertos
                    arestas_remover = list(grafo.edges(vertice)) + list(grafo.edges(vizinho))
                    grafo.remove_edges_from(arestas_remover)
                else:
                    # Não há vizinhos disponíveis, remove o vértice
                    grafo.remove_node(vertice)
            else:
                break
        
        return emparelhamento
    
    @staticmethod
    def emparelhamento_maximo_bipartido(G, particao=None):
        """
        Encontra emparelhamento máximo em grafo bipartido usando algoritmo de caminhos aumentantes.
        
        Para grafos bipartidos, implementa o algoritmo de Hopcroft-Karp simplificado.
        
        Args:
            G: Grafo do networkx (Graph)
            particao: Tupla com as duas partições (opcional)
            
        Returns:
            set: Conjunto de arestas do emparelhamento máximo
        """
        if G is None or G.number_of_nodes() == 0:
            return set()
        
        # Se não forneceu partição, tenta detectar
        if particao is None:
            try:
                # Tenta detectar se é bipartido
                if nx.is_bipartite(G):
                    particao = nx.bipartite.sets(G)
                else:
                    # Se não for bipartido, retorna o algoritmo guloso
                    return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G)
            except:
                # Se não for bipartido, retorna o algoritmo guloso
                return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G)
        
        # Converte para listas (garantindo que os nós são strings para consistência)
        U = [str(u) for u in particao[0]]
        V = [str(v) for v in particao[1]]
        
        emparelhamento = {}
        emparelhamento_rev = {}
        
        # Constrói grafo como dicionário
        grafo_dict = {u: [str(v) for v in G.neighbors(u)] for u in U}
        
        # Algoritmo de busca por caminhos aumentantes
        def busca_caminho_aumentante(u, visitados):
            for v in grafo_dict.get(u, []):
                if v not in visitados:
                    visitados.add(v)
                    if v not in emparelhamento_rev or busca_caminho_aumentante(emparelhamento_rev[v], visitados):
                        emparelhamento[u] = v
                        emparelhamento_rev[v] = u
                        return True
            return False
        
        # Encontra emparelhamento máximo
        for u in U:
            busca_caminho_aumentante(u, set())
        
        # Converte para conjunto de arestas
        resultado = set()
        for u, v in emparelhamento.items():
            # Garante ordem consistente
            if str(u) < str(v):
                resultado.add((u, v))
            else:
                resultado.add((v, u))
        
        return resultado
    
    @staticmethod
    def calcular_emparelhamento(G, orientado=False):
        """
        Calcula o emparelhamento máximo do grafo.
        
        Args:
            G: Grafo do networkx (Graph ou DiGraph)
            orientado: Booleano indicando se o grafo é orientado
            
        Returns:
            set: Conjunto de arestas do emparelhamento máximo
        """
        if G is None or G.number_of_nodes() == 0:
            return set()
        
        if orientado:
            # Para grafos orientados, converte para não orientado temporariamente
            G_nao_orientado = nx.Graph()
            G_nao_orientado.add_nodes_from(G.nodes())
            # Adiciona arestas ignorando direção
            for u, v in G.edges():
                G_nao_orientado.add_edge(u, v)
            return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G_nao_orientado)
        else:
            # Para grafos não orientados, tenta usar algoritmo bipartido se possível
            try:
                if nx.is_bipartite(G):
                    return EmparelhamentoMaximo.emparelhamento_maximo_bipartido(G)
                else:
                    return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G)
            except:
                return EmparelhamentoMaximo.emparelhamento_maximo_nao_orientado(G)


# Função de teste (opcional)
if __name__ == "__main__":
    # Teste com um grafo simples
    G = nx.Graph()
    G.add_edges_from([(1, 2), (2, 3), (3, 4), (4, 1)])
    
    emp = EmparelhamentoMaximo.calcular_emparelhamento(G)
    print(f"Emparelhamento máximo: {emp}")
    print(f"Número de arestas no emparelhamento: {len(emp)}")
    
    # Teste com grafo bipartido
    G_bipartido = nx.Graph()
    G_bipartido.add_edges_from([(1, 'a'), (1, 'b'), (2, 'b'), (2, 'c')])
    
    emp_bip = EmparelhamentoMaximo.calcular_emparelhamento(G_bipartido)
    print(f"\nEmparelhamento máximo (bipartido): {emp_bip}")
    print(f"Número de arestas: {len(emp_bip)}")
