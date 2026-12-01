# Euterpes no Android

O Euterpes funciona em tablets e telefones Android por meio do **Chaquopy**, que incorpora Python em
um aplicativo Android comum: telas nativas em Kotlin e Jetpack Compose, organizadas como no desktop,
acionam pelo mesmo núcleo Python por meio da fachada sem Qt
[`euterpes.mobile`](../../../euterpes/mobile.py). Motivo: [ADR 7](../../adr/007-android-with-chaquopy.md).

## Estado (alfa; tablets primeiro, telefones iniciados)

Verificado num emulador de tablet (1280 × 800 dp, paisagem), nos temas claro e escuro, em 23 de
novembro de 2026:

- **A janela**, como no desktop: trilho de páginas (Doar e Opções no fim), página e barra inferior
  (reproduzir, parar, andamento de 25 a 200%, metrônomo, compasso e tempo, som).
- **Escrever:** a faixa (abas Escrever, Sinais, Partitura e Exibir; Novo, Abrir, Salvar, Importar,
  Gravar e Exportar à direita), o texto LilyPond colorido como no desktop e com aba deslizante, e a
  partitura gravada pelo próprio gravador em folhas A4 com margens de 2 cm: pinça para zoom, arraste
  para rolar, Ajustar, virar páginas e cursor que acompanha a reprodução. A partitura é clara
  independentemente do tema, como no desktop.
- **Edição, como no desktop:** toque numa nota para escolhê-la (fica na cor de destaque), depois num
  símbolo da faixa: valores, pausas e acidentes da aba Escrever; Altura (um grau ou oitava acima ou
  abaixo), *Adicionar nota* (de Dó a Si após a escolhida) e área de transferência; articulações,
  ornamentos, dinâmicas, hairpins e palavras da aba Sinais; andamento, repetições, pedal, claves,
  tonalidades (*Outra tonalidade…* lista todas as trinta) e compassos da aba Partitura. Pressionar
  por mais tempo nomeia o símbolo. Os comandos são os do desktop
  (`euterpes/core/lilypond/commands.py`). Desfazer e Refazer ficam no alto em qualquer aba. O painel
  de texto também é editável: a partitura acompanha depois de uma pausa na digitação.
- **Editar ou ler:** *Editar* (ao lado de Desfazer) alterna entre selecionar notas com um toque e ler
  a partitura. Fora de Editar, um dedo move a música em qualquer direção e a deixa deslizar, dois
  dedos ampliam, um toque duplo amplia ou volta à largura da folha, e nada é selecionado. No
  telefone, a faixa mostra apenas as abas quando em Editar.
- **Novo e Salvar**, como no desktop: Novo começa com a melodia curta do desktop; peça incluída abre
  como cópia, então o primeiro Salvar pede título e a guarda como própria do usuário em
  *Minhas partituras* na biblioteca (com as imagens); salvamentos posteriores escrevem ali. Uma
  estrela antes do título marca alterações não salvas, e Novo ou abrir peça pergunta antes se devem
  ser salvas.
- **Exportar**, com a lista do desktop; cada opção pergunta onde pelo seletor Android: PDF em folhas
  A4 com margens de 2 cm e números de página; uma imagem PNG ou SVG alta (o SVG traz glifos
  musicais em contorno e imagens incorporadas, sem depender de fonte); MIDI, WAV (sintetizador aditivo
  do desktop, levado ao Kotlin em `Rendering.kt`), MusicXML e cópia do texto LilyPond. MP3 aparece,
  mas explica por que não pode ser gravado: Android não tem codificador MP3.
- **Biblioteca:** as peças incluídas, copiadas ao armazenamento do aplicativo no primeiro início,
  na árvore de pastas do desktop (período, autor, peça); toque numa peça para detalhes e de novo para
  abri-la.
- **Metrônomo:** o pêndulo do desktop. Arraste a haste para definir o andamento (silencioso enquanto
  segurada, batendo de onde for solta); toque nela para parar; 30 a 250 batidas por minuto, tempos
  por compasso, acento e tap tempo. É o mesmo metrônomo da barra inferior, onde um pêndulo pequeno
  oscila durante os cliques, em qualquer página.
- **Afinador:** escuta como no desktop: o rastreador YIN (`euterpes/dsp/pitch.py`, em Kotlin em
  `Listening.kt`) encontra a nota e a agulha mostra os cents, em relação à mais próxima ou à
  escolhida; tom de referência, contínuo ou tocado uma vez, para cada corda de instrumento ou
  qualquer nota, com Lá4 de 400 a 480 Hz. O Android pede acesso ao microfone na primeira vez; nada
  ouvido fica guardado.
- **Silêncio global do microfone** na barra inferior, como no desktop: quando ativo, nada ouve.
- **Opções**, página como no desktop: seis temas, atraso da imagem em relação ao som (0 a 500 ms: o
  cursor e toda exibição do pulso esperam pelo som, ajustado de ouvido com o metrônomo), Doar e sobre
  o programa.
- **Exibições do pulso**, como no desktop: além do pêndulo, uma barra de tempos, bola oscilante e
  círculo (página Metrônomo, *Exibir*); um toque nelas inicia e para o metrônomo.
- **O ícone** é adaptável, feito a partir do desenho do desktop (`tools/lyre.svg`) por
  `tools/make_icon.py`: o iniciador aplica sua máscara, e ícones temáticos tingem a lira.
- **Telefones** (retrato primeiro; um único aplicativo assume o layout de telefone em tela com
  largura menor que 600 dp ou altura menor que 480 dp, alternando ao girar tablet ou desdobrar
  telefone): Escrever, Praticar, Composição, Biblioteca e Opções (≡) na parte inferior; Afinador e
  Metrônomo abrem pela barra de controles; barra superior fina com nome da página (título da
  partitura em Escrever), Editar, Desfazer, Refazer, texto e comandos de arquivo; abas da faixa ao
  pé de Escrever, cada uma abrindo grupos num painel sobre a barra, com partitura ainda visível para
  tocar notas; texto no lugar da partitura; partitura gravada em papel de 100 mm de largura, para a
  pauta manter tamanho legível e a música fluir pela tela. Reproduzir, parar, posição, Afinador,
  Metrônomo, andamento (seu menu contém a chave do metrônomo), microfone e som permanecem visíveis. A
  Biblioteca põe os detalhes sob a árvore; controles de Metrônomo e Afinador quebram linha.

Ainda não estão no Android: letras e títulos pela faixa, arrastar notas, selecionar várias notas de
uma vez, Prática, Composição, soundfonts do desktop (a reprodução usa o sintetizador General MIDI do
Android), MP3, gráfico e resumo do afinador, importação, modos de rolagem e acompanhamento,
traduções e layout paisagem para telefone deitado (veja [telefones](../../../android/PHONES.md)).

## Compilar

O projeto Gradle fica em `android/`.

- Abra `android/` no Android Studio, ou execute `gradlew assembleDebug` ali com JDK 17 ou mais novo
  e Android SDK (API 35). No Windows, por exemplo:
  `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…` e depois
  `gradlew assembleDebug`.
- A compilação copia o pacote `euterpes` do repositório para o aplicativo, sem `ui/`, adaptadores do
  desktop e linha de comando, além da fonte Bravura e do ícone como recursos Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` instala num dispositivo ou
  emulador. Para experimentar o layout de tablet num emulador de telefone: `adb shell wm size
  2560x1600` e `adb shell wm density 320` (desfaça com `wm size reset` e `wm density reset`, que
  volta ao layout de telefone enquanto o aplicativo roda).

## Onde fica o código

| Parte | Local |
|---|---|
| Fachada chamada pelo Kotlin (biblioteca, gravação, MIDI, metrônomo, afinador) | `euterpes/mobile.py` |
| Layout de página compartilhado com a visualização do desktop | `euterpes/core/engraving/pages.py` |
| Caminhos do Android (`IS_ANDROID`, pasta privada do aplicativo) | `euterpes/paths.py` |
| A janela: trilho, barra inferior, Opções; escolha do layout | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Janela do telefone: barra superior, páginas ao pé, controles | `Phone.kt` |
| Páginas | `WritePage.kt`, `LibraryPage.kt`, `MetronomePage.kt`, `TunerPage.kt` |
| Desenho da partitura e cursor | `ScoreView.kt`, `Engraving.kt` |
| Estado e chamadas a Python | `AppState.kt`, `Python.kt` |
| Som: reprodução, cliques, tom | `Player.kt`, `Sound.kt` |
| Audição: microfone e rastreador YIN | `Listening.kt` (testes em `app/src/test/`) |
| Exportar: desenho PDF e PNG, contornos de glifos para SVG; renderização WAV | `Exports.kt`, `Rendering.kt` |
| Gravador SVG (núcleo compartilhado) | `euterpes/core/engraving/svg.py` |
| Cores e componentes copiados do desktop | `Theme.kt`, `Widgets.kt` |
| Testes da fachada | `tests/test_mobile.py` |
