"""
LAM+ Core Explorer - interface texts in Portuguese and Spanish
==============================================================

TR maps the English text of the interface to (Portuguese, Spanish). A key may
hold {placeholders} (see i18n.py); the same names must appear in the
translations. Technical names stay as they are in the field: pool, clr, CLR
PCA, QF0-QF3, kV, Avaatech, LAM+ Core QC. Files written to disk stay in English.

Fonte do dado: written for this app (2026-12-11).
Obtido em: -
Reproduzir: -
"""

TR: dict = {
    # ------------------------------------------------------------------ generic joins (parts get translated)
    "{a}  ·  {b}": ("{a}  ·  {b}", "{a}  ·  {b}"),
    "{a}  ·  {b}  ·  {c}": ("{a}  ·  {b}  ·  {c}", "{a}  ·  {b}  ·  {c}"),

    # ------------------------------------------------------------------ top bar, header, footer, guide
    "Language": ("Idioma", "Idioma"),
    "Guide": ("Guia", "Guía"),
    "Language of the interface. Files are always written in English.":
        ("Idioma da interface. Os arquivos são sempre gravados em inglês.",
         "Idioma de la interfaz. Los archivos siempre se guardan en inglés."),
    "What each pane and step does": ("O que cada painel e etapa faz", "Qué hace cada panel y cada paso"),
    "LAM+ Laboratory": ("Laboratório LAM+", "Laboratorio LAM+"),
    "XRF-CS · part II after LAM+ Core QC": ("XRF-CS · parte II, depois do LAM+ Core QC",
                                            "XRF-CS · parte II, después de LAM+ Core QC"),
    "Composite depth, QC masking, element pool, CLR PCA and ratios, step by step":
        ("Profundidade composta, máscara do QC, pool de elementos, CLR PCA e razões, passo a passo",
         "Profundidad compuesta, máscara del QC, pool de elementos, CLR PCA y cocientes, paso a paso"),
    "Raw data are never changed · results go to the run folder you choose":
        ("Os dados brutos nunca são alterados · os resultados vão para a pasta que você escolher",
         "Los datos brutos nunca se modifican · los resultados van a la carpeta que elija"),
    "Welcome to LAM+ Core Explorer": ("Bem-vindo ao LAM+ Core Explorer", "Bienvenido a LAM+ Core Explorer"),
    "Part II of the XRF-CS processing, after LAM+ Core QC: from the Avaatech workbook to a composite depth, a clean element pool and a CLR PCA. Your files are never changed.":
        ("Parte II do processamento de XRF-CS, depois do LAM+ Core QC: da planilha da Avaatech a uma profundidade "
         "composta, um pool de elementos confiável e uma CLR PCA. Seus arquivos nunca são alterados.",
         "Parte II del procesamiento de XRF-CS, después de LAM+ Core QC: de la planilla de Avaatech a una "
         "profundidad compuesta, un pool de elementos confiable y una CLR PCA. Sus archivos nunca se modifican."),
    "Left": ("Esquerda", "Izquierda"),
    "Right": ("Direita", "Derecha"),
    "The steps, and the controls of the step that is open.": ("As etapas e os controles da etapa aberta.",
                                                              "Los pasos y los controles del paso abierto."),
    "Messages: what was done, what needs attention, what comes next.":
        ("Mensagens: o que foi feito, o que precisa de atenção, o que vem depois.",
         "Mensajes: qué se hizo, qué requiere atención, qué sigue."),
    "Results: Overview, Figures, Tables and Log (and Exploration or Comparison in steps 6 and 7).":
        ("Resultados: Visão geral, Figuras, Tabelas e Registro (e Exploração ou Comparação nas etapas 6 e 7).",
         "Resultados: Resumen, Figuras, Tablas y Registro (y Exploración o Comparación en los pasos 6 y 7)."),
    "Eight steps, in order": ("Oito etapas, em ordem", "Ocho pasos, en orden"),
    "A step opens when the one before has run. Click a finished step to see what it produced.":
        ("Uma etapa abre quando a anterior já rodou. Clique numa etapa concluída para ver o que ela produziu.",
         "Un paso se abre cuando el anterior ya se ejecutó. Haga clic en un paso terminado para ver lo que produjo."),
    "Good to know": ("Bom saber", "Bueno saber"),
    "Nothing is written before step 5, and saving is optional.":
        ("Nada é gravado antes da etapa 5, e gravar é opcional.",
         "No se guarda nada antes del paso 5, y guardar es opcional."),
    "Each run of step 3 is a new pool version (v1, v2…): compare them in step 7.":
        ("Cada rodada da etapa 3 é uma nova versão do pool (v1, v2…): compare-as na etapa 7.",
         "Cada ejecución del paso 3 es una nueva versión del pool (v1, v2…): compárelas en el paso 7."),
    "Language and this guide are in the green bar at the top.":
        ("O idioma e este guia ficam na barra verde do topo.",
         "El idioma y esta guía están en la barra verde de arriba."),
    "Raw data are never changed; results are never written inside C:\\AI-Python-source.":
        ("Os dados brutos nunca são alterados; nenhum resultado é gravado dentro de C:\\AI-Python-source.",
         "Los datos brutos nunca se modifican; ningún resultado se guarda dentro de C:\\AI-Python-source."),
    "Do not open this guide when the app starts": ("Não abrir este guia quando o app iniciar",
                                                    "No abrir esta guía al iniciar la aplicación"),
    "It opens again by itself only when it gets new content. The Guide button at the top always opens it.":
        ("Ele só volta a abrir sozinho quando tiver conteúdo novo. O botão Guia no topo sempre o abre.",
         "Solo vuelve a abrirse sola cuando tenga contenido nuevo. El botón Guía de arriba siempre la abre."),
    "Skip": ("Pular", "Omitir"),
    "Back": ("Voltar", "Atrás"),
    "Next": ("Próximo", "Siguiente"),
    "Start": ("Começar", "Empezar"),
    "read and check the workbook": ("ler e verificar a planilha", "leer y verificar la planilla"),
    "composite depth, age model": ("profundidade composta, modelo de idade", "profundidad compuesta, modelo de edad"),
    "blank the flagged positions": ("apagar as posições marcadas", "borrar las posiciones marcadas"),
    "tick the elements": ("marcar os elementos", "marcar los elementos"),
    "components and loadings": ("componentes e cargas", "componentes y cargas"),
    "write the run folder": ("gravar a pasta da rodada", "guardar la carpeta de la ejecución"),
    "plot any element or ratio": ("plotar qualquer elemento ou razão", "graficar cualquier elemento o cociente"),
    "two versions side by side": ("duas versões lado a lado", "dos versiones lado a lado"),
    "Explore one core, one step at a time": ("Explore um testemunho, uma etapa de cada vez",
                                             "Explore un testigo, un paso a la vez"),
    "Load the Avaatech workbook (preferably the output of LAM+ Core QC). Each step shows its result on this side before you move on; nothing is written until step 5.":
        ("Carregue a planilha da Avaatech (de preferência a saída do LAM+ Core QC). Cada etapa mostra o resultado "
         "deste lado antes de você seguir; nada é gravado até a etapa 5.",
         "Cargue la planilla de Avaatech (preferiblemente la salida de LAM+ Core QC). Cada paso muestra su resultado "
         "de este lado antes de seguir; no se guarda nada hasta el paso 5."),
    "read the file, check it, keep the raw data unchanged": ("ler o arquivo, verificá-lo, manter os dados brutos intactos",
                                                             "leer el archivo, verificarlo, mantener intactos los datos brutos"),
    "join the sections into a composite depth; optional age model":
        ("unir as seções numa profundidade composta; modelo de idade opcional",
         "unir las secciones en una profundidad compuesta; modelo de edad opcional"),
    "blank the flagged positions (QF2 and QF3 by default)": ("apagar as posições marcadas (QF2 e QF3 por padrão)",
                                                             "borrar las posiciones marcadas (QF2 y QF3 por defecto)"),
    "tick the elements and choose the voltage of each": ("marcar os elementos e escolher a voltagem de cada um",
                                                         "marcar los elementos y elegir el voltaje de cada uno"),
    "components, loadings; refine the pool and run again (pool v2, v3…)":
        ("componentes, cargas; refinar o pool e rodar de novo (pool v2, v3…)",
         "componentes, cargas; refinar el pool y ejecutar de nuevo (pool v2, v3…)"),
    "write everything to a new run folder": ("gravar tudo numa nova pasta de rodada",
                                             "guardar todo en una nueva carpeta de ejecución"),
    "plot any element, clr or ratio; never changes the pool": ("plotar qualquer elemento, clr ou razão; nunca muda o pool",
                                                               "graficar cualquier elemento, clr o cociente; nunca cambia el pool"),
    "put two pool versions side by side": ("colocar duas versões do pool lado a lado",
                                           "poner dos versiones del pool lado a lado"),

    # ------------------------------------------------------------------ steps and their help
    "Steps": ("Etapas", "Pasos"),
    "Step {a}": ("Etapa {a}", "Paso {a}"),
    "Load and check": ("Carregar e verificar", "Cargar y verificar"),
    "Depth and age": ("Profundidade e idade", "Profundidad y edad"),
    "QC masking": ("Máscara do QC", "Máscara del QC"),
    "Element pool": ("Pool de elementos", "Pool de elementos"),
    "CLR PCA": ("CLR PCA", "CLR PCA"),
    "Workbook and figures": ("Planilha e figuras", "Planilla y figuras"),
    "Manual exploration": ("Exploração manual", "Exploración manual"),
    "Compare versions": ("Comparar versões", "Comparar versiones"),
    "Read the workbook and check it. The data are never changed; problems are listed, not fixed.":
        ("Lê a planilha e a verifica. Os dados nunca são alterados; os problemas são listados, não corrigidos.",
         "Lee la planilla y la verifica. Los datos nunca se modifican; los problemas se listan, no se corrigen."),
    "Join the sections into one composite depth, set their order, and add an age model if you have one.":
        ("Une as seções numa profundidade composta, define a ordem delas e acrescenta um modelo de idade, se houver.",
         "Une las secciones en una profundidad compuesta, define su orden y agrega un modelo de edad si lo tiene."),
    "Blank the positions that LAM+ Core QC flagged. Rows are kept, so depths stay aligned.":
        ("Apaga as posições que o LAM+ Core QC marcou. As linhas são mantidas, então as profundidades continuam alinhadas.",
         "Borra las posiciones que LAM+ Core QC marcó. Las filas se mantienen, así que las profundidades siguen alineadas."),
    "Tick the elements of the PCA, in atomic-number order. Elements read at more than one voltage let you choose the voltage.":
        ("Marque os elementos da PCA, em ordem de número atômico. Elementos lidos em mais de uma voltagem permitem "
         "escolher a voltagem.",
         "Marque los elementos de la PCA, en orden de número atómico. Los elementos leídos en más de un voltaje "
         "permiten elegir el voltaje."),
    "Components that pass parallel analysis, loadings and scores. Go back to step 3 to refine the pool.":
        ("Componentes que passam na análise paralela, cargas e escores. Volte à etapa 3 para refinar o pool.",
         "Componentes que pasan el análisis paralelo, cargas y puntuaciones. Vuelva al paso 3 para refinar el pool."),
    "Write the workbook, every figure (PNG and SVG), the logs and notas.md to a new run folder.":
        ("Grava a planilha, todas as figuras (PNG e SVG), os registros e o notas.md numa nova pasta de rodada.",
         "Guarda la planilla, todas las figuras (PNG y SVG), los registros y notas.md en una nueva carpeta de ejecución."),
    "Plot any element, clr or ratio against depth or age. This never changes the pool.":
        ("Plote qualquer elemento, clr ou razão contra profundidade ou idade. Isso nunca muda o pool.",
         "Grafique cualquier elemento, clr o cociente contra profundidad o edad. Esto nunca cambia el pool."),
    "Put two versions side by side: different pools, or the same pool run with another PCA option, mask or age model. Each run of step 3 is a version.":
        ("Coloque duas versões lado a lado: pools diferentes, ou o mesmo pool rodado com outra opção de PCA, máscara "
         "ou modelo de idade. Cada rodada da etapa 3 é uma versão.",
         "Ponga dos versiones lado a lado: pools distintos, o el mismo pool con otra opción de PCA, máscara o modelo "
         "de edad. Cada ejecución del paso 3 es una versión."),
    "<b>Already run.</b> Its results are on the right (Figures, Tables). Your settings are kept below; running it again redoes the steps after it.":
        ("<b>Já rodada.</b> Os resultados estão à direita (Figuras, Tabelas). Suas escolhas estão mantidas abaixo; "
         "rodar de novo refaz as etapas seguintes.",
         "<b>Ya ejecutado.</b> Sus resultados están a la derecha (Figuras, Tablas). Sus opciones se mantienen abajo; "
         "ejecutarlo de nuevo rehace los pasos siguientes."),
    "Opens when there are two versions (run step 3 again with another pool or option)":
        ("Abre quando houver duas versões (rode a etapa 3 de novo com outro pool ou opção)",
         "Se abre cuando hay dos versiones (ejecute el paso 3 de nuevo con otro pool u opción)"),

    # ------------------------------------------------------------------ step 0
    "Avaatech workbook (LAM+ Core QC output, or RAW)": ("Planilha da Avaatech (saída do LAM+ Core QC, ou RAW)",
                                                        "Planilla de Avaatech (salida de LAM+ Core QC, o RAW)"),
    "RAW workbook with the replicates (optional, with a QC input)":
        ("Planilha RAW com as réplicas (opcional, com uma entrada do QC)",
         "Planilla RAW con las réplicas (opcional, con una entrada del QC)"),
    "Use file paths on this computer instead": ("Usar caminhos de arquivo deste computador",
                                                "Usar rutas de archivo de esta computadora"),
    "Workbook path": ("Caminho da planilha", "Ruta de la planilla"),
    "RAW workbook path (optional)": ("Caminho da planilha RAW (opcional)", "Ruta de la planilla RAW (opcional)"),
    "Core ID": ("ID do testemunho", "ID del testigo"),
    "e.g. DGL-1913": ("ex.: DGL-1913", "p. ej. DGL-1913"),
    "Choose a workbook (upload one, or give a path that exists).":
        ("Escolha uma planilha (envie uma, ou informe um caminho que exista).",
         "Elija una planilla (súbala, o indique una ruta que exista)."),

    # ------------------------------------------------------------------ step 1
    "Depth method": ("Método de profundidade", "Método de profundidad"),
    "Top and base of each section (default)": ("Topo e base de cada seção (padrão)",
                                               "Tope y base de cada sección (por defecto)"),
    "Each section starts at its top; when the base is known too, the scanner ruler is stretched or squeezed to fit exactly between top and base (corrects expansion or shortening of the section).":
        ("Cada seção começa no seu topo; quando a base também é conhecida, a régua do scanner é esticada ou "
         "comprimida para caber exatamente entre topo e base (corrige expansão ou encurtamento da seção).",
         "Cada sección empieza en su tope; cuando también se conoce la base, la regla del escáner se estira o "
         "comprime para caber exactamente entre tope y base (corrige la expansión o el acortamiento de la sección)."),
    "Top of each section only": ("Só o topo de cada seção", "Solo el tope de cada sección"),
    "Composite depth = top of the section + position on the ruler, with no stretching. Use it when the bases are not reliable.":
        ("Profundidade composta = topo da seção + posição na régua, sem esticar. Use quando as bases não são confiáveis.",
         "Profundidad compuesta = tope de la sección + posición en la regla, sin estirar. Úselo cuando las bases no son confiables."),
    "First measured point = top": ("Primeiro ponto medido = topo", "Primer punto medido = tope"),
    "The first point measured in each section is placed at its top, instead of the zero of the ruler.":
        ("O primeiro ponto medido em cada seção é colocado no topo, em vez do zero da régua.",
         "El primer punto medido en cada sección se coloca en su tope, en lugar del cero de la regla."),
    "Stack the sections end to end": ("Empilhar as seções uma após a outra", "Apilar las secciones una tras otra"),
    "No depths are known: the sections are placed one below the other in the core order of the table (each as long as its scan, or the nominal length below).":
        ("Nenhuma profundidade é conhecida: as seções são colocadas uma abaixo da outra na ordem da tabela (cada uma "
         "com o comprimento medido, ou o comprimento nominal abaixo).",
         "No se conoce ninguna profundidad: las secciones se colocan una debajo de otra en el orden de la tabla (cada "
         "una con su largo medido, o el largo nominal de abajo)."),
    "Sections": ("Seções", "Secciones"),
    "<b>Section order</b> (#1, #2…): order of the sections in the core, top first. Change a number, use the arrows below, or load a table.":
        ("<b>Ordem das seções</b> (#1, #2…): ordem das seções no testemunho, do topo para baixo. Mude um número, use "
         "as setas abaixo ou carregue uma tabela.",
         "<b>Orden de las secciones</b> (#1, #2…): orden de las secciones en el testigo, desde el tope. Cambie un "
         "número, use las flechas de abajo o cargue una tabla."),
    "<b>Measurement order</b>: order in which the sections were measured (their order in the workbook before the QC). It never changes.":
        ("<b>Ordem de medição</b>: ordem em que as seções foram medidas (a ordem na planilha antes do QC). Nunca muda.",
         "<b>Orden de medición</b>: orden en que se midieron las secciones (su orden en la planilla antes del QC). "
         "Nunca cambia."),
    "<b>Top</b> and <b>base</b> (mm) can be edited.": ("<b>Topo</b> e <b>base</b> (mm) podem ser editados.",
                                                      "<b>Tope</b> y <b>base</b> (mm) se pueden editar."),
    "<b>Measurement used</b>: a section measured more than once (e.g. rescanned after the QC) has every scan listed in Flags; choose latest, first or all.":
        ("<b>Medição usada</b>: uma seção medida mais de uma vez (ex.: medida de novo depois do QC) tem todas as "
         "medições listadas em Flags; escolha a última (latest), a primeira (first) ou todas (all).",
         "<b>Medición usada</b>: una sección medida más de una vez (p. ej. medida de nuevo después del QC) tiene todas "
         "las mediciones listadas en Flags; elija la última (latest), la primera (first) o todas (all)."),
    "Move section": ("Mover seção", "Mover sección"),
    "Move up one place": ("Subir uma posição", "Subir un lugar"),
    "Move down one place": ("Descer uma posição", "Bajar un lugar"),
    "To #": ("Para #", "A #"),
    "Move": ("Mover", "Mover"),
    "Move the section to a given section order": ("Mover a seção para uma posição da ordem",
                                                  "Mover la sección a una posición del orden"),
    "Section table template (CSV)": ("Modelo da tabela de seções (CSV)", "Plantilla de la tabla de secciones (CSV)"),
    "Edit it in Excel (Order = section order, Top_mm, Base_mm, Use) and load it back":
        ("Edite no Excel (Order = ordem das seções, Top_mm, Base_mm, Use) e carregue de volta",
         "Edítela en Excel (Order = orden de las secciones, Top_mm, Base_mm, Use) y cárguela de nuevo"),
    "Load a section table…": ("Carregar uma tabela de seções…", "Cargar una tabla de secciones…"),
    "CSV or XLSX with the columns of the template: Section and any of Order, Top_mm, Base_mm, Use (a Xelerate TD file also works).":
        ("CSV ou XLSX com as colunas do modelo: Section e qualquer uma de Order, Top_mm, Base_mm, Use (um arquivo TD "
         "do Xelerate também serve).",
         "CSV o XLSX con las columnas de la plantilla: Section y cualquiera de Order, Top_mm, Base_mm, Use (un archivo "
         "TD de Xelerate también sirve)."),
    "Section table": ("Tabela de seções", "Tabla de secciones"),
    "Section table loaded from {a}: {b} rows": ("Tabela de seções carregada de {a}: {b} linhas",
                                                "Tabla de secciones cargada de {a}: {b} filas"),
    "Could not read the section file: {a}": ("Não foi possível ler o arquivo de seções: {a}",
                                             "No se pudo leer el archivo de secciones: {a}"),
    "Only for a section measured more than once": ("Só para uma seção medida mais de uma vez",
                                                   "Solo para una sección medida más de una vez"),
    "Section edges (optional)": ("Bordas das seções (opcional)", "Bordes de las secciones (opcional)"),
    "Blank this much at each end of every section (cm)": ("Apagar isto em cada ponta de todas as seções (cm)",
                                                          "Borrar esto en cada extremo de todas las secciones (cm)"),
    "Only blanks the element values near the ends, where the sediment can be disturbed; depths do not move. Leave 0 when the tops and bases were already set to the good sediment.":
        ("Só apaga os valores dos elementos perto das pontas, onde o sedimento pode estar perturbado; as "
         "profundidades não mudam. Deixe 0 quando topos e bases já foram definidos no sedimento bom.",
         "Solo borra los valores de los elementos cerca de los extremos, donde el sedimento puede estar perturbado; "
         "las profundidades no cambian. Deje 0 cuando los topes y bases ya se definieron en el sedimento bueno."),
    "Nominal section length for stacking (mm; 0 = the scanned length)":
        ("Comprimento nominal da seção para empilhar (mm; 0 = comprimento medido)",
         "Largo nominal de la sección para apilar (mm; 0 = largo medido)"),
    "Build composite depth": ("Montar a profundidade composta", "Construir la profundidad compuesta"),
    "Build composite depth and apply the age model": ("Montar a profundidade composta e aplicar o modelo de idade",
                                                      "Construir la profundidad compuesta y aplicar el modelo de edad"),
    "Age model (optional)": ("Modelo de idade (opcional)", "Modelo de edad (opcional)"),
    "Age model file (CSV, TXT or XLSX)": ("Arquivo do modelo de idade (CSV, TXT ou XLSX)",
                                          "Archivo del modelo de edad (CSV, TXT o XLSX)"),
    "File format and templates": ("Formato do arquivo e modelos", "Formato del archivo y plantillas"),
    "Tie points template": ("Modelo de pontos de amarração", "Plantilla de puntos de anclaje"),
    "Ready model template": ("Modelo de modelo pronto", "Plantilla de modelo listo"),
    "Expected units: depth in cm and age in ka (uncertainty in ka too). Change them here if your file uses other units.":
        ("Unidades esperadas: profundidade em cm e idade em ka (incerteza também em ka). Mude aqui se o seu arquivo "
         "usa outras unidades.",
         "Unidades esperadas: profundidad en cm y edad en ka (incertidumbre también en ka). Cámbielas aquí si su "
         "archivo usa otras unidades."),
    "Depth unit in the file": ("Unidade de profundidade no arquivo", "Unidad de profundidad en el archivo"),
    "Age unit in the file": ("Unidade de idade no arquivo", "Unidad de edad en el archivo"),
    "Could not read the age model: {a}": ("Não foi possível ler o modelo de idade: {a}",
                                          "No se pudo leer el modelo de edad: {a}"),
    "tie points": ("pontos de amarração", "puntos de anclaje"),
    "a ready age model (median, lower, upper)": ("um modelo de idade pronto (mediana, inferior, superior)",
                                                 "un modelo de edad listo (mediana, inferior, superior)"),
    "Read as {a}: {b} rows, {c}-{d} cm.{e}": ("Lido como {a}: {b} linhas, {c}-{d} cm.{e}",
                                             "Leído como {a}: {b} filas, {c}-{d} cm.{e}"),
    "The uncertainty column is": ("A coluna de incerteza é", "La columna de incertidumbre es"),
    "Propagate the age uncertainty (Monte Carlo)": ("Propagar a incerteza da idade (Monte Carlo)",
                                                    "Propagar la incertidumbre de la edad (Monte Carlo)"),
    "Off: ages are exact, as in the file. On: each tie-point age is drawn 1000 times within its uncertainty.":
        ("Desligado: as idades são exatas, como no arquivo. Ligado: a idade de cada ponto de amarração é sorteada "
         "1000 vezes dentro da sua incerteza.",
         "Apagado: las edades son exactas, como en el archivo. Encendido: la edad de cada punto de anclaje se sortea "
         "1000 veces dentro de su incertidumbre."),
    "{a} tie points have no uncertainty. Give one (1σ, {b}) by type, or one value for all of them; 0 keeps them exact.":
        ("{a} pontos de amarração não têm incerteza. Informe uma (1σ, {b}) por tipo, ou um valor para todos; "
         "0 os mantém exatos.",
         "{a} puntos de anclaje no tienen incertidumbre. Indique una (1σ, {b}) por tipo, o un valor para todos; "
         "0 los mantiene exactos."),
    "Every other tie point without uncertainty: 1σ ({a})": ("Todos os outros pontos sem incerteza: 1σ ({a})",
                                                            "Todos los demás puntos sin incertidumbre: 1σ ({a})"),
    "Lower and upper in the file are the": ("Inferior e superior no arquivo são a", "Inferior y superior en el archivo son el"),
    "{a} range": ("faixa de {a}", "rango de {a}"),
    "How the age uncertainty is used": ("Como a incerteza da idade é usada", "Cómo se usa la incertidumbre de la edad"),
    "<b>Tie points without uncertainty</b>: the age is interpolated linearly between them, exactly as in your model. No range is shown, because nothing in the file says how uncertain they are.":
        ("<b>Pontos de amarração sem incerteza</b>: a idade é interpolada linearmente entre eles, exatamente como no "
         "seu modelo. Nenhuma faixa é mostrada, porque nada no arquivo diz quão incertos eles são.",
         "<b>Puntos de anclaje sin incertidumbre</b>: la edad se interpola linealmente entre ellos, exactamente como "
         "en su modelo. No se muestra ningún rango, porque nada en el archivo dice cuán inciertos son."),
    "<b>Tie points with uncertainty</b> (each with its own 1σ, e.g. 14C ±1 ka and LR04 ±4 ka, or a min-max range for biostratigraphy):":
        ("<b>Pontos de amarração com incerteza</b> (cada um com seu 1σ, ex.: 14C ±1 ka e LR04 ±4 ka, ou uma faixa "
         "mín-máx para bioestratigrafia):",
         "<b>Puntos de anclaje con incertidumbre</b> (cada uno con su 1σ, p. ej. 14C ±1 ka y LR04 ±4 ka, o un rango "
         "mín-máx para bioestratigrafía):"),
    "1000 sets of ages are drawn: normal within ±1σ, uniform within min-max, fixed when nothing is given;":
        ("1000 conjuntos de idades são sorteados: normal dentro de ±1σ, uniforme dentro de mín-máx, fixo quando "
         "nada é informado;",
         "se sortean 1000 conjuntos de edades: normal dentro de ±1σ, uniforme dentro de mín-máx, fijo cuando no se "
         "indica nada;"),
    "sets in which age does not increase with depth are rejected;":
        ("conjuntos em que a idade não aumenta com a profundidade são rejeitados;",
         "se rechazan los conjuntos en que la edad no aumenta con la profundidad;"),
    "each set is interpolated linearly (constant sedimentation rate between two tie points);":
        ("cada conjunto é interpolado linearmente (taxa de sedimentação constante entre dois pontos);",
         "cada conjunto se interpola linealmente (tasa de sedimentación constante entre dos puntos);"),
    "the spread gives the 68 % and 95 % age range at each depth;":
        ("a dispersão dá as faixas de idade de 68 % e 95 % em cada profundidade;",
         "la dispersión da los rangos de edad de 68 % y 95 % en cada profundidad;"),
    "on the age axis each curve is placed on 200 of these sets: the shading is the 95 % range of the curve.":
        ("no eixo de idade cada curva é colocada em 200 desses conjuntos: o sombreado é a faixa de 95 % da curva.",
         "en el eje de edad cada curva se coloca sobre 200 de esos conjuntos: el sombreado es el rango de 95 % de "
         "la curva."),
    "<b>A ready model</b> from other software (e.g. Bacon, undatable) is used as given: median and range interpolated, nothing recalculated.":
        ("<b>Um modelo pronto</b> de outro programa (ex.: Bacon, undatable) é usado como está: mediana e faixa "
         "interpoladas, nada é recalculado.",
         "<b>Un modelo listo</b> de otro programa (p. ej. Bacon, undatable) se usa tal cual: mediana y rango "
         "interpolados, no se recalcula nada."),
    "Preview": ("Prévia", "Vista previa"),
    "Type": ("Tipo", "Tipo"),
    "Tie points: columns depth, age; optional uncertainty (same unit as age; say if it is 1σ or 2σ), type (e.g. 14C, LR04, biostratigraphy) and min, max (an age range, used when there is no uncertainty). Ready model: columns depth, median (or age), lower, upper. A first row with names is recommended; without it, 2 columns are read as depth, age and 3 columns as depth, age, uncertainty.":
        ("Pontos de amarração: colunas depth, age; opcionais uncertainty (mesma unidade da idade; diga se é 1σ ou "
         "2σ), type (ex.: 14C, LR04, bioestratigrafia) e min, max (uma faixa de idade, usada quando não há "
         "incerteza). Modelo pronto: colunas depth, median (ou age), lower, upper. Recomenda-se uma primeira linha "
         "com os nomes; sem ela, 2 colunas são lidas como depth, age e 3 colunas como depth, age, uncertainty.",
         "Puntos de anclaje: columnas depth, age; opcionales uncertainty (misma unidad que la edad; indique si es 1σ "
         "o 2σ), type (p. ej. 14C, LR04, bioestratigrafía) y min, max (un rango de edad, usado cuando no hay "
         "incertidumbre). Modelo listo: columnas depth, median (o age), lower, upper. Se recomienda una primera "
         "fila con los nombres; sin ella, 2 columnas se leen como depth, age y 3 columnas como depth, age, "
         "uncertainty."),
    "Building the composite depth": ("Montando a profundidade composta", "Construyendo la profundidad compuesta"),
    "Section table and composite depth…": ("Tabela de seções e profundidade composta…",
                                           "Tabla de secciones y profundidad compuesta…"),
    "Age model: Monte Carlo draws of the tie-point ages…": ("Modelo de idade: sorteios de Monte Carlo das idades…",
                                                           "Modelo de edad: sorteos de Monte Carlo de las edades…"),

    # ------------------------------------------------------------------ step 2
    "Positions to blank": ("Posições a apagar", "Posiciones a borrar"),
    "QF2 and QF3 (default)": ("QF2 e QF3 (padrão)", "QF2 y QF3 (por defecto)"),
    "QF3 only": ("Só QF3", "Solo QF3"),
    "None": ("Nenhuma", "Ninguna"),
    "INDETERMINATE positions are kept and listed in the messages. Edge-trimmed positions, and the unused measurement of a section measured twice, are blanked too.":
        ("Posições INDETERMINATE são mantidas e listadas nas mensagens. Posições das bordas cortadas e a medição não "
         "usada de uma seção medida duas vezes também são apagadas.",
         "Las posiciones INDETERMINATE se mantienen y se listan en los mensajes. También se borran las posiciones de "
         "los bordes recortados y la medición no usada de una sección medida dos veces."),
    "RAW workbook: there are no quality flags, so nothing is masked except the section edges. Every output is marked NOT QC-CHECKED.":
        ("Planilha RAW: não há flags de qualidade, então nada é mascarado além das bordas das seções. Toda saída é "
         "marcada NOT QC-CHECKED.",
         "Planilla RAW: no hay flags de calidad, así que solo se enmascaran los bordes de las secciones. Toda salida "
         "se marca NOT QC-CHECKED."),
    "Apply mask": ("Aplicar a máscara", "Aplicar la máscara"),
    "Masking and checking the element lines": ("Mascarando e verificando as linhas dos elementos",
                                               "Enmascarando y verificando las líneas de los elementos"),
    "Masking the flagged positions…": ("Mascarando as posições marcadas…", "Enmascarando las posiciones marcadas…"),
    "Choosing the voltage of each element and checking quality…":
        ("Escolhendo a voltagem de cada elemento e verificando a qualidade…",
         "Eligiendo el voltaje de cada elemento y verificando la calidad…"),

    # ------------------------------------------------------------------ step 3
    "Suggested": ("Sugerido", "Sugerido"),
    "Clear": ("Limpar", "Limpiar"),
    "Include all reliable": ("Incluir todos os confiáveis", "Incluir todos los confiables"),
    "Include all": ("Incluir todos", "Incluir todos"),
    "LAM+ default: Good quality, not doubtful, not left out by the laboratory":
        ("Padrão do LAM+: qualidade Good, não duvidoso, não excluído pelo laboratório",
         "Por defecto del LAM+: calidad Good, no dudoso, no excluido por el laboratorio"),
    "First exploratory PCA: every element that is not doubtful, not left out by the laboratory (Na, Mg, Cl, Co, Cu) and not Reject":
        ("Primeira PCA exploratória: todo elemento que não é duvidoso, não foi excluído pelo laboratório (Na, Mg, "
         "Cl, Co, Cu) e não é Reject",
         "Primera PCA exploratoria: todo elemento que no es dudoso, no fue excluido por el laboratorio (Na, Mg, Cl, "
         "Co, Cu) y no es Reject"),
    "Every element measured in the sediment, whatever its quality":
        ("Todo elemento medido no sedimento, qualquer que seja a qualidade",
         "Todo elemento medido en el sedimento, cualquiera que sea su calidad"),
    "ticked": ("marcados", "marcados"),
    "low loading in the last PCA": ("carga baixa na última PCA", "carga baja en la última PCA"),
    "{c} of {d} ticked": ("{c} de {d} marcados", "{c} de {d} marcados"),
    "PCA options": ("Opções da PCA", "Opciones de la PCA"),
    "Zeros and negative counts": ("Zeros e contagens negativas", "Ceros y cuentas negativas"),
    "leave the position out (default)": ("deixar a posição de fora (padrão)", "dejar la posición fuera (por defecto)"),
    "half the smallest positive count": ("metade da menor contagem positiva", "la mitad de la menor cuenta positiva"),
    "PCA on the": ("PCA sobre a", "PCA sobre la"),
    "correlation of the clr values (default)": ("correlação dos valores clr (padrão)",
                                                "correlación de los valores clr (por defecto)"),
    "covariance of the clr values": ("covariância dos valores clr", "covarianza de los valores clr"),
    "clr scaled by replicate precision": ("clr escalado pela precisão das réplicas",
                                          "clr escalado por la precisión de las réplicas"),
    "Correlation (clr standardized): every element weighs the same, so the PCA shows how elements co-vary whatever their range; parallel analysis is designed for it. Covariance (clr only centred, the classic log-ratio PCA of Aitchison, 1983): elements that vary more weigh more; in marine cores the carbonate-dilution element (Ca) can take almost all the variance.":
        ("Correlação (clr padronizado): todo elemento pesa igual, então a PCA mostra como os elementos variam juntos "
         "qualquer que seja a amplitude; a análise paralela foi feita para ela. Covariância (clr só centrado, a PCA "
         "de log-razões clássica de Aitchison, 1983): elementos que variam mais pesam mais; em testemunhos marinhos "
         "o elemento da diluição por carbonato (Ca) pode ficar com quase toda a variância.",
         "Correlación (clr estandarizado): todo elemento pesa lo mismo, así la PCA muestra cómo covarían los "
         "elementos sea cual sea su rango; el análisis paralelo está pensado para ella. Covarianza (clr solo "
         "centrado, la PCA de log-cocientes clásica de Aitchison, 1983): los elementos que varían más pesan más; en "
         "testigos marinos el elemento de dilución por carbonato (Ca) puede llevarse casi toda la varianza."),
    "Colour of the points in the biplot": ("Cor dos pontos no biplot", "Color de los puntos en el biplot"),
    "depth (default)": ("profundidade (padrão)", "profundidad (por defecto)"),
    "age": ("idade", "edad"),
    "no colour": ("sem cor", "sin color"),
    "Only the colour of the points: depth and age never enter the PCA":
        ("Só a cor dos pontos: profundidade e idade nunca entram na PCA",
         "Solo el color de los puntos: la profundidad y la edad nunca entran en la PCA"),
    "Run CLR PCA · pool v{a}": ("Rodar CLR PCA · pool v{a}", "Ejecutar CLR PCA · pool v{a}"),
    "Tick at least 3 elements": ("Marque pelo menos 3 elementos", "Marque al menos 3 elementos"),
    "Voltage of {a}": ("Voltagem de {a}", "Voltaje de {a}"),
    "Good": ("Good", "Good"),
    "Marginal": ("Marginal", "Marginal"),
    "Reject": ("Reject", "Reject"),
    "doubtful": ("duvidoso", "dudoso"),
    "lab default: out": ("padrão do lab: fora", "por defecto del lab: fuera"),
    "low quality": ("baixa qualidade", "baja calidad"),
    "low loading": ("carga baixa", "carga baja"),
    "instrument line": ("linha do instrumento", "línea del instrumento"),
    "overlapped line": ("linha sobreposta", "línea superpuesta"),
    "no error": ("sem erro", "sin error"),
    "median counting error": ("erro de contagem mediano", "error de conteo mediano"),
    "CLR and PCA": ("CLR e PCA", "CLR y PCA"),
    "CLR of the pool…": ("CLR do pool…", "CLR del pool…"),
    "PCA with parallel analysis (200 permutations)…": ("PCA com análise paralela (200 permutações)…",
                                                       "PCA con análisis paralelo (200 permutaciones)…"),

    # ------------------------------------------------------------------ step 4
    "CLR PCA · pool v{a}": ("CLR PCA · pool v{a}", "CLR PCA · pool v{a}"),
    "Run the PCA in step 3 first.": ("Rode a PCA na etapa 3 primeiro.", "Ejecute primero la PCA en el paso 3."),
    "{a} components pass parallel analysis ({b} elements):": ("{a} componentes passam na análise paralela ({b} elementos):",
                                                             "{a} componentes pasan el análisis paralelo ({b} elementos):"),
    "PC1-PC{a} together": ("PC1-PC{a} juntos", "PC1-PC{a} juntos"),
    "positions in the PCA": ("posições na PCA", "posiciones en la PCA"),
    "Untick the low-loading elements and refine": ("Desmarcar os elementos de carga baixa e refinar",
                                                   "Desmarcar los elementos de carga baja y refinar"),
    "Refine pool": ("Refinar o pool", "Refinar el pool"),
    "Write workbook": ("Gravar a planilha", "Guardar la planilla"),
    "Horizontal axis": ("Eixo horizontal", "Eje horizontal"),
    "Vertical axis": ("Eixo vertical", "Eje vertical"),
    "Only the components that pass parallel analysis (at least PC1 and PC2).":
        ("Só os componentes que passam na análise paralela (pelo menos PC1 e PC2).",
         "Solo los componentes que pasan el análisis paralelo (al menos PC1 y PC2)."),

    # ------------------------------------------------------------------ step 5
    "Output folder": ("Pasta de saída", "Carpeta de salida"),
    "Browse for a folder…": ("Procurar uma pasta…", "Buscar una carpeta…"),
    "Opens the folder dialog of this computer": ("Abre a janela de pastas deste computador",
                                                 "Abre la ventana de carpetas de esta computadora"),
    "Use the last folder": ("Usar a última pasta", "Usar la última carpeta"),
    "A new session or another core starts from the default folder; the folder you choose is kept for the next versions of this session.":
        ("Uma nova sessão ou outro testemunho começa pela pasta padrão; a pasta que você escolher fica para as "
         "próximas versões desta sessão.",
         "Una nueva sesión u otro testigo empieza por la carpeta por defecto; la carpeta que elija se mantiene para "
         "las siguientes versiones de esta sesión."),
    "Folders inside it": ("Pastas dentro dela", "Carpetas dentro de ella"),
    "A folder for the core, then one per run (default)": ("Uma pasta para o testemunho, depois uma por rodada (padrão)",
                                                          "Una carpeta para el testigo, luego una por ejecución (por defecto)"),
    "One folder per run, directly in the output folder": ("Uma pasta por rodada, direto na pasta de saída",
                                                          "Una carpeta por ejecución, directamente en la carpeta de salida"),
    "<b>Will be written to</b><br><code style=\"word-break:break-all\">{a}</code><br>{b} figures (PNG and SVG) in <code>figures</code>, the workbook{c}, the activity log, the issues, session.json and notas.md. Each click makes a new run folder.":
        ("<b>Será gravado em</b><br><code style=\"word-break:break-all\">{a}</code><br>{b} figuras (PNG e SVG) em "
         "<code>figures</code>, a planilha{c}, o registro de atividades, os problemas, session.json e notas.md. Cada "
         "clique cria uma nova pasta de rodada.",
         "<b>Se guardará en</b><br><code style=\"word-break:break-all\">{a}</code><br>{b} figuras (PNG y SVG) en "
         "<code>figures</code>, la planilla{c}, el registro de actividad, los problemas, session.json y notas.md. "
         "Cada clic crea una nueva carpeta de ejecución."),
    ", the age-model workbook": (", a planilha do modelo de idade", ", la planilla del modelo de edad"),
    "What to write": ("O que gravar", "Qué guardar"),
    "Workbook and every figure (PNG and SVG)": ("Planilha e todas as figuras (PNG e SVG)",
                                                "Planilla y todas las figuras (PNG y SVG)"),
    "Workbook only (faster; figures can be downloaded one by one)":
        ("Só a planilha (mais rápido; as figuras podem ser baixadas uma a uma)",
         "Solo la planilla (más rápido; las figuras se pueden descargar una a una)"),
    "Saving is not needed to go on: steps 3 and 6 stay open.": ("Não é preciso gravar para seguir: as etapas 3 e 6 continuam abertas.",
                                                                "No hace falta guardar para seguir: los pasos 3 y 6 siguen abiertos."),
    "Write pool v{a}": ("Gravar o pool v{a}", "Guardar el pool v{a}"),
    "Open the folder": ("Abrir a pasta", "Abrir la carpeta"),
    "Choose an output folder.": ("Escolha uma pasta de saída.", "Elija una carpeta de salida."),
    "Results are never written inside C:\\AI-Python-source: choose another folder.":
        ("Nenhum resultado é gravado dentro de C:\\AI-Python-source: escolha outra pasta.",
         "Ningún resultado se guarda dentro de C:\\AI-Python-source: elija otra carpeta."),
    "The folder dialog is not available here ({a}); type the folder instead.":
        ("A janela de pastas não está disponível aqui ({a}); digite a pasta.",
         "La ventana de carpetas no está disponible aquí ({a}); escriba la carpeta."),
    "Open it by hand: {a}": ("Abra manualmente: {a}", "Ábrala a mano: {a}"),
    "Writing the workbook{a}": ("Gravando a planilha{a}", "Guardando la planilla{a}"),
    " and the figures": (" e as figuras", " y las figuras"),
    "Figure {a} of {b}: {c}…": ("Figura {a} de {b}: {c}…", "Figura {a} de {b}: {c}…"),
    "Figure {a} of {b} (the others in parallel): {c}…":
        ("Figura {a} de {b} (as outras em paralelo): {c}…", "Figura {a} de {b} (las otras en paralelo): {c}…"),
    "Writing the workbook and drawing the figures…": ("Gravando a planilha e desenhando as figuras…",
                                                      "Guardando la planilla y dibujando las figuras…"),
    "Finishing the figures drawn in parallel…": ("Concluindo as figuras desenhadas em paralelo…",
                                                 "Terminando las figuras dibujadas en paralelo…"),
    "Finishing the workbook…": ("Concluindo a planilha…", "Terminando la planilla…"),
    "pool v{a}: {b}": ("pool v{a}: {b}", "pool v{a}: {b}"),
    "No element has this voltage as its default; it can be picked on the card of an element read here too.":
        ("Nenhum elemento tem esta voltagem como padrão; ela pode ser escolhida no cartão de um elemento lido aqui também.",
         "Ningún elemento tiene este voltaje como predeterminado; puede elegirse en la tarjeta de un elemento leído aquí también."),

    # ------------------------------------------------------------------ step 6
    "Plot": ("Plotar", "Graficar"),
    "Counts": ("Contagens", "Cuentas"),
    "Ratios": ("Razões", "Cocientes"),
    "Counts of any element measured, at the voltage it is read. Choose the elements in the periodic table on the right.":
        ("Contagens de qualquer elemento medido, na voltagem em que é lido. Escolha os elementos na tabela periódica "
         "à direita.",
         "Cuentas de cualquier elemento medido, en el voltaje en que se lee. Elija los elementos en la tabla "
         "periódica de la derecha."),
    "clr of the elements of pool v{a}. Choose them in the periodic table on the right.":
        ("clr dos elementos do pool v{a}. Escolha-os na tabela periódica à direita.",
         "clr de los elementos del pool v{a}. Elíjalos en la tabla periódica de la derecha."),
    "Numerator": ("Numerador", "Numerador"),
    "Denominator": ("Denominador", "Denominador"),
    "Add": ("Adicionar", "Agregar"),
    "Add this ratio": ("Adicionar esta razão", "Agregar esta razón"),
    "Video": ("Vídeo", "Video"),
    "Video tutorial": ("Vídeo-tutorial", "Video tutorial"),
    "Video tutorial (about 4 minutes) in the language of the screen":
        ("Vídeo-tutorial (cerca de 4 minutos) no idioma da tela", "Video tutorial (unos 4 minutos) en el idioma de la pantalla"),
    "There is no Spanish version yet: the English video is shown.":
        ("Ainda não há versão em espanhol: é mostrado o vídeo em inglês.",
         "Todavía no hay versión en español: se muestra el video en inglés."),
    "The same video is in the tutorials folder of the app: {a}":
        ("O mesmo vídeo está na pasta tutorials do app: {a}", "El mismo video está en la carpeta tutorials de la app: {a}"),
    "Video not found: {a}. Download the app again or copy the tutorials folder next to the src folder.":
        ("Vídeo não encontrado: {a}. Baixe o app de novo ou copie a pasta tutorials ao lado da pasta src.",
         "Video no encontrado: {a}. Descargue la app de nuevo o copie la carpeta tutorials junto a la carpeta src."),
    "Guide opens this tour again; Video plays the video tutorial in the language of the screen.":
        ("Guia abre este tour de novo; Vídeo mostra o vídeo-tutorial no idioma da tela.",
         "Guía abre este tour de nuevo; Video muestra el video tutorial en el idioma de la pantalla."),
    "Ratios (ln)": ("Razões (ln)", "Cocientes (ln)"),
    "Position": ("Posição", "Posición"),
    "Depth": ("Profundidade", "Profundidad"),
    "Age": ("Idade", "Edad"),
    "Invert axes": ("Inverter eixos", "Invertir ejes"),
    "Position along the horizontal axis, panels stacked": ("Posição no eixo horizontal, painéis empilhados",
                                                           "Posición en el eje horizontal, paneles apilados"),
    "Depth (or age) along the horizontal axis, panels stacked": ("Profundidade (ou idade) no eixo horizontal, painéis empilhados",
                                                                 "Profundidad (o edad) en el eje horizontal, paneles apilados"),
    "Running median (points)": ("Mediana móvel (pontos)", "Mediana móvil (puntos)"),
    "filled = plotted · outline = click to add · grey = not measured":
        ("cheio = plotado · contorno = clique para adicionar · cinza = não medido",
         "lleno = graficado · contorno = clic para agregar · gris = no medido"),
    "Choose at least one series.": ("Escolha pelo menos uma série.", "Elija al menos una serie."),
    "Plots use pool v{a}; nothing here changes the pool or the files already written. Download what you need under the figure.":
        ("Os gráficos usam o pool v{a}; nada aqui muda o pool nem os arquivos já gravados. Baixe o que precisar "
         "embaixo da figura.",
         "Los gráficos usan el pool v{a}; nada aquí cambia el pool ni los archivos ya guardados. Descargue lo que "
         "necesite debajo de la figura."),

    # ------------------------------------------------------------------ step 7
    "Version A": ("Versão A", "Versión A"),
    "Version B": ("Versão B", "Versión B"),
    "pool v{a}": ("pool v{a}", "pool v{a}"),
    "Compare": ("Comparar", "Comparar"),
    "Show all": ("Mostrar tudo", "Mostrar todo"),
    "PCA: variance, loadings, scores against depth": ("PCA: variância, cargas, escores × profundidade",
                                                      "PCA: varianza, cargas, puntuaciones × profundidad"),
    "Loadings and their difference (heat map)": ("Cargas e a diferença entre elas (mapa de calor)",
                                                 "Cargas y su diferencia (mapa de calor)"),
    "clr of the elements in both pools": ("clr dos elementos dos dois pools", "clr de los elementos de ambos pools"),
    "Age models and PC1 on each age axis": ("Modelos de idade e PC1 no eixo de idade de cada um",
                                            "Modelos de edad y PC1 en el eje de edad de cada uno"),
    "Age models: neither version has one.": ("Modelos de idade: nenhuma versão tem.",
                                             "Modelos de edad: ninguna versión tiene."),
    "Age models: both versions use the same one, so there is nothing to compare.":
        ("Modelos de idade: as duas versões usam o mesmo, então não há o que comparar.",
         "Modelos de edad: ambas versiones usan el mismo, así que no hay nada que comparar."),
    "Both versions must come from this session. To compare different PCA options on the same pool, run step 3 again with only that option changed.":
        ("As duas versões precisam ser desta sessão. Para comparar opções de PCA diferentes no mesmo pool, rode a "
         "etapa 3 de novo mudando só essa opção.",
         "Ambas versiones deben ser de esta sesión. Para comparar opciones de PCA distintas en el mismo pool, ejecute "
         "el paso 3 de nuevo cambiando solo esa opción."),
    "Save this comparison": ("Gravar esta comparação", "Guardar esta comparación"),
    "Writes the figures (PNG, SVG) and the tables (XLSX) to a new folder next to the run folders":
        ("Grava as figuras (PNG, SVG) e as tabelas (XLSX) numa nova pasta ao lado das pastas das rodadas",
         "Guarda las figuras (PNG, SVG) y las tablas (XLSX) en una nueva carpeta junto a las carpetas de ejecución"),
    "Choose two different versions on the left.": ("Escolha duas versões diferentes à esquerda.",
                                                   "Elija dos versiones distintas a la izquierda."),
    "What differs between the two versions": ("O que muda entre as duas versões", "Qué cambia entre las dos versiones"),
    "Setting": ("Configuração", "Configuración"),
    "changed": ("mudou", "cambió"),
    "Comparison saved in {a}": ("Comparação gravada em {a}", "Comparación guardada en {a}"),
    "Could not save the comparison: {a}": ("Não foi possível gravar a comparação: {a}",
                                           "No se pudo guardar la comparación: {a}"),
    "Results are never written inside C:\\AI-Python-source: choose another folder in step 5.":
        ("Nenhum resultado é gravado dentro de C:\\AI-Python-source: escolha outra pasta na etapa 5.",
         "Ningún resultado se guarda dentro de C:\\AI-Python-source: elija otra carpeta en el paso 5."),
    "only in A": ("só em A", "solo en A"),
    "only in B": ("só em B", "solo en B"),
    "voltage changed": ("voltagem mudou", "voltaje cambió"),
    "Change": ("Mudança", "Cambio"),
    "Comparing <b>pool v{a}</b> with <b>pool v{b}</b>. What differs: {c}.":
        ("Comparando o <b>pool v{a}</b> com o <b>pool v{b}</b>. O que muda: {c}.",
         "Comparando el <b>pool v{a}</b> con el <b>pool v{b}</b>. Qué cambia: {c}."),
    "nothing in the settings": ("nada nas configurações", "nada en la configuración"),
    "Signs of a PC can flip from one run to another: version B is aligned with A where it is drawn. Nothing here changes a version.":
        ("O sinal de uma PC pode inverter de uma rodada para outra: a versão B é alinhada com a A onde é desenhada. "
         "Nada aqui muda uma versão.",
         "El signo de una PC puede invertirse de una ejecución a otra: la versión B se alinea con la A donde se "
         "dibuja. Nada aquí cambia una versión."),
    "Choose what to compare on the left; save the comparison to a folder if you want it with the run files.":
        ("Escolha à esquerda o que comparar; grave a comparação numa pasta se quiser guardá-la com os arquivos das "
         "rodadas.",
         "Elija a la izquierda qué comparar; guarde la comparación en una carpeta si la quiere con los archivos de "
         "las ejecuciones."),

    # ------------------------------------------------------------------ settings names and values
    "Pool": ("Pool", "Pool"),
    "Elements": ("Elementos", "Elementos"),
    "elements": ("elementos", "elementos"),
    "Voltages changed by the user": ("Voltagens trocadas pelo usuário", "Voltajes cambiados por el usuario"),
    "PCA scaling": ("Escala da PCA", "Escala de la PCA"),
    "Zeros and negatives": ("Zeros e negativos", "Ceros y negativos"),
    "QC mask": ("Máscara do QC", "Máscara del QC"),
    "Depth method": ("Método de profundidade", "Método de profundidad"),
    "Section edges (cm)": ("Bordas das seções (cm)", "Bordes de las secciones (cm)"),
    "Positions in the PCA": ("Posições na PCA", "Posiciones en la PCA"),
    "correlation": ("correlação", "correlación"),
    "covariance": ("covariância", "covarianza"),
    "replicate": ("réplicas", "réplicas"),
    "none": ("nenhuma", "ninguna"),
    "drop": ("deixar de fora", "dejar fuera"),
    "half_min": ("metade do mínimo", "mitad del mínimo"),
    "no age model": ("sem modelo de idade", "sin modelo de edad"),
    "PCs": ("PCs", "PCs"),
    "Value": ("Valor", "Valor"),

    # ------------------------------------------------------------------ messages
    "Start here": ("Comece aqui", "Empiece aquí"),
    "Stopped": ("Parado", "Detenido"),
    "Saved": ("Gravado", "Guardado"),
    "Messages · {a}": ("Mensagens · {a}", "Mensajes · {a}"),
    "Wide view": ("Visão ampla", "Vista amplia"),
    "Hide the steps so the results use the whole width": ("Esconde as etapas para os resultados usarem toda a largura",
                                                          "Oculta los pasos para que los resultados usen todo el ancho"),
    "{a} more messages": ("mais {a} mensagens", "{a} mensajes más"),
    "Load an Avaatech workbook in <b>step 0</b>: the output of LAM+ Core QC, or the RAW export.":
        ("Carregue uma planilha da Avaatech na <b>etapa 0</b>: a saída do LAM+ Core QC, ou a exportação RAW.",
         "Cargue una planilla de Avaatech en el <b>paso 0</b>: la salida de LAM+ Core QC, o la exportación RAW."),
    "A blocking problem stops the analysis: {a}": ("Um problema impeditivo para a análise: {a}",
                                                   "Un problema bloqueante detiene el análisis: {a}"),
    "Read <b>{a}</b>: {b} voltages, {c} workbook.": ("Lido <b>{a}</b>: {b} voltagens, planilha {c}.",
                                                     "Leído <b>{a}</b>: {b} voltajes, planilla {c}."),
    "Data check: {a} item(s) to look at (Tables › Input and diagnosis › Data check). Nothing was changed in the data.":
        ("Verificação dos dados: {a} item(ns) para olhar (Tabelas › Entrada e diagnóstico › Verificação dos dados). "
         "Nada foi alterado nos dados.",
         "Verificación de los datos: {a} punto(s) para revisar (Tablas › Entrada y diagnóstico › Verificación de "
         "los datos). No se cambió nada en los datos."),
    "Data check: no problem found.": ("Verificação dos dados: nenhum problema.",
                                      "Verificación de los datos: ningún problema."),
    "Next: <b>step 1</b>, composite depth and age model.": ("Próximo: <b>etapa 1</b>, profundidade composta e modelo de idade.",
                                                            "Siguiente: <b>paso 1</b>, profundidad compuesta y modelo de edad."),
    "{a} sections joined by <b>{b}</b>; {c} place(s) where the depth does not increase.":
        ("{a} seções unidas por <b>{b}</b>; {c} ponto(s) onde a profundidade não aumenta.",
         "{a} secciones unidas por <b>{b}</b>; {c} lugar(es) donde la profundidad no aumenta."),
    "{a} sections flagged: {b} resolved, {c} not resolved (Tables › Sections: yellow resolved, red not resolved).":
        ("{a} seções com flag: {b} resolvidas, {c} não resolvidas (Tabelas › Seções: amarelo resolvida, vermelho "
         "não resolvida).",
         "{a} secciones con flag: {b} resueltas, {c} no resueltas (Tablas › Secciones: amarillo resuelta, rojo no "
         "resuelta)."),
    "Age model: {a}": ("Modelo de idade: {a}", "Modelo de edad: {a}"),
    "Next: <b>step 2</b>, mask the positions flagged by the QC.": ("Próximo: <b>etapa 2</b>, mascarar as posições marcadas pelo QC.",
                                                                    "Siguiente: <b>paso 2</b>, enmascarar las posiciones marcadas por el QC."),
    "Masked: {a}; {b} positions blanked (rows kept).": ("Mascarado: {a}; {b} posições apagadas (linhas mantidas).",
                                                        "Enmascarado: {a}; {b} posiciones borradas (filas mantenidas)."),
    "<b>Never in a pool</b> (instrument and overlapped lines): {a}":
        ("<b>Nunca num pool</b> (linhas do instrumento e sobrepostas): {a}",
         "<b>Nunca en un pool</b> (líneas del instrumento y superpuestas): {a}"),
    "Left out of the LAM+ default pool (tick them to add them back): {a}":
        ("Fora do pool padrão do LAM+ (marque para incluí-los de volta): {a}",
         "Fuera del pool por defecto del LAM+ (márquelos para volver a incluirlos): {a}"),
    "Doubtful lines: {a}": ("Linhas duvidosas: {a}", "Líneas dudosas: {a}"),
    "Method limits: {a}": ("Limites do método: {a}", "Límites del método: {a}"),
    "Tick the elements and press <b>Run CLR PCA</b>.": ("Marque os elementos e aperte <b>Rodar CLR PCA</b>.",
                                                        "Marque los elementos y presione <b>Ejecutar CLR PCA</b>."),
    "<b>Pool v{a}</b> ({b} elements, {c} positions): {d} components pass parallel analysis: {e}.":
        ("<b>Pool v{a}</b> ({b} elementos, {c} posições): {d} componentes passam na análise paralela: {e}.",
         "<b>Pool v{a}</b> ({b} elementos, {c} posiciones): {d} componentes pasan el análisis paralelo: {e}."),
    "Low loading on every significant PC (communality &lt; 0.3): <b>{a}</b>. Removing them is a suggestion, not a rule.":
        ("Carga baixa em todas as PCs significativas (comunalidade &lt; 0,3): <b>{a}</b>. Retirá-los é uma sugestão, "
         "não uma regra.",
         "Carga baja en todas las PC significativas (comunalidad &lt; 0,3): <b>{a}</b>. Quitarlos es una sugerencia, "
         "no una regla."),
    "Pool versions: {a}. Compare them in step 7, Compare versions.":
        ("Versões do pool: {a}. Compare-as na etapa 7, Comparar versões.",
         "Versiones del pool: {a}. Compárelas en el paso 7, Comparar versiones."),
    "Next: refine the pool and run again, or write the workbook (buttons at the bottom left). Steps 5 and 6 can be opened without saving.":
        ("Próximo: refine o pool e rode de novo, ou grave a planilha (botões embaixo à esquerda). As etapas 5 e 6 "
         "podem ser abertas sem gravar.",
         "Siguiente: refine el pool y ejecute de nuevo, o guarde la planilla (botones abajo a la izquierda). Los "
         "pasos 5 y 6 se pueden abrir sin guardar."),
    "Pool v{a} saved in <code>{b}</code>.": ("Pool v{a} gravado em <code>{b}</code>.", "Pool v{a} guardado en <code>{b}</code>."),
    "Next: look at any element, clr or ratio in <b>step 6 Manual exploration</b> (nothing changes), or go back to <b>step 3</b> for a new pool selection (it becomes pool v{a}).":
        ("Próximo: veja qualquer elemento, clr ou razão na <b>etapa 6 Exploração manual</b> (nada muda), ou volte à "
         "<b>etapa 3</b> para uma nova seleção do pool (ela vira o pool v{a}).",
         "Siguiente: vea cualquier elemento, clr o cociente en el <b>paso 6 Exploración manual</b> (nada cambia), o "
         "vuelva al <b>paso 3</b> para una nueva selección del pool (será el pool v{a})."),
    "Choose the output folder and write pool v{a}.": ("Escolha a pasta de saída e grave o pool v{a}.",
                                                      "Elija la carpeta de salida y guarde el pool v{a}."),
    "New pool selection": ("Nova seleção do pool", "Nueva selección del pool"),

    # ------------------------------------------------------------------ right pane
    "Overview": ("Visão geral", "Resumen"),
    "Figures": ("Figuras", "Figuras"),
    "Tables": ("Tabelas", "Tablas"),
    "Log": ("Registro", "Registro"),
    "Exploration": ("Exploração", "Exploración"),
    "Comparison": ("Comparação", "Comparación"),
    "Quality check · LAM+ Core QC": ("Controle de qualidade · LAM+ Core QC", "Control de calidad · LAM+ Core QC"),
    "Input file": ("Arquivo de entrada", "Archivo de entrada"),
    "MD5 (fingerprint of the file content: proves which file was used)":
        ("MD5 (impressão digital do conteúdo: prova qual arquivo foi usado)",
         "MD5 (huella del contenido del archivo: prueba qué archivo se usó)"),
    "Replicates": ("Réplicas", "Réplicas"),
    "from the input file": ("do arquivo de entrada", "del archivo de entrada"),
    "Status": ("Status", "Estado"),
    "RAW workbook: not QC-checked.": ("Planilha RAW: sem controle do QC.", "Planilla RAW: sin control del QC."),
    "Core Explorer · pool v{a}": ("Core Explorer · pool v{a}", "Core Explorer · pool v{a}"),
    "voltages": ("voltagens", "voltajes"),
    "Pool v{a}": ("Pool v{a}", "Pool v{a}"),
    "Suggested pool (not run yet)": ("Pool sugerido (ainda não rodado)", "Pool sugerido (aún no ejecutado)"),
    "{a} · filled = in the pool (colour = voltage read) · grey = left out":
        ("{a} · cheio = no pool (cor = voltagem lida) · cinza = de fora",
         "{a} · lleno = en el pool (color = voltaje leído) · gris = fuera"),
    "Visual summary (Figure 0.1)": ("Resumo visual (Figura 0.1)", "Resumen visual (Figura 0.1)"),
    "Attention ({a})": ("Atenção ({a})", "Atención ({a})"),
    "Nothing.": ("Nada.", "Nada."),
    "Drawing…": ("Desenhando…", "Dibujando…"),
    "Drawing {a}…": ("Desenhando {a}…", "Dibujando {a}…"),
    "Figures appear here from step 1 on.": ("As figuras aparecem aqui a partir da etapa 1.",
                                            "Las figuras aparecen aquí a partir del paso 1."),
    "Figure (grouped by subject)": ("Figura (agrupada por assunto)", "Figura (agrupada por tema)"),
    "Workbook sheet: {a}. Every figure is written in step 5. Click the image corner to see it full screen.":
        ("Aba da planilha: {a}. Todas as figuras são gravadas na etapa 5. Clique no canto da imagem para vê-la em "
         "tela cheia.",
         "Hoja de la planilla: {a}. Todas las figuras se guardan en el paso 5. Haga clic en la esquina de la imagen "
         "para verla a pantalla completa."),
    "Tables appear here after step 0.": ("As tabelas aparecem aqui depois da etapa 0.",
                                         "Las tablas aparecen aquí después del paso 0."),
    "Category": ("Categoria", "Categoría"),
    "Table": ("Tabela", "Tabla"),
    "Pool version shown": ("Versão do pool mostrada", "Versión del pool mostrada"),
    "Input and diagnosis": ("Entrada e diagnóstico", "Entrada y diagnóstico"),
    "Age model": ("Modelo de idade", "Modelo de edad"),
    "Pool versions": ("Versões do pool", "Versiones del pool"),
    "PCA": ("PCA", "PCA"),
    "Data check": ("Verificação dos dados", "Verificación de los datos"),
    "Voltages": ("Voltagens", "Voltajes"),
    "Tie points": ("Pontos de amarração", "Puntos de anclaje"),
    "Every 0.5 cm": ("A cada 0,5 cm", "Cada 0,5 cm"),
    "At XRF resolution": ("Na resolução do XRF", "En la resolución del XRF"),
    "Elements of the version": ("Elementos da versão", "Elementos de la versión"),
    "Settings of the version": ("Configurações da versão", "Configuración de la versión"),
    "Variance": ("Variância", "Varianza"),
    "Loadings": ("Cargas", "Cargas"),
    "Scores (depth and age)": ("Escores (profundidade e idade)", "Puntuaciones (profundidad y edad)"),
    "How many: the number of rows (positions) concerned by each line; for section names, the number of different names.":
        ("Quantos: número de linhas (posições) a que cada item se refere; para nomes de seção, o número de nomes "
         "diferentes.",
         "Cuántos: número de filas (posiciones) a las que se refiere cada línea; para los nombres de sección, el "
         "número de nombres distintos."),
    "Yellow: flagged and resolved. Red: flagged, not resolved.": ("Amarelo: com flag e resolvida. Vermelho: com flag, não resolvida.",
                                                                  "Amarillo: con flag y resuelta. Rojo: con flag, no resuelta."),
    "Each element starts at the voltage of the {a} when it was measured there; otherwise at the voltage with the lowest counting error among the lines that are not doubtful.":
        ("Cada elemento começa na voltagem da {a} quando foi medido nela; senão, na voltagem com o menor erro de "
         "contagem entre as linhas que não são duvidosas.",
         "Cada elemento empieza en el voltaje de la {a} cuando se midió en él; si no, en el voltaje con el menor error "
         "de conteo entre las líneas que no son dudosas."),
    "PCA on the {a}.": ("PCA sobre a {a}.", "PCA sobre la {a}."),
    "Issues": ("Problemas", "Problemas"),
    "Activity": ("Atividade", "Actividad"),
    "Nothing yet.": ("Nada ainda.", "Nada todavía."),
    "Peak area counts at the voltage each element is read": ("Contagens de área de pico na voltagem em que cada elemento é lido",
                                                             "Cuentas de área de pico en el voltaje en que se lee cada elemento"),
    "clr, pool v{a}": ("clr, pool v{a}", "clr, pool v{a}"),
    "Natural-log ratios of counts": ("Razões de contagens em log natural", "Cocientes de cuentas en logaritmo natural"),
    "pos.": ("pos.", "pos."),
    "* voltage or user note": ("* voltagem ou nota do usuário", "* voltaje o nota del usuario"),

    # ------------------------------------------------------------------ table titles
    "Component": ("Componente", "Componente"),
    "Explained variance (%)": ("Variância explicada (%)", "Varianza explicada (%)"),
    "Cumulative variance (%)": ("Variância acumulada (%)", "Varianza acumulada (%)"),
    "Eigenvalue": ("Autovalor", "Autovalor"),
    "Parallel analysis 95% threshold": ("Limiar de 95% da análise paralela", "Umbral de 95% del análisis paralelo"),
    "Passes parallel analysis": ("Passa na análise paralela", "Pasa el análisis paralelo"),
    "Separated from next (North)": ("Separada da seguinte (North)", "Separada de la siguiente (North)"),
    "Element": ("Elemento", "Elemento"),
    "Voltage": ("Voltagem", "Voltaje"),
    "Median counts": ("Contagens medianas", "Cuentas medianas"),
    "Median counting error (%)": ("Erro de contagem mediano (%)", "Error de conteo mediano (%)"),
    "Doubtful (why)": ("Duvidoso (por quê)", "Dudoso (por qué)"),
    "Read here": ("Lido aqui", "Leído aquí"),
    "Lowest counting error": ("Menor erro de contagem", "Menor error de conteo"),
    "Voltage table": ("Tabela de voltagens", "Tabla de voltajes"),
    "Measured at": ("Medido em", "Medido en"),
    "Severity": ("Gravidade", "Gravedad"),
    "Sheet": ("Aba", "Hoja"),
    "Issue": ("Problema", "Problema"),
    "Column": ("Coluna", "Columna"),
    "How many": ("Quantos", "Cuántos"),
    "Example Excel rows": ("Linhas do Excel de exemplo", "Filas de Excel de ejemplo"),
    "Line (keV)": ("Linha (keV)", "Línea (keV)"),
    "Counts ≤ 0 (%)": ("Contagens ≤ 0 (%)", "Cuentas ≤ 0 (%)"),
    "Replicate RSD (%)": ("RSD das réplicas (%)", "RSD de las réplicas (%)"),
    "In pool": ("No pool", "En el pool"),
    "Code": ("Código", "Código"),
    "Note": ("Nota", "Nota"),
    "Method note": ("Nota do método", "Nota del método"),
    "Voltage note": ("Nota da voltagem", "Nota del voltaje"),
    "Section": ("Seção", "Sección"),
    "Section order": ("Ordem das seções", "Orden de las secciones"),
    "Measurement order": ("Ordem de medição", "Orden de medición"),
    "Top (mm)": ("Topo (mm)", "Tope (mm)"),
    "Base (mm)": ("Base (mm)", "Base (mm)"),
    "First point given (mm)": ("Primeiro ponto informado (mm)", "Primer punto indicado (mm)"),
    "Last point given (mm)": ("Último ponto informado (mm)", "Último punto indicado (mm)"),
    "First data point, ruler (mm)": ("Primeiro ponto medido, régua (mm)", "Primer punto medido, regla (mm)"),
    "Last data point, ruler (mm)": ("Último ponto medido, régua (mm)", "Último punto medido, regla (mm)"),
    "First data point, composite (cm)": ("Primeiro ponto medido, composta (cm)", "Primer punto medido, compuesta (cm)"),
    "Last data point, composite (cm)": ("Último ponto medido, composta (cm)", "Último punto medido, compuesta (cm)"),
    "Data points": ("Pontos medidos", "Puntos medidos"),
    "Times measured": ("Vezes medida", "Veces medida"),
    "Measurement used": ("Medição usada", "Medición usada"),
    "Flags": ("Flags", "Flags"),
    "Resolution": ("Resolução", "Resolución"),
    "Composite depth (cm)": ("Profundidade composta (cm)", "Profundidad compuesta (cm)"),
    "Section depth (mm)": ("Posição na seção (mm)", "Posición en la sección (mm)"),
    "Variance of each PC (%)": ("Variância de cada PC (%)", "Varianza de cada PC (%)"),
    "Variance (%)": ("Variância (%)", "Varianza (%)"),
    "Cumulative (%)": ("Acumulada (%)", "Acumulada (%)"),
    "Parallel 95%": ("Paralela 95%", "Paralelo 95%"),
    "Error (%)": ("Erro (%)", "Error (%)"),
    "RSD (%)": ("RSD (%)", "RSD (%)"),
    "Measured": ("Medição", "Medición"),
    "Order": ("Ordem", "Orden"),
    "Times": ("Vezes", "Veces"),
    "First, ruler (mm)": ("1º, régua (mm)", "1º, regla (mm)"),
    "Last, ruler (mm)": ("Último, régua (mm)", "Último, regla (mm)"),
    "First (cm)": ("1º (cm)", "1º (cm)"),
    "Last (cm)": ("Último (cm)", "Último (cm)"),
    "First (mm)": ("1º (mm)", "1º (mm)"),
    "Last (mm)": ("Último (mm)", "Último (mm)"),
    "Points": ("Pontos", "Puntos"),
    "Depth (cm)": ("Prof. (cm)", "Prof. (cm)"),
    "Ruler (mm)": ("Régua (mm)", "Regla (mm)"),
    "Positions": ("Posições", "Posiciones"),
    "PCs (%)": ("PCs (%)", "PCs (%)"),
    "Names in the file": ("Nomes no arquivo", "Nombres en el archivo"),
    "Step (mm)": ("Passo (mm)", "Paso (mm)"),
    "{a} variance (%)": ("variância de {a} (%)", "varianza de {a} (%)"),
    "Changed": ("Mudou", "Cambió"),
    "Date": ("Data", "Fecha"),
    "Message": ("Mensagem", "Mensaje"),

    # ------------------------------------------------------------------ figures list (names only; figures stay in English)
    "Summary": ("Resumo", "Resumen"),
    "Input and depth": ("Entrada e profundidade", "Entrada y profundidad"),
    "CLR and ratios": ("CLR e razões", "CLR y cocientes"),
    "Visual summary of the session": ("Resumo visual da sessão", "Resumen visual de la sesión"),
    "Sections on the composite scale": ("Seções na escala composta", "Secciones en la escala compuesta"),
    "Age model and sedimentation rate": ("Modelo de idade e taxa de sedimentação", "Modelo de edad y tasa de sedimentación"),
    "{a} element counts vs depth, QF marked": ("Contagens dos elementos a {a} × profundidade, QF marcados",
                                               "Cuentas de los elementos a {a} × profundidad, QF marcados"),
    "Pool elements (counts) vs depth after masking": ("Elementos do pool (contagens) × profundidade após a máscara",
                                                      "Elementos del pool (cuentas) × profundidad tras la máscara"),
    "PCA on standardized counts beside PCA on CLR": ("PCA das contagens padronizadas ao lado da PCA do CLR",
                                                     "PCA de cuentas estandarizadas junto a la PCA del CLR"),
    "CLR PCA biplot PC{a}-PC{b}": ("Biplot da CLR PCA PC{a}-PC{b}", "Biplot de la CLR PCA PC{a}-PC{b}"),
    "Scree with parallel analysis": ("Scree com análise paralela", "Scree con análisis paralelo"),
    "Loadings": ("Cargas", "Cargas"),
    "PC scores vs depth": ("Escores das PCs × profundidade", "Puntuaciones de las PC × profundidad"),
    "PC scores vs age": ("Escores das PCs × idade", "Puntuaciones de las PC × edad"),
    "Pool elements in CLR vs depth": ("Elementos do pool em CLR × profundidade", "Elementos del pool en CLR × profundidad"),
    "Pool elements in CLR vs age": ("Elementos do pool em CLR × idade", "Elementos del pool en CLR × edad"),
    "Main ln ratios vs depth": ("Principais razões ln × profundidade", "Principales cocientes ln × profundidad"),
    "Main ln ratios vs age": ("Principais razões ln × idade", "Principales cocientes ln × edad"),

    # ------------------------------------------------------------------ progress and errors
    "Loading and checking the workbook": ("Carregando e verificando a planilha", "Cargando y verificando la planilla"),
    "Starting…": ("Começando…", "Empezando…"),
    "Reading {a} (every voltage sheet)…": ("Lendo {a} (todas as abas de voltagem)…", "Leyendo {a} (todas las hojas de voltaje)…"),
    "Reading the replicates from {a}…": ("Lendo as réplicas de {a}…", "Leyendo las réplicas de {a}…"),
    "Checking the data (blanks, text, duplicated positions, section names)…":
        ("Verificando os dados (vazios, texto, posições duplicadas, nomes das seções)…",
         "Verificando los datos (vacíos, texto, posiciones duplicadas, nombres de las secciones)…"),
    "Running for {a} s": ("Rodando há {a} s", "En ejecución hace {a} s"),
    "No progress for {a} min on this stage. Large files can take long; if it does not move, press Stop (top right of the page), then go back to the previous step or restart the session.":
        ("Sem progresso há {a} min nesta fase. Arquivos grandes podem demorar; se não andar, aperte Stop (no canto "
         "superior direito da página), depois volte à etapa anterior ou reinicie a sessão.",
         "Sin avance desde hace {a} min en esta fase. Los archivos grandes pueden tardar; si no avanza, presione Stop "
         "(arriba a la derecha de la página), luego vuelva al paso anterior o reinicie la sesión."),
    "stopped by an error": ("interrompido por um erro", "detenido por un error"),
    "{a}: done in {b} s": ("{a}: concluído em {b} s", "{a}: listo en {b} s"),
    "Something went wrong while {a}: {b}. The data on disk were not changed.":
        ("Algo deu errado ao {a}: {b}. Os dados no disco não foram alterados.",
         "Algo salió mal al {a}: {b}. Los datos en el disco no se modificaron."),
    "drawing the page": ("desenhar a página", "dibujar la página"),
    "loading and checking the workbook": ("carregar e verificar a planilha", "cargar y verificar la planilla"),
    "building the composite depth": ("montar a profundidade composta", "construir la profundidad compuesta"),
    "masking and checking the element lines": ("mascarar e verificar as linhas dos elementos",
                                               "enmascarar y verificar las líneas de los elementos"),
    "clr and pca": ("calcular o CLR e a PCA", "calcular el CLR y la PCA"),
    "writing the workbook": ("gravar a planilha", "guardar la planilla"),
    "writing the workbook and the figures": ("gravar a planilha e as figuras", "guardar la planilla y las figuras"),
    "Back to step {a}": ("Voltar à etapa {a}", "Volver al paso {a}"),
    "Restart the session": ("Reiniciar a sessão", "Reiniciar la sesión"),
    "Clears the analysis (your last output folder is kept)": ("Limpa a análise (sua última pasta de saída é mantida)",
                                                              "Borra el análisis (se mantiene su última carpeta de salida)"),
    "Dismiss": ("Fechar", "Cerrar"),
    "Details for the developer": ("Detalhes para o desenvolvedor", "Detalles para el desarrollador"),
    "This interface needs Streamlit {a} or newer (found {b}). Update it in the environment:  python -m pip install -U streamlit":
        ("Esta interface precisa do Streamlit {a} ou mais novo (encontrado {b}). Atualize no ambiente:  "
         "python -m pip install -U streamlit",
         "Esta interfaz necesita Streamlit {a} o más nuevo (encontrado {b}). Actualícelo en el entorno:  "
         "python -m pip install -U streamlit"),

    # ------------------------------------------------------------------ header chips and KPI cards
    "Core": ("Testemunho", "Testigo"),
    "{a} workbook": ("planilha {a}", "planilla {a}"),
    "pool": ("pool", "pool"),
    "saved": ("gravado", "guardado"),
    "sections": ("seções", "secciones"),
    "composite depth": ("profundidade composta", "profundidad compuesta"),
    "elements in the pool": ("elementos no pool", "elementos en el pool"),
    "significant PCs": ("PCs significativas", "PC significativas"),
    "variance in PC1-PC{a}": ("variância nas PC1-PC{a}", "varianza en las PC1-PC{a}"),
    "positions masked": ("posições mascaradas", "posiciones enmascaradas"),
    "masked positions ({a})": ("posições mascaradas ({a})", "posiciones enmascaradas ({a})"),
    "masked (RAW)": ("mascaradas (RAW)", "enmascaradas (RAW)"),
    # ------------------------------------------------------------------ age model text shown in the interface
    "{a} tie points from {b}; age interpolated linearly between them (blank outside); sedimentation rate constant between two tie points. No uncertainty was used: the age at each depth is exact as far as the model goes.":
        ("{a} pontos de amarração de {b}; idade interpolada linearmente entre eles (vazia fora deles); taxa de "
         "sedimentação constante entre dois pontos. Nenhuma incerteza foi usada: a idade em cada profundidade é "
         "exata dentro do que o modelo diz.",
         "{a} puntos de anclaje de {b}; edad interpolada linealmente entre ellos (vacía fuera de ellos); tasa de "
         "sedimentación constante entre dos puntos. No se usó incertidumbre: la edad en cada profundidad es exacta "
         "dentro de lo que dice el modelo."),
    "{a} tie points from {b}; age interpolated linearly between them (blank outside); sedimentation rate constant between two tie points. Uncertainty by Monte Carlo: {c} draws (seed {d}); each age drawn from a normal distribution with its 1σ ({e} points), uniformly between min and max ({f} points), or kept fixed ({g} points without uncertainty); draws in which age does not increase with depth are rejected ({h} accepted). At each depth the 2.5, 16, 50, 84 and 97.5 percentiles of the draws give the 68 % and 95 % age ranges ({i}). The central age is the linear model through the tie-point ages. On the age axis, each series is placed on the ages of 200 draws and the 95 % range of the result is shaded.":
        ("{a} pontos de amarração de {b}; idade interpolada linearmente entre eles (vazia fora deles); taxa de "
         "sedimentação constante entre dois pontos. Incerteza por Monte Carlo: {c} sorteios (semente {d}); cada "
         "idade sorteada de uma distribuição normal com seu 1σ ({e} pontos), uniforme entre mín e máx ({f} pontos), "
         "ou mantida fixa ({g} pontos sem incerteza); sorteios em que a idade não aumenta com a profundidade são "
         "rejeitados ({h} aceitos). Em cada profundidade, os percentis 2,5, 16, 50, 84 e 97,5 dos sorteios dão as "
         "faixas de idade de 68 % e 95 % ({i}). A idade central é o modelo linear pelos pontos de amarração. No eixo "
         "de idade, cada série é colocada sobre as idades de 200 sorteios e a faixa de 95 % do resultado é sombreada.",
         "{a} puntos de anclaje de {b}; edad interpolada linealmente entre ellos (vacía fuera de ellos); tasa de "
         "sedimentación constante entre dos puntos. Incertidumbre por Monte Carlo: {c} sorteos (semilla {d}); cada "
         "edad sorteada de una distribución normal con su 1σ ({e} puntos), uniforme entre mín y máx ({f} puntos), o "
         "fija ({g} puntos sin incertidumbre); se rechazan los sorteos en que la edad no aumenta con la profundidad "
         "({h} aceptados). En cada profundidad, los percentiles 2,5, 16, 50, 84 y 97,5 de los sorteos dan los rangos "
         "de edad de 68 % y 95 % ({i}). La edad central es el modelo lineal por los puntos de anclaje. En el eje de "
         "edad, cada serie se coloca sobre las edades de 200 sorteos y se sombrea el rango de 95 % del resultado."),
    "Ready age model from {a} used as given: median age interpolated linearly between its rows; the lower and upper ages ({b} range as given in the file) are interpolated the same way. Nothing is recalculated.":
        ("Modelo de idade pronto de {a} usado como está: idade mediana interpolada linearmente entre as linhas; as "
         "idades inferior e superior (faixa de {b}, como no arquivo) são interpoladas da mesma forma. Nada é "
         "recalculado.",
         "Modelo de edad listo de {a} usado tal cual: edad mediana interpolada linealmente entre sus filas; las "
         "edades inferior y superior (rango de {b}, como en el archivo) se interpolan de la misma forma. No se "
         "recalcula nada."),
    "{a} rows without a number in depth or age were skipped": ("{a} linhas sem número em profundidade ou idade foram ignoradas",
                                                               "se omitieron {a} filas sin número en profundidad o edad"),
    "depths were not in increasing order; they were sorted": ("as profundidades não estavam em ordem crescente; foram ordenadas",
                                                              "las profundidades no estaban en orden creciente; se ordenaron"),
    "age decreases with depth at {a} cm (age reversal)": ("a idade diminui com a profundidade em {a} cm (inversão de idade)",
                                                          "la edad disminuye con la profundidad en {a} cm (inversión de edad)"),
    "uncertainty read as 2σ and halved to 1σ": ("incerteza lida como 2σ e dividida por 2 para 1σ",
                                               "incertidumbre leída como 2σ y dividida por 2 para 1σ"),
    "The age model needs at least two rows with depth and age": ("O modelo de idade precisa de pelo menos duas linhas com profundidade e idade",
                                                                 "El modelo de edad necesita al menos dos filas con profundidad y edad"),
    "Settings": ("Configurações", "Configuración"),
    "A blocking problem stops the analysis: see the message board and the data check.":
        ("Um problema impeditivo para a análise: veja o quadro de mensagens e a verificação dos dados.",
         "Un problema bloqueante detiene el análisis: vea el tablero de mensajes y la verificación de los datos."),
    "QC workbook": ("planilha do QC", "planilla del QC"),
    "not resolved": ("não resolvida", "no resuelta"),
    "resolved": ("resolvida", "resuelta"),
    "Element counts": ("Contagens dos elementos", "Cuentas de los elementos"),
    "Elements in centred log-ratio": ("Elementos em log-razão centrada", "Elementos en log-cociente centrado"),
    "Element ratios": ("Razões de elementos", "Cocientes de elementos"),
}

TR.update({
    "covariance (clr centred, not scaled)": ("covariância (clr centrado, sem escala)", "covarianza (clr centrado, sin escala)"),
    "correlation (clr standardized to z-scores)": ("correlação (clr padronizado em escores z)",
                                                   "correlación (clr estandarizado a puntuaciones z)"),
    "replicate precision": ("precisão das réplicas", "precisión de las réplicas"),
    "position left out": ("posição deixada de fora", "posición dejada fuera"),
    "half the smallest positive": ("metade do menor positivo", "la mitad del menor positivo"),
    "{a} ({b}; {c})": ("{a} ({b}; {c})", "{a} ({b}; {c})"),
    "tiepoints": ("pontos de amarração", "puntos de anclaje"),
    "model": ("modelo pronto", "modelo listo"),
    "monte carlo": ("Monte Carlo", "Monte Carlo"),
    "linear": ("linear", "lineal"),
    "as given": ("como está", "tal cual"),
    "first pool": ("primeiro pool", "primer pool"),
    "refined pool": ("pool refinado", "pool refinado"),
    "PCA on the {a}.": ("PCA sobre a {a}.", "PCA sobre la {a}."),
    'A folder for the core, then one per pool version (default)': ('Uma pasta para o testemunho e, dentro, uma por versão do pool (padrão)', 'Una carpeta para el testigo y, dentro, una por versión del pool (por defecto)'),
    'One folder per pool version, directly in the output folder': ('Uma pasta por versão do pool, direto na pasta de saída', 'Una carpeta por versión del pool, directamente en la carpeta de salida'),
    'A short tour of the screen: five areas, then what the app expects as input.': ('Um tour rápido pela tela: cinco áreas e, no fim, o que o app espera como entrada.', 'Un recorrido breve por la pantalla: cinco áreas y, al final, lo que la app espera como entrada.'),
    'Use Next and Back, or Skip at any time. The Guide button in the green bar opens it again.': ('Use Próximo e Voltar, ou Pular a qualquer momento. O botão Guia na barra verde abre o tour de novo.', 'Use Siguiente y Atrás, u Omitir en cualquier momento. El botón Guía de la barra verde lo abre de nuevo.'),
    'The green bar': ('A barra verde', 'La barra verde'),
    'Language of the screen (EN, PT, ES). Files are always written in English.': ('Idioma da tela (EN, PT, ES). Os arquivos são sempre gravados em inglês.', 'Idioma de la pantalla (EN, PT, ES). Los archivos siempre se escriben en inglés.'),
    'Guide opens this tour again.': ('Guia abre este tour de novo.', 'Guía abre este recorrido de nuevo.'),
    'Links to the LAM+ site and to LAM+ Core QC on GitHub.': ('Links para o site do LAM+ e para o LAM+ Core QC no GitHub.', 'Enlaces al sitio del LAM+ y a LAM+ Core QC en GitHub.'),
    'Eight steps, in order: load, depth and age, QC masking, element pool, CLR PCA, workbook and figures, manual exploration, comparison of versions.': ('Oito etapas, em ordem: carregar, profundidade e idade, máscara de QC, pool de elementos, CLR PCA, planilha e figuras, exploração manual, comparação de versões.', 'Ocho etapas, en orden: cargar, profundidad y edad, máscara de QC, pool de elementos, CLR PCA, libro y figuras, exploración manual, comparación de versiones.'),
    'Settings of the open step': ('Ajustes da etapa aberta', 'Ajustes de la etapa abierta'),
    'The choices of the step you are in, and the button that runs it.': ('As escolhas da etapa em que você está e o botão que a executa.', 'Las opciones de la etapa en la que está y el botón que la ejecuta.'),
    'The (?) next to an option explains it. Nothing is written to disk before step 5.': ('O (?) ao lado de uma opção a explica. Nada é gravado em disco antes da etapa 5.', 'El (?) junto a una opción la explica. Nada se escribe en disco antes de la etapa 5.'),
    'What was done, what needs attention and what comes next, after each step.': ('O que foi feito, o que pede atenção e o que vem a seguir, depois de cada etapa.', 'Lo que se hizo, lo que requiere atención y lo que viene después, tras cada etapa.'),
    'Its buttons jump to the next step. Wide view hides the steps so the results use the whole width.': ('Os botões levam à próxima etapa. A visão ampla esconde as etapas para os resultados usarem toda a largura.', 'Sus botones llevan a la etapa siguiente. La vista amplia oculta las etapas para que los resultados usen todo el ancho.'),
    'Figures and tables': ('Figuras e tabelas', 'Figuras y tablas'),
    'Overview: the summary of the run. Figures: every figure, chosen in the list above it.': ('Visão geral: o resumo da rodada. Figuras: todas as figuras, escolhidas na lista acima delas.', 'Resumen: el resumen de la corrida. Figuras: todas las figuras, elegidas en la lista de arriba.'),
    'Tables: grouped by category (input, depth and age, pool, PCA, pool versions); pick the category, then the table. Log: issues and activity.': ('Tabelas: agrupadas por categoria (entrada, profundidade e idade, pool, PCA, versões do pool); escolha a categoria e depois a tabela. Registro: problemas e atividade.', 'Tablas: agrupadas por categoría (entrada, profundidad y edad, pool, PCA, versiones del pool); elija la categoría y luego la tabla. Registro: problemas y actividad.'),
    'With two pool versions or more, the version picker on top switches every tab.': ('Com duas ou mais versões do pool, o seletor de versão no topo troca todas as abas.', 'Con dos o más versiones del pool, el selector de versión de arriba cambia todas las pestañas.'),
    'What goes in': ('O que entra', 'Qué entra'),
    'Core Explorer works with the workbook of the Avaatech XRF core scanner. It reads the RAW export, but it works best on RAW data that went through LAM+ Core QC first.': ('O Core Explorer trabalha com a planilha do scanner XRF Avaatech. Ele lê a exportação RAW, mas funciona melhor com dados RAW que passaram antes pelo LAM+ Core QC.', 'Core Explorer trabaja con el libro del escáner XRF Avaatech. Lee la exportación RAW, pero funciona mejor con datos RAW que pasaron antes por LAM+ Core QC.'),
    'Load any of three kinds; the app recognises which:': ('Carregue qualquer um dos três tipos; o app reconhece qual é:', 'Cargue cualquiera de los tres tipos; la app reconoce cuál es:'),
    'Do not open this tour when the app starts': ('Não abrir este tour ao iniciar o app', 'No abrir este recorrido al iniciar la app'),
    'It opens again by itself only when it gets new content. The Guide button in the green bar always opens it.': ('Ele só abre sozinho de novo quando tiver conteúdo novo. O botão Guia na barra verde sempre o abre.', 'Solo se abre solo de nuevo cuando tenga contenido nuevo. El botón Guía de la barra verde siempre lo abre.'),
    'Core Explorer reads the Avaatech workbook: the RAW export works, but run the RAW data through LAM+ Core QC first for the best result.': ('O Core Explorer lê a planilha do Avaatech: a exportação RAW funciona, mas para o melhor resultado passe antes os dados RAW pelo LAM+ Core QC.', 'Core Explorer lee el libro del Avaatech: la exportación RAW funciona, pero para el mejor resultado pase antes los datos RAW por LAM+ Core QC.'),
    'Run the RAW data through LAM+ Core QC first': ('Passe antes os dados RAW pelo LAM+ Core QC', 'Pase antes los datos RAW por LAM+ Core QC'),
    'How it works': ('Como funciona', 'Cómo funciona'),
    'LAM+ Core QC output': ('Saída do LAM+ Core QC', 'Salida de LAM+ Core QC'),
    'recommended: positions flagged QF2 and QF3 are masked in step 2': ('recomendado: as posições marcadas QF2 e QF3 são mascaradas na etapa 2', 'recomendado: las posiciones marcadas QF2 y QF3 se enmascaran en la etapa 2'),
    'RAW Avaatech export': ('Exportação RAW do Avaatech', 'Exportación RAW del Avaatech'),
    'works too, but nothing is quality-checked': ('também funciona, mas nada passa por controle de qualidade', 'también funciona, pero nada pasa por control de calidad'),
    'Either one edited by hand': ('Qualquer uma das duas, editada à mão', 'Cualquiera de los dos, editado a mano'),
    'flagged rows removed, composite depth (and age) columns added: they are used as they are': ('linhas marcadas removidas, colunas de profundidade composta (e idade) adicionadas: são usadas como estão', 'filas marcadas eliminadas, columnas de profundidad compuesta (y edad) añadidas: se usan tal cual'),
    'Workbook (.xlsx)': ('Planilha (.xlsx)', 'Libro (.xlsx)'),
    'Use a file path on this computer instead': ('Usar um caminho de arquivo deste computador', 'Usar una ruta de archivo de este ordenador'),
    'With a path, the replicates of a QC workbook are read from the RAW file next to it, when there is one.': ('Com um caminho, as réplicas de uma planilha do QC são lidas do arquivo RAW ao lado dela, quando houver.', 'Con una ruta, las réplicas de un libro del QC se leen del archivo RAW que está al lado, si existe.'),
    'Expected: age in ka (uncertainty in ka too). Change it if your file uses another unit.': ('Esperado: idade em ka (incerteza também em ka). Mude se o seu arquivo usar outra unidade.', 'Esperado: edad en ka (incertidumbre también en ka). Cámbiela si su archivo usa otra unidad.'),
    'Expected: depth in cm. Change it if your file uses another unit.': ('Esperado: profundidade em cm. Mude se o seu arquivo usar outra unidade.', 'Esperado: profundidad en cm. Cámbiela si su archivo usa otra unidad.'),
    'Composite depth from the file': ('Profundidade composta do arquivo', 'Profundidad compuesta del archivo'),
    'The workbook already has a composite depth column, added by hand: it is used as it is.': ('A planilha já tem uma coluna de profundidade composta, adicionada à mão: ela é usada como está.', 'El libro ya tiene una columna de profundidad compuesta, añadida a mano: se usa tal cual.'),
    "The workbook has an age column ('{a}'): it is used as the age model. Load a file here only to replace it.": ("A planilha tem uma coluna de idade ('{a}'): ela é usada como modelo de idade. Carregue um arquivo aqui só para substituí-la.", "El libro tiene una columna de edad ('{a}'): se usa como modelo de edad. Cargue un archivo aquí solo para reemplazarla."),
    'Folder layout': ('Organização das pastas', 'Organización de carpetas'),
    'All of v{a}': ('Tudo da v{a}', 'Todo de v{a}'),
    'All pools': ('Todos os pools', 'Todos los pools'),
    'Workbook (Excel)': ('Planilha (Excel)', 'Libro (Excel)'),
    'Figures (PNG and SVG)': ('Figuras (PNG e SVG)', 'Figuras (PNG y SVG)'),
    'pool v{a} · {b} elements · {c} PCs': ('pool v{a} · {b} elementos · {c} PCs', 'pool v{a} · {b} elementos · {c} PCs'),
    'shown now': ('mostrada agora', 'mostrada ahora'),
    'Will be written to': ('Será gravado em', 'Se escribirá en'),
    'workbook': ('planilha', 'libro'),
    '{a} figures': ('{a} figuras', '{a} figuras'),
    'Each pool version gets its own folder, with the activity log, session.json and notas.md.': ('Cada versão do pool tem a sua pasta, com o registro de atividade, session.json e notas.md.', 'Cada versión del pool tiene su carpeta, con el registro de actividad, session.json y notas.md.'),
    'Write the selection': ('Gravar a seleção', 'Escribir la selección'),
    'Tick something to write': ('Marque algo para gravar', 'Marque algo para escribir'),
    'Writing the selection': ('Gravando a seleção', 'Escribiendo la selección'),
    'Saved {a} in {b}': ('{a} gravado em {b}', '{a} guardado en {b}'),
    'Tick what to write for each pool version on the left, then write the selection. Each version gets its own folder.': ('Marque à esquerda o que gravar de cada versão do pool e grave a seleção. Cada versão tem a sua pasta.', 'Marque a la izquierda qué escribir de cada versión del pool y escriba la selección. Cada versión tiene su carpeta.'),
    'Pool version to explore': ('Versão do pool a explorar', 'Versión del pool a explorar'),
    'Every tab shows this version. Running step 3 again starts a new version from it.': ('Todas as abas mostram esta versão. Rodar a etapa 3 de novo cria uma versão nova a partir dela.', 'Todas las pestañas muestran esta versión. Correr la etapa 3 de nuevo crea una versión nueva a partir de ella.'),
    'Age (ka)': ('Idade (ka)', 'Edad (ka)'),
    'Uncertainty 1σ (ka)': ('Incerteza 1σ (ka)', 'Incertidumbre 1σ (ka)'),
    'Uncertainty from': ('Incerteza a partir de', 'Incertidumbre a partir de'),
    'QC workbook; masked: {a}': ('planilha do QC; mascarado: {a}', 'libro del QC; enmascarado: {a}'),
    "Choose, for each pool version, the workbook and the figures (PNG and SVG) to write; each version gets its own folder.": ("Escolha, para cada versão do pool, a planilha e as figuras (PNG e SVG) a gravar; cada versão tem a sua pasta.", "Elija, para cada versión del pool, el libro y las figuras (PNG y SVG) que escribir; cada versión tiene su carpeta."),
    "Figures (PNG and SVG) · {a}/{b}": ("Figuras (PNG e SVG) · {a}/{b}", "Figuras (PNG y SVG) · {a}/{b}"),
    'Plot any element, clr, ratio or PC score against depth or age. This never changes the pool.': ('Plote qualquer elemento, clr, razão ou score de PC contra profundidade ou idade. Isso nunca muda o pool.', 'Grafique cualquier elemento, clr, razón o score de PC contra profundidad o edad. Esto nunca cambia el pool.'),
    'Export workbook and figures': ('Exportar planilha e figuras', 'Exportar libro y figuras'),
    '5 Export': ('5 Exportar', '5 Exportar'),
    'Optional tools, any time after step 4': ('Ferramentas opcionais, a qualquer momento após a etapa 4', 'Herramientas opcionales, en cualquier momento tras la etapa 4'),
    'Plot any element, clr, ratio or PC of a pool version. Never changes the pool.': ('Plote qualquer elemento, clr, razão ou PC de uma versão do pool. Nunca muda o pool.', 'Grafique cualquier elemento, clr, razón o PC de una versión del pool. Nunca cambia el pool.'),
    'Put pool versions side by side.': ('Coloque versões do pool lado a lado.', 'Ponga versiones del pool lado a lado.'),
    'choose, per pool version, what to write; one folder per version': ('escolha, por versão do pool, o que gravar; uma pasta por versão', 'elija, por versión del pool, qué escribir; una carpeta por versión'),
    'plot any element, clr, ratio or PC; never changes the pool': ('plote qualquer elemento, clr, razão ou PC; nunca muda o pool', 'grafique cualquier elemento, clr, razón o PC; nunca cambia el pool'),
    'put pool versions side by side': ('coloque versões do pool lado a lado', 'ponga versiones del pool lado a lado'),
    'Summary, input and depth': ('Resumo, entrada e profundidade', 'Resumen, entrada y profundidad'),
    'Pool v{a}: element pool, PCA, CLR and ratios': ('Pool v{a}: pool de elementos, PCA, CLR e razões', 'Pool v{a}: pool de elementos, PCA, CLR y razones'),
    'Workbooks (Excel)': ('Planilhas (Excel)', 'Libros (Excel)'),
    'Main workbook: data, CLR, ratios and PCA': ('Planilha principal: dados, CLR, razões e PCA', 'Libro principal: datos, CLR, razones y PCA'),
    'Age model workbook: tie points, model and sedimentation rate': ('Planilha do modelo de idade: tie points, modelo e taxa de sedimentação', 'Libro del modelo de edad: tie points, modelo y tasa de sedimentación'),
    'age model workbook': ('planilha do modelo de idade', 'libro del modelo de edad'),
    'PCA: variance, loadings, scores against depth or age': ('PCA: variância, loadings, scores contra profundidade ou idade', 'PCA: varianza, loadings, scores contra profundidad o edad'),
    'PCA biplots side by side': ('Biplots da PCA lado a lado', 'Biplots de la PCA lado a lado'),
    'Position axis': ('Eixo de posição', 'Eje de posición'),
    'For the PC scores, the clr comparison and the colour of the biplots. Age needs an age model in both versions; each version is drawn on its own age axis.': ('Para os scores das PCs, a comparação de clr e a cor dos biplots. Idade exige modelo de idade nas duas versões; cada versão é desenhada no seu próprio eixo de idade.', 'Para los scores de las PC, la comparación de clr y el color de los biplots. Edad requiere modelo de edad en las dos versiones; cada versión se dibuja en su propio eje de edad.'),
    'Biplot x': ('Biplot x', 'Biplot x'),
    'Biplot y': ('Biplot y', 'Biplot y'),
    'Components significant in both versions': ('Componentes significativas nas duas versões', 'Componentes significativas en las dos versiones'),
    'Elements in the pool': ('Elementos no pool', 'Elementos en el pool'),
    'Significant PCs (parallel analysis)': ('PCs significativas (análise paralela)', 'PC significativas (análisis paralelo)'),
    'Variance of the significant PCs (%)': ('Variância das PCs significativas (%)', 'Varianza de las PC significativas (%)'),
    'Tables (Excel): settings, elements, variance, loadings': ('Tabelas (Excel): ajustes, elementos, variância, loadings', 'Tablas (Excel): ajustes, elementos, varianza, loadings'),
    'Save the selection': ('Gravar a seleção', 'Guardar la selección'),
    'Writes to a compare_vA-vB folder in the core folder, next to the pool folders; uses the output folder of step 5.': ('Grava numa pasta compare_vA-vB dentro da pasta do testemunho, ao lado das pastas dos pools; usa a pasta de saída da etapa 5.', 'Escribe en una carpeta compare_vA-vB dentro de la carpeta del testigo, junto a las carpetas de los pools; usa la carpeta de salida de la etapa 5.'),
    'Save this plot': ('Gravar este gráfico', 'Guardar este gráfico'),
    'Figure (PNG and SVG)': ('Figura (PNG e SVG)', 'Figura (PNG y SVG)'),
    'Table (Excel)': ('Tabela (Excel)', 'Tabla (Excel)'),
    'Writes to an exploration folder in the core folder, next to the pool folders; uses the output folder of step 5.': ('Grava numa pasta exploration dentro da pasta do testemunho, ao lado das pastas dos pools; usa a pasta de saída da etapa 5.', 'Escribe en una carpeta exploration dentro de la carpeta del testigo, junto a las carpetas de los pools; usa la carpeta de salida de la etapa 5.'),
    'Pool versions to explore': ('Versões do pool a explorar', 'Versiones del pool a explorar'),
    'Components (significant in the versions chosen)': ('Componentes (significativas nas versões escolhidas)', 'Componentes (significativas en las versiones elegidas)'),
    'Several versions: each PC is drawn once per version, side by side, with the sign of the other versions aligned with the first one. The other tabs show the version picked on top of the results.': ('Várias versões: cada PC é desenhada uma vez por versão, lado a lado, com o sinal das outras versões alinhado à primeira. As outras abas mostram a versão escolhida no topo dos resultados.', 'Varias versiones: cada PC se dibuja una vez por versión, lado a lado, con el signo de las otras versiones alineado con la primera. Las otras pestañas muestran la versión elegida arriba de los resultados.'),
    'Principal component scores': ('Scores das componentes principais', 'Scores de las componentes principales'),
    'Exploration saved in {a}': ('Exploração gravada em {a}', 'Exploración guardada en {a}'),
    'Six steps, in order: load, depth and age, QC masking, element pool, CLR PCA, export of the workbook and figures. A step opens when the one before has run; click a finished step to see what it produced.': ('Seis etapas, em ordem: carregar, profundidade e idade, máscara de QC, pool de elementos, CLR PCA, exportação da planilha e das figuras. Uma etapa abre quando a anterior foi rodada; clique numa etapa concluída para ver o que ela produziu.', 'Seis etapas, en orden: cargar, profundidad y edad, máscara de QC, pool de elementos, CLR PCA, exportación del libro y de las figuras. Una etapa se abre cuando la anterior se ha corrido; haga clic en una etapa terminada para ver lo que produjo.'),
    'Below the line, two optional tools for any time after step 4: manual exploration (any element, clr, ratio or PC) and comparison of pool versions. Each saves its own files.': ('Abaixo da linha, duas ferramentas opcionais para qualquer momento após a etapa 4: exploração manual (qualquer elemento, clr, razão ou PC) e comparação de versões do pool. Cada uma grava os seus próprios arquivos.', 'Debajo de la línea, dos herramientas opcionales para cualquier momento tras la etapa 4: exploración manual (cualquier elemento, clr, razón o PC) y comparación de versiones del pool. Cada una guarda sus propios archivos.'),
    "From the workbook (column '{a}')": ("Da planilha (coluna '{a}')", "Del libro (columna '{a}')"),
    'Load another age model file': ('Carregar outro arquivo de modelo de idade', 'Cargar otro archivo de modelo de edad'),
    'No age model': ('Sem modelo de idade', 'Sin modelo de edad'),
    'Age model': ('Modelo de idade', 'Modelo de edad'),
    'The ages of the workbook are used exactly as given at each position. Another file gives another version of the age model: run step 3 again and compare the versions in step 7.': ('As idades da planilha são usadas exatamente como estão em cada posição. Outro arquivo gera outra versão do modelo de idade: rode a etapa 3 de novo e compare as versões na etapa 7.', 'Las edades del libro se usan exactamente como están en cada posición. Otro archivo da otra versión del modelo de edad: corra la etapa 3 de nuevo y compare las versiones en la etapa 7.'),
    "The ages of column '{a}' are placed on the composite depth when step 1 runs.": ("As idades da coluna '{a}' são colocadas na profundidade composta quando a etapa 1 roda.", "Las edades de la columna '{a}' se colocan en la profundidad compuesta cuando corre la etapa 1."),
    'Read from the workbook: ages {a}-{b} ka over {c}-{d} cm; interpolated to the scanner positions, no tie points and no uncertainty in the file.': ('Lido da planilha: idades de {a} a {b} ka em {c}-{d} cm; interpoladas para as posições do scanner, sem tie points e sem incerteza no arquivo.', 'Leído del libro: edades de {a} a {b} ka en {c}-{d} cm; interpoladas a las posiciones del escáner, sin tie points y sin incertidumbre en el archivo.'),
    'The workbook already has the values of {a} of its {b} QF2/QF3 positions removed (empty cells). Masking again makes sure none is left; the figures 1.x mark those positions on the depth axis.': ('A planilha já tem os valores de {a} das suas {b} posições QF2/QF3 removidos (células vazias). Mascarar de novo garante que nenhum ficou; as figuras 1.x marcam essas posições no eixo da profundidade.', 'El libro ya tiene los valores de {a} de sus {b} posiciones QF2/QF3 eliminados (celdas vacías). Enmascarar de nuevo asegura que no quede ninguno; las figuras 1.x marcan esas posiciones en el eje de profundidad.'),
    'The quality flags (QualityFlag column) were not found in the file: the positions removed by hand cannot be marked in the figures.': ('As marcações de qualidade (coluna QualityFlag) não foram encontradas no arquivo: as posições removidas à mão não podem ser marcadas nas figuras.', 'Las marcas de calidad (columna QualityFlag) no se encontraron en el archivo: las posiciones eliminadas a mano no se pueden marcar en las figuras.'),
    'Clear all': ('Limpar tudo', 'Borrar todo'),
    'Choose a figure': ('Escolher uma figura', 'Elegir una figura'),
    'It still opens once by itself after three weeks without using the app, and when it gets new content. The Guide button in the green bar always opens it.': ('Ele ainda abre sozinho uma vez depois de três semanas sem usar o app, e quando tiver conteúdo novo. O botão Guia na barra verde sempre o abre.', 'Aun así se abre solo una vez tras tres semanas sin usar la app, y cuando tenga contenido nuevo. El botón Guía de la barra verde siempre lo abre.'),
    'QC workbook (edited)': ('planilha do QC (editada)', 'libro del QC (editado)'),
    'RAW workbook (edited)': ('planilha RAW (editada)', 'libro RAW (editado)'),
    'Edited by hand: columns of {a} found; used in step 1 (you can choose another age model there).': ('Editada à mão: colunas de {a} encontradas; usadas na etapa 1 (lá você pode escolher outro modelo de idade).', 'Editado a mano: columnas de {a} encontradas; usadas en la etapa 1 (allí puede elegir otro modelo de edad).'),
    'Composite depth already in the file (column {a}): the record is used as it is. The workbook has no sections, so there is no section table.': ('Profundidade composta já presente no arquivo (coluna {a}): o registro é usado como está. A planilha não tem seções, por isso não há tabela de seções.', 'Profundidad compuesta ya presente en el archivo (columna {a}): el registro se usa tal cual. El libro no tiene secciones, por eso no hay tabla de secciones.'),
    'Age already in the file (column {a}) and no depth column: the record is placed by its age. The workbook has no sections, so there is no section table; the depth axis of the figures shows the position number.': ('Idade já presente no arquivo (coluna {a}) e nenhuma coluna de profundidade: o registro é posicionado pela idade. A planilha não tem seções, por isso não há tabela de seções; o eixo de profundidade das figuras mostra o número da posição.', 'Edad ya presente en el archivo (columna {a}) y ninguna columna de profundidad: el registro se ubica por su edad. El libro no tiene secciones, por eso no hay tabla de secciones; el eje de profundidad de las figuras muestra el número de la posición.'),
    'The depth columns of the sheets give different units for the same values: {a} is used (the unit that gives a scanning step closest to 1 cm).': ('As colunas de profundidade das abas dão unidades diferentes para os mesmos valores: usa-se {a} (a unidade que dá um passo de varredura mais próximo de 1 cm).', 'Las columnas de profundidad de las hojas dan unidades distintas para los mismos valores: se usa {a} (la unidad que da un paso de barrido más cercano a 1 cm).'),
    'Next step': ('Avançar', 'Siguiente paso'),
    'Composite depth already in the workbook (column {a}): the record is already a composite, not tops and bases of sections. The section table below was built from it (top and base = first and last data point of each section).': ('Profundidade composta já presente na planilha (coluna {a}): o registro já é um composite, e não topos e bases de seções. A tabela de seções abaixo foi montada a partir dela (topo e base = primeiro e último ponto de cada seção).', 'Profundidad compuesta ya presente en el libro (columna {a}): el registro ya es un compuesto, no topes y bases de secciones. La tabla de secciones de abajo se construyó a partir de ella (tope y base = primer y último punto de cada sección).'),
    'No QC information in this workbook (it is not the output of LAM+ Core QC and has no QualityFlag column): there is no mask to apply. Every output is marked NOT QC-CHECKED.': ('Esta planilha não tem informação de QC (não é a saída do LAM+ Core QC e não tem a coluna QualityFlag): não há máscara a aplicar. Todas as saídas são marcadas NOT QC-CHECKED.', 'Este libro no tiene información de QC (no es la salida de LAM+ Core QC y no tiene la columna QualityFlag): no hay máscara que aplicar. Todas las salidas se marcan NOT QC-CHECKED.'),
    'Only the section edges set in step 1 are blanked.': ('Só as bordas de seção definidas na etapa 1 são apagadas.', 'Solo se borran los bordes de sección definidos en la etapa 1.'),
    'The workbook does not say at which voltage each element was read: only the elements of the table are offered, grouped by sheet, and the voltage rules of the LAM+ pool are not applied.': ('A planilha não informa em que voltagem cada elemento foi lido: só os elementos da tabela são oferecidos, agrupados por aba, e as regras de voltagem do pool LAM+ não são aplicadas.', 'El libro no indica a qué voltaje se leyó cada elemento: solo se ofrecen los elementos de la tabla, agrupados por hoja, y no se aplican las reglas de voltaje del pool LAM+.'),
    'No counting error in the table: the quality status uses sqrt(counts) as the error, a rough guide only.': ('Sem erro de contagem na tabela: o status de qualidade usa √contagens como erro, apenas uma orientação aproximada.', 'Sin error de conteo en la tabla: el estado de calidad usa √cuentas como error, solo una guía aproximada.'),
    'Read <b>{a}</b>: simple table, {b} sheet(s) of element counts.': ('Lido <b>{a}</b>: tabela simples, {b} aba(s) de contagens de elementos.', 'Leído <b>{a}</b>: tabla simple, {b} hoja(s) de cuentas de elementos.'),
    'Already in the workbook: {a}; used in step 1 (you can choose another age model there).': ('Já presente na planilha: {a}; usado na etapa 1 (lá você pode escolher outro modelo de idade).', 'Ya presente en el libro: {a}; usado en la etapa 1 (allí puede elegir otro modelo de edad).'),
    'composite depth <b>{a}</b>': ('profundidade composta <b>{a}</b>', 'profundidad compuesta <b>{a}</b>'),
    'age <b>{a}</b>': ('idade <b>{a}</b>', 'edad <b>{a}</b>'),
    'One record, placed by the depth of the file.': ('Um registro, posicionado pela profundidade do arquivo.', 'Un registro, ubicado por la profundidad del archivo.'),
    'One record, placed by the age of the file.': ('Um registro, posicionado pela idade do arquivo.', 'Un registro, ubicado por la edad del archivo.'),
    'Next: <b>step 2</b> (no QC information in this workbook: nothing to mask).': ('Próximo: <b>etapa 2</b> (sem informação de QC nesta planilha: nada a mascarar).', 'Siguiente: <b>etapa 2</b> (sin información de QC en este libro: nada que enmascarar).'),
    'The depth columns of the sheets give different units ({a}) for the same values: {b} is used (scanning step {c} mm). Check the headers of the workbook if this is not right.': ('As colunas de profundidade das abas dão unidades diferentes ({a}) para os mesmos valores: usa-se {b} (passo de varredura {c} mm). Confira os cabeçalhos da planilha se isso não estiver certo.', 'Las columnas de profundidad de las hojas dan unidades distintas ({a}) para los mismos valores: se usa {b} (paso de barrido {c} mm). Revise los encabezados del libro si no es correcto.'),
    '{a}: the {b} column goes back {c} times; the rows are placed by their {d}, not by their order in the sheet': ('{a}: a coluna de {b} volta {c} vezes; as linhas são posicionadas pela {d}, não pela ordem na aba', '{a}: la columna de {b} retrocede {c} veces; las filas se ubican por su {d}, no por su orden en la hoja'),
    'The workbook does not say at which voltage each element was read: every element of the table can go into the pool; the voltage rules of the LAM+ pool cannot be checked': ('A planilha não informa em que voltagem cada elemento foi lido: todo elemento da tabela pode entrar no pool; as regras de voltagem do pool LAM+ não podem ser verificadas', 'El libro no indica a qué voltaje se leyó cada elemento: cualquier elemento de la tabla puede entrar en el pool; no se pueden comprobar las reglas de voltaje del pool LAM+'),
    "Sheet '{a}' has no data (only blanks or zeros): left out": ("Aba '{a}' sem dados (só vazios ou zeros): deixada de fora", "Hoja '{a}' sin datos (solo vacíos o ceros): dejada fuera"),
    'Simple table: one record placed by its depth; no sections': ('Tabela simples: um registro posicionado pela profundidade; sem seções', 'Tabla simple: un registro ubicado por su profundidad; sin secciones'),
    'Simple table: one record placed by its age; no sections': ('Tabela simples: um registro posicionado pela idade; sem seções', 'Tabla simple: un registro ubicado por su edad; sin secciones'),
    'No counting error in the table: sqrt(counts) used as the error': ('Sem erro de contagem na tabela: √contagens usado como erro', 'Sin error de conteo en la tabla: √cuentas usado como error'),
    'simple table': ('tabela simples', 'tabla simple'),
    'Simple table (depth or age + counts): not QC-checked.': ('Tabela simples (profundidade ou idade + contagens): sem controle do QC.', 'Tabla simple (profundidad o edad + cuentas): sin control del QC.'),
    'sheets': ('abas', 'hojas'),
    'record (depth from the file)': ('registro (profundidade do arquivo)', 'registro (profundidad del archivo)'),
    'record (age from the file)': ('registro (idade do arquivo)', 'registro (edad del archivo)'),
    'Read <b>{a}</b>: {b} voltages, RAW workbook with its composite depth.': ('Lido <b>{a}</b>: {b} voltagens, planilha RAW com a sua profundidade composta.', 'Leído <b>{a}</b>: {b} voltajes, libro RAW con su profundidad compuesta.'),
    'RAW workbook (composite depth)': ('planilha RAW (profundidade composta)', 'libro RAW (profundidad compuesta)'),
    "Replicates in the file: {a}; used for the replicate RSD of each element and the “replicate” PCA scaling.": ("Réplicas no arquivo: {a}; usadas no RSD das réplicas de cada elemento e na escala “replicate” da PCA.", "Réplicas en el archivo: {a}; usadas en el RSD de réplicas de cada elemento y en la escala “replicate” de la PCA."),
    "Replicates in the file: {a} (no replicate column: repeated positions taken as replicates); used for the replicate RSD of each element and the “replicate” PCA scaling.": ("Réplicas no arquivo: {a} (sem coluna de réplica: posições repetidas tomadas como réplicas); usadas no RSD das réplicas de cada elemento e na escala “replicate” da PCA.", "Réplicas en el archivo: {a} (sin columna de réplica: posiciones repetidas tomadas como réplicas); usadas en el RSD de réplicas de cada elemento y en la escala “replicate” de la PCA."),
    "No replicates in the file: the replicate RSD and the “replicate” PCA scaling are not available.": ("Sem réplicas no arquivo: o RSD das réplicas e a escala “replicate” da PCA não estão disponíveis.", "Sin réplicas en el archivo: el RSD de réplicas y la escala “replicate” de la PCA no están disponibles."),
    '{a} positions measured {b} times ({c})': ('{a} posições medidas {b} vezes ({c})', '{a} posiciones medidas {b} veces ({c})'),
    'from the input file: {a}': ('do arquivo de entrada: {a}', 'del archivo de entrada: {a}'),
    'No QC information (no QualityFlag column): nothing is masked and every output is marked NOT QC-CHECKED': ('Sem informação de QC (sem coluna QualityFlag): nada é mascarado e todas as saídas são marcadas NOT QC-CHECKED', 'Sin información de QC (sin columna QualityFlag): nada se enmascara y todas las salidas se marcan NOT QC-CHECKED'),
    'Results are never written inside the folder of the app: choose another folder.': ('Nenhum resultado é gravado dentro da pasta do app: escolha outra pasta.', 'Ningún resultado se guarda dentro de la carpeta de la app: elija otra carpeta.'),
    'Results are never written inside the folder of the app: choose another folder in step 5.': ('Nenhum resultado é gravado dentro da pasta do app: escolha outra pasta na etapa 5.', 'Ningún resultado se guarda dentro de la carpeta de la app: elija otra carpeta en el paso 5.'),
})
