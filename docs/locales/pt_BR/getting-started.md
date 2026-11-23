# Primeiros passos

## Requisitos

- Windows 10 ou posterior, de 64 bits, ou um desktop Linux de 64 bits: testado no Debian 13; o Ubuntu 24.04 ou posterior e outras distribuições com glibc 2.39 ou posterior devem funcionar.
- Um dispositivo de saída de som.
- Opcional: um teclado MIDI ou um microfone, para [praticar](practice.md) e [gravar](recording.md).
- Opcional: [LilyPond](https://lilypond.org/) 2.24 ou posterior, para gravação de qualidade gráfica.
- Opcional: [Audiveris](https://audiveris.github.io/audiveris/), para ler partituras digitalizadas.

## Instalar

1. Baixe o **Euterpes-Setup.exe** da [versão mais recente](https://github.com/DutraIRS/Euterpes/releases/latest) e execute-o. Ou descompacte o **Euterpes-Portable.zip** e execute `Euterpes.exe`.
2. O instalador também pode criar um ícone na área de trabalho e associar arquivos `.ly` ao Euterpes, para abri-los com um duplo clique.

No Linux, instale o **Euterpes-Linux-amd64.deb** no Debian ou Ubuntu (`sudo apt install ./Euterpes-Linux-amd64.deb`), ou descompacte o **Euterpes-Linux-x86_64.tar.gz** onde quiser e execute `Euterpes/Euterpes`. O som precisa do PortAudio (`libportaudio2`), que o .deb instala; para gravação com qualidade de impressão, `sudo apt install lilypond`.

O Euterpes não precisa de conta nem de internet.

## A primeira abertura

**Você deve ver** a página Write com a *Song of Seikilos* aberta: o texto LilyPond à esquerda, a pauta à direita e a barra de reprodução embaixo.

Uma única vez, duas coisas podem ser oferecidas:

- **Choose your library.** Escolha uma pasta para sua [biblioteca](library.md). O padrão é *Documents\Euterpes\Library*. Sete peças para experimentar são colocadas lá.
- **Orpheus' Journey.** Uma breve aventura que ensina o programa, habilidade por habilidade. Escolha *Begin the adventure* ou *Not now*. Ela fica no menu **Help**.

## A janela

Uma barra à esquerda escolhe a página:

| Página | Atalho | Para |
|---|---|---|
| Write | Ctrl+1 | O texto e a pauta. |
| Practice | Ctrl+2 | Tocar sua parte. |
| Tuner | Ctrl+3 | Afinar um instrumento. |
| Metronome | Ctrl+4 | Um clique com pêndulo oscilante. |
| Composition | Ctrl+5 | Adicionar pautas de instrumentos. |
| Library | Ctrl+6 | Suas peças. |

Abaixo ficam **Donate** (o Euterpes é gratuito; Donate abre o Ko-fi) e **Options** (Ctrl+,).

A barra inferior tem Play, Stop, o andamento, um botão para o metrônomo, as chaves de microfone e som e um contador de problemas do texto.

## Abrir uma partitura

Pressione **Ctrl+O** e escolha um arquivo `.ly`. Você também pode iniciar o Euterpes com um arquivo: `Euterpes.exe piece.ly`. Para outros tipos de arquivo, veja [Importar e exportar](import-export.md).

Pressione **Ctrl+S** para salvar. O Euterpes salva exatamente o texto que você vê.

## Temas

*View ▸ Theme* (ou Options) oferece Follow Windows (no Linux, Follow the system), Light, Dark, Sepia, Midnight e High contrast. A escolha é lembrada.

## Atualizações

Cerca de quatro segundos após iniciar, o Euterpes faz uma única requisição HTTPS a `https://dutrairs.github.io/Euterpes/version.json`. Ela envia a versão do programa no agente de usuário e nada mais. Se houver versão mais nova, um pequeno aviso oferece **Download** (abre a página de versões); ele aparece uma vez por versão. Falhas são silenciosas.

Para desligar a verificação, desmarque *Help ▸ Check for updates at startup* ou *Check for updates at startup* em Options.

## Desinstalar

Use *Configurações ▸ Aplicativos* ou o desinstalador na pasta de instalação. Ele pergunta se deve apagar **sua biblioteca e todos os dados do Euterpes** (configurações, registros, caches, cópias de soundfonts). O padrão é manter tudo, para você reinstalar sem perder nada. Veja [Privacidade](privacy.md) para saber o que fica onde.

## Executar a partir do código-fonte

Desenvolvedores podem executar o Euterpes a partir de um ambiente Python 3.12; veja [Desenvolvimento](development.md).
