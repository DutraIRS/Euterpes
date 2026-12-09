# Primeiros passos

## Requisitos

- Windows 10 ou posterior, de 64 bits, ou desktop Linux de 64 bits: testado no Debian 13; Ubuntu
  24.04 ou posterior e outras distribuições com glibc 2.39 ou posterior devem funcionar.
- Um dispositivo de saída de áudio.
- Opcional: teclado MIDI ou microfone, para [praticar](practice.md) e [gravar](recording.md).
- Opcional: [LilyPond](https://lilypond.org/) 2.24 ou posterior, para gerar partituras com qualidade
  de impressão.

## Instalar

1. Baixe o **Euterpes-Setup.exe** da [versão mais
   recente](https://github.com/DutraIRS/Euterpes/releases/latest) e execute-o. Ou extraia o
   **Euterpes-Portable.zip** e execute `Euterpes.exe`.
2. O instalador pergunta qual soundfont baixar, se alguma, e onde manter sua **biblioteca** de peças
   (*Documents\Euterpes\Library*, salvo outra escolha); veja [A
   biblioteca](library.md#escolher-onde-ela-fica). Uma instalação silenciosa aceita
   `/LIBRARY=<folder>` e `/SOUNDFONT=light|standard|best|none`.
3. O instalador também pode criar ícone na área de trabalho e associar arquivos `.ly` ao Euterpes,
   para um duplo clique abri-los. O Euterpes mantém uma janela: um arquivo aberto enquanto ele roda
   vai para essa janela, que pede para salvar alterações antes e é trazida à frente.

Todos os pacotes estão na [versão mais
recente](https://github.com/DutraIRS/Euterpes/releases/latest), cada um com checksum SHA-256 em
`SHA256SUMS.txt`:

| Pacote | Para | Como |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 e 11, 64 bits | Execute-o. Pergunta sobre soundfont e biblioteca, como acima. |
| **Euterpes-Portable.zip** | Windows, sem instalar | Extraia em qualquer lugar e execute `Euterpes.exe`. Configurações e registros ficam em `%LOCALAPPDATA%\Euterpes`, como na instalação, e a localização da biblioteca é pedida na primeira vez. |
| **Microsoft Store** | Windows | Obtenha na Store; a Store mantém atualizado. |
| **Euterpes-Linux-amd64.deb** | Debian e Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Qualquer Linux de 64 bits | Extraia em qualquer lugar e execute `Euterpes/Euterpes`. |
| **Euterpes-Linux-x86_64.flatpak** | Qualquer Linux com Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, depois `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Qualquer Linux com snapd | `sudo snap install euterpes`, ou pela [Snap Store](https://snapcraft.io/euterpes), que o mantém atualizado. |

O som precisa do PortAudio (`libportaudio2`), instalado pelo .deb; para gerar partituras com qualidade
de impressão, use `sudo apt install lilypond`. O Flatpak pode ler sua pasta pessoal e usa os
dispositivos de som; o snap solicita o mesmo pelas interfaces.

O Euterpes não precisa de conta nem de internet.

## A primeira execução

**Você deve ver** a página Escrever com o *Epitáfio de Seikilos* aberto: texto LilyPond à esquerda,
pauta à direita e barra de reprodução na parte inferior.

Duas coisas podem ser oferecidas, uma única vez:

- **Escolha sua biblioteca.** Selecione uma pasta para a [biblioteca](library.md). O padrão é
  *Documents\Euterpes\Library*. Dez peças para experimentar são colocadas ali. Após a instalação do
  Windows, que já perguntou, esta etapa é pulada e a biblioteca é preenchida imediatamente.
- **A Jornada de Orfeu.** Uma breve aventura que ensina o programa, uma habilidade por vez. Escolha
  *Começar a aventura* ou *Agora não*. Ela fica em **Ajuda** quando você quiser.

## A janela

A barra à esquerda escolhe a página:

| Página | Atalho | Para |
|---|---|---|
| Escrever | Ctrl+1 | O texto e a pauta. |
| Praticar | Ctrl+2 | Tocar sua parte. |
| Afinador | Ctrl+3 | Afinar um instrumento. |
| Metrônomo | Ctrl+4 | Um clique com um pêndulo que balança. |
| Biblioteca | Ctrl+5 | Suas peças. |

No fim da barra ficam **Doar** (o Euterpes é gratuito; Doar abre o Ko-fi) e **Opções** (Ctrl+,).

A barra inferior contém Tocar, Parar, andamento, botão do metrônomo, chaves de microfone e som
e contador de problemas do texto.

## Abrir uma partitura

Pressione **Ctrl+O** e escolha um arquivo `.ly`. Também é possível iniciar o Euterpes com um arquivo:
`Euterpes.exe piece.ly`, ou arrastar um arquivo do Explorador de Arquivos ou de um gerenciador de
arquivos para a janela: um arquivo `.ly` é aberto, e qualquer outro (MusicXML, MIDI, uma gravação,
uma página digitalizada) é importado. Para outros tipos, veja [Importar e exportar](import-export.md).

Pressione **Ctrl+S** para salvar. O Euterpes salva exatamente o texto exibido. Se outro programa tiver
alterado o arquivo desde que o Euterpes o leu, você é consultado antes, e essa versão é guardada ao
lado dele com outro nome.

## Temas e idioma

*Exibir ▸ Tema do programa* (ou Opções) oferece Seguir o Windows (no Linux, Seguir o sistema), Claro, Escuro,
Sépia, Meia-noite, Preto e Alto contraste. A escolha é lembrada. *Opções ▸ Geral ▸ Idioma* escolhe
o idioma, usado a partir da próxima execução, e *Opções ▸ Acessibilidade*, o tamanho do programa
inteiro, de 100 a 200%. Opções também tem *Quebrar linhas longas
do editor na borda da janela*: desativado por padrão, para um compasso longo permanecer numa linha
do texto; marque para quebrar o texto na largura do painel.

## Atualizações

Cerca de quatro segundos após iniciar, o Euterpes faz uma requisição HTTPS para
`https://dutrairs.github.io/Euterpes/version.json`. Envia a versão do programa no agente de usuário e
nada mais. Se houver versão mais nova, um aviso diz em uma frase o que há de novo e oferece
**Baixar** uma vez por versão. **Baixar** abre a Snap Store num snap, o `.deb` mais recente numa instalação por `.deb`, a Microsoft Store no Windows
e, nos demais casos, os downloads do site. No Windows, o aviso espera até a Microsoft Store oferecer
a nova versão, o que pode levar alguns dias após o lançamento. Falhas são silenciosas.

Para desligar essa procura, desmarque *Ajuda ▸ Procurar atualizações ao iniciar* ou *Procurar
atualizações ao iniciar* em Opções.

## Desinstalar

Use *Configurações ▸ Aplicativos* ou o desinstalador na pasta de instalação. Ele mostra uma caixa
desmarcada, **Delete the library, the settings, the logs and the caches** (o texto dessa caixa só existe
em inglês): clique em *OK* sem marcá-la e somente o programa é removido, para reinstalar sem perder
nada. Veja
[Privacidade](privacy.md#onde-seus-dados-ficam) para saber o que fica onde.

## Executar a partir do código-fonte

Desenvolvedores podem executar o Euterpes em Python 3.12; veja [Desenvolvimento](development.md).
