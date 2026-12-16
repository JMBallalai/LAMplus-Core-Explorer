"""Roteiro do vídeo-tutorial do LAM+ Core Explorer, em português (pt) e inglês (en).

Fonte: escrito para o vídeo-tutorial da versão 0.5.4. Obtido em: 2026-12-15.
Reproduzir: importado por tts.py, capture.py, assets.py, titles.py e build.py.
Cada cena tem o rótulo da barra e as falas nas duas línguas, na mesma ordem (as ações do vídeo se ancoram
no índice da fala). A legenda mostra o texto; a voz lê o texto com as trocas de pronúncia de SPEAK.
"""
VERSION = "0.5.4"
VOICE = {"pt": ("pf_dora", "pt-br", 1.10), "en": ("af_heart", "en-us", 1.06)}

SPEAK = {
    "pt": [("LAM+", "Lâm mais"), ("XRF core scanner", "xis erre efe córi iscâner"), ("Avaatech", "Avatéc"),
           ("PCA", "pê cê á"), ("CLR", "cê éle érre"), ("clr", "cê éle érre"), ("QF2", "quê efe dois"),
           ("QF3", "quê efe três"), ("PNG", "pê ene gê"), ("SVG", "ésse vê gê"), ("CSV", "cê ésse vê"),
           ("Excel", "Écsel"), ("v1", "vê um"), ("v2", "vê dois"), ("Etapa 0", "Etapa zero"),
           ("de 0 a 5", "de zero a cinco"), ("10, 30 e 50 kV", "dez, trinta e cinquenta quilovolts"),
           ("Core QC", "Córi quê cê"), ("Core Explorer", "Córi Explórer"), ("zip", "zípe"),
           ("loadings", "lôudins"), ("scores", "iscórs"), ("scree", "iscrí"), ("biplot", "bai plót")],
    "en": [("LAM+", "Lam plus"), ("XRF core scanner", "X-R-F core scanner"), ("Avaatech", "Ava-tek"),
           ("CLR", "C-L-R"), ("clr", "C-L-R"), ("PCA", "P-C-A"), ("QF2", "Q-F 2"), ("QF3", "Q-F 3"),
           ("PNG", "P-N-G"), ("SVG", "S-V-G"), ("CSV", "C-S-V"), ("v1", "v 1"), ("v2", "v 2"),
           ("Core QC", "Core Q-C"), ("10, 30 and 50 kV", "10, 30 and 50 kilovolts"), ("Step 0", "Step zero"),
           ("0 to 5", "zero to five")],
}


def speak(text: str, lang: str) -> str:
    for a, b in SPEAK[lang]:
        text = text.replace(a, b)
    return text.replace("—", ",").replace(":", ",")


def S(sid, label_pt, label_en, pt, en):
    assert len(pt) == len(en), sid
    return {"id": sid, "label": {"pt": label_pt, "en": label_en}, "lines": {"pt": pt, "en": en}}


SCENES = [
    S("intro", "", "", [
        "O LAM+ Core Explorer é a segunda etapa do processamento dos dados do XRF core scanner no laboratório.",
        "Ele parte da planilha do Avaatech e leva você à profundidade composta, ao pool de elementos, à PCA em CLR, "
        "às planilhas e às figuras.",
        "Vamos acompanhar um testemunho de exemplo, com dados sintéticos, do começo ao fim.",
    ], [
        "LAM+ Core Explorer is the second stage of processing XRF core scanner data in the lab.",
        "It starts from the Avaatech workbook and takes you to the composite depth, the element pool, the CLR PCA, "
        "the workbooks and the figures.",
        "Let's follow an example core, with synthetic data, from start to finish.",
    ]),
    S("tela", "A tela", "The screen", [
        "Ao abrir, um guia rápido apresenta a tela. Na barra verde, você escolhe o idioma: aqui, português.",
        "Ao lado, o Guia reabre este tour, e o botão Vídeo mostra este tutorial.",
        "À esquerda ficam as etapas, de 0 a 5, e duas ferramentas opcionais. À direita, as mensagens e os resultados.",
    ], [
        "When it opens, a short guide walks you through the screen. The green bar sets the language: English, "
        "Portuguese or Spanish.",
        "Next to it, Guide opens this tour again, and Video plays this tutorial.",
        "On the left are the steps, 0 to 5, and two optional tools. On the right, the messages and the results.",
    ]),
    S("e0", "Etapa 0 · Carregar e verificar", "Step 0 · Load and check", [
        "Etapa 0: carregue a planilha. Pode ser a saída bruta do Avaatech, a do LAM+ Core QC, ou uma delas editada à mão.",
        "O tipo é reconhecido sozinho. Dê um nome ao testemunho e clique em Carregar e verificar.",
        "A verificação só informa: o arquivo original nunca é alterado.",
    ], [
        "Step 0: load the workbook. It can be the raw Avaatech export, the LAM+ Core QC output, or either one edited "
        "by hand.",
        "The kind is recognised automatically. Give the core a name and click Load and check.",
        "The check only reports: the original file is never changed.",
    ]),
    S("e1", "Etapa 1 · Profundidade e idade", "Step 1 · Depth and age", [
        "Etapa 1: a profundidade composta. As seções vêm dos nomes dos espectros, com topo, base e ordem no testemunho.",
        "Aqui, também carregamos um modelo de idade, com a incerteza de cada ponto de controle.",
        "Clique em montar a profundidade composta: o modelo de idade aparece com as faixas de incerteza.",
    ], [
        "Step 1: the composite depth. The sections come from the spectrum names, with their top, base and order in "
        "the core.",
        "Here we also load an age model, with the uncertainty of each tie point.",
        "Click build composite depth: the age model appears with its uncertainty ranges.",
    ]),
    S("e2", "Etapa 2 · Máscara do QC", "Step 2 · QC masking", [
        "Etapa 2: a máscara do controle de qualidade. As figuras mostram, no eixo de profundidade, as posições marcadas.",
        "Por padrão, QF2 e QF3 são esvaziadas, voltagem por voltagem. Nenhuma linha é apagada, e as profundidades "
        "continuam alinhadas.",
    ], [
        "Step 2: the quality-control mask. The figures mark the flagged positions on the depth axis.",
        "By default, QF2 and QF3 are blanked, voltage by voltage. No row is deleted, so the depths stay aligned.",
    ]),
    S("e3", "Etapa 3 · Pool de elementos", "Step 3 · Element pool", [
        "Etapa 3: o pool de elementos. Cada cartão mostra o erro de contagem, a qualidade e as energias das linhas.",
        "Os grupos são sempre 10, 30 e 50 kV. Cada elemento começa na voltagem da tabela da Avaatech, e você pode "
        "trocá-la aqui.",
        "O pool sugerido já vem marcado; as linhas duvidosas ficam de fora, com aviso.",
    ], [
        "Step 3: the element pool. Each card shows the counting error, the quality and the line energies.",
        "The groups are always 10, 30 and 50 kV. Each element starts at the voltage of the Avaatech table, and you "
        "can switch it here.",
        "The suggested pool is already ticked; doubtful lines are left out, with a warning.",
    ]),
    S("e4", "Etapa 4 · CLR PCA", "Step 4 · CLR PCA", [
        "Etapa 4: rode a PCA em CLR. A análise paralela diz quantos componentes são significativos: aqui, três.",
        "Na aba Figuras, escolha na lista: o biplot, o scree, os loadings e os scores. Cada figura pode ser baixada "
        "em PNG ou SVG.",
    ], [
        "Step 4: run the CLR PCA. Parallel analysis tells how many components are significant: three, here.",
        "In the Figures tab, pick from the list: the biplot, the scree, the loadings and the scores. Each figure "
        "downloads as PNG or SVG.",
    ]),
    S("tab", "Resultados · Tabelas", "Results · Tables", [
        "Na aba Tabelas, os resultados ficam por categoria: entrada e diagnóstico, modelo de idade, versões do pool e PCA.",
        "Escolha a tabela; cada uma pode ser baixada em CSV ou Excel.",
    ], [
        "The Tables tab groups the results by category: input and diagnosis, age model, pool versions and PCA.",
        "Pick a table; each one downloads as CSV or Excel.",
    ]),
    S("v2", "Etapa 3 · Nova versão do pool", "Step 3 · New pool version", [
        "Para testar outro conjunto, refine o pool: inclua ou retire elementos e rode de novo.",
        "Cada rodada vira uma nova versão, o pool v2, sem perder a v1.",
    ], [
        "To try another set, refine the pool: add or remove elements and run it again.",
        "Each run becomes a new version, pool v2, and v1 is kept.",
    ]),
    S("e5", "Etapa 5 · Exportar planilha e figuras", "Step 5 · Export workbook and figures", [
        "Etapa 5: escolha a pasta de saída. Digite, procure ou use a última; e escolha como organizar as pastas.",
        "Para cada versão, marque a planilha principal, a do modelo de idade e cada figura. Os botões marcam tudo de "
        "uma versão, ou de todos os pools.",
        "Grave: cada versão vai para a sua própria pasta, com as planilhas, as figuras em PNG e SVG, e o registro da sessão.",
    ], [
        "Step 5: choose the output folder. Type it, browse, or use the last one; and choose how the folders are laid out.",
        "For each version, tick the main workbook, the age-model workbook and each figure. The buttons tick everything "
        "of a version, or of all pools.",
        "Write: each version goes to its own folder, with the workbooks, the figures as PNG and SVG, and the session log.",
    ]),
    S("e6", "Ferramenta 6 · Exploração manual", "Tool 6 · Manual exploration", [
        "A exploração manual desenha qualquer elemento, clr, razão ou componente principal, sem mudar o pool.",
        "Aqui, as razões ao longo do tempo, com a faixa de incerteza do modelo de idade.",
        "Cada gráfico pode ser gravado com a sua tabela, sem passar pela etapa 5.",
    ], [
        "Manual exploration plots any element, clr, ratio or principal component, without changing the pool.",
        "Here, the ratios through time, with the uncertainty range of the age model.",
        "Each plot can be saved with its table, without going through step 5.",
    ]),
    S("e7", "Ferramenta 7 · Comparar versões", "Tool 7 · Compare versions", [
        "A comparação mostra o que mudou entre a v1 e a v2: primeiro, a tabela de diferenças.",
        "Depois, as figuras lado a lado: PCA, biplots, loadings e o clr dos elementos em comum.",
        "Marque o que quer guardar e grave a comparação numa pasta própria.",
    ], [
        "Comparison shows what changed between v1 and v2: first, the table of differences.",
        "Then the figures side by side: PCA, biplots, loadings and the clr of the shared elements.",
        "Tick what you want to keep and save the comparison to its own folder.",
    ]),
    S("outro", "", "", [
        "Pronto: do scanner à interpretação, com cada escolha registrada.",
        "Para instalar, extraia o zip e rode o instalador: o ícone do LAM+ Core Explorer aparece na área de trabalho.",
    ], [
        "That's it: from the scanner to interpretation, with every choice recorded.",
        "To install, extract the zip and run the installer: the LAM+ Core Explorer icon appears on your desktop.",
    ]),
]
