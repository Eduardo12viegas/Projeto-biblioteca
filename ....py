"""
ORQUESTRADOR da apresentação (fica na área de trabalho).
Abre os slides (HTML no navegador), o Spotify, passa os slides e roda os outros projetos.

Para cancelar a qualquer momento: jogue o mouse em um canto da tela.
Instalação:  pip install pyautogui pandas   (só Windows)
"""

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

import pyautogui

# =============== CONFIGURAÇÕES ===============
PASTA = Path(r"C:\Users\odrau\OneDrive\Documentos\Atividades Fatec\Projeto biblioteca")
SLIDES = PASTA / "Apresentacao_PyAutoGUI.html"
NAVEGADOR = "msedge"        # ou "chrome"
TITULO_SLIDES = "PyAutoGUI Slides"   # <title> do html (para achar a janela)
CSV = PASTA / "produtos.csv"

# Segundos que cada slide fica na tela (o slide 8 dura o tempo do desenho).
# 9 = Projeto 3, 10 = Agora a execução, 11 = final.
DURACAO = {1: 15, 2: 18, 3: 23, 4: 4, 5: 20, 6: 2, 7: 12, 9: 7, 10: 2, 11: 20}

ESPERA_SLIDES = 3          # tempo para a janela dos slides abrir
CADASTRO_MANUAL_S = 8      # página aberta enquanto você cadastra 1 produto
ESPERA_CSV = 4             # tempo para o CSV abrir
SCROLL_VEZES = 8           # quantas rolagens no CSV
SCROLL_PASSO = -120        # tamanho de cada rolagem (-120 = 1 "clique" da rodinha)
SCROLL_INTERVALO = 0.5     # segundos entre as rolagens
CADASTRO_AUTO_S = 35       # tempo do cadastro automático (inclui ~8 s de preparo do script)
DINO_JOGO_S = 20           # segundos do dinossauro JOGANDO (o preparo, ~10 s, é à parte)
FECHAR_DINO = True         # fecha a janela do Chrome (Ctrl+W) depois da demo
SLIDES_ATRAS_APOS = 11     # s depois de iniciar o Paint: slides voltam atrás do Paint
# =============================================

sys.path.insert(0, str(PASTA))
from cadastrar_produtos import abrir_cadastro  # mesma abertura do outro script

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

user32 = ctypes.windll.user32


# ---------- controle de janelas ----------
user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 5


def achar_janela(testar):
    """Acha a primeira janela visível cujo título passa em testar(titulo)."""
    achadas = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def checar(h, _):
        n = user32.GetWindowTextLengthW(h)
        if n and user32.IsWindowVisible(h):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(h, buf, n + 1)
            if testar(buf.value):
                achadas.append(h)
        return True

    user32.EnumWindows(checar, 0)
    return achadas[0] if achadas else 0


def slides():
    """Janela dos slides (pelo título da página)."""
    return achar_janela(lambda t: TITULO_SLIDES in t)


def paint():
    """Janela do Paint (o título termina com 'Paint')."""
    return achar_janela(lambda t: t.endswith("Paint"))


em_tela_cheia = False


def tela_cheia(ligar):
    """Liga/desliga a tela cheia (F11). A janela dos slides precisa estar em foco."""
    global em_tela_cheia
    if ligar != em_tela_cheia:
        pyautogui.press("f11")
        em_tela_cheia = ligar
        time.sleep(1)


def trazer_para_frente(hwnd):
    user32.keybd_event(0x12, 0, 0, 0)       # truque do ALT: libera o SetForegroundWindow
    user32.keybd_event(0x12, 0, 2, 0)
    user32.ShowWindow(hwnd, 9)              # restaurar
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.8)


def slides_para_frente():
    h = slides()
    if h:
        trazer_para_frente(h)
    else:
        print("AVISO: janela de slides não encontrada; tentando Alt+Tab.")
        pyautogui.hotkey("alt", "tab")
        time.sleep(0.8)
    tela_cheia(True)                        # F11 (se já estiver em tela cheia, não faz nada)


def slides_para_tras():
    """Coloca os slides logo ABAIXO do Paint (acima do resto, inclusive o Rainmeter)."""
    h = slides()
    if not h:
        print("AVISO: janela de slides não encontrada.")
        return
    user32.ShowWindow(h, 4)                 # restaura sem ativar
    p = paint()
    # NOSIZE=1 | NOMOVE=2 | NOACTIVATE=0x10
    if p:
        user32.SetWindowPos(h, p, 0, 0, 0, 0, 0x13)   # logo abaixo do Paint
    else:
        print("AVISO: Paint não encontrado; slides no fundo (o Rainmeter pode aparecer).")
        user32.SetWindowPos(h, 1, 0, 0, 0, 0, 0x13)   # HWND_BOTTOM


def minimizar_slides():
    h = slides()
    if h:
        tela_cheia(False)                   # sai do F11 antes de minimizar
        user32.ShowWindow(h, 6)             # minimizar


def proximo_slide():
    pyautogui.press("right")


def ir_para_slide(n):
    pyautogui.write(str(n))
    pyautogui.press("enter")


def rodar(nome, esperar=True, args=()):
    cmd = [sys.executable, str(PASTA / nome), *args]
    if esperar:
        return subprocess.run(cmd, cwd=PASTA).returncode
    return subprocess.Popen(cmd, cwd=PASTA)


def passar_slides(de, ate):
    """Mostra os slides de..ate usando DURACAO; vai para o próximo ao fim de cada um."""
    for n in range(de, ate + 1):
        print(f"Slide {n} ({DURACAO[n]} s)")
        time.sleep(DURACAO[n])
        if n < ate:
            proximo_slide()


# ---------- etapas ----------
def abrir_tudo():
    print("Abrindo os slides (só abrir)...")
    subprocess.Popen(f'start "" {NAVEGADOR} --app="{SLIDES.as_uri()}"', shell=True)
    time.sleep(ESPERA_SLIDES)
    slides_para_frente()                    # foco + F11 (tela cheia)

    print("Spotify...")
    rodar("tocar_spotify.py")               # minimiza tudo no final

    print("Voltando para os slides...")
    slides_para_frente()
    time.sleep(1)


def demo_cadastro():
    print("Demo 1: abrindo o cadastro...")
    minimizar_slides()
    pyautogui.hotkey("win", "m")
    time.sleep(1)
    abrir_cadastro()                        # abre a pasta e o .html
    print(f"Cadastro manual ({CADASTRO_MANUAL_S} s)...")
    time.sleep(CADASTRO_MANUAL_S)

    print("Abrindo a lista (CSV) e rolando...")
    os.startfile(CSV)
    time.sleep(ESPERA_CSV)
    w, h = pyautogui.size()
    pyautogui.moveTo(w // 2, h // 2, duration=0.4)
    for _ in range(SCROLL_VEZES):
        pyautogui.scroll(SCROLL_PASSO)
        time.sleep(SCROLL_INTERVALO)

    print(f"Cadastro automático ({CADASTRO_AUTO_S} s)...")
    proc = rodar("cadastrar_produtos.py", esperar=False)
    try:
        time.sleep(CADASTRO_AUTO_S)
    finally:
        proc.terminate()
        proc.wait()

    slides_para_frente()
    ir_para_slide(7)


def demo_paint():
    proximo_slide()                         # slide 7 -> 8 (comandos, metade esquerda)
    print("Demo 2: Paint...")
    proc = rodar("desenhar_paint.py", esperar=False)
    try:
        time.sleep(SLIDES_ATRAS_APOS)       # o script minimiza tudo e abre o Paint à direita
        slides_para_tras()
        proc.wait()
    finally:
        if proc.poll() is None:
            proc.terminate()

    slides_para_frente()
    ir_para_slide(9)                        # Projeto 3


def demo_dino():
    print("Demo 3: dinossauro...")
    minimizar_slides()
    proc = rodar("jogar_dinossauro.py", esperar=False, args=[str(DINO_JOGO_S)])
    try:
        proc.wait(timeout=DINO_JOGO_S + 30)     # o script termina sozinho depois de jogar
    except subprocess.TimeoutExpired:
        pass
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    if FECHAR_DINO:
        pyautogui.hotkey("ctrl", "w")
        time.sleep(0.5)

    slides_para_frente()
    ir_para_slide(11)


def main():
    print("Começando em 1 segundo... (mouse em um canto da tela cancela)")
    time.sleep(1)

    abrir_tudo()
    passar_slides(1, 6)     # capa ... "Agora, a execução"
    demo_cadastro()         # volta no slide 7
    print(f"Slide 7 ({DURACAO[7]} s)")
    time.sleep(DURACAO[7])
    demo_paint()            # termina no slide 9 (Projeto 3)
    passar_slides(9, 10)    # Projeto 3 ... "Agora, a execução"
    demo_dino()             # volta no slide 11
    print(f"Slide 11 ({DURACAO[11]} s)")
    time.sleep(DURACAO[11])
    print("Fim!")


if __name__ == "__main__":
    main()