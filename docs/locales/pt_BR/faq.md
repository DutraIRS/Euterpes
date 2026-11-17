# Perguntas frequentes

## O Euterpes está pronto para editar partituras no dia a dia?

Não. É um software em pré-alfa. Mantenha cópias de segurança dos arquivos de origem e espere limitações no analisador ou na interface. Ainda não há uma versão estável.

## Ele é compatível com qualquer arquivo LilyPond?

Não. O Euterpes analisa um subconjunto documentado e em evolução. A sintaxe não compatível pode ser preservada no texto, mas aparecer incompleta ou diferente na visualização ao vivo. O LilyPond continua sendo a referência para a gravação completa.

## Preciso ter o LilyPond instalado?

Não para usar a visualização interativa integrada da partitura. O LilyPond é opcional e usado na integração de visualização/saída gravada. Evite compilar arquivos `.ly` não confiáveis, pois o LilyPond permite Scheme executável.

## Por que a reprodução está sem som?

Verifique se o Windows tem um dispositivo de saída ativo e se o Euterpes não está silenciado no mixer de volume. O hardware de áudio e os drivers variam; teste a reprodução na máquina de destino.

## Posso importar uma digitalização ou um arquivo MIDI?

O trabalho de importação está em andamento. Não conte com um fluxo de importação específico a menos que ele esteja presente e documentado na versão exata que você usa. O roteiro inclui reconhecimento de partituras por mecanismos OMR externos e caminhos de conversão; isso não equivale a um recurso OCR lançado e estável.

## Posso praticar com um microfone ou teclado MIDI?

São direções planejadas, não funcionalidades atualmente prometidas aos usuários finais. Consulte o [roteiro](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md).

## Onde posso relatar um defeito?

Use o [rastreador de problemas do GitHub](https://github.com/DutraIRS/Euterpes/issues). Inclua o sistema operacional, a versão do Python, as etapas para reproduzir o problema e um arquivo de partitura mínimo, se for seguro compartilhá-lo.
