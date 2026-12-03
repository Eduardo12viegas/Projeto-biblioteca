"""
Abre o Spotify, pesquisa "Harris Heller - Endless", toca a 2ª música
da lista (Endless Drift), pula para o segundo 6 e minimiza o Spotify (a música continua tocando).

Para parar a qualquer momento: jogue o mouse em um canto da tela.

Instalação:  pip install pyautogui
"""

import time

import pyautogui

# =============== CONFIGURAÇÕES ===============
# Posições (x, y). Se algo clicar no lugar errado, descubra a posição certa com:
#   python -c "import pyautogui,time;time.sleep(5);print(pyautogui.position())"
# (deixe o mouse em cima do alvo durante os 5 segundos)

BUSCA_XY = (900, 39)              # caixa de pesquisa do Spotify (topo)
SEGUNDA_MUSICA_XY = (749, 234)    # miniatura (botão play) do 2º resultado

# Barra de progresso da música (embaixo, no centro) — do seu print:
# começa em x=652 (0:00) e termina em x=1269 (2:03), na altura y=992.
SEGUNDO_INICIAL = 6          # a música vai pular para este segundo
DURACAO_MUSICA = 123         # duração da música em segundos (2:03)
BARRA_X_INICIO = 652
BARRA_X_FIM = 1269
BARRA_Y = 992
ESPERA_TOCAR = 1.5           # segundos para a música carregar antes de pular

TEXTO_BUSCA = "Harris Heller - Endless"

ESPERA_ABRIR = 4             # segundos para o Spotify abrir/aparecer
ESPERA_RESULTADOS = 2        # segundos para a lista de resultados carregar
ESPERA_ANTES_DE_MINIMIZAR = 2  # segundos depois do play, antes de minimizar
# =============================================

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


def main():
    print("Comecando em 3 segundos... (mouse em um canto da tela cancela)")
    time.sleep(3)

    print("Minimizando janelas...")
    pyautogui.hotkey("win", "m")
    time.sleep(1)

    print("Abrindo o Spotify pela pesquisa do Windows...")
    pyautogui.press("win")                 # abre o menu Iniciar/Pesquisar
    time.sleep(0.7)
    pyautogui.write("spotify", interval=0.03)
    time.sleep(0.8)                        # tempo da pesquisa achar o Spotify
    pyautogui.press("enter")
    time.sleep(ESPERA_ABRIR)

    # garante a janela maximizada (as posições dependem disso)
    pyautogui.hotkey("win", "up")
    time.sleep(1)

    print("Pesquisando...")
    pyautogui.click(*BUSCA_XY)
    time.sleep(0.5)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.write(TEXTO_BUSCA, interval=0.05)
    time.sleep(ESPERA_RESULTADOS)

    print("Tocando a segunda musica...")
    pyautogui.moveTo(*SEGUNDA_MUSICA_XY, duration=0.4)  # o botao play aparece ao passar o mouse
    time.sleep(0.4)
    pyautogui.click()

    print(f"Pulando para {SEGUNDO_INICIAL}s da musica...")
    time.sleep(ESPERA_TOCAR)
    x_barra = BARRA_X_INICIO + (BARRA_X_FIM - BARRA_X_INICIO) * SEGUNDO_INICIAL / DURACAO_MUSICA
    pyautogui.moveTo(x_barra, BARRA_Y, duration=0.3)
    time.sleep(0.3)
    pyautogui.click()

    time.sleep(ESPERA_ANTES_DE_MINIMIZAR)
    print("Minimizando o Spotify...")
    pyautogui.hotkey("win", "m")   # minimiza tudo; a musica continua tocando
    print("Pronto!")


if __name__ == "__main__":
    main()