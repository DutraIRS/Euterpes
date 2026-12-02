# Suas próprias soundfonts

O Euterpes toca com um sintetizador embutido pequeno e não precisa de mais nada. Para um som mais
natural, baixe uma de três soundfonts gratuitas em Opções ou traga qualquer arquivo SoundFont 2
(`.sf2`). O programa não traz nenhuma incluída e só baixa uma quando você pede.

## Pelo instalador

O instalador do Windows tem uma página Som que oferece uma de três soundfonts General MIDI gratuitas,
ou nenhuma:

| Escolha | Soundfont | Tamanho | Licença |
|---|---|---|---|
| Nenhuma | o sintetizador embutido | nada para baixar | |
| Leve | TimGM6mb | cerca de 6 MB | GPL 2 |
| Padrão (recomendada) | GeneralUser GS 2.0.3 | cerca de 32 MB | Licença GeneralUser GS |
| Melhor | MuseScore General | cerca de 216 MB | MIT |

O arquivo é baixado durante a instalação, com barra de progresso, de um endereço que identifica uma
versão fixa, e conferido pelo checksum SHA-256 dessa versão; um arquivo que não corresponda é
recusado. Ele fica na pasta `Soundfonts` dos dados locais do Euterpes, escolhido para a música e para
o tom do afinador (seu piano de cauda) e listado em Soundfonts instaladas nas Opções. Se o download
falhar ou for cancelado, o Euterpes é instalado com o sintetizador embutido.

Uma instalação silenciosa não baixa nada sem pedido: `/SOUNDFONT=light`, `standard` ou `best`.

## Baixar uma pelas Opções

Abra Opções e vá a Som. Em *Soundfonts gratuitas para baixar* estão as três do instalador (Leve,
Padrão e Melhor, como na tabela), cada uma com tamanho e licença.

Abaixo delas, em *Só por diversão*, há outras brincalhonas que o instalador não oferece:

| Soundfont | Tamanho | Licença | O que é |
|---|---|---|---|
| Chiptune: THV bChipFreak | cerca de 1 MB | CC BY 4.0, Jayvee Enaguas | estilo 8 bits, todo instrumento General MIDI em ondas quadradas, dente de serra e ruído (em desenvolvimento) |
| Toy keyboard: Hi-Fi Toy Keyboard | cerca de 9 MB | CC0 | harpa, acordeão, flauta, celesta e mais, de brinquedo |
| Cartoon: LibreAnimals | cerca de 1 MB | CC0 | alguns sons de jogos de desenho animado: piano, marimba, harpa submarina, coro |

Não servem para qualquer peça (a de desenho animado tem quatro instrumentos, e as outras deixam de fora alguns instrumentos General MIDI, que então tocam como piano).

- **Baixar** obtém o arquivo, com barra de progresso e **Cancelar**, no mesmo endereço fixo do
  instalador, e só o mantém se o checksum SHA-256 estiver correto. Ele toca a música imediatamente
  (com o piano de cauda); o botão passa a dizer *Em uso*.
- **Usar** volta para uma baixada anteriormente, sem outro download. Trocar nunca exclui as demais.
- **Excluir** remove-a do computador, após confirmação. Se ela estiver em uso, o sintetizador
  embutido assume.

As soundfonts baixadas ficam na pasta `Soundfonts` dos dados locais do Euterpes, ao lado de qualquer
cópia acrescentada, e também aparecem em Soundfonts instaladas. **Abrir a pasta de soundfonts**
mostra essa pasta, para ver os arquivos ou colocar outros ali manualmente.

## Adicionar uma

Qualquer arquivo SoundFont 2 que você tenha é bem-vindo, independentemente da origem.

Abra Opções e vá a Som.

1. Pressione Adicionar uma soundfont e escolha um arquivo `.sf2`. Marque antes “Manter uma cópia na
   pasta própria deste programa” se quiser copiar o arquivo para `Soundfonts` nos dados locais do
   Euterpes; caso contrário, ele permanece onde está e é lido dali.
2. Os presets do arquivo são listados (nome, banco, programa). O primeiro toca a música
   imediatamente.
3. Escolha “Som da música” e “Som do tom do afinador” nas listas. O tom do afinador é o tom simples
   se você não escolher um preset. Um preset com amostra em repetição sustenta o tom pelo tempo
   desejado; uma amostra única (uma bateria, por exemplo) toca uma vez.
4. Suas soundfonts aparecem em “Suas soundfonts”, cada uma com **Usar** ou **Em uso** (a que está
   tocando fica em negrito) e **Excluir**. Excluir remove, após confirmação, uma cópia feita pelo
   Euterpes; um arquivo mantido no local apenas sai da lista. Seu arquivo original nunca é
   excluído. “Sintetizador embutido”, na mesma lista, para de usar soundfont e mantém o arquivo.

As mudanças valem na hora, sem reiniciar o som. Se o arquivo não puder ser lido (danificado, não for
SoundFont 2, tiver sido movido ou excluído), Opções explica o motivo e o sintetizador embutido toca.

## O que é compatível

Presets e instrumentos, extensões de tecla e velocidade, tecla raiz e afinação, repetição, envelope
de volume (atraso, ataque, sustentação inicial, decaimento, sustentação e liberação) e atenuação.
Filtros, moduladores, efeitos, panorâmica e arquivos SoundFont 3 (comprimidos) não são compatíveis.
As amostras são lidas do arquivo quando tocadas pela primeira vez, de modo que um arquivo grande
consome pouca memória.

## Exportações

A exportação WAV e MP3, a primeira reprodução do áudio de uma peça na biblioteca e o comando
`render --soundfont` da linha de comando usam o preset escolhido para a música (a linha de comando
usa somente o arquivo indicado). O clique do metrônomo é sempre o embutido.

## Privacidade

Nada é enviado. O caminho do seu arquivo fica nas preferências deste computador. Um download, pelo
instalador ou pelas Opções e somente quando você escolhe, apenas busca o arquivo no local publicado
(GitHub para as opções leve e padrão; o espelho MuseScore no OSU Open Source Lab para a melhor).
