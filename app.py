"""
TCC - Análise da Lei 15.100/2025 no IFPE Campus Jaboatão dos Guararapes
Aplicação web (Streamlit) para visualização interativa dos resultados.

Para rodar localmente: streamlit run app.py
Para publicar: suba este arquivo + processamento.py + as duas planilhas .xlsx
para um repositório no GitHub e conecte no share.streamlit.io
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud

from processamento import carregar_dados, calcular_resumo_apps, PALETA

# ------------------------------------------------------------------
# CONFIGURAÇÃO GERAL DA PÁGINA
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Lei 15.100/2025 no IFPE Jaboatão",
    page_icon="📱",
    layout="wide"
)

sns.set_theme(style="whitegrid")
plt.rcParams['font.size'] = 10
plt.rcParams['axes.titleweight'] = 'bold'


# ------------------------------------------------------------------
# CARREGAMENTO DE DADOS (com cache, para não reprocessar a cada clique)
# ------------------------------------------------------------------
@st.cache_data
def obter_dados():
    df_alunos, df_prof = carregar_dados('respostas-alunos.xlsx', 'respostas-professores.xlsx')
    return df_alunos, df_prof


def grafico_antes_depois(df, idx_antes, idx_depois, titulo):
    """Gera comparativo Antes/Depois para uma pergunta de escala Nunca/Às vezes/Sempre."""
    col_antes = df.columns[idx_antes]
    col_depois = df.columns[idx_depois]

    melted = df[[col_antes, col_depois]].melt(var_name='Periodo', value_name='Resposta')
    melted['Periodo'] = melted['Periodo'].map({col_antes: 'Antes da Lei', col_depois: 'Depois da Lei'})

    fig, ax = plt.subplots(figsize=(7, 4.5))
    sns.countplot(data=melted, x='Resposta', hue='Periodo',
                  order=['Nunca', 'Às vezes', 'Sempre'],
                  palette=[PALETA[0], PALETA[2]], ax=ax)
    ax.set_title(titulo, fontsize=11, fontweight='bold', pad=10)
    ax.set_xlabel('')
    ax.set_ylabel('Quantidade de Alunos')
    ax.legend(title='')
    for p in ax.patches:
        h = p.get_height()
        if h > 0:
            ax.annotate(f'{int(h)}', (p.get_x() + p.get_width() / 2, h),
                        ha='center', va='bottom', fontsize=9, fontweight='bold')
    fig.tight_layout()
    return fig


# ------------------------------------------------------------------
# CABEÇALHO
# ------------------------------------------------------------------
st.title("📱 Análise da Lei 15.100/2025")
st.subheader("IFPE Campus Jaboatão dos Guararapes")
st.caption(
    "Pesquisa: Análise do uso de celular entre discentes durante as atividades acadêmicas. "
    "Trabalho de Conclusão de Curso — Análise e Desenvolvimento de Sistemas."
)

try:
    df_alunos, df_prof = obter_dados()
except FileNotFoundError:
    st.error(
        "Não encontrei os arquivos `respostas-alunos.xlsx` e `respostas-professores.xlsx` "
        "na mesma pasta deste app. Verifique se eles foram enviados junto no repositório."
    )
    st.stop()

# ------------------------------------------------------------------
# SCORECARD (resumo no topo)
# ------------------------------------------------------------------
total_alunos = len(df_alunos)
total_prof = len(df_prof)
tem_celular_pct = (df_alunos.iloc[:, 6] == 'Sim').mean() * 100
tempo_medio_horas = df_alunos['horas_tela'].dropna().mean()
uso_sala_sempre_antes = (df_alunos.iloc[:, 9] == 'Sempre').sum()
uso_sala_sempre_depois = (df_alunos.iloc[:, 10] == 'Sempre').sum()
reconhece_valor_pedagogico = df_alunos.iloc[:, 24].isin(['Às vezes', 'Sempre']).sum()
col_facilidade = df_prof.columns[5]
prof_dificuldade_implementar = (df_prof[col_facilidade] == 'Está sendo difícil aplicar').sum()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Alunos respondentes", total_alunos)
c2.metric("Professores respondentes", total_prof)
c3.metric("Tempo médio de tela/dia", f"{tempo_medio_horas:.1f}h")
c4.metric("Possuem celular próprio", f"{tem_celular_pct:.0f}%")
c5.metric("Uso 'Sempre' em sala (antes→depois)", f"{uso_sala_sempre_antes}→{uso_sala_sempre_depois}")

st.divider()

# ------------------------------------------------------------------
# ABAS
# ------------------------------------------------------------------
aba_perfil, aba_antes_depois, aba_apps, aba_cruzamentos, aba_professores, aba_sobre = st.tabs([
    "👥 Perfil da Amostra",
    "🔄 Antes x Depois",
    "📱 Apps e Tempo de Tela",
    "🔀 Cruzamentos",
    "🗣️ Voz dos Professores",
    "ℹ️ Sobre a Metodologia"
])

# --- ABA 1: PERFIL ---
with aba_perfil:
    st.header("Quem respondeu a pesquisa?")

    col1, col2, col3 = st.columns(3)

    with col1:
        col_curso = df_alunos.columns[3]
        contagem_curso = df_alunos[col_curso].value_counts()
        fig, ax = plt.subplots(figsize=(5, 5))
        ax.pie(contagem_curso, labels=contagem_curso.index, autopct='%1.0f%%',
               colors=PALETA, textprops={'fontsize': 8}, wedgeprops={'edgecolor': 'white', 'linewidth': 2})
        ax.set_title('Distribuição por Curso', fontsize=11, fontweight='bold')
        st.pyplot(fig)

    with col2:
        fig, ax = plt.subplots(figsize=(5, 5))
        sns.histplot(df_alunos['idade_limpa'], bins=10, kde=True, color=PALETA[0], ax=ax)
        ax.set_title('Distribuição por Idade', fontsize=11, fontweight='bold')
        ax.set_xlabel('Idade')
        ax.set_ylabel('Quantidade de Alunos')
        st.pyplot(fig)

    with col3:
        col_genero = df_alunos.columns[5]
        contagem_genero = df_alunos[col_genero].value_counts()
        fig, ax = plt.subplots(figsize=(5, 5))
        sns.barplot(x=contagem_genero.values, y=contagem_genero.index, ax=ax, color=PALETA[0])
        ax.set_title('Distribuição por Gênero', fontsize=11, fontweight='bold')
        ax.set_xlabel('Quantidade de Alunos')
        for i, v in enumerate(contagem_genero.values):
            ax.text(v + 0.3, i, str(v), va='center', fontweight='bold')
        st.pyplot(fig)

    st.info(
        "⚠️ A amostra apresenta desequilíbrio de gênero (maioria se identifica como homem cisgênero) "
        "e cursos com tamanhos bem diferentes (ex: Administração tem apenas 4 respondentes). "
        "Essas limitações devem ser consideradas na generalização das conclusões."
    )

    st.subheader("Perfil dos Professores")
    col1, col2 = st.columns(2)
    with col1:
        col_modalidade_prof = df_prof.columns[3]
        contagem_mod_prof = df_prof[col_modalidade_prof].value_counts()
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.barplot(x=contagem_mod_prof.values, y=contagem_mod_prof.index, ax=ax, color=PALETA[0])
        ax.set_title('Modalidade de Ensino Vinculada', fontsize=11, fontweight='bold')
        ax.set_xlabel('Quantidade de Professores')
        for i, v in enumerate(contagem_mod_prof.values):
            ax.text(v + 0.1, i, str(v), va='center', fontweight='bold')
        fig.tight_layout()
        st.pyplot(fig)

    with col2:
        col_aplicacao = df_prof.columns[4]
        contagem_aplicacao = df_prof[col_aplicacao].value_counts()
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.pie(contagem_aplicacao, labels=contagem_aplicacao.index, autopct='%1.0f%%',
               colors=PALETA[1:], textprops={'fontsize': 8}, wedgeprops={'edgecolor': 'white', 'linewidth': 2})
        ax.set_title('A lei está sendo aplicada na turma?', fontsize=11, fontweight='bold')
        st.pyplot(fig)

    st.caption(
        "Os 5 professores do IFPE também exercem a função de coordenador do curso técnico "
        "correspondente, agregando visão de gestão pedagógica à experiência em sala de aula."
    )

# --- ABA 2: ANTES X DEPOIS ---
with aba_antes_depois:
    st.header("O efeito da lei no comportamento dos alunos")
    st.markdown("Compare a frequência das respostas **antes** e **depois** da Lei 15.100/2025.")

    pares_perguntas = {
        "Uso do celular DENTRO da sala de aula": (9, 10),
        "Uso do celular ENQUANTO o professor ministra aula": (19, 20),
        "Uso do celular para Pesquisas escolares": (13, 14),
        "Interferência no desempenho escolar": (31, 32),
        "Uso em ÁREAS COMUNS (corredor, cantina, pátio)": (7, 8),
        "Professor solicitou uso do celular p/ atividade": (21, 22),
        "Celular ajuda a relaxar quando preocupado/chateado": (37, 38),
        "Passa tempo excessivo no smartphone": (47, 48),
        '"O celular pode ajudar na aprendizagem?"': (23, 24),
        '"Ficar longe do celular te deixa angustiado?"': (28, 29),
    }

    escolha = st.selectbox("Escolha a pergunta para visualizar:", list(pares_perguntas.keys()))
    idx_antes, idx_depois = pares_perguntas[escolha]
    fig = grafico_antes_depois(df_alunos, idx_antes, idx_depois, escolha)
    st.pyplot(fig)

    st.markdown("##### Ver todas de uma vez")
    if st.checkbox("Mostrar painel com todas as comparações"):
        for nome, (ia, idp) in pares_perguntas.items():
            st.pyplot(grafico_antes_depois(df_alunos, ia, idp, nome))

# --- ABA 3: APPS E TEMPO DE TELA ---
with aba_apps:
    st.header("Tempo de tela e aplicativos mais usados")

    n_validos = df_alunos['minutos_tela'].notna().sum()
    st.caption(f"Tempo de tela identificado em {n_validos} de {total_alunos} respostas ({n_validos/total_alunos*100:.0f}%).")

    fig, ax = plt.subplots(figsize=(9, 5))
    dados_validos = df_alunos['horas_tela'].dropna()
    sns.histplot(dados_validos, bins=10, kde=True, color=PALETA[3], ax=ax)
    media = dados_validos.mean()
    ax.axvline(media, color=PALETA[2], linestyle='--', linewidth=2, label=f'Média: {media:.1f}h/dia')
    ax.set_title(f'Tempo de Tela Diário Autorrelatado (n={n_validos})', fontsize=12, fontweight='bold')
    ax.set_xlabel('Horas de uso de celular por dia')
    ax.set_ylabel('Quantidade de Alunos')
    ax.legend()
    fig.tight_layout()
    st.pyplot(fig)

    st.markdown("##### Ranking de aplicativos (entre os que citaram no Top-3 de uso)")
    df_resumo_apps = calcular_resumo_apps(df_alunos)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.barplot(data=df_resumo_apps, x='mencoes', y='app', ax=ax, hue='app',
                    palette='rocket', legend=False)
        ax.set_title('Apps mais citados', fontsize=11, fontweight='bold')
        ax.set_xlabel('Número de alunos que citaram')
        ax.set_ylabel('')
        for p in ax.patches:
            w = p.get_width()
            if w > 0:
                ax.annotate(f'{int(w)}', (w, p.get_y() + p.get_height() / 2), ha='left', va='center',
                            xytext=(5, 0), textcoords='offset points', fontsize=9, fontweight='bold')
        fig.tight_layout()
        st.pyplot(fig)

    with col2:
        df_tempo_ordenado = df_resumo_apps.sort_values('tempo_medio_horas', ascending=True)
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.barplot(data=df_tempo_ordenado, x='tempo_medio_horas', y='app', ax=ax, hue='app',
                    palette='mako', legend=False)
        ax.set_title('Tempo médio de tela entre quem usa cada app', fontsize=11, fontweight='bold')
        ax.set_xlabel('Horas de uso diário (média)')
        ax.set_ylabel('')
        for p in ax.patches:
            w = p.get_width()
            if w > 0:
                ax.annotate(f'{w:.1f}h', (w, p.get_y() + p.get_height() / 2), ha='left', va='center',
                            xytext=(5, 0), textcoords='offset points', fontsize=9, fontweight='bold')
        fig.tight_layout()
        st.pyplot(fig)

    st.markdown("##### Redes sociais e jogos")
    col1, col2 = st.columns(2)
    with col1:
        col_rede = df_alunos.columns[25]
        contagem_rede = df_alunos[col_rede].value_counts()
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.pie(contagem_rede, labels=contagem_rede.index, autopct='%1.0f%%',
               colors=PALETA, textprops={'fontsize': 9}, wedgeprops={'edgecolor': 'white', 'linewidth': 2})
        ax.set_title('Rede Social Mais Usada', fontsize=11, fontweight='bold')
        st.pyplot(fig)
    with col2:
        col_joga = df_alunos.columns[17]
        contagem_joga = df_alunos[col_joga].value_counts()
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.bar(contagem_joga.index, contagem_joga.values, color=[PALETA[0], PALETA[3]])
        ax.set_title('Costuma Jogar no Celular?', fontsize=11, fontweight='bold')
        ax.set_ylabel('Quantidade de Alunos')
        for i, v in enumerate(contagem_joga.values):
            ax.text(i, v + 0.3, str(v), ha='center', fontweight='bold')
        st.pyplot(fig)

    st.markdown("##### Idade de quem joga x quem não joga no celular")
    st.caption(
        "Alunos mais jovens tendem a jogar mais: média de idade dos jogadores é 18 anos, "
        "contra 24 anos entre os que não jogam."
    )

    col_joga = df_alunos.columns[17]
    df_jogo = df_alunos[[col_joga, 'idade_limpa']].dropna()
    df_jogo = df_jogo.rename(columns={col_joga: 'Joga no celular', 'idade_limpa': 'Idade'})

    jogadores = df_jogo[df_jogo['Joga no celular'] == 'Sim']['Idade']
    nao_jogadores = df_jogo[df_jogo['Joga no celular'] == 'Não']['Idade']

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    fig.suptitle('Relação entre Idade e Hábito de Jogar no Celular',
                 fontsize=14, fontweight='bold', y=1.02)

    # Boxplot com média marcada
    sns.boxplot(data=df_jogo, x='Joga no celular', y='Idade',
                hue='Joga no celular', palette={'Sim': PALETA[0], 'Não': PALETA[3]},
                order=['Sim', 'Não'], legend=False, ax=axes[0], width=0.5)
    for i, (grupo, cor) in enumerate([('Sim', PALETA[0]), ('Não', PALETA[3])]):
        media = df_jogo[df_jogo['Joga no celular'] == grupo]['Idade'].mean()
        mediana = df_jogo[df_jogo['Joga no celular'] == grupo]['Idade'].median()
        axes[0].plot(i, media, 'D', color=PALETA[2], markersize=9, zorder=5,
                     label='Média ◆' if i == 0 else '')
        axes[0].annotate(f'Média: {media:.1f}\nMediana: {mediana:.0f}',
                         xy=(i, media), xytext=(i + 0.28, media + 1.5), fontsize=8.5)
    axes[0].set_title('Distribuição de Idades por Grupo\n(boxplot com média ◆)',
                      fontsize=11, fontweight='bold')
    axes[0].set_xlabel('')
    axes[0].set_ylabel('Idade')
    axes[0].legend(fontsize=9)

    # Histograma sobreposto
    axes[1].hist(jogadores, bins=8, alpha=0.65, color=PALETA[0],
                 label=f'Joga (n={len(jogadores)})', edgecolor='white')
    axes[1].hist(nao_jogadores, bins=8, alpha=0.65, color=PALETA[3],
                 label=f'Não joga (n={len(nao_jogadores)})', edgecolor='white')
    axes[1].axvline(jogadores.mean(), color=PALETA[0], linestyle='--', linewidth=2,
                    label=f'Média jogadores: {jogadores.mean():.1f}')
    axes[1].axvline(nao_jogadores.mean(), color=PALETA[3], linestyle='--', linewidth=2,
                    label=f'Média não jogadores: {nao_jogadores.mean():.1f}')
    axes[1].set_title('Sobreposição de Idades por Grupo', fontsize=11, fontweight='bold')
    axes[1].set_xlabel('Idade')
    axes[1].set_ylabel('Quantidade de Alunos')
    axes[1].legend(fontsize=8.5)

    fig.tight_layout()
    st.pyplot(fig)

    st.caption(
        "📚 A média de idade dos jogadores encontrada nesta pesquisa (18,2 anos) é "
        "compatível com a literatura nacional sobre o perfil etário de jogadores "
        "eletrônicos no Brasil, estimada em torno de 19 anos. Fonte: GONÇALVES, M. K.; "
        "AZAMBUJA, L. S. Onde termina o uso recreativo e inicia a dependência de jogos "
        "eletrônicos: uma revisão da literatura. *Aletheia*, v. 54, n. 1, p. 146-155, 2021. "
        "Disponível em: https://pepsic.bvsalud.org/pdf/aletheia/v54n1/v54n1a17.pdf"
    )

# --- ABA 4: CRUZAMENTOS ---
with aba_cruzamentos:
    st.header("Cruzamentos entre grupos")

    st.subheader("Curso x Percepção de prejuízo aos estudos")
    st.caption("⚠️ Alguns cursos têm poucos respondentes (ex: Administração, n=4). Interprete com cautela.")

    col_curso = df_alunos.columns[3]
    col_prejudica_antes = df_alunos.columns[55]
    col_prejudica_depois = df_alunos.columns[56]

    st.write("Quantidade de alunos por curso:")
    st.dataframe(df_alunos[col_curso].value_counts().rename("Respondentes"))

    col1, col2 = st.columns(2)
    with col1:
        tabela_antes = pd.crosstab(df_alunos[col_curso], df_alunos[col_prejudica_antes], normalize='index') * 100
        fig, ax = plt.subplots(figsize=(7, 5))
        tabela_antes[['Nunca', 'Às vezes', 'Sempre']].plot(kind='barh', stacked=True, ax=ax, color=PALETA[:3])
        ax.set_title('ANTES da Lei', fontsize=11, fontweight='bold')
        ax.set_xlabel('% de respostas dentro do curso')
        ax.set_ylabel('')
        fig.tight_layout()
        st.pyplot(fig)
    with col2:
        tabela_depois = pd.crosstab(df_alunos[col_curso], df_alunos[col_prejudica_depois], normalize='index') * 100
        fig, ax = plt.subplots(figsize=(7, 5))
        tabela_depois[['Nunca', 'Às vezes', 'Sempre']].plot(kind='barh', stacked=True, ax=ax, color=PALETA[:3])
        ax.set_title('DEPOIS da Lei', fontsize=11, fontweight='bold')
        ax.set_xlabel('% de respostas dentro do curso')
        ax.set_ylabel('')
        fig.tight_layout()
        st.pyplot(fig)

    st.divider()
    st.subheader("IFPE (Coordenadores) x Rede Estadual")
    st.caption("Amostra: IFPE n=5 (coordenadores) | EREM Dom Sebastião Leme n=9")

    col_resistencia = df_prof.columns[7]
    col1, col2 = st.columns(2)
    with col1:
        ct1 = pd.crosstab(df_prof['instituicao'], df_prof[col_facilidade], normalize='index') * 100
        fig, ax = plt.subplots(figsize=(7, 5))
        ct1.plot(kind='barh', stacked=True, ax=ax, color=PALETA[:len(ct1.columns)])
        ax.set_title('Facilidade de implementação?', fontsize=11, fontweight='bold')
        ax.set_xlabel('% de respondentes do grupo')
        ax.set_ylabel('')
        ax.legend(fontsize=7)
        fig.tight_layout()
        st.pyplot(fig)
    with col2:
        ct2 = pd.crosstab(df_prof['instituicao'], df_prof[col_resistencia], normalize='index') * 100
        fig, ax = plt.subplots(figsize=(7, 5))
        ct2.plot(kind='barh', stacked=True, ax=ax, color=PALETA[:len(ct2.columns)])
        ax.set_title('Resistência dos alunos?', fontsize=11, fontweight='bold')
        ax.set_xlabel('% de respondentes do grupo')
        ax.set_ylabel('')
        ax.legend(fontsize=7)
        fig.tight_layout()
        st.pyplot(fig)

# --- ABA 5: VOZ DOS PROFESSORES ---
with aba_professores:
    st.header("O que os professores relatam?")
    st.markdown(
        "Análise das respostas abertas sobre **dificuldades de implementação** e "
        "**reações dos alunos**, usando nuvem de palavras e classificação de sentimento."
    )

    col1, col2 = st.columns(2)
    cores_sentimento = {'Negativo': '#C73E1D', 'Neutro': '#F18F01', 'Positivo': '#73AB84'}
    with col1:
        contagem = df_prof['sentimento_dificuldades'].value_counts()
        cores = [cores_sentimento[c] for c in contagem.index]
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.pie(contagem, labels=contagem.index, autopct='%1.0f%%', colors=cores,
               textprops={'fontsize': 10, 'fontweight': 'bold'}, wedgeprops={'edgecolor': 'white', 'linewidth': 2})
        ax.set_title('Tom das respostas: Dificuldades', fontsize=11, fontweight='bold')
        st.pyplot(fig)
    with col2:
        contagem = df_prof['sentimento_reacoes'].value_counts()
        cores = [cores_sentimento[c] for c in contagem.index]
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.pie(contagem, labels=contagem.index, autopct='%1.0f%%', colors=cores,
               textprops={'fontsize': 10, 'fontweight': 'bold'}, wedgeprops={'edgecolor': 'white', 'linewidth': 2})
        ax.set_title('Tom das respostas: Reações dos alunos', fontsize=11, fontweight='bold')
        st.pyplot(fig)

    st.markdown("##### Nuvem de palavras")
    stopwords_pt = set([
        "de", "a", "o", "que", "e", "do", "da", "em", "um", "para", "com", "não",
        "uma", "os", "as", "no", "na", "mais", "por", "ao", "aos", "seu", "sua",
        "foi", "como", "mas", "já", "tem", "ter", "se", "ele", "ela", "eles", "elas",
        "sobre", "são", "ainda", "está", "pelo", "pois", "esse", "essa", "tudo",
        "outros", "dos", "das", "ou", "tão", "muito", "isso", "também", "quando",
        "celular", "celulares", "aparelho", "aparelhos", "aula", "aulas", "alunos",
        "aluno", "uso", "lei"
    ])
    col_dificuldades = df_prof.columns[6]
    col_reacoes = df_prof.columns[8]
    texto_completo = " ".join(df_prof[col_dificuldades].dropna().astype(str)) + " " + \
                      " ".join(df_prof[col_reacoes].dropna().astype(str))

    nuvem = WordCloud(width=1000, height=450, background_color='white',
                       stopwords=stopwords_pt, colormap='magma', min_font_size=10,
                       collocations=False).generate(texto_completo)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.imshow(nuvem, interpolation='bilinear')
    ax.axis("off")
    fig.tight_layout(pad=0)
    st.pyplot(fig)

    with st.expander("Ver respostas originais dos professores"):
        st.write("**Dificuldades relatadas:**")
        for v in df_prof[col_dificuldades].dropna():
            st.markdown(f"- {v}")
        st.write("**Reações dos alunos relatadas:**")
        for v in df_prof[col_reacoes].dropna():
            st.markdown(f"- {v}")

# --- ABA 6: SOBRE A METODOLOGIA ---
with aba_sobre:
    st.header("Sobre esta análise")
    st.markdown("""
Esta aplicação foi desenvolvida em **Python**, usando as bibliotecas `pandas` (manipulação de
dados), `matplotlib`/`seaborn` (visualização) e `wordcloud` (nuvem de palavras), com o framework
**Streamlit** para a interface web.

**Limitações importantes a considerar:**

- A classificação de sentimento das respostas dos professores é uma **heurística baseada em
  léxico de palavras-chave**, calibrada manualmente lendo as 14 respostas desta pesquisa. Não é
  um modelo de Machine Learning treinado em uma base externa, e pode não capturar corretamente
  negações complexas ou ironia.
- Alguns cruzamentos (como por curso) envolvem grupos pequenos (ex.: Administração, n=4), o que
  limita a força estatística das conclusões — tratá-las como indícios, não certezas.
- O tempo de tela e os aplicativos foram extraídos de respostas de texto livre usando expressões
  regulares (regex); 9 de 36 alunos não informaram um tempo total identificável.
- Os dados são autorrelatados pelos próprios participantes, sujeitos a viés de memória e de
  desejabilidade social.

**Fonte dos dados:** formulários aplicados a alunos dos cursos técnicos do IFPE Campus Jaboatão
dos Guararapes e a professores do IFPE (que também acumulam função de coordenação) e da EREM Dom
Sebastião Leme (rede estadual de Pernambuco).
""")