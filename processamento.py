"""
Módulo de processamento de dados para o TCC sobre a Lei 15.100/2025 no IFPE Jaboatão.
Toda a lógica de limpeza, extração e cálculo fica aqui, separada da parte visual (app.py),
seguindo boas práticas de separação de responsabilidades.
"""

import pandas as pd
import numpy as np
import re
import unicodedata
from collections import Counter, defaultdict

PALETA = ['#2E86AB', '#A23B72', '#F18F01', '#3B1F2B', '#73AB84', '#C73E1D']


def limpar_idade(valor):
    """Remove caracteres não numéricos (ex: o apóstrofo em "35'")."""
    try:
        return int(re.sub(r'[^0-9]', '', str(valor)))
    except (ValueError, TypeError):
        return np.nan


def classificar_instituicao(modalidade):
    """Classifica o professor como IFPE (coordenador) ou rede estadual,
    a partir da modalidade de ensino informada."""
    if 'Ensino Médio Regular' in str(modalidade):
        return 'EREM Dom Sebastião Leme (Rede Estadual)'
    return 'IFPE (Professor-Coordenador)'


def extrair_minutos_totais(texto):
    """Reconhece o tempo de tela escrito em texto livre e converte para minutos."""
    texto_orig = str(texto).lower()

    m = re.match(r'^\s*(\d{1,2}):(\d{2})', texto_orig)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))

    if re.search(r'(\d+)\s*h(?:ora)?\s*e\s*meia', texto_orig):
        m2 = re.search(r'(\d+)\s*h(?:ora)?\s*e\s*meia', texto_orig)
        return int(m2.group(1)) * 60 + 30
    if 'uma hora e 30' in texto_orig or '1 hora e 30' in texto_orig:
        return 90

    m3 = re.search(r'(\d+)\s*horas?\s*e\s*(\d+)\s*min', texto_orig)
    if m3:
        return int(m3.group(1)) * 60 + int(m3.group(2))

    m4 = re.search(r'(\d+)\s*h(?:rs?)?\s*(?:e\s*)?(\d{1,2})?\s*m(?:in)?', texto_orig)
    if m4 and m4.group(2):
        return int(m4.group(1)) * 60 + int(m4.group(2))

    m5 = re.search(r'(\d+)\s*h(?:oras?)?(?!\w)', texto_orig)
    if m5:
        return int(m5.group(1)) * 60

    m6 = re.search(r'^(\d+)\s*min', texto_orig.strip())
    if m6:
        return int(m6.group(1))

    return None


APPS_CONHECIDOS = [
    'whatsapp', 'instagram', 'youtube', 'tiktok', 'tik tok', 'chrome', 'netflix',
    'twitter', 'clash royale', 'capcut', 'roblox', 'spotify', 'google', 'gmail',
    'bandlab', 'tomato', 'genshin impact', 'firefox', 'google docs', 'classroom',
    'class room', 'facebook', 'chatgpt', 'canva'
]


def normalizar_texto_apps(texto):
    texto = texto.lower()
    texto = texto.replace('tik tok', 'tiktok').replace('class room', 'classroom')
    return texto


def extrair_apps(texto):
    t = normalizar_texto_apps(str(texto))
    encontrados = set()
    for app in APPS_CONHECIDOS:
        chave = app.replace('tik tok', 'tiktok').replace('class room', 'classroom')
        if chave in t:
            encontrados.add(chave)
    return encontrados


def remover_acentos(texto):
    nfkd = unicodedata.normalize('NFKD', texto)
    return ''.join([c for c in nfkd if not unicodedata.combining(c)])


PALAVRAS_NEGATIVAS = [
    'dificil', 'dificuldade', 'nao respeitam', 'resistencia', 'indisciplina',
    'punicao', 'desobedien', 'insistem', 'falta de', 'ansiedade', 'motim',
    'abstinencia', 'agressividade', 'inquietacao', 'reclamacoes', 'insatisfacao',
    'ignoram', 'nao se aplica', 'vicio', 'controvers', 'escondido',
    'nao adequada', 'nao e adequada', 'nao adequado'
]
PALAVRAS_POSITIVAS = [
    'obedecem', 'normal', 'superad', 'concentracao', 'ambiente mais vivo',
    'tudo certo', 'acostumando', 'dinamicas'
]
PADROES_NEUTRALIZADORES = [
    'nao e tao presente', 'nao encontro problema', 'nao tem problema', 'sem problema'
]


def classificar_sentimento(texto):
    """Classificação heurística por léxico, calibrada manualmente nas respostas
    desta pesquisa. NÃO é um modelo de Machine Learning treinado externamente."""
    if pd.isna(texto):
        return None
    t = remover_acentos(str(texto).lower())
    if any(p in t for p in PADROES_NEUTRALIZADORES):
        return 'Positivo'
    score_neg = sum(1 for p in PALAVRAS_NEGATIVAS if remover_acentos(p) in t)
    score_pos = sum(1 for p in PALAVRAS_POSITIVAS if remover_acentos(p) in t)
    if score_neg > score_pos:
        return 'Negativo'
    elif score_pos > score_neg:
        return 'Positivo'
    return 'Neutro'


def carregar_dados(caminho_alunos='respostas-alunos.xlsx', caminho_prof='respostas-professores.xlsx'):
    """Carrega e processa as duas planilhas, devolvendo os DataFrames já tratados."""
    df_alunos = pd.read_excel(caminho_alunos)
    df_prof = pd.read_excel(caminho_prof)

    # --- Alunos ---
    df_alunos['idade_limpa'] = df_alunos.iloc[:, 4].apply(limpar_idade)

    col_tempo_apps = df_alunos.columns[30]
    df_alunos['minutos_tela'] = df_alunos[col_tempo_apps].apply(extrair_minutos_totais)
    df_alunos['horas_tela'] = df_alunos['minutos_tela'] / 60

    # --- Professores ---
    col_modalidade_prof = df_prof.columns[3]

    # Decisao da orientadora: manter apenas os coordenadores do IFPE.
    # Remove todas as linhas onde a modalidade e "Ensino Medio Regular" (EREM Dom Sebastiao Leme).
    df_prof = df_prof[
        ~df_prof[col_modalidade_prof].str.contains('Ensino Médio Regular', na=False)
    ].reset_index(drop=True)

    df_prof['instituicao'] = df_prof[col_modalidade_prof].apply(classificar_instituicao)

    col_dificuldades = df_prof.columns[6]
    col_reacoes = df_prof.columns[8]
    df_prof['sentimento_dificuldades'] = df_prof[col_dificuldades].apply(classificar_sentimento)
    df_prof['sentimento_reacoes'] = df_prof[col_reacoes].apply(classificar_sentimento)

    return df_alunos, df_prof


def calcular_resumo_apps(df_alunos):
    """Calcula menções e tempo médio de tela por app citado no top-3."""
    col_tempo_apps = df_alunos.columns[30]

    contador_apps = Counter()
    for resposta in df_alunos[col_tempo_apps].dropna().astype(str):
        contador_apps.update(extrair_apps(resposta))

    tempos_por_app = defaultdict(list)
    for _, linha in df_alunos.iterrows():
        if pd.notna(linha['minutos_tela']):
            apps_da_linha = extrair_apps(linha[col_tempo_apps])
            for app in apps_da_linha:
                tempos_por_app[app].append(linha['minutos_tela'])

    resumo = []
    for app, tempos in tempos_por_app.items():
        if len(tempos) >= 3:
            resumo.append({
                'app': app.title(),
                'mencoes': contador_apps[app],
                'tempo_medio_horas': sum(tempos) / len(tempos) / 60
            })

    return pd.DataFrame(resumo).sort_values('mencoes', ascending=False)