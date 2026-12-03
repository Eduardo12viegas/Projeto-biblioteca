"""
PROJETO 3 - Robô do jogo do dinossauro

O que faz:
  1. Minimiza tudo e abre o jogo do dinossauro (Dinossauro.html) no Edge, em tela cheia.
  2. Aperta ESPAÇO para começar e acha o jogo na tela (linha do chão).
  3. Fica tirando prints de uma faixinha NA FRENTE do dinossauro: se aparecer
     pixel diferente do fundo (cacto), ele aperta ESPAÇO e pula.

Para parar: jogue o mouse em um canto da tela (FAILSAFE) ou espere MAX_SEGUNDOS.
Instalação:  pip install pyautogui numpy mss   (o mss deixa o robô MUITO mais rápido)
Uso:         python jogar_dinossauro.py [segundos_jogando]
Se ele não pular direito, abra o "dino_debug.png" que o script salva na pasta:
os retângulos vermelhos mostram onde ele está olhando.
"""

import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pyautogui
from PIL import Image, ImageDraw

try:
    import mss             # captura de tela rápida
except ImportError:
    mss = None

# =============== CONFIGURAÇÕES ===============
NAVEGADOR = "msedge"       # ou "chrome"
# O Edge não tem o chrome://dino, então usamos uma cópia offline do jogo (na mesma pasta).
# Se quiser usar o jogo original no Chrome: NAVEGADOR = "chrome" e URL = "chrome://dino"
URL = Path(__file__).with_name("Dinossauro.html").as_uri()
ESPERA_INICIAL = 2         # segundos antes de começar
ESPERA_ABRIR = 3           # tempo para o Chrome abrir
MAX_SEGUNDOS = 120         # tempo jogando (ou o 1º argumento: python jogar_dinossauro.py 20)
SEGUNDOS_JOGO_ANTES = 2    # o jogo já rodava ~2 s quando o robô começa a jogar

ANTECEDENCIA = 0.27        # s: quando o pulo COMEÇA, o cacto está a esse tempo de encostar
                           # (maior = pula mais cedo; menor = pula mais tarde)
ATRASO_TECLA = 0.05        # s: atraso entre apertar a tecla e o dino sair do chão
ESPERA_PULO = 0.5          # s sem olhar depois de pular (o dino está no ar)
SEGURAR_PULO = 0.12        # s segurando o espaço (pulo completo)
LIMIAR = 60                # diferença de cor para contar como "obstáculo"
MIN_PIXELS = 4             # quantos pixels diferentes para contar como obstáculo

# Medidas do jogo no tamanho original (600 px de largura); o script ajusta a escala
LARGURA_JOGO = 600
FRENTE_DINO = 100          # da borda esquerda do jogo até um pouco à frente do dinossauro
ALTURA_MAX = 40            # até que altura acima do chão ele procura obstáculo
ALTURA_MIN = 10            # ignora o que estiver colado no chão (irregularidades)
VEL_INICIAL = 360          # px/s no começo do jogo
ACELERACAO = 3.6           # px/s a mais a cada segundo de jogo
VEL_MAX = 780
# =============================================

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0        # sem pausas: precisa ser rápido

DEBUG = Path(__file__).with_name("dino_debug.png")


_sct = mss.mss() if mss else None


def cinza(img):
    return np.asarray(img.convert("L"), dtype=np.int16)


def tela_inteira():
    """Print da tela toda: (imagem PIL, (esquerda, topo) da imagem na tela)."""
    if _sct:
        m = _sct.monitors[0]
        s = _sct.grab(m)
        return Image.frombytes("RGB", s.size, s.bgra, "raw", "BGRX"), (m["left"], m["top"])
    return pyautogui.screenshot(), (0, 0)


def capturar(x, y, w, h):
    """Faixa da tela em tons de cinza. Com mss leva ~5 ms; sem ele, 100 ms ou mais."""
    if _sct:
        a = np.asarray(_sct.grab({"left": x, "top": y, "width": w, "height": h}))
        return a[:, :, :3].mean(axis=2)
    return cinza(pyautogui.screenshot(region=(x, y, w, h)))


def calibrar():
    """Acha a linha do chão do jogo na tela. Devolve x0, y e escala (ou None)."""
    img, off = tela_inteira()
    g = cinza(img)
    mascara = np.abs(g - np.median(g)) > LIMIAR   # tudo que difere do fundo da página
    linhas = mascara.sum(axis=1)
    y = int(linhas.argmax())                      # a linha do chão é a mais "comprida"
    if linhas[y] < 150:
        return None
    xs = np.flatnonzero(mascara[y])
    x0, x1 = int(xs[0]), int(xs[-1])
    escala = (x1 - x0 + 1) / LARGURA_JOGO
    if not 0.6 < escala < 5:
        return None
    return {"x0": x0 + off[0], "y": y + off[1], "escala": escala, "img": img, "off": off}


def regiao(cal, vel, atraso):
    """Faixa na frente do dino (x, y, largura, altura).
    Quanto mais rápido o jogo e mais lenta a captura, mais longe ele olha."""
    k = cal["escala"]
    x = cal["x0"] + FRENTE_DINO * k
    y = cal["y"] - ALTURA_MAX * k
    w = vel * (ANTECEDENCIA + atraso) * k
    h = (ALTURA_MAX - ALTURA_MIN) * k
    return int(x), int(y), max(int(w), 8), max(int(h), 4)


def salvar_debug(cal):
    img = cal["img"].copy()
    ox, oy = cal["off"]
    d = ImageDraw.Draw(img)
    for vel in (VEL_INICIAL, VEL_MAX):
        x, y, w, h = regiao(cal, vel, ATRASO_TECLA + 0.01)
        d.rectangle([x - ox, y - oy, x - ox + w, y - oy + h], outline="red", width=2)
    cx, cy = cal["x0"] - ox, cal["y"] - oy
    d.line([cx, cy, cx + LARGURA_JOGO * cal["escala"], cy], fill="lime", width=2)
    img.save(DEBUG)
    print(f"Imagem de conferência salva em {DEBUG}")


def tem_obstaculo(g):
    fundo = np.median(g)
    return np.count_nonzero(np.abs(g - fundo) > LIMIAR) >= MIN_PIXELS


def pular():
    pyautogui.keyDown("space")
    time.sleep(SEGURAR_PULO)
    pyautogui.keyUp("space")


def jogar(cal, duracao):
    inicio = time.perf_counter()
    media = 0.02                 # tempo médio de cada captura (ajusta a distância sozinho)
    pulos = 0
    print(f"Jogando por {duracao:.0f} s! (mouse em um canto da tela para parar)")
    while True:
        agora = time.perf_counter()
        if agora - inicio >= duracao:
            break
        vel = min(VEL_INICIAL + ACELERACAO * (agora - inicio + SEGUNDOS_JOGO_ANTES), VEL_MAX)
        x, y, w, h = regiao(cal, vel, media + ATRASO_TECLA)
        t0 = time.perf_counter()
        faixa = capturar(x, y, w, h)
        media = 0.9 * media + 0.1 * (time.perf_counter() - t0)
        if tem_obstaculo(faixa):
            pular()
            pulos += 1
            time.sleep(ESPERA_PULO)
        else:
            time.sleep(0.004)
    print(f"Fim! {pulos} pulos. Captura média: {media * 1000:.0f} ms")
    if not _sct:
        print("Dica: pip install mss  (deixa a captura bem mais rápida e o robô mais preciso)")


def main():
    print(f"Começando em {ESPERA_INICIAL} segundos...")
    time.sleep(ESPERA_INICIAL)

    print("Minimizando janelas...")
    pyautogui.hotkey("win", "m")
    time.sleep(1)

    print("Abrindo o jogo do dinossauro...")
    subprocess.Popen(f'start "" {NAVEGADOR} --new-window {URL}', shell=True)
    time.sleep(ESPERA_ABRIR)

    pyautogui.press("f11")                  # tela cheia: some a barra do navegador
    time.sleep(2)
    pyautogui.press("space")                # começa o jogo
    time.sleep(1.5)

    cal = None
    for _ in range(3):
        cal = calibrar()
        if cal:
            break
        time.sleep(1)
    if not cal:
        print("Não achei o jogo na tela. Confira se o jogo abriu em tela cheia.")
        return

    print(f"Jogo achado: chão em y={cal['y']}, escala {cal['escala']:.2f}")
    salvar_debug(cal)
    duracao = float(sys.argv[1]) if len(sys.argv) > 1 else MAX_SEGUNDOS
    jogar(cal, duracao)


if __name__ == "__main__":
    main()