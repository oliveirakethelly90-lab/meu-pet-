import os
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from html import escape


# ==========================================
# CONFIGURAÇÕES INICIAIS
# ==========================================

PASTA = os.path.dirname(os.path.abspath(__file__))
PORTA = 8000

# O pet fica guardado na memória enquanto o servidor estiver ligado.
pet = None


# ==========================================
# OPÇÕES DE ADOÇÃO
# ==========================================

TIPOS = {
    "gato": "Gatinho",
    "coelho": "Coelho",
    "urso": "Ursinho",
}

CORES = {
    "verde": "Verde",
    "rosa": "Rosa",
    "azul": "Azul",
    "laranja": "Laranja",
}


# ==========================================
# NECESSIDADES DO PET
# ==========================================

STATUS = {
    "alimentacao": "Alimentação",
    "energia": "Energia",
    "diversao": "Diversão",
    "higiene": "Higiene",
}

PERDA_POR_MINUTO = {
    "alimentacao": 3,
    "energia": 2,
    "diversao": 4,
    "higiene": 2,
}

GANHO_DE_SONO = 10


# ==========================================
# EFEITOS DAS AÇÕES
# ==========================================

EFEITOS = {
    "alimentar": {
        "alimentacao": 30,
        "higiene": -5,
    },
    "brincar": {
        "diversao": 30,
        "energia": -15,
        "alimentacao": -10,
    },
    "banho": {
        "higiene": 100,
        "diversao": -5,
    },
}

ANIMACOES = {
    "alimentar": "comendo",
    "brincar": "brincando",
    "banho": "banhando",
}

FRASES = {
    "alimentar": "{nome} comeu tudo. Que delícia!",
    "brincar": "{nome} correu atrás da bolinha.",
    "banho": "{nome} tomou banho e ficou cheiroso.",
}


# ==========================================
# HUMORES DO PET
# ==========================================

HUMORES = {
    "feliz": ("Feliz", "Adoro quando você cuida de mim!"),
    "normal": ("Tranquilo", "Está tudo bem por aqui."),
    "faminto": ("Com fome", "Minha barriga está roncando..."),
    "cansado": ("Cansado", "Estou com muito sono..."),
    "sujo": ("Sujo", "Acho que preciso de um banho."),
    "entediado": ("Entediado", "Vamos brincar? Que tédio!"),
    "dormindo": ("Dormindo", "Zzz... Zzz..."),
}


# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================

def ler_arquivo(nome):
    caminho = os.path.join(PASTA, nome)

    with open(caminho, encoding="utf-8") as arquivo:
        return arquivo.read()


def limitar(valor):
    return max(0, min(100, valor))


# ==========================================
# ADOÇÃO DO PET
# ==========================================

def validar_adocao(nome, tipo, cor):
    if len(nome) < 2 or len(nome) > 15:
        return "O nome precisa ter de 2 a 15 caracteres."

    if tipo not in TIPOS:
        return "Escolha o tipo do seu pet."

    if cor not in CORES:
        return "Escolha a cor do seu pet."

    return ""


def adotar(nome, tipo, cor):
    agora = datetime.now()

    novo = {
        "nome": nome,
        "tipo": tipo,
        "cor": cor,
        "alimentacao": 80,
        "energia": 80,
        "diversao": 80,
        "higiene": 80,
        "dormindo": False,
        "cuidados": 0,
        "nascimento": agora,
        "atualizado": agora,
        "mensagem": None,
        "efeito": "",
        "diario": [],
    }

    texto = f"{nome} chegou em casa. Agora é com você!"

    novo["mensagem"] = ("sucesso", texto)

    registrar(novo, texto)

    return novo


# ==========================================
# DIÁRIO DE CUIDADOS
# ==========================================

def registrar(pet, texto):
    hora = datetime.now().strftime("%H:%M")

    pet["diario"].insert(0, (hora, texto))
    pet["diario"] = pet["diario"][:5]


# ==========================================
# PASSAGEM DO TEMPO
# ==========================================

def passar_tempo(pet):
    agora = datetime.now()

    segundos = (agora - pet["atualizado"]).total_seconds()
    minutos = segundos / 60

    pet["atualizado"] = agora

    for chave, perda in PERDA_POR_MINUTO.items():

        if pet["dormindo"] and chave == "energia":
            ganho = GANHO_DE_SONO * minutos
            pet[chave] = limitar(pet[chave] + ganho)

        else:
            pet[chave] = limitar(pet[chave] - perda * minutos)

    # O pet acorda sozinho quando a energia chega a 100.
    if pet["dormindo"] and pet["energia"] >= 100:
        pet["dormindo"] = False
        registrar(pet, f"{pet['nome']} acordou sozinho.")


# ==========================================
# AÇÕES DO PET
# ==========================================

def realizar_acao(pet, acao):
    nome = pet["nome"]

    if acao != "dormir" and acao not in EFEITOS:
        return "aviso", "Ação desconhecida."

    # Dormir ou acordar.
    if acao == "dormir":

        if pet["dormindo"]:
            pet["dormindo"] = False
            return "sucesso", f"{nome} acordou e espreguiçou."

        if pet["energia"] >= 90:
            return "aviso", f"{nome} não está com sono agora."

        pet["dormindo"] = True

        return "sucesso", f"{nome} foi dormir. Boa noite!"

    # Não permite cuidar do pet enquanto ele dorme.
    if pet["dormindo"]:
        return "aviso", f"Shhh! {nome} está dormindo."

    # Verifica as condições de cada ação.
    if acao == "alimentar" and pet["alimentacao"] >= 90:
        return "aviso", f"{nome} está de barriga cheia."

    if acao == "brincar" and pet["energia"] < 20:
        return "aviso", f"{nome} está cansado demais."

    if acao == "banho" and pet["higiene"] >= 90:
        return "aviso", f"{nome} já está limpinho."

    # Aplica os efeitos da ação.
    for chave, valor in EFEITOS[acao].items():
        pet[chave] = limitar(pet[chave] + valor)

    return "sucesso", FRASES[acao].format(nome=nome)


# ==========================================
# HUMOR DO PET
# ==========================================

def calcular_humor(pet):

    if pet["dormindo"]:
        return "dormindo"

    if pet["alimentacao"] < 30:
        return "faminto"

    if pet["energia"] < 25:
        return "cansado"

    if pet["higiene"] < 30:
        return "sujo"

    if pet["diversao"] < 30:
        return "entediado"

    soma = 0

    for chave in STATUS:
        soma += pet[chave]

    media = soma / len(STATUS)

    if media >= 70:
        return "feliz"

    return "normal"


# ==========================================
# CRESCIMENTO E IDADE
# ==========================================

def calcular_fase(cuidados):

    if cuidados < 10:
        return "filhote", "Filhote"

    if cuidados < 25:
        return "jovem", "Jovem"

    return "adulto", "Adulto"


def formatar_idade(nascimento):
    segundos = (datetime.now() - nascimento).total_seconds()

    minutos = int(segundos // 60)

    if minutos < 60:
        return f"{minutos} min"

    return f"{minutos // 60} h {minutos % 60} min"


# ==========================================
# MONTAGEM DAS BARRAS DE NECESSIDADES
# ==========================================

def montar_barras(pet):
    html = ""

    for chave, rotulo in STATUS.items():

        valor = round(pet[chave])

        if valor >= 60:
            nivel = "alto"

        elif valor >= 30:
            nivel = "medio"

        else:
            nivel = "baixo"

        html += f"""
        <li class="status">
            <span class="status-nome">{rotulo}</span>
            <span class="status-valor">{valor}%</span>
            <span class="barra">
                <span class="nivel {nivel}" style="width: {valor}%">
                </span>
            </span>
        </li>
        """

    return html


# ==========================================
# MONTAGEM DO DIÁRIO
# ==========================================

def montar_diario(pet):
    html = ""

    for hora, texto in pet["diario"]:
        html += f"""
        <li>
            <span class="hora">{hora}</span>
            {escape(texto)}
        </li>
        """

    return html


# ==========================================
# MENSAGENS DO SISTEMA
# ==========================================

def montar_mensagem(mensagem):

    if mensagem is None:
        return ""

    tipo, texto = mensagem

    return f'<p class="mensagem {tipo}">{escape(texto)}</p>'


# ==========================================
# PÁGINA DE ADOÇÃO
# ==========================================

def montar_adocao(erro="", nome=""):

    pagina = ler_arquivo("index.html")

    if erro:
        aviso = montar_mensagem(("aviso", erro))
    else:
        aviso = ""

    pagina = pagina.replace("{{MENSAGEM}}", aviso)
    pagina = pagina.replace("{{NOME}}", escape(nome))

    return pagina


# ==========================================
# PAINEL DO PET
# ==========================================

def montar_painel(pet):

    humor = calcular_humor(pet)
    humor_nome, fala = HUMORES[humor]

    fase, fase_nome = calcular_fase(pet["cuidados"])

    if pet["dormindo"]:
        cenario = "noite"
        botao_sono = "Acordar"

    else:
        cenario = "dia"
        botao_sono = "Dormir"

    trocas = {
        "{{NOME}}": escape(pet["nome"]),
        "{{TIPO}}": pet["tipo"],
        "{{TIPO_NOME}}": TIPOS[pet["tipo"]],
        "{{COR}}": pet["cor"],
        "{{HUMOR}}": humor,
        "{{HUMOR_NOME}}": humor_nome,
        "{{FALA}}": fala,
        "{{FASE}}": fase,
        "{{FASE_NOME}}": fase_nome,
        "{{CENARIO}}": cenario,
        "{{BOTAO_SONO}}": botao_sono,
        "{{IDADE}}": formatar_idade(pet["nascimento"]),
        "{{CUIDADOS}}": str(pet["cuidados"]),
        "{{BARRAS}}": montar_barras(pet),
        "{{DIARIO}}": montar_diario(pet),
        "{{MENSAGEM}}": montar_mensagem(pet["mensagem"]),
        "{{EFEITO}}": pet["efeito"],
    }

    pet["mensagem"] = None
    pet["efeito"] = ""

    pagina = ler_arquivo("pet.html")

    for marcacao, valor in trocas.items():
        pagina = pagina.replace(marcacao, valor)

    return pagina


# ==========================================
# SERVIDOR WEB
# ==========================================

class Cuidador(BaseHTTPRequestHandler):

    # Recebe solicitações GET.
    def do_GET(self):

        if self.path == "/style.css":

            css = ler_arquivo("style.css")

            self.responder(css, "text/css; charset=utf-8")

        elif self.path == "/":

            if pet is None:
                self.responder(montar_adocao())

            else:
                passar_tempo(pet)
                self.responder(montar_painel(pet))

        else:

            self.responder(
                "<h1>Página não encontrada</h1>",
                status=404
            )

    # Recebe solicitações POST.
    def do_POST(self):

        global pet

        dados = self.ler_formulario()

        if self.path == "/adotar":

            nome = dados.get("nome", "").strip()
            tipo = dados.get("tipo", "")
            cor = dados.get("cor", "")

            erro = validar_adocao(nome, tipo, cor)

            if erro:
                self.responder(montar_adocao(erro, nome))
                return

            pet = adotar(nome, tipo, cor)

        elif self.path == "/acao" and pet is not None:

            passar_tempo(pet)

            acao = dados.get("acao", "")

            tipo, texto = realizar_acao(pet, acao)

            if tipo == "sucesso":

                pet["cuidados"] += 1

                registrar(pet, texto)

                pet["efeito"] = ANIMACOES.get(acao, "")

            pet["mensagem"] = (tipo, texto)

        elif self.path == "/recomecar":

            pet = None

        self.redirecionar()

    # Lê os dados enviados pelos formulários.
    def ler_formulario(self):

        tamanho = int(self.headers.get("Content-Length", 0))

        corpo = self.rfile.read(tamanho).decode("utf-8")

        campos = parse_qs(corpo)

        dados = {}

        for chave, valores in campos.items():
            dados[chave] = valores[0]

        return dados

    # Redireciona o navegador para a página inicial.
    def redirecionar(self):

        self.send_response(303)

        self.send_header("Location", "/")

        self.end_headers()

    # Envia uma resposta ao navegador.
    def responder(
        self,
        texto,
        tipo="text/html; charset=utf-8",
        status=200
    ):

        conteudo = texto.encode("utf-8")

        self.send_response(status)

        self.send_header("Content-Type", tipo)

        self.send_header(
            "Content-Length",
            str(len(conteudo))
        )

        self.end_headers()

        self.wfile.write(conteudo)


# ==========================================
# INICIALIZAÇÃO DO PROGRAMA
# ==========================================

if __name__ == "__main__":

    endereco = ("127.0.0.1", PORTA)

    servidor = ThreadingHTTPServer(
        endereco,
        Cuidador
    )

    print("Pet Virtual rodando em http://127.0.0.1:8000")
    print("Para desligar o servidor, aperte Ctrl + C")

    try:
        servidor.serve_forever()

    except KeyboardInterrupt:
        print("Servidor desligado. Até a próxima!")