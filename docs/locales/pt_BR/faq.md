# Perguntas frequentes

### O Euterpes é gratuito?

Sim. É gratuito e de código aberto, colocado em domínio público sob a [Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Você pode apoiá-lo com **Doar** (Ko-fi) no programa ou no [site](https://dutrairs.github.io/Euterpes/).

### Está pronto para o uso diário?

Sim. O Euterpes é estável desde a 1.0, e seus testes são rigorosos. O aplicativo Android ainda é alfa. Guarde uma cópia das partituras importantes.

### Funciona no Android?

Sim, como alfa, em tablets e telefones: o mesmo editor, a reprodução (também num soundfont), a prática, a gravação em notação, a importação e a digitalização de uma página com a câmera, o afinador, o metrônomo e a biblioteca, adaptados ao toque. Digitalizar precisa dos modelos de leitura, que vêm com o aplicativo pelo Google Play. O jogo de ritmo e a leitura à primeira vista também estão no aplicativo, como abas da página Praticar; o ditado existe só no desktop. Veja [Euterpes no Android](android.md), que também explica como compilar o aplicativo.

### Precisa de internet?

Não. Tudo funciona off-line. A única requisição própria é uma pequena verificação de atualização ao iniciar, que pode ser desligada. Veja [Privacidade](privacy.md).

### Aceita qualquer arquivo LilyPond?

Não. O Euterpes lê a parte comum do LilyPond. O restante fica no texto, nunca é apagado e aparece como problema. Veja [Texto da partitura](score-text.md).

### Preciso ter o LilyPond instalado?

Não. O Euterpes desenha, toca, exporta e edita partituras sem ele. O LilyPond é opcional, para PDF, PNG e SVG com qualidade de impressão e uma visualização de impressão. Veja [Gerar a partitura com o LilyPond](lilypond.md).

### Por que a reprodução não faz som?

Verifique se o Windows tem dispositivo de saída ativo, se o Euterpes não está silenciado no mixer e se a chave de **alto-falante** da barra inferior não está desligada (**Ctrl+Shift+K** alterna).

### A partitura não acompanha minha digitação

Ela acompanha um instante depois de você parar. Se uma linha está sublinhada, há um problema no texto; passe o mouse sobre ela.

### Posso importar digitalização, MIDI ou MusicXML?

Sim: *Arquivo ▸ Importar…*, ou solte o arquivo na janela. MusicXML, MEI, ABC, MIDI e LaTeX são lidos diretamente. Digitalizações e imagens (PDF, PNG, JPG, TIFF, SVG) são lidas pelo [homr](https://github.com/liebharc/homr), incluído no Euterpes, e uma gravação de uma só voz (WAV, MP3, FLAC, Ogg) é transcrita de ouvido. Os dois são experimentais, então confira o resultado. No Android, Importar lê os mesmos arquivos, exceto que uma página digitalizada precisa ser uma imagem PNG ou JPEG, e *Digitalizar* fotografa uma com a câmera. Veja [Importar e exportar](import-export.md).

### Posso tocar uma peça e obter a partitura?

Sim, com teclado MIDI, teclas da tela ou microfone: *Arquivo ▸ Gravar do teclado ou microfone…*, ou **Gravar** na faixa. No Android, **Gravar** fica na página Escrever (no menu ⋮ no telefone). Veja [Gravar em notação](recording.md).

### Posso praticar com microfone ou teclado MIDI?

Sim. Na página Praticar, escolha em *Entrada* um teclado MIDI ou microfone (uma voz por vez). Se notas tocadas no tempo forem contadas como atrasadas, meça o atraso de entrada. Veja [Praticar](practice.md).

### Posso usar meus próprios sons de instrumento?

Sim: *Opções ▸ Som* baixa um dos soundfonts gratuitos da lista, ou adiciona qualquer arquivo SoundFont 2 (`.sf2`) que você tenha, no desktop e no Android. Veja [Seus próprios soundfonts](soundfonts.md).

### Meu microfone é gravado?

Só se você pedir. O microfone só abre enquanto o afinador, a prática ou a gravação ouve. O som é analisado ao chegar e nunca enviado. Ele só é guardado num caso: você marca **Gravar esta rodada** na página Praticar e toca com o microfone; a gravação fica então no seu computador até você apagá-la. Veja [Privacidade](privacy.md#o-microfone).

### O Euterpes verifica atualizações?

Sim, uma vez ao iniciar: uma requisição por um arquivo pequeno no site do projeto, sem informações sobre você ou suas partituras. Uma versão nova gera aviso uma vez. Desative em *Ajuda ▸ Procurar atualizações ao iniciar*.

### Como desinstalo e o que acontece com meus arquivos?

Use *Configurações ▸ Aplicativos*. O desinstalador pergunta se deve excluir a biblioteca e todos os dados; o padrão é mantê-los. Partituras salvas em outros locais são sempre preservadas. Veja [Primeiros passos](getting-started.md#desinstalar).

### Em quais idiomas ele está disponível?

O programa e a documentação estão disponíveis em árabe, alemão, inglês, espanhol, francês, italiano, japonês, coreano, português do Brasil, russo e chinês simplificado. O programa acompanha o idioma do sistema, e *Opções* permite escolher outro.

### Posso deixar o programa maior, ou sem movimento?

Sim, no desktop: *Opções ▸ Acessibilidade* define o **Tamanho do programa** (de 100% a 200%, a partir da próxima execução). **Movimento calmo** para as pulsações, explosões e outros movimentos, e **Cores do resultado** pode deixar o vermelho e o verde fora da prática. Veja [Opções](options.md#acessibilidade).

### Onde relato um defeito?

*Ajuda ▸ Relatar um problema…* abre o formulário no [rastreador de problemas do GitHub](https://github.com/DutraIRS/Euterpes/issues), e *Ajuda ▸ Abrir a pasta do registro* mostra o registro do programa, guardado somente no seu computador. Se aparecer uma janela de erro, **Relatar no GitHub…** copia um relatório para colar no formulário. Inclua os passos para reproduzir e, se puder compartilhar, uma partitura pequena.
