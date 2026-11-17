# Reprodução e metrônomo

O Euterpes converte eventos compatíveis da partitura em notas temporizadas para reprodução. As posições musicais escritas usam valores racionais exatos internamente; a conversão para segundos ocorre na interface com o áudio. O transporte oferece controles básicos de reprodução e temporização, enquanto o metrônomo fornece sequências de cliques e ferramentas de andamento.

## Reprodução

Conecte um dispositivo de saída de áudio antes de iniciar a reprodução. O aplicativo agenda notas sintetizadas com base no relógio do fluxo de áudio, para que a saída audível e o cursor da partitura compartilhem a mesma referência temporal. Os sons de instrumentos disponíveis são sintetizados; não se trata de uma biblioteca orquestral de amostras.

A implementação atual tem limitações herdadas do analisador de partituras e do modelo de reprodução. Sintaxe, articulações, dinâmicas ou detalhes de instrumentos não compatíveis talvez não soem como esperado. Quando a representação ao vivo divergir, use a partitura de origem e a saída do LilyPond como referências oficiais da notação.

## Metrônomo

O metrônomo pode gerar cliques com base na temporização da partitura ou funcionar independentemente em um andamento escolhido. O mecanismo de temporização trata de batidas de acordo com o compasso, agrupamentos de batidas, anacruses e sequências de contagem inicial. Os controles expostos pelo aplicativo atual podem ser mais limitados que os recursos do mecanismo central de temporização.

## Ainda não é uma plataforma de prática

A avaliação de entrada MIDI, o rastreamento de altura por microfone e um acompanhamento que aguarda o intérprete são recursos planejados. Não se deve presumir que estejam disponíveis no aplicativo atual. Consulte [ROADMAP.md](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md) para conhecer a direção do projeto e as notas de versão para ver as mudanças implementadas.
