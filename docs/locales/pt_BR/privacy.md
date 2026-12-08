# Privacidade

## O que sai do seu computador

**Nada, além de uma pequena verificação de atualização e dos downloads que você solicita.** O
Euterpes não tem contas, telemetria nem anúncios e não carrega nada da internet durante o trabalho.
Estas são todas as solicitações de rede que ele pode fazer:

| Quando | O Euterpes contata | O que é enviado |
|---|---|---|
| Cerca de 4 segundos após iniciar (pode ser desligado) | `https://dutrairs.github.io/Euterpes/version.json` | Uma requisição HTTPS pelo arquivo, com o cabeçalho `User-Agent: Euterpes/<version>`. Nenhuma partitura, configuração ou identificação. Falhas são silenciosas. |
| Você clica em um link da web, em **Doar**, em *Ajuda ▸ Documentação* ou em **Baixar** no aviso de atualização | Seu navegador abre a página | Nada partindo do Euterpes. |
| Você escolhe **Relatar no GitHub…** na janela de erro | O navegador abre um formulário de nova ocorrência, vazio, com um título | Nada até você colar o relatório e enviá-lo. |
| Durante a instalação, se escolheu um soundfont na página Sound do instalador | GitHub, ou o espelho MuseScore no OSU Open Source Lab para a melhor opção | Um download HTTPS do arquivo. Nada sobre você ou seu computador. |
| Você pressiona **Baixar** ao lado de um soundfont gratuito em *Opções ▸ Som* | Os endereços do instalador para os três dele; o GitHub ou o Internet Archive para os mais lúdicos | Um download HTTPS do arquivo, com `User-Agent: Euterpes/<version>`, mantido apenas se o checksum SHA-256 estiver certo. Nada sobre você ou seu computador. |
| Você adiciona um bloco de texto LaTeX, nenhum programa LaTeX é encontrado e você aceita baixar o Tectonic (Windows) | GitHub, para uma versão fixa do Tectonic | Um download HTTPS, mantido apenas se o checksum SHA-256 estiver certo. Na primeira vez que o Tectonic compõe um bloco, ele mesmo baixa da internet os pacotes TeX de que precisa. |

Para interromper a verificação de atualização, desmarque *Ajuda ▸ Procurar atualizações ao iniciar*
(ou a mesma opção em Opções). O Euterpes deixa então de fazer qualquer solicitação de rede própria.

No Android não há verificação de atualização: o aplicativo só acessa a internet para baixar um
soundfont que você escolher em *Opções ▸ Som*, e seus links da web abrem no seu navegador.

LilyPond, homr, o leitor de texto dele, um programa LaTeX e seu soundfont são executados ou lidos **neste computador**. Seu trabalho nunca
é enviado.

## O microfone

O microfone abre somente enquanto o afinador, a prática (incluindo seus exercícios) ou a gravação
escutam. O som é analisado
quando chega, para identificar a altura, e **nunca é enviado** nem escrito nos registros. Ele é
guardado em um único caso: você marca **Gravar esta rodada** na página Praticar e usa o microfone. A
gravação então fica em `Documents\Euterpes\Recordings` até você excluí-la em *Gravações…* ou
manualmente. A gravação em notação mantém as notas tocadas somente na memória; cabe a você salvar ou
descartar a partitura escrita a partir delas.

Duas chaves na barra inferior prevalecem sobre tudo: a chave do **microfone** mantém o microfone
fechado independentemente do que o solicite, e a chave de **som** silencia o programa inteiro. As
escolhas são lembradas.

## Onde seus dados ficam

| O quê | Onde |
|---|---|
| Suas partituras | Onde você as salvar. |
| No Android, uma partitura com alterações não salvas | O armazenamento privado do aplicativo, fora dos backups, até você salvá-la ou descartá-la. |
| A biblioteca: LilyPond, MIDI, PDF, áudio e `metadata.json` de cada peça | A pasta escolhida, por padrão *Documents\Euterpes\Library*. |
| Preferências e progresso da aventura | O Registro, em `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| O que praticar em seguida | `practice-progress.json` em `%LOCALAPPDATA%\Euterpes`. Somente contagens, nunca suas notas ou o nome da peça. No máximo 200 peças. **Esquecer meu histórico** exclui o arquivo. |
| Registros | `%LOCALAPPDATA%\Euterpes\Logs`, alternados perto de 1 MB, em quatro arquivos. Registram erros, não sua música. |
| Soundfonts baixados, e cópias dos adicionados com *Guardar uma cópia* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| O Tectonic, se você deixar o Euterpes baixá-lo | `%LOCALAPPDATA%\Euterpes\Tools` |
| Uma cópia do texto da partitura | Dentro de cada arquivo exportado (PDF, imagens, MIDI, MusicXML, áudio), para reabrir sem perdas. Quem receber o arquivo também recebe a cópia, inclusive comentários; desative em *Opções ▸ Geral* ([detalhes](import-export.md#uma-copia-da-partitura-em-cada-arquivo)). |

A janela de erro mostra o rastreamento completo. **Copiar o relatório** coloca-o na área de
transferência, substituindo a pasta inicial por `~`, para não divulgar seu nome de usuário.

## Segurança dos arquivos de partitura

Um arquivo `.ly` pode conter código Scheme. O leitor próprio do Euterpes nunca o executa. O LilyPond
o executa ao gerar a partitura, com seu acesso ao computador (não há modo seguro no LilyPond desde a
versão 2.23.12). Por isso, o Euterpes pergunta antes de gerar uma partitura com `\include` ou Scheme
e executa o LilyPond com limite de tempo em uma pasta temporária. Veja [Gerar a partitura com o
LilyPond](lilypond.md#seguranca).

## Remover tudo

Removido o programa, o desinstalador mostra uma caixa desmarcada, **Delete the library, the
settings, the logs and the caches** (o desinstalador só existe em inglês). Clique em *OK* sem
marcá-la e somente o programa é removido. Marque-a antes e a pasta da biblioteca, as
configurações, os registros e os dados locais também são excluídos. Uma desinstalação silenciosa
(`/VERYSILENT`) mantém seus dados a menos que você acrescente `/DELETEDATA`. Para excluir
manualmente, remova a pasta da biblioteca, `%LOCALAPPDATA%\Euterpes` e a chave do Registro acima.
