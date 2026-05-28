# BIBLIOTECAS -----------------------------------------------------------

from javascript import require, On # ponte entre Python e Node.js
                                   # require() carrega libs JS
                                   # On() escuta eventos do bot

import time                        # time.sleep() pra dar pausas
import threading                   # rodar coisas em paralelo (watchdog, rodar)

from collections import deque      # fila do BFS (mais rapido que lista)
import heapq                       # fila de prioridade do UCS (heap)

mineflayer = require("mineflayer") # lib principal do bot
Vec3 = require("vec3")             # representa coordenadas 3D // ex: Vec3(x, y, z)

# VARIÁVEIS -------------------------------------------------------------

START = (-13, -63, -18) # onde spawna
END   = (17,  -63,  22) # onde tem que chegar
 
ALGORITMO = "bfs" # opções: "bfs" ou "ucs" 

LOMBADA = {"warped_hyphae"} #define tipo de bloco usado para construir lombada

MOVIMENTOS = [

    # andar reto nos 4 lados (sem subir nem descer)
    (1, 0, 0),  # frente
    (-1, 0, 0), # atras
    (0, 0, 1),  # direita
    (0, 0, -1), # esquerda

    # pular pra frente/atras/lados (sobe 1 bloco andando)
    (1, 1, 0),  # pula pra frente
    (-1, 1, 0), # pula pra atras
    (0, 1, 1),  # pula pra direita
    (0, 1, -1), # pula pra esquerda

    # descer pra frente/atras/lados (desce 1 bloco andando)
    (1, -1, 0), # desce pra frente
    (-1, -1, 0),# desce pra atras
    (0, -1, 1), # desce pra direita
    (0, -1, -1),# desce pra esquerda
]

# MAPA -------------------------------------------------------------------

# define os limites da area a escanear
def escanear_mapa(bot, start, end, margem=5): 
    print("Escaneando mapa...")
    min_x = min(start[0], end[0]) - margem
    max_x = max(start[0], end[0]) + margem
    min_z = min(start[2], end[2]) - margem
    max_z = max(start[2], end[2]) + margem

    # so escaneia os Y relevantes: chao normal e topo das lombadas
    ys_relevantes = [start[1], start[1] + 1]  # -63 e -62

    caminhavel = set()# conjunto de coordenadas onde o bot pode estar
                      # O set() é uma estrutura de dados do Python que guarda valores sem repetição e com busca ultra rápida.
                      # é o mesmo conceito de um dicionário

    # percorre todos os blocos dentro da area definida
    for x in range(min_x, max_x + 1):
        for z in range(min_z, max_z + 1):
            for y in ys_relevantes:
                try:
                    corpo  = bot.blockAt(Vec3(x, y,     z)).name
                    cabeca = bot.blockAt(Vec3(x, y + 1, z)).name
                    chao   = bot.blockAt(Vec3(x, y - 1, z)).name
                    
                    # corpo e cabeca livres E tem chao solido
                    if corpo == "air" and cabeca == "air" and chao != "air":
                        caminhavel.add((x, y, z))
                        
                except:
                    pass

    print(f"Mapa escaneado! {len(caminhavel)} blocos caminhaveis.")
    return caminhavel

# identifica lombadas no percurso
def escanear_lombadas(bot, caminhavel):

    lombadas = set() # conjunto de coordenadas onde as lombadas podem estar

    # pra cada posicao caminhavel que ja conhecemos...
    for (x, y, z) in caminhavel:
        try:
            # olha o bloco ABAIXO dessa posicao (o chao)
            chao = bot.blockAt(Vec3(x, y - 1, z)).name

            # se o chao for warped_hyphae, essa posicao e em cima de lombada
            if chao in LOMBADA:
                lombadas.add((x, y, z))
        except:
            pass

    print(f"{len(lombadas)} blocos em cima de lombadas.")

    return lombadas

# ALGORITMOS ----------------------------------------------------------------

#BFS ------------------------------------------------------------------------
def bfs(caminhavel, start, end, bot):
    print("Rodando BFS...")

    fila = deque()
    fila.append((start, [start]))
    visitados = {start}

    while fila:
        (x, y, z), caminho = fila.popleft()

        if (x, y, z) == end:
            print(f"BFS achou caminho com {len(caminho)} passos!")
            return caminho

        for dx, dy, dz in MOVIMENTOS:
            nx, ny, nz = x+dx, y+dy, z+dz

            if (nx, ny, nz) not in visitados and (nx, ny, nz) in caminhavel:
                # exige chao solido embaixo
                try:
                    chao = bot.blockAt(Vec3(nx, ny - 1, nz)).name
                except:
                    chao = "air"

                if chao != "air":  # so anda se tiver algo solido embaixo
                    visitados.add((nx, ny, nz))
                    fila.append(((nx, ny, nz), caminho + [(nx, ny, nz)]))

    print("BFS nao achou caminho!")
    return None

#UCS ------------------------------------------------------------------------

def ucs(caminhavel, lombadas, start, end):

    print("Rodando UCS...")

    heap = [(0, start, [start])] # fila de prioridade: (custo, posicao, caminho)
                                 # começa com custo 0 no start
                                 
    visitados = {} # dicionario: posicao -> menor custo conhecido

    while heap: # enquanto tiver posicoes pra explorar...

        # pega sempre o de MENOR CUSTO da fila (diferente do BFS que pega o mais antigo)
        custo, (x, y, z), caminho = heapq.heappop(heap)

        if (x, y, z) == end: # chegou no destino e gera log!
            print(f"UCS achou caminho! custo={custo:.1f} passos={len(caminho)}")
            passos_lombada = [p for p in caminho if p in lombadas]
            print(f"Passos em cima de lombada: {len(passos_lombada)} -> {passos_lombada}")
            return caminho

        if (x, y, z) in visitados:
            continue # ja achou um caminho mais barato ate aqui antes, ignora
        visitados[(x, y, z)] = custo # registra o custo minimo pra chegar aqui

        for dx, dy, dz in MOVIMENTOS:
            nx, ny, nz = x+dx, y+dy, z+dz

            if (nx, ny, nz) not in visitados and (nx, ny, nz) in caminhavel:
                if dy == 1:
                    c = 50.0 if (nx, ny, nz) in lombadas else 3.0
                elif dy == -1:
                    c = 1.5
                else:
                    c = 1.0

                # penaliza QUALQUER passo em cima de lombada, independente da direcao
                if (nx, ny, nz) in lombadas:
                    c += 50.0

                heapq.heappush(heap, (custo + c, (nx, ny, nz), caminho + [(nx, ny, nz)]))

    print("UCS nao achou caminho!")
    return None

#EXECUAÇÃO --------------------------------------------------------------------

def executar_caminho(bot, caminho):
    for i, (x, y, z) in enumerate(caminho):  # percorre cada posicao do caminho
        
        try:
            print(f"  Passo {i+1}/{len(caminho)} -> ({x}, {y}, {z})")
            bot.chat(f"/tp {x} {y} {z}")     # teleporta o bot pra essa posicao
            time.sleep(0.3)                  # espera 0.3s antes do proximo tp
        
        except:
            print("Bot desconectou durante o percurso")
            break

# BOT -------------------------------------------------------------------

def criar_bot():
    bot = mineflayer.createBot({
        "username": "Robot",  # nome do bot no servidor
        "host": "127.0.0.1",  # endereco do servidor (local)
        "port": 58703,  # <---------------------------- PORTA DO SERVIDOR
        "version": "1.21.11", # versão do minecraft
        "auth": "offline",    # sem autenticacao da microsoft
        "hideErrors": False   # não mostra erros no terminal
    })

    ultima_pos = {"x": None, "z": None}  # guarda a ultima posicao conhecida do bot
    reiniciando = {"valor": False}       # flag pra evitar reinicio duplo

    # obs: usamos dicionario em vez de variavel simples porque
    #      funcoes internas (watchdog) precisam modificar o valor
    #      e variaveis simples nao podem ser reatribuidas de dentro

# TIMEOUT ------------------------------------------------------------------

    #essa função aqui é pra detectar inatividade 
    def watchdog():
        while not reiniciando["valor"]:    # para se ja estiver reiniciando
            
            time.sleep(20)                 # checa a cada 20 segundos
            
            try:
                # pega posicao atual do bot
                pos = bot.entity.position  

                # arredonda pra comparar
                x, z = round(pos.x, 2), round(pos.z, 2)

                # posicao igual a 20s atras = bot travado
                if x == ultima_pos["x"] and z == ultima_pos["z"]:

                    print("Bot parado! Reiniciando percurso...")

                    reiniciando["valor"] = True # ativa flag

                    bot.chat(f"/tp {START[0]} {START[1]} {START[2]}")  # volta pro inicio
                    
                    time.sleep(1) 
                    
                    reiniciando["valor"] = False # desativa flag

                else:
                    # bot se moveu normalmente, atualiza posicao
                    ultima_pos["x"] = x
                    ultima_pos["z"] = z
            except:
                # bot desconectou, encerra o watchdog
                break

# EVENTOS ------------------------------------------------------------------

#@On() é a função que conecta eventos do bot a funções Python.

    @On(bot, "login") # evento disparado quando o bot entra no servidor
    def login(*args):
        print("Bot entrou no mundo")

    @On(bot, "spawn") # evento disparado quando o bot aparece no mundo
    def spawn(*args):
        
        # vai pro ponto inicial
        bot.chat(f"/tp {START[0]} {START[1]} {START[2]}") 
        time.sleep(2)

        # inicia watchdog em paralelo
        # daemon=True significa que a thread morre junto com o programa principal
        threading.Thread(target=watchdog, daemon=True).start()
        
        def rodar():
            # loop infinito, reinicia o percurso automaticamente

            while True:
                print(f"\nUsando: {ALGORITMO.upper()}")

                bot.chat(f"/tp {START[0]} {START[1]} {START[2]}") # volta pro inicio
                time.sleep(2)
         
                caminhavel = escanear_mapa(bot, START, END)  # escaneia blocos caminhaveis
            
                '''
                print(f"START no caminhavel: {START in caminhavel}")
                print(f"END no caminhavel: {END in caminhavel}")

                x_end, y_end, z_end = END
                vizinhos_end = [(x,y,z) for (x,y,z) in caminhavel 
                                if abs(x-x_end) <= 2 and abs(z-z_end) <= 2]
                print(f"Blocos caminhaveis perto do END: {vizinhos_end}")
                '''

                lombadas   = escanear_lombadas(bot, caminhavel)  # escaneia lombadas
                
                print(f"Lombadas encontradas: {lombadas}")

                from collections import Counter
                por_y = Counter(y for (x, y, z) in caminhavel) # conta blocos por altura
               
                print(f"Blocos caminhaveis por Y: {dict(sorted(por_y.items()))}")

                if ALGORITMO == "bfs":
                    caminho = bfs(caminhavel, START, END, bot)
                    if caminho:
                        executar_caminho(bot, caminho)

                elif ALGORITMO == "ucs":
                    caminho = ucs(caminhavel, lombadas, START, END)
                    if caminho:
                        executar_caminho(bot, caminho)

                print("Reiniciando percurso...")
                time.sleep(1)

        threading.Thread(target=rodar, daemon=True).start()

    @On(bot, "end") # evento disparado quando o bot desconecta
    def on_end(this, reason):
        print(f"Desconectado: {reason}. Reconectando em 3s...")
        time.sleep(3)
        criar_bot() # recria o bot do zero
 
    @On(bot, "error") # evento disparado em caso de erro
    def on_error(this, err):
        print(f"Erro: {err}")

    @On(bot, "chat") # evento disparado em caso de mensagem do player
    def on_chat(this, username, message, *args):
        if username == "Robot":  # ignora mensagens do proprio bot
            return
        
        if message == "pare":
            print(f"{username} pediu reinicio!")
            bot.chat("Reiniciando...")
            time.sleep(1)
            bot.quit()  # desconecta, o on_end cuida de recriar

criar_bot()  # inicia tudo