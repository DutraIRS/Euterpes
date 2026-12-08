# Grabar en notación

Toca una pieza y Euterpes la escribe. Abre **Archivo ▸ Grabar desde el teclado o el micrófono…** o pulsa **Grabar** a la derecha de la cinta.

1. **Tocar con**: las teclas en pantalla y del ordenador (A S D F… para las teclas blancas; Z y X para cambiar de octava), un teclado MIDI (pulsa *Buscar teclados* si no aparece el tuyo) o el micrófono, que oye una nota cada vez.
2. Elige el **tempo**, la **indicación de compás**, si el **metrónomo** marca el tiempo y cuántos compases de **cuenta previa** van primero, y en **Redondear el ritmo a**, el valor de nota más breve que usará la partitura.
3. Pulsa **Iniciar**, toca después de la cuenta previa y pulsa **Detener y crear la partitura**.

El resultado se abre como una partitura nueva y sin guardar: guárdala para conservarla. Se transcribe como quedaría un archivo MIDI al importarlo. Las posiciones se redondean a la cuadrícula elegida; las notas que empiezan juntas se convierten en acordes; una pieza tocada con ambas manos pasa a dos pentagramas; las notas largas se ligan entre compases; una nota soltada poco antes de la siguiente dura hasta ella cuando la separación es menor que una corchea y la nota ya ha durado tres cuartos de su duración; los espacios más largos se convierten en silencios; y la armadura se infiere de las notas. La partitura es texto LilyPond plano, por lo que puedes ajustar cualquier detalle a mano o volver a grabarla.

Sin metrónomo no hay cuenta previa: la primera nota inicia el primer compás y el tempo elegido se usa para medir el ritmo.

La aplicación de Android también tiene *Grabar*, con las mismas opciones y la misma notación; consulta [Android](android.md).

## Privacidad y límites

Mientras tocas, el micrófono se analiza y nunca se graba. Las notas interpretadas se guardan en memoria solo hasta que guardas la partitura. Una toma se detiene automáticamente después de veinte minutos y la partitura lo indica.

## Aún no disponible

No se ofrecen tresillos: se redondearían a la semicorchea más cercana.
