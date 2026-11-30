# Perguntas frequentes

### O Euterpes é gratuito?

Sim. É gratuito e de código aberto, liberado ao domínio público sob [a Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Você pode apoiá-lo com **Donate** (Ko-fi) no programa ou no [site](https://dutrairs.github.io/Euterpes/).

### Está pronto para o uso diário?

É software pré-alfa. Funciona e seus testes são rigorosos, mas ainda não há versão estável. Guarde uma cópia das partituras que importam para você.

### Precisa de internet?

Não. Tudo funciona off-line. A única requisição própria é uma pequena verificação de atualização ao iniciar, que você pode desligar. Veja [Privacidade](privacy.md).

### Suporta qualquer arquivo LilyPond?

Não. O Euterpes lê a parte comum do LilyPond. Todo o resto é mantido no texto, nunca apagado, e mostrado como problema. Veja [Texto da partitura](score-text.md).

### Preciso ter o LilyPond instalado?

Não. O Euterpes desenha, toca, exporta e edita partituras sem ele. O LilyPond é opcional, para PDF, PNG e SVG de qualidade gráfica e uma visualização de impressão. Veja [Gravação com o LilyPond](lilypond.md).

### Por que a reprodução está muda?

Verifique se o Windows tem um dispositivo de saída ativo, se o Euterpes não está mudo no mixer de volume e se a chave de **som** da barra inferior não está no mudo (**Ctrl+Shift+K** a alterna).

### A partitura não acompanha o que digito

Ela acompanha um instante depois de você parar de digitar. Se uma linha está sublinhada, há um problema no texto; deixe o mouse sobre ela.

### Posso importar uma digitalização, um arquivo MIDI ou MusicXML?

Sim: *File ▸ Import…*. MusicXML, MIDI e LaTeX são lidos diretamente. Digitalizações (PDF, PNG, JPG, TIFF) são lidas pelo [Audiveris](https://audiveris.github.io/audiveris/), que vem com o Euterpes; o recurso é experimental, então confira o resultado com a página. Veja [Importar e exportar](import-export.md).

### Posso tocar uma peça e obter a partitura?

Sim, com um teclado MIDI, as teclas da tela ou um microfone: *File ▸ Record from keyboard or microphone…*. Veja [Gravar em notação](recording.md).

### Posso praticar com microfone ou teclado MIDI?

Sim. Na página Practice, escolha em *You play on* um teclado MIDI ou o microfone (uma voz por vez). Se notas tocadas no tempo contam como atrasadas, meça o atraso de entrada. Veja [Praticar](practice.md).

### Posso usar meus próprios sons de instrumentos?

Sim: *Options ▸ Sound* adiciona um arquivo SoundFont 2 (`.sf2`). Veja [Reprodução e metrônomo](playback.md).

### Meu microfone é gravado?

Não. O microfone só abre enquanto o afinador, a prática ou a gravação escutam. O som é analisado ao chegar e nunca é guardado nem enviado. Veja [Privacidade](privacy.md).

### O Euterpes verifica atualizações?

Sim, uma vez ao iniciar: uma requisição de um arquivo pequeno do site do projeto, sem nada sobre você ou suas partituras. Uma versão mais nova gera um aviso, uma vez. Desligue em *Help ▸ Check for updates at startup*.

### Como desinstalo e o que acontece com meus arquivos?

Use *Configurações ▸ Aplicativos*. O desinstalador pergunta se deve apagar sua biblioteca e todos os dados do Euterpes; o padrão é mantê-los. Partituras salvas em outro lugar são sempre mantidas. Veja [Primeiros passos](getting-started.md).

### Que idiomas ele fala?

A interface do programa está em inglês e em português do Brasil; ela segue o idioma do sistema, e *Opções* escolhe outro. Esta documentação também existe em árabe, alemão, espanhol, francês, italiano, japonês, coreano, português do Brasil, russo e chinês simplificado (algumas páginas recorrem ao inglês).

### Onde relato um defeito?

*Help ▸ Report a problem…* abre o formulário no [rastreador de problemas do GitHub](https://github.com/DutraIRS/Euterpes/issues), e *Help ▸ Open the log folder* mostra o registro do programa, guardado só no seu computador. Se aparecer uma janela de erro, **Report on GitHub…** copia um relatório para colar no problema. Inclua os passos para reproduzir e, se puder, uma pequena partitura.
