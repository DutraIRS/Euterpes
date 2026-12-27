# Seus próprios soundfonts

O Euterpes toca com um pequeno sintetizador interno e não precisa de mais nada. Para um som mais
natural, baixe um dos soundfonts gratuitos oferecidos em Opções ou traga qualquer arquivo SoundFont 2
(`.sf2`) que você tenha. O programa não traz nenhum incluído e só baixa um quando você pede.

## Pelo instalador

O instalador do Windows tem uma página Sound que oferece um de três soundfonts General MIDI gratuitos,
ou nenhum. A página Sound do instalador está só em inglês, então suas opções aparecem aqui com os nomes que ele mostra:

| Escolha | Soundfont | Tamanho | Licença |
|---|---|---|---|
| None | o sintetizador interno | nada para baixar | |
| Light | TimGM6mb | cerca de 6 MB | GPL 2 |
| Standard (recommended) | GeneralUser GS 2.0.3 | cerca de 32 MB | Licença GeneralUser GS |
| Best | MuseScore General | cerca de 216 MB | MIT |

O arquivo é baixado durante a instalação, com barra de progresso, de um endereço fixo, e conferido
pelo checksum SHA-256 de uma versão conhecida dele; um arquivo que não corresponda é
recusado. Ele fica na pasta `Soundfonts` dos dados locais do Euterpes, escolhido para a música e para
o tom do afinador (seu piano de cauda) e listado em *Seus soundfonts* nas Opções. Se o
download falhar ou for cancelado, o Euterpes é instalado com o sintetizador interno.

Uma instalação silenciosa não baixa nada sem pedido: `/SOUNDFONT=light`, `standard` ou `best`.

## Baixar um pelas Opções

Abra Opções e vá a Som. Em *Soundfonts gratuitos para baixar* estão os três do instalador (Leve,
Padrão e Melhor; na tabela acima, Light, Standard e Best), cada um com tamanho e licença. Abaixo deles, em *Só por
diversão*, há outros, divertidos, que o instalador não oferece:

| Soundfont | Tamanho | Licença | O que é |
|---|---|---|---|
| Chiptune: THV bChipFreak | cerca de 1 MB | CC BY 4.0, Jayvee Enaguas | estilo 8 bits, todo instrumento General MIDI em ondas quadradas, dente de serra e ruído (em desenvolvimento) |
| Toy keyboard: Hi-Fi Toy Keyboard | cerca de 9 MB | CC0 | harpa, acordeão, flauta, celesta e mais, de brinquedo |
| Cartoon: LibreAnimals | cerca de 1 MB | CC0 | alguns sons de jogos de desenho animado: piano, marimba, harpa submarina, coro |

Não servem para qualquer peça (o de desenho animado tem quatro instrumentos, e os outros deixam de fora alguns instrumentos General MIDI, que então tocam como piano).

- **Baixar** obtém o arquivo, com barra de progresso e **Cancelar**, num endereço fixo (para os
  três do instalador, o do próprio instalador), e só o mantém se o checksum SHA-256 estiver correto. Ele toca a música imediatamente
  (com o piano de cauda); o botão passa a dizer *Em uso*.
- **Usar** volta para um baixado anteriormente, sem outro download. Trocar nunca exclui os demais.
- **Excluir** remove-o do computador, após confirmação. Se ele estiver em uso, o sintetizador
  interno assume.

Os soundfonts baixados ficam na pasta `Soundfonts` dos dados locais do Euterpes, ao lado de qualquer
cópia acrescentada, e também aparecem em *Seus soundfonts*. **Abrir a pasta de soundfonts**
mostra essa pasta, para ver os arquivos ou colocar outros ali manualmente.

## Adicionar um

Qualquer arquivo SoundFont 2 que você tenha é bem-vindo, independentemente da origem.

Abra Opções e vá a Som.

1. Pressione *Adicionar um soundfont…* e escolha um arquivo `.sf2`. Marque antes “Guardar uma cópia na
   pasta do próprio programa” se quiser copiar o arquivo para `Soundfonts` nos dados locais do
   Euterpes; caso contrário, ele permanece onde está e é lido dali.
2. Os presets do arquivo são listados (nome, banco, programa). O primeiro toca a música
   imediatamente.
3. Escolha “Som da música” e “Som do tom do afinador” nas listas, e pressione **Aplicar** ou
   **OK**. O tom do afinador recebe o mesmo preset da música quando um soundfont é adicionado ou usado; escolha outro, ou *Tom de afinação simples*, na lista dele. Um preset com amostra em repetição sustenta o tom pelo tempo
   desejado; uma amostra sem repetição (a de um tambor, por exemplo) soa uma vez.
4. Seus soundfonts aparecem em “Seus soundfonts”, cada um com **Usar** ou **Em uso** (o que está
   tocando fica em negrito) e **Excluir** ou **Remover da lista**. **Excluir** remove, após
   confirmação, uma cópia feita pelo Euterpes; **Remover da lista** esquece um arquivo
   usado onde está e deixa o arquivo lá. Seu arquivo original nunca é
   excluído. “Sintetizador interno”, na mesma lista, para de usar um soundfont e mantém o arquivo.

Adicionar, **Usar**, **Excluir** e **Remover da lista** valem na hora, sem esperar por **Aplicar**
e sem reiniciar o som. Se o arquivo não puder ser lido (danificado, não for
SoundFont 2, tiver sido movido ou excluído), Opções explica o motivo e o sintetizador interno toca.

## O que é compatível

Presets e instrumentos, extensões de tecla e velocidade, tecla raiz e afinação, repetição, envelope
de volume (atraso, ataque, sustentação inicial, decaimento, sustentação e liberação) e atenuação.
Filtros, moduladores, efeitos, panorâmica e arquivos SoundFont 3 (comprimidos) não são compatíveis.
As amostras são lidas do arquivo quando tocadas pela primeira vez, de modo que um arquivo grande
consome pouca memória.

## Exportações

A exportação WAV, FLAC, MP3 e Ogg Vorbis, o áudio de uma peça adicionada à biblioteca e o comando
`render --soundfont` da linha de comando usam o preset escolhido para a música (a linha de comando
usa somente o arquivo indicado). O clique do metrônomo é sempre o interno.

## Privacidade

Nada é enviado. O caminho do seu arquivo fica nas preferências deste computador. Um download, pelo
instalador ou pelas Opções e somente quando você escolhe, apenas busca o arquivo no local publicado
(GitHub para Light e Standard, o teclado de brinquedo e o de desenho animado; o espelho do
MuseScore no OSU Open Source Lab para Best; e o Internet Archive para o chiptune).

## No Android

*Opções ▸ Som* do telefone adiciona qualquer arquivo SoundFont 2 e baixa a mesma lista, cada um
conferido pelo seu SHA-256. A partitura toca no som escolhido depois que o telefone a renderiza; o
tom do afinador continua sendo o simples. Veja [Euterpes no Android](android.md).
