"""
Abre o Paint (na METADE DIREITA da tela), espera você desenhar (16 s),
apaga tudo, volta para o lápis (menu Ferramentas + tecla P), ajusta o tamanho e desenha sozinho.
A metade esquerda da tela fica livre (tudo é minimizado antes).

Dois modos de desenho:
  - Se existir um arquivo "gyro.png" (ou .jpg) na mesma pasta deste script,
    ele pega os contornos da imagem e redesenha no Paint.
  - Se não existir, desenha uma espiral dourada (o "giro" da Steel Ball).

Para cancelar durante o desenho: segure a tecla ESC.

Instalação:  pip install pyautogui pillow opencv-python numpy
"""

import ctypes
import math
import time
from pathlib import Path

import numpy as np
import pyautogui

# =============== CONFIGURAÇÕES ===============
TEMPO_DESENHO_MANUAL = 16   # segundos para você desenhar a demonstração

# Botão "Ferramentas" do Paint (aparece como menu quando a janela é estreita).
# Valores: distância da borda ESQUERDA da janela do Paint, altura na tela.
# O atalho P (lápis) só funciona depois de abrir esse menu.
FERRAMENTAS_OFFSET = (228, 140)

# Tamanho do lápis (barra vertical da esquerda, aparece com o lápis ativo).
# O script acha a bolinha da barra e ARRASTA até a altura abaixo.
# TAMANHO_Y = altura da bolinha quando o lápis está em 2px (do seu print).
# Referência: 4px = 784, 2px = 792 (cada 1px de lápis ~ 4 pixels de tela).
# Mais para cima (y menor) = mais grosso | mais para baixo (y maior) = mais fino.
# Use None para não mexer no tamanho.
TAMANHO_Y = 792
TAMANHO_X_OFFSET = 41     # distância da borda esquerda da janela do Paint

# Velocidade do desenho:
PAUSA_PONTO = 0.006   # pausa (s) entre cada movimento. Faltou traço? Aumente (0.01)
PASSO_PX = 8          # o mouse anda em passos de no máximo X pixels

# O script detecta sozinho a área branca do Paint. Se a detecção falhar,
# ele usa esta área reserva (esquerda, topo, direita, baixo):
AREA_RESERVA = (1100, 275, 1890, 900)

# Nomes aceitos para a imagem a ser redesenhada (na pasta do script)
IMAGENS = ["gyro.png", "gyro.jpg", "gyro.jpeg"]

LIMIAR_CANNY = (80, 180)    # sensibilidade dos contornos (maior = menos detalhes)
TAMANHO_MINIMO = 25         # ignora contornos pequenos (ruído)
SIMPLIFICAR = 1.5           # quanto maior, menos pontos (desenho mais rápido)
# =============================================

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

# ---------- mouse "de verdade" (Windows) ----------
# O pyautogui.moveTo usa SetCursorPos, que o Paint não enxerga como movimento
# real enquanto o botão está apertado. Aqui usamos eventos de mouse reais.
_user32 = ctypes.windll.user32
_MOVE, _ABSOLUTE = 0x0001, 0x8000
_LEFTDOWN, _LEFTUP = 0x0002, 0x0004
_VK_ESCAPE = 0x1B


def _mover(x, y):
    largura, altura = pyautogui.size()
    nx = int(round(x * 65535 / (largura - 1)))
    ny = int(round(y * 65535 / (altura - 1)))
    _user32.mouse_event(_MOVE | _ABSOLUTE, nx, ny, 0, 0)


def _botao(apertado):
    _user32.mouse_event(_LEFTDOWN if apertado else _LEFTUP, 0, 0, 0, 0)


def _checar_esc():
    if _user32.GetAsyncKeyState(_VK_ESCAPE) & 0x8000:
        raise SystemExit("Cancelado com ESC.")


def clicar(x, y):
    """Clique 'calmo': passa o mouse, espera, aperta e solta."""
    _mover(x, y)
    time.sleep(0.25)
    _botao(True)
    time.sleep(0.12)
    _botao(False)
    time.sleep(0.3)


# ---------- passos do programa ----------
def esperar_janela_paint(limite=10):
    """Espera a janela do Paint aparecer (em vez de uma espera fixa)."""
    inicio = time.time()
    while time.time() - inicio < limite:
        try:
            if [w for w in pyautogui.getAllWindows() if w.title.endswith("Paint")]:
                return True
        except Exception:
            time.sleep(3)          # sem como checar: espera fixa
            return False
        time.sleep(0.15)
    return False


def abrir_paint():
    print("Minimizando janelas (deixando a tela limpa)...")
    pyautogui.hotkey("win", "m")
    time.sleep(0.6)

    print("Abrindo o Paint pela pesquisa...")
    pyautogui.press("win")                 # abre o menu Iniciar/Pesquisar
    time.sleep(0.7)
    pyautogui.write("paint", interval=0.03)
    time.sleep(0.8)                        # tempo da pesquisa achar o Paint
    pyautogui.press("enter")

    esperar_janela_paint()
    time.sleep(0.5)                        # deixa a janela terminar de abrir

    print("Colocando o Paint na metade direita...")
    pyautogui.hotkey("win", "right")       # encaixa na metade direita da tela
    time.sleep(0.8)
    pyautogui.press("esc")                 # fecha a sugestão de janelas do encaixe
    time.sleep(0.3)


def esperar_usuario():
    print(f"Desenhe a sua demonstracao! Voce tem {TEMPO_DESENHO_MANUAL}s...")
    for restante in range(TEMPO_DESENHO_MANUAL, 0, -1):
        print(f"  {restante}...", end="\r")
        time.sleep(1)
    print("  Tempo esgotado!   ")


def apagar_tudo():
    print("Apagando tudo...")
    pyautogui.hotkey("ctrl", "a")          # seleciona a tela toda
    time.sleep(0.4)
    pyautogui.press("delete")              # apaga a seleção
    time.sleep(0.4)
    pyautogui.press("esc")                 # tira a seleção
    time.sleep(0.6)


def escolher_lapis():
    # O Ctrl+A troca a ferramenta para "Selecionar". Para voltar ao lápis:
    # abre o menu "Ferramentas" e aperta P (na janela estreita o P só funciona assim).
    largura, _ = pyautogui.size()
    x = largura // 2 + FERRAMENTAS_OFFSET[0]
    y = FERRAMENTAS_OFFSET[1]
    print(f"Abrindo o menu Ferramentas (clique em {x}, {y}) e escolhendo o lapis...")
    clicar(x, y)
    time.sleep(0.4)
    pyautogui.press("p")
    time.sleep(0.8)


def arrastar(x1, y1, x2, y2):
    """Arrasta com o mouse 'de verdade': aperta em (x1,y1) e solta em (x2,y2)."""
    _mover(x1, y1)
    time.sleep(0.4)
    _botao(True)
    time.sleep(0.2)
    passos = max(1, int(abs(y2 - y1) / 3))
    for k in range(1, passos + 1):
        _mover(x1 + (x2 - x1) * k / passos, y1 + (y2 - y1) * k / passos)
        time.sleep(0.015)
    time.sleep(0.2)
    _botao(False)
    time.sleep(0.4)


def achar_bolinha_tamanho():
    """Procura a bolinha vermelha da barra de tamanho olhando a tela."""
    largura, _ = pyautogui.size()
    esq, topo, larg, alt = largura // 2 + 15, 380, 60, 450
    imagem = pyautogui.screenshot(region=(esq, topo, larg, alt)).convert("RGB")
    px = np.asarray(imagem).astype(int)
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    vermelho = (r > 170) & (g < 150) & (b < 150) & ((r - g) > 60)
    linhas = np.where(vermelho.sum(axis=1) >= 10)[0]   # a bolinha é larga; a barra é fina
    if len(linhas) == 0:
        return None
    colunas = np.where(vermelho[linhas].sum(axis=0) > 0)[0]
    return esq + int(colunas.mean()), topo + int(linhas.mean())


def ajustar_tamanho():
    if TAMANHO_Y is None:
        return
    largura, _ = pyautogui.size()

    # Clique "neutro" numa parte vazia da barra de cima: o primeiro clique depois
    # do menu Ferramentas costuma ser engolido pelo Paint.
    clicar(largura - 160, 150)

    bolinha = achar_bolinha_tamanho()
    if bolinha is None:
        print("Nao achei a bolinha da barra de tamanho; mantendo o tamanho atual.")
        return
    x, y = bolinha
    print(f"Bolinha do tamanho em ({x}, {y}); alvo y={TAMANHO_Y} (2px).")
    if abs(y - TAMANHO_Y) <= 2:
        print("Ja esta em 2px.")
        return

    # 1ª tentativa: clicar na barra, na altura do alvo
    clicar(x, TAMANHO_Y)
    nova = achar_bolinha_tamanho()
    if nova and abs(nova[1] - TAMANHO_Y) <= 3:
        print("Tamanho ajustado para 2px.")
        return

    # 2ª tentativa: arrastar a bolinha
    print("O clique nao moveu a bolinha; tentando arrastar...")
    base = nova if nova else (x, y)
    arrastar(base[0], base[1], base[0], TAMANHO_Y)
    final = achar_bolinha_tamanho()
    if final and abs(final[1] - TAMANHO_Y) <= 3:
        print("Tamanho ajustado para 2px.")
    else:
        print("Nao consegui mexer na barra de tamanho; seguindo com o tamanho atual.")


def detectar_area():
    """Acha a área branca (a 'folha') do Paint olhando a tela."""
    largura, altura = pyautogui.size()
    esq0 = largura // 2 + 135              # depois das barras laterais do Paint
    topo0 = 240                            # abaixo dos botões do topo
    base0 = altura - 120                   # acima da barra de status
    regiao = (esq0, topo0, largura - esq0, base0 - topo0)

    imagem = pyautogui.screenshot(region=regiao).convert("RGB")
    branco = (np.asarray(imagem) >= 250).all(axis=2)
    colunas = np.where(branco.sum(axis=0) >= 80)[0]
    linhas = np.where(branco.sum(axis=1) >= 80)[0]
    if len(colunas) == 0 or len(linhas) == 0:
        return None

    margem = 15
    esq, dir_ = esq0 + int(colunas.min()), esq0 + int(colunas.max())
    topo, base = topo0 + int(linhas.min()), topo0 + int(linhas.max())
    area = (esq + margem, topo + margem, dir_ - margem, base - margem)
    if area[2] - area[0] < 100 or area[3] - area[1] < 100:
        return None
    return area


def tracar(pontos):
    """Desenha uma linha ligando os pontos (botão apertado, movimento real)."""
    if len(pontos) < 2:
        return
    xa, ya = pontos[0]
    _mover(xa, ya)
    time.sleep(0.02)
    _botao(True)
    time.sleep(0.04)                       # dá tempo do Paint registrar o clique
    try:
        for x, y in pontos[1:]:
            distancia = math.hypot(x - xa, y - ya)
            passos = max(1, int(distancia / PASSO_PX))
            for k in range(1, passos + 1):
                _mover(xa + (x - xa) * k / passos, ya + (y - ya) * k / passos)
                time.sleep(PAUSA_PONTO)
                _checar_esc()
            xa, ya = x, y
    finally:
        time.sleep(0.02)
        _botao(False)                      # sempre solta o botão, mesmo se cancelar
        time.sleep(0.01)


def desenhar_espiral(area):
    print("Desenhando a espiral dourada...")
    esq, topo, dir_, base = area
    cx, cy = (esq + dir_) / 2, (topo + base) / 2
    raio_max = min(dir_ - esq, base - topo) / 2 - 10

    b = math.log((1 + math.sqrt(5)) / 2) / (math.pi / 2)   # razão áurea
    voltas = 4 * math.pi
    a = raio_max / math.exp(b * voltas)

    pontos = []
    t = 0.0
    while t <= voltas:
        r = a * math.exp(b * t)
        pontos.append((int(cx + r * math.cos(t)), int(cy + r * math.sin(t))))
        t += 0.08
    tracar(pontos)

    # a "bola de aço": um círculo no centro
    circulo = [
        (int(cx + 18 * math.cos(k / 10)), int(cy + 18 * math.sin(k / 10)))
        for k in range(0, 64)
    ]
    tracar(circulo)


def achar_imagem():
    pasta = Path(__file__).resolve().parent
    for nome in IMAGENS:
        if (pasta / nome).exists():
            return pasta / nome
    return None


def desenhar_imagem(caminho, area):
    import cv2  # importado aqui para o modo espiral funcionar sem o OpenCV

    print(f"Pegando os contornos de {caminho.name}...")
    img = cv2.imread(str(caminho))
    if img is None:
        print("Nao consegui abrir a imagem; desenhando a espiral no lugar.")
        desenhar_espiral(area)
        return

    esq, topo, dir_, base = area
    largura, altura = dir_ - esq, base - topo

    # redimensiona para caber na área, mantendo a proporção
    h, w = img.shape[:2]
    escala = min(largura / w, altura / h)
    img = cv2.resize(img, (int(w * escala), int(h * escala)))
    h, w = img.shape[:2]
    desloc_x = esq + (largura - w) // 2
    desloc_y = topo + (altura - h) // 2

    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cinza = cv2.GaussianBlur(cinza, (5, 5), 0)
    bordas = cv2.Canny(cinza, *LIMIAR_CANNY)
    contornos, _ = cv2.findContours(bordas, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

    # contornos maiores primeiro (as partes importantes aparecem antes)
    contornos = [c for c in contornos if len(c) >= TAMANHO_MINIMO]
    contornos.sort(key=len, reverse=True)
    print(f"{len(contornos)} tracos para desenhar... (segure ESC para cancelar)")

    for i, c in enumerate(contornos, start=1):
        c = cv2.approxPolyDP(c, SIMPLIFICAR, False)
        pontos = [(int(p[0][0]) + desloc_x, int(p[0][1]) + desloc_y) for p in c]
        tracar(pontos)
        if i % 20 == 0:
            print(f"  {i}/{len(contornos)}", end="\r")
    print("  tracos concluidos.   ")


def main():
    print("Comecando em 3 segundos... (mouse em um canto da tela cancela)")
    time.sleep(3)

    abrir_paint()
    esperar_usuario()
    apagar_tudo()
    escolher_lapis()
    ajustar_tamanho()

    area = detectar_area()
    if area:
        print(f"Area de desenho detectada: {area}")
    else:
        area = AREA_RESERVA
        print(f"Nao consegui detectar a folha; usando a area reserva: {area}")

    imagem = achar_imagem()
    if imagem:
        desenhar_imagem(imagem, area)
    else:
        desenhar_espiral(area)

    print("Pronto!")


if __name__ == "__main__":
    main()