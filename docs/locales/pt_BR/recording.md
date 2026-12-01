# Gravar em notação

Toque uma peça e o Euterpes a escreve. Abra **Arquivo ▸ Gravar pelo teclado ou pelo
microfone…** ou pressione **Gravar** na barra de ferramentas.

1. **Tocar com**: as teclas da tela e do computador (A S D F… para as teclas brancas, Z e X para
   mudar de oitava), um teclado MIDI (pressione *Procurar teclados* se o seu não estiver na lista) ou
   o microfone, que ouve uma nota de cada vez.
2. Escolha o **andamento**, o **compasso**, se o **metrônomo** deve marcar e quantos
   compassos de **contagem inicial** vêm antes, além do valor de nota para **arredondar o ritmo**.
3. Pressione **Começar**, toque após a contagem inicial e pressione **Parar e fazer a partitura**.

O resultado abre como uma nova partitura ainda não salva: salve-a para mantê-la. Ela é escrita em
notação da mesma forma que um arquivo MIDI ao ser importado. As posições são arredondadas na grade
escolhida, notas que começam juntas viram acordes, uma peça tocada com as duas mãos vai para duas
pautas, notas longas recebem ligaduras nas divisões de compasso, uma nota solta um pouco antes
(menos de uma colcheia antes da seguinte, após três quartos de sua duração) dura até a próxima,
intervalos maiores viram pausas, e a armadura é deduzida das notas. A partitura é texto LilyPond
simples, para que você possa ajustar tudo à mão ou gravar de novo.

Sem o metrônomo não há contagem inicial: a primeira nota inicia o primeiro compasso, e o andamento
escolhido continua sendo a referência para medir o ritmo.

## Privacidade e limites

O microfone é analisado enquanto você toca e nunca é gravado. As notas tocadas ficam apenas na
memória até você salvar a partitura. Uma tomada para sozinha depois de vinte minutos, e a partitura
indica isso.

## Ainda não disponível

Quiálteras não são oferecidas: seriam arredondadas para a semicolcheia mais próxima.
