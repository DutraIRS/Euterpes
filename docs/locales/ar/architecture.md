# البنية

يتكوّن Euterpes من خمس طبقات، ويوجد اختبار (`tests/test_architecture.py`) يفشل عملية البناء إذا خالف استيرادٌ إحدى القواعد.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, OMR engines.
dsp/        Signal processing with numpy: synthesiser voices, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- لا تستورد `core` إلا المكتبة القياسية.
- تستورد `dsp` مكتبة numpy و`core`.
- تستورد `adapters` مكتبتها الخارجية و`core` و`dsp`، ولا تستورد Qt مطلقاً.
- تستورد `services` حزمة `core` فقط، وتتلقى المحوّلات كوسائط إلى الباني.
- يجوز لـ`ui` استيراد كل شيء. ولا يستورد `ui` أي شيء سوى `app.py`، جذر تركيب التطبيق.

كل اعتماد خارجي — الساعة، وبطاقة الصوت، ومنفذ MIDI، والمُركِّب، ومنضّد الطباعة، ومحركات التعرّف — ممثل ببروتوكول `Protocol` صغير في `core/ports.py`، وله بديل وهمي في الاختبارات. يتيح ذلك اختبار البرنامج كله دون أجهزة، ونقله عبر إعادة كتابة `adapters/` و`ui/` فقط.

القرارات التي تقف وراء هذه البنية موثقة في [سجلات القرارات](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): مجموعة التقنيات (ADR 1)، والطبقات (ADR 2)، والنص بوصفه المصدر الوحيد للحقيقة (ADR 3)، ومنضّدا التنضيد (ADR 4)، والساعة الواحدة (ADR 5).

## وحدات النواة

| الوحدة | المهمة |
|---|---|
| `core/pitch.py` | طبقات صوتية ذات تهجئة، وفواصل، ومفاتيح موسيقية، وأرقام MIDI |
| `core/duration.py` | مدد مدونة بوصفها كسوراً دقيقة من النغمة الكاملة |
| `core/model.py` | نموذج النوتة: أحداث، وأصوات، ومدارج، وموازير، وإعادات |
| `core/bars.py` | تقسيم الزمن المدون إلى موازير |
| `core/timing.py` | خريطة السرعة، وترتيب العزف، والموازير والنبضات |
| `core/playback.py` | تحويل النوتة إلى نغمات مسموعة محددة التوقيت |
| `core/metronome.py` | جداول النقرات، والعدّ التمهيدي، وتحديد السرعة بالنقر |
| `core/transport.py` | تشغيل، وإيقاف مؤقت، وانتقال إلى موضع، وتكرار، ومضاعفة السرعة، وتعليق |
| `core/midifile.py` | كاتب مبسط لملفات Standard MIDI File |
| `core/lilypond/` | محلل رموز، ومحلل نحوي، ومفسر، وكاتب، وتعديلات، ومستند |
| `core/engraving/` | تخطيط المنضّد الحي |
| `core/practice/` | النغمات المتوقعة، والمتتبعات، والتقييم، والتقسيم |
