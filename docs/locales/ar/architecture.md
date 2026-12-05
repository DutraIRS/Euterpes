# البنية

يتكوّن Euterpes من خمس طبقات، ويوجد اختبار (`tests/test_architecture.py`) يفشل عملية البناء إذا خالف استيرادٌ إحدى القواعد.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, recording, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, homr, MP3.
dsp/        Signal processing with numpy: synthesiser voices, soundfonts, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- لا تستورد `core` إلا المكتبة القياسية.
- تستورد `dsp` مكتبة numpy و`core`.
- تستورد `adapters` مكتبتها الخارجية و`core` و`dsp`، ولا تستورد Qt مطلقاً.
- تستورد `services` حزمة `core` فقط، وتتلقى المحوّلات كوسائط إلى الباني.
- يجوز لـ`ui` استيراد كل شيء. ولا يستورد `ui` أيُّ شيء سوى `app.py`، جذر تركيب التطبيق، و`cli.py` الذي يرسم الصور خارج الشاشة بأداة الرسم الخاصة بالناقش.

كل اعتماد خارجي (الساعة، وبطاقة الصوت، ومنفذ MIDI، والمركّب، وناقش الطباعة، ومحركات التعرّف، ومرمّز MP3) ممثَّل ببروتوكول `Protocol` صغير في `core/ports.py`، وله بديل وهمي في الاختبارات. وهذا ما يتيح اختبار البرنامج كله دون أجهزة.

ثلاث قواعد تشكّل الشيفرة:

1. **النص هو الأصل.** المدونة ملف `.ly`. التعديلات التي تُجرى على المدرج دوال نقية تُرجع تعديلات نصية (`core/lilypond/note_edits.py`، `editing.py`)؛ ولا يُغيَّر نموذج المدونة ثم يُكتب من جديد أبدًا.
2. **زمن دقيق.** المواضع والأطوال المكتوبة كسور `Fraction` من النوتة الكاملة. ولا تتحول إلى ثوانٍ عشرية إلا عند الحافة.
3. **منافذ لا أجهزة.** يُضاف المنفذ مع أول من يستخدمه.

القرارات التي تقف وراء ذلك موثّقة في [سجلات القرارات](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): مجموعة التقنيات (ADR 1)، والطبقات (ADR 2)، والنص بوصفه المصدر الوحيد للحقيقة (ADR 3)، والناقشان (ADR 4)، والساعة الواحدة (ADR 5).

## وحدات النواة

| الوحدة | المهمة |
|---|---|
| `core/pitch.py`، `duration.py` | النغمات بتهجئتها، والمقامات، والفواصل؛ والمدد بوصفها كسورًا دقيقة |
| `core/model.py` | نموذج المدونة: الأحداث، والأصوات، والمدرجات، والمازورات، والتكرارات |
| `core/lilypond/` | المحلل اللفظي، والمحلل النحوي، والمفسّر، والكاتب، والتعديلات النصية، والمستند |
| `core/bars.py`، `timing.py` | تقسيم الزمن إلى مازورات؛ خريطة السرعة، وترتيب العزف |
| `core/playback.py` | تحويل المدونة إلى نوتات مسموعة محددة التوقيت |
| `core/metronome.py`، `transport.py`، `looping.py` | النقرات والعدّ التمهيدي؛ التشغيل والانتقال والسرعة؛ التكرار وتدرّج السرعة |
| `core/engraving/`، `engraved.py` | تخطيط الناقش الحي؛ نتيجة نقش LilyPond |
| `core/practice/` | النوتات المتوقعة، والمتتبّعات، والتقييم، والمعايرة، وإحصاءات مواطن الضعف، والاقتراحات |
| `core/recording.py` | النوتات المعزوفة مباشرة، محوَّلة إلى مدونة |
| `core/importers/`، `core/exporters/` | إدخال MusicXML وMIDI وLaTeX؛ إخراج MusicXML |
| `core/instruments.py`، `tuning.py` | مديات الآلات؛ حسابات الموالف وأوتاره |
| `core/library.py` | البيانات الوصفية لقطع المكتبة |
| `core/midifile.py` | كاتب مبسّط لملفات Standard MIDI File |

## الطبقات الأخرى

| الطبقة | أمثلة |
|---|---|
| `dsp/` | `synth.py` (الأصوات المدمجة)، و`sf2.py` و`soundfont.py` (ملفات SoundFont 2)، و`switching.py`، و`offline.py` (التوليد إلى عينات)، و`pitch.py` (YIN)، و`click.py` |
| `adapters/` | `audio.py` (بطاقة الصوت)، و`midi.py`، و`lilypond.py`، و`omr.py` (homr، يشغّله `omr_worker.py` في عملية خاصة به)، و`mp3.py` (LAME)، و`updates.py` |
| `services/` | `session.py`، و`player.py`، و`practice.py`، و`progress.py`، و`recorder.py`، و`library.py`، و`importing.py`، و`listening.py` |
| `ui/` | `main_window.py` (الربط؛ و`window_parts.py` يبني أجزاءها، وملفات `*_controller.py` تحمل ميزاتها)، والصفحات، و`staff_editor.py` (إيماءات المدرج إلى تعديلات نصية)، و`score_view.py`، و`theme.py`، و`tutorial.py` |

الحالة القابلة للتغيير موجودة في عدد قليل من الخدمات؛ أما النموذج في `core` فمجمَّد (فئات بيانات `slots`).
