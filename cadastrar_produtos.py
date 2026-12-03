"""
Cadastro automático de produtos com PyAutoGUI + Pandas.
    Kombucha - item de bebidas  
    Suco de Maca    P031    Beb 7.07    167 Suco de Maca - item de bebidas  
    56.39   170 Cafe Pronto - item de bebidas   
    
Fluxo:
  1. Lê o produtos.csv
  2. Minimiza todas as janelas (inclusive o VS Code)
  3. Abre a pasta do projeto e depois o "Cadastro de Produtos.html"
  4. Clica em "Limpar lista"
  5. Cadastra todos os produtos, um por um

Para parar a qualquer momento: jogue o mouse em um canto da tela.

Instalação:  pip install pyautogui pandas
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd
import pyautogui

# =============== CONFIGURAÇÕES ===============
# A pasta do projeto é a mesma pasta deste arquivo .py (nada para configurar).
ESPERA_PASTA = 1.5              # segundos para a pasta abrir no Explorer
ARQUIVO_HTML = "Cadastro de Produtos.html"

# Opcional: posição do campo "Nome do produto" na página (x, y).
# Só preencha se o cursor NÃO começar no campo Nome ao abrir a página.
NOME_XY = None

ESPERA_ABRIR = 2.5              # segundos para o navegador abrir a página
INTERVALO_TECLAS = 0.01       # velocidade da digitação
PAUSA_ENTRE_PRODUTOS = 0.2   # pausa depois de cada produto salvo
LIMITE = None                 # para testar, use um número (ex.: 5). None = todos
# =============================================

pyautogui.FAILSAFE = True     # mouse em um canto da tela = aborta o script
pyautogui.PAUSE = 0.05

# Quantidade de TABs entre o campo Nome e o botão "Limpar lista":
# Nome > Código > Categoria > Preço > Qtd > Descrição > Salvar > Baixar CSV > Limpar lista
TABS_ATE_LIMPAR = 8


def achar_csv() -> Path:
    pasta = Path(__file__).resolve().parent
    candidatos = [
        pasta / "produtos.csv",
        Path.home() / "Desktop" / "produtos.csv",
        Path.home() / "OneDrive" / "Desktop" / "produtos.csv",
    ]
    for caminho in candidatos:
        if caminho.exists():
            return caminho
    sys.exit("Nao achei o produtos.csv. Coloque-o na mesma pasta deste arquivo .py.")


def carregar_produtos() -> pd.DataFrame:
    df = pd.read_csv(achar_csv(), dtype=str).fillna("")
    if LIMITE:
        df = df.head(LIMITE)

    # O PyAutoGUI nao digita acentos/caracteres especiais direito.
    texto = df.to_string()
    if not texto.isascii():
        print("AVISO: o CSV tem caracteres com acento; eles podem nao ser digitados.")
    return df


def abrir_cadastro():
    """Mostra a pasta do projeto e abre o .html do cadastro."""
    pasta = Path(__file__).resolve().parent
    print("Abrindo a pasta do projeto...")
    os.startfile(pasta)
    time.sleep(ESPERA_PASTA)

    print("Abrindo o Cadastro de Produtos...")
    os.startfile(pasta / ARQUIVO_HTML)
    time.sleep(ESPERA_ABRIR)

    if NOME_XY:
        pyautogui.click(*NOME_XY)
        time.sleep(0.3)


def preparar_tela():
    print("Minimizando janelas...")
    pyautogui.hotkey("win", "m")          # minimiza tudo (VS Code incluso)
    time.sleep(1)
    abrir_cadastro()


def limpar_lista():
    print("Limpando a lista...")
    pyautogui.press("tab", presses=TABS_ATE_LIMPAR, interval=0.05)
    pyautogui.press("enter")              # aperta "Limpar lista"
    time.sleep(0.3)

    # volta o foco para o campo Nome
    with pyautogui.hold("shift"):
        pyautogui.press("tab", presses=TABS_ATE_LIMPAR, interval=0.05)
    time.sleep(0.3)


def cadastrar(produto):
    pyautogui.write(produto.nome, interval=INTERVALO_TECLAS)
    pyautogui.press("tab")
    pyautogui.write(produto.codigo, interval=INTERVALO_TECLAS)
    pyautogui.press("tab")
    # 3 primeiras letras bastam para escolher a categoria na lista
    pyautogui.write(produto.categoria[:3], interval=INTERVALO_TECLAS)
    pyautogui.press("tab")
    pyautogui.write(produto.preco, interval=INTERVALO_TECLAS)
    pyautogui.press("tab")
    pyautogui.write(produto.qtd, interval=INTERVALO_TECLAS)
    pyautogui.press("tab")
    pyautogui.write(produto.desc, interval=INTERVALO_TECLAS)
    pyautogui.press("tab")
    pyautogui.press("enter")              # aperta "Salvar produto"
    # a pagina devolve o foco para o campo Nome sozinha
    time.sleep(PAUSA_ENTRE_PRODUTOS)


def main():
    produtos = carregar_produtos()
    total = len(produtos)
    print(f"{total} produtos carregados.")

    print("Comecando em 3 segundos... (mouse em um canto da tela cancela)")
    time.sleep(3)

    preparar_tela()
    limpar_lista()

    for i, produto in enumerate(produtos.itertuples(index=False), start=1):
        cadastrar(produto)
        print(f"[{i}/{total}] {produto.nome}")

    print("Cadastro concluido!")
    pyautogui.alert(f"{total} produtos cadastrados!", "PyAutoGUI")


if __name__ == "__main__":
    main()