# سطر الأوامر

ينفّذ `euterpes-cli` من دون نافذة ما ينفّذه البرنامج من نافذة. يُثبَّت بجوار
`Euterpes.exe` (وباسم `euterpes-cli` مع `pip install`)، وهو مخصّص للنصوص
والأعمال الدفعية: فحص مجلد من المقطوعات، أو تحويل مجموعة من ملفات MusicXML، أو
توليد صوت مكتبة.

```
euterpes-cli check piece.ly                      # المشكلات؛ رمز الخروج 1 إن وُجدت
euterpes-cli convert song.musicxml -o song.ly    # MusicXML أو MIDI أو LaTeX أو مسح أو تسجيل
euterpes-cli convert take.mp3 -o take.musicxml   # أي صيغة إلى أخرى، عبر LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .mp3 .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # الصوت (.wav أو .mp3)؛ أضف --soundfont your.sf2 لاستخدام خط صوتك
euterpes-cli --json check *.ly                   # إجابات JSON، للنصوص
euterpes-cli info piece.ly                       # العناوين والميزان والمقام والسرعة والمدة وكل مدرّج
euterpes-cli transpose piece.ly --to Bb -o b.ly  # إلى مقام، أو --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # مدرّج واحد كمقطوعة مستقلة؛ من دون --staff تُذكر المدرجات
euterpes-cli library list                        # المكتبة، ضمن مجلداتها
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## الأوامر

- **check** يقرأ كل مقطوعة ويسرد ما تعذّر فهمه، مع السطر والعمود. ما يحتفظ به
  القارئ لكنه لا يرسمه ليس مشكلة. والأمر غير المعروف تحذير، إلا إذا كان الملف
  يضم ملفًا آخر بـ `\include` قد يعرّفه.
- **convert** يستورد ملفًا من نوع آخر ويكتب نص LilyPond إلى `-o` أو إلى المخرج
  القياسي. حين يعيّن `-o` صيغة أخرى (`.musicxml`، `.mid`، `.pdf`، `.mp3`، أو أي
  شيء يكتبه `export`)، تنتقل الموسيقى إليه. يختار `--piece N` مقطوعة من ملف LaTeX
  يحوي عدة مقطوعات. تتطلب المسوحات (PDF وPNG وJPG وTIFF وSVG) تثبيت
  [Audiveris](https://audiveris.github.io/audiveris/)؛ وتُدوَّن التسجيلات (WAV
  وMP3 وFLAC وOgg) بصوت واحد. يعيد الملف الذي صدّره Euterpes مقطوعته تمامًا
  ([النسخة المضمّنة فيه](import-export.md#نسخة-من-المقطوعة-في-كل-ملف)).
- **export** يكتب صورة (`.pdf`، `.png`، `.jpg`، `.svg`)، أو MIDI، أو صوتًا، أو
  MusicXML (`.musicxml` أو `.xml`)، أو نسخة من النص، وفق امتداد `-o`. يحمل الملف
  نسخة من المقطوعة إلا إذا استُخدم `--no-copy`، وتُذكر على الخطأ القياسي ما لا
  تستوعبه الصيغة من المقطوعة (تحت `"loses"` مع `--json`). يرسم الصور محرك Euterpes
  نفسه؛ ومع `--engraver lilypond` تُصفّف `.pdf` و`.png` و`.svg` باستخدام
  [LilyPond](lilypond.md) بدلًا منه (استخدم `--lilypond PATH` إن لم يكن في PATH).
  تُكتب الصورة متعددة الصفحات باسم `name-1` ثم `name-2` وهكذا.
- **render** يكتب الأداء في ملف WAV من 16 بت، أو MP3 أحاديًا بسرعة 192 كيلوبت/ث
  وتردد 44.1 كيلوهرتز عندما ينتهي `-o` بـ `.mp3`. يتطلب MP3 مشفّر `lameenc` المرفق
  بالبرنامج؛ إن غاب، يُبلغ الأمر بذلك ويخرج بالرمز 1. يشغّل `--soundfont FILE.sf2`
  الموسيقى باستخدام [خط صوتك](soundfonts.md) (`--preset BANK:PROGRAM`، والأول
  افتراضيًا)؛ ويُبلغ عن الملف غير الصالح ويخرج بالرمز 1.
- **info** يصف محتوى المقطوعة: العنوان والمؤلف وعدد الموازير ومفاتيح الميزان
  والمقام وعلامات السرعة والمدة بالثواني ومشكلات `check`، ثم اسم كل مدرّج وأدنى
  وأعلى نوتاته، وعدد النوتات الخارجة عن مجال آلته إن سُمّي باسم آلة.
- **transpose** ينقل المقطوعة إلى مفتاح يعيّنه `--to` (`D`، `Bb`، `F#m`، `c minor`)
  أو بفاصلة `--interval`: النوع والعدد، صعودًا أو نزولًا، مثل `"up M3"` أو
  `"down P5"` أو `+m2` أو `--interval=-A4` (P كامل، M كبير، m صغير، A زائد،
  d ناقص). تنتقل مفاتيح السلالم أيضًا، ويبقى باقي النص كما كُتب.
- **part** يسرد مدرّجات المقطوعة، أو يكتب مدرّجًا واحدًا — باسمه أو رقمه بعد
  `--staff` — كمقطوعة مستقلة: النص بعد حذف المدرجات الأخرى مع إبقاء الأقواس
  والكلمات والترويسة، كما يفعل *استخراج جزء* في تبويب Instruments.
- **library** يتعامل مع [المكتبة](library.md)، وهي مكتبة البرنامج ما لم يعيّن
  `--root FOLDER` أخرى. يعرض `list` كل المقاطع ضمن مجلداتها؛ يضيف `add FILE` ملف
  `.ly` أو أي ملف يقرأه `convert`، مع PDF وMIDI والصوت، ويضعه `--folder`
  (`romantic/chopin` بصيغة kebab-case)، بينما يتجاوز `--title` و`--composer` ما في
  الملف؛ وينقل `move PIECE-OR-FOLDER INTO` مقطوعة (بـ slug) أو مجلدًا، و`/` هو
  المستوى الأعلى؛ ويعيد `render-audio` توليد صوت كل مقطوعة.

يطبع `--version` الإصدار ثم يخرج. يوضع `--json` قبل الأمر. يجيب كل أمر بكائن مثل
`{"ok": true, "written": "piece.pdf"}` أو `{"ok": false, "error": "..."}`؛ ويجيب
`check` بمشكلات كل ملف.

## رموز الخروج

| الرمز | المعنى |
|---|---|
| 0 | تمّ كل شيء بنجاح. |
| 1 | تحوي المقطوعة مشكلات، أو الملف مفقود، أو تعذّر إنشاء ملف. |
| 2 | الوسائط خاطئة. |

لا يُرسل شيء إلى أي مكان: يقرأ سطر الأوامر الملفات التي تحددها ويكتب فيها فقط.
