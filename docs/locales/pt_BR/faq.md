# Perguntas frequentes

### O Euterpes é gratuito?

Sim. É gratuito e de código aberto, colocado em domínio público sob a [Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Você pode apoiá-lo com **Doar** (Ko-fi) no programa ou no [site](https://dutrairs.github.io/Euterpes/).

### Está pronto para o uso diário?

É software pré-alfa. Funciona e seus testes são rigorosos, mas ainda não há uma versão estável. Guarde uma cópia das partituras importantes.

### Precisa de internet?

Não. Tudo funciona off-line. A única requisição própria é uma pequena verificação de atualização ao iniciar, que pode ser desligada. Veja [Privacidade](privacy.md).

### Aceita qualquer arquivo LilyPond?

Não. O Euterpes lê a parte comum do LilyPond. O restante fica no texto, nunca é apagado e aparece como problema. Veja [Texto da partitura](score-text.md).

### Preciso ter o LilyPond instalado?

Não. O Euterpes desenha, toca, exporta e edita partituras sem ele. O LilyPond é opcional, para PDF, PNG e SVG com qualidade de impressão e visualização prévia. Veja [Gravação com o LilyPond](lilypond.md).

### Por que a reprodução não faz som?

Verifique se o Windows tem dispositivo de saída ativo, se o Euterpes não está silenciado no mixer e se a chave de **alto-falante** da barra inferior não está desligada (**Ctrl+Shift+K** alterna).

### A partitura não acompanha minha digitação

Ela acompanha um instante depois de você parar. Se uma linha está sublinhada, há um problema no texto; passe o mouse sobre ela.

### Posso importar digitalização, MIDI ou MusicXML?

Sim: *Arquivo ▸ Importar…*. MusicXML, MIDI e LaTeX são lidos diretamente. Digitalizações (PDF, PNG, JPG, TIFF) são lidas pelo [Audiveris](https://audiveris.github.io/audiveris/), incluído no Euterpes; é experimental, então confira o resultado. Veja [Importar e exportar](import-export.md).

### Posso tocar uma peça e obter a partitura?

Sim, com teclado MIDI, teclas da tela ou microfone: *Arquivo ▸ Gravar pelo teclado ou pelo microfone…*. Veja [Gravar em notação](recording.md).

### Posso praticar com microfone ou teclado MIDI?

Sim. Na página Praticar, escolha em *Você toca com* um teclado MIDI ou microfone (uma voz por vez). Se notas tocadas no tempo forem contadas como atrasadas, meça o atraso de entrada. Veja [Praticar](practice.md).

### Posso usar meus próprios sons de instrumento?

Sim: *Opções ▸ Som* adiciona um arquivo SoundFont 2 (`.sf2`). Veja [Reprodução e metrônomo](playback.md#sua-propria-soundfont).

### Meu microfone é gravado?

Não. O microfone só abre enquanto o afinador, a prática ou a gravação ouve. O som é analisado ao chegar e nunca guardado ou enviado. Veja [Privacidade](privacy.md#o-microfone).

### O Euterpes verifica atualizações?

Sim, uma vez ao iniciar: uma requisição por um arquivo pequeno no site do projeto, sem informações sobre você ou suas partituras. Uma versão nova gera aviso uma vez. Desative em *Ajuda ▸ Verificar atualizações ao iniciar*.

### Como desinstalo e o que acontece com meus arquivos?

Use *Configurações ▸ Aplicativos*. O desinstalador pergunta se deve excluir a biblioteca e todos os dados; o padrão é mantê-los. Partituras salvas em outros locais são sempre preservadas. Veja [Primeiros passos](getting-started.md#desinstalar).

### Em quais idiomas ele está disponível?

A interface está em inglês e português do Brasil; acompanha o idioma do sistema, e *Opções* permite outro. Esta documentação também está disponível em árabe, alemão, espanhol, francês, italiano, japonês, coreano, português do Brasil, russo e chinês simplificado (algumas páginas recorrem ao inglês).

### Onde relato um defeito?

*Ajuda ▸ Relatar um problema…* abre o formulário no [rastreador de problemas do GitHub](https://github.com/DutraIRS/Euterpes/issues), e *Ajuda ▸ Abrir a pasta de registros* mostra os registros guardados somente no computador. Se aparecer uma janela de erro, **Relatar no GitHub…** copia o relatório. Inclua os passos e, se puder compartilhar, uma partitura pequena.
