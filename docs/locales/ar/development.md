# التطوير

## الإعداد

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(على Linux وmacOS: `.venv/bin/python`.) يلزم Python 3.12 أو أحدث. يُثبَّت كل شيء داخل `.venv`، ولا يذهب شيء إلى Python الخاص بالنظام.

لتستورد الصفحات الممسوحة من شجرة المصدر، شغّل `.venv\Scripts\python tools\fetch_engines.py` مرة واحدة: يجلب إلى `engines/homr` النماذج الثلاثة التي يقرأ بها homr الموسيقى والثلاثة التي يقرأ بها RapidOCR الكلمات، ويرفض كل نموذج لا يطابق SHA-256 الخاص به. وتشغّله سكربتات التحزيم قبل البناء.

على Linux، تأتي حزمتا نظام أولًا: ترويسات ALSA، لأن `python-rtmidi` ليس له wheel لنظام Linux
فيُترجَم أثناء التثبيت، وPortAudio للصوت (على Debian وUbuntu:
`sudo apt install libasound2-dev libportaudio2`). يبني `bash packaging/build-linux.sh` مجلد التطبيق
وملف `.tar.gz` وحزمة `.deb`؛ ويحوّل `packaging/make_appimage.sh` المجلد إلى AppImage.

## التشغيل

```
.venv\Scripts\python -m euterpes            # the app
.venv\Scripts\python -m euterpes piece.ly   # open a file
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

يتحقق `--self-test`، دون نافذة، من أن كل جزء يُستورد ويعمل. ويشغّله البناء على البرنامج المعبّأ.

## الفحوصات

شغّل كل هذه الفحوصات قبل كل إيداع؛ إذ يشغّل CI المجموعة نفسها.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: اختبارات الوحدات والخصائص (Hypothesis) والنتائج المرجعية والبنية والعقود، مع تغطية الفروع (الحد الأدنى: 85 في المئة، و90 لـ `euterpes/core`). تحاكي الاختبارات بنية الحزمة: `tests/core/test_model.py` لـ `core/model.py`. أدوات بناء المدونات المشتركة في `tests/builders.py`؛ والبدائل الوهمية للمنافذ في `tests/fakes.py`. وتعمل اختبارات الواجهة خارج الشاشة.
- **ruff**: فحص الأسلوب مع قواعد سلاسل التوثيق (أسلوب Google) وحدّ أقصى للتعقيد قدره 10 لكل دالة.
- **mypy**: صارم، على `euterpes/core` و`euterpes/services` و`euterpes/mobile.py`.

ويفحص CI أيضًا المتطلبات بحثًا عن ثغرات معروفة (`pip-audit`)، ويبني تطبيق Android مع اختبارات وحدات Kotlin (انظر [Euterpes على Android](android.md#building)).

العلامات: `-m "not lilypond"` يتخطى الاختبارات التي تحتاج إلى LilyPond؛ و`-m hardware` لا يشغّل إلا الاختبارات التي تحتاج إلى جهاز حقيقي.

يفرض `tests/test_architecture.py` الطبقات. شغّله بعد إضافة أي استيراد.

### تحقّق في النافذة الحقيقية، لا في الاختبارات فقط

نجاح مجموعة الاختبارات لا يثبت إلا القليل عمّا يراه الإنسان: كثير من اختبارات الواجهة تتحقق من أرقام لا من الشاشة. لا تُعدّ الميزة عاملة إلا بعد تشغيلها في النافذة الحقيقية والنظر إليها.

- **لقطات شاشة مقروءة خارج الشاشة** تحتاج إلى `QT_QPA_PLATFORM=offscreen` و`QT_QPA_FONTDIR=C:/Windows/Fonts` معًا؛ ودون الثاني يصير كل حرف مربعًا فارغًا.
- **لا تمسّ تفضيلاتك الخاصة أبدًا:** اضبط `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` و`LOCALAPPDATA=<scratch>/local` قبل استيراد Qt. مجموعة الاختبارات و`tools/screenshots.py` تفعلان ذلك مسبقًا.
- **شغّلها كما يفعل الإنسان:** ابنِ `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`، واعرضها، واستخدم نقرات `QTest` ومفاتيحه على عناصر الواجهة الحقيقية. قدّم التشغيل بـ `clock.advance(dt)` و`window._tick()`. اقرأ نص الجلسة وما طُلب من `RecordingSynth` عزفه، ثم احفظ `window.grab()` وانظر إليها.
- **جرّب الحالات الحدّية:** مدرجان، وكوردات، وسكتات، وأقواس ربط، ومجموعات نغمية، والنوتة الأولى والأخيرة، وأوضاع الصفحات والتمرير والمتابعة، والتكبير، ونمط آخر، وقطعة كبيرة من المكتبة، والتراجع والإعادة.

## ما على القرص

مجمَّد منذ 0.9.0، أول إصدار بيتا: كل إصدار لاحق يقرأ هذه الملفات، وأي تغيير يحتاج إلى ترحيل.
يفشل `tests/test_formats.py` حين ينكسر أحدها.

| ماذا | أين | الإصدار |
|---|---|---|
| مدونة | ملف `.ly` | إصدار LilyPond نفسه |
| قطعة في المكتبة | `metadata.json` بجانب المدونة، في مجلد يحمل اسم القطعة | `format`، 1 (الملف الذي يخلو منه هو 1)؛ وتُحفظ الحقول التي يضيفها الآخرون |
| جلسة مسجّلة | `take.json` و`microphone.wav` | `format`، 1 |
| سجل التدريب | `practice-progress.json` | `version`، 1؛ يُترك ملف الإصدار اللاحق كما هو، ويُعاد تسمية الملف غير المقروء إلى `.unreadable` |
| التفضيلات | QSettings: مفاتيح `euterpes/settings.py` | لا يُحذف مفتاح ولا يُعطى نوعًا آخر |

تُكتب المدونات والبيانات الوصفية وسجل التدريب بـ `core.files.write_safely`: كاملةً أو
لا تُكتب أبدًا.

## الأدوات

| الأداة | ما تفعله |
|---|---|
| `tools/screenshots.py <folder>` | ترسم كل صفحة من البرنامج الحقيقي، بالفاتح والداكن، في ملفات PNG. |
| `tools/build_site.py` (`python -m tools.build_site`) | تولّد `docs/` والموقع في `website/`. |
| `tools/fetch_engines.py` | نماذج homr وقارئ نصوصه، مثبَّتة بـ SHA-256، إلى `engines/`. |
| `tools/accuracy/benchmark.py train` (أو `test --at COMMIT`) | تقرأ معيار استيراد الموسيقى المطبوعة: مجموعة تدريب واحدة ومجموعة اختبار واحدة (`tools/accuracy/benchmark.json`)، في كل منهما مسوح لمطبوعات حقيقية وقطع اصطناعية وملفات PDF من Mutopia، ويُقرأ الأخيران مرة كمسح ومرة من علامات ملف PDF نفسه. تُقرأ كل قطعة في عملية خاصة بها وتُحفظ فور قراءتها، فالتشغيل الذي أُوقف يكمل من حيث توقف. `--at COMMIT` يقرأ ببرنامج إيداع معيّن، و`--compare` يضع عمودين جنبًا إلى جنب قطعةً قطعة. مجموعة الاختبار مغلقة: لا تُقرأ إلا لإصدار، ببرنامج مودَع، ولا تُسمّى أي قطعة منها. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | قطعة واحدة أو نوع واحد من قطع مجموعة التدريب، مع ما فات القراءة أو ما اختلقته. |
| `tools/accuracy/accuracy_table.py` | تطبع أحدث أرقام كل عمود، المحفوظة في `ACCURACY-TABLE.csv`: كل تشغيل لـ `benchmark.py` يضع فيه كل عمود يقرؤه. |
| `tools/accuracy/release_record.py VERSION RUN` | تنشر ما يقرؤه إصدار: `tools/accuracy/releases/VERSION.json` و`ACCURACY.md`. وترفض إذا كان رقم أدنى مما في الإصدار السابق. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | قطع جديدة للمعيار: موسيقى مؤلفة عشوائيًا من بذرة ومنقوشة بـ LilyPond، ليُجرَّب القارئ على قطع لم يُصلَح عليها قط. |
| `tools/i18n.py extract`، `check`، `merge`، `rename` | تجمع نصوص الواجهة في `messages.json`؛ وتبلّغ عن الترجمات الناقصة والقديمة والمعطوبة؛ وتضيف ترجمات ملف JSON؛ وتحتفظ بترجمات النص المعاد صوغه. |
| `tools/make_icon.py`، `make_smufl_subset.py` | الأيقونة، والمجموعة الفرعية من خط الموسيقى. |

يوجد التوثيق في `docs/`؛ والترجمات في `docs/locales/<code>/`. الموقع مولَّد، ويُبنى من جديد من `docs/` كلما تغيّر `main` (`.github/workflows/pages.yml`)؛ وما دام إصدار `main` لم يُنشر بعد فإن البناء ينتظر، ويجري عند نشره. لا تعدّل HTML المولَّد يدويًا، وأودِع `website/` بعد إعادة بنائه مع تغييرات التوثيق. اقتصر في ادعاءاتك على ما تُظهره الشيفرة والاختبارات.

## بناء حزم Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

يشغّل هذا الاختبارات، ويبني مجلد PyInstaller، والملف المحمول (`dist\Euterpes-Portable.zip`) ومثبّت Inno Setup (`dist\Euterpes-Setup.exe`، ويحتاج إلى Inno Setup 6)، ويشغّل `--self-test` في البرنامج المعبّأ. ويضع أيضًا `euterpes-cli.exe` بجانب `Euterpes.exe`.

## اختبار المثبّت

بعد البناء:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

لا يمسّ السكربت نسخة Euterpes الخاصة بك أبدًا. فهو يبني مثبّتًا تجريبيًا من `dist\Euterpes` باسم آخر (*EuterpesProbe*: له مدخل إلغاء تثبيت ومفتاح إعدادات ومجلد بيانات خاصة به)، ويثبّته بصمت في مجلد مؤقت، ويشغّل الاختبار الذاتي للبرنامج المثبّت مع إعداداته في ذلك المجلد، ويتحقق من اختصار قائمة ابدأ ومن مدخل إلغاء التثبيت، ثم يلغي التثبيت، ويتحقق من أنه لم يبقَ شيء إلا ما يُفترض أن يبقى. مع `-DeleteData` يحذف برنامج إلغاء التثبيت مكتبة مؤقتة، وإعدادات النسخة التجريبية ومجلد بياناتها. ومع `-Interactive` يمرّ إلغاء التثبيت عبر نوافذ برنامج إلغاء التثبيت نفسه: يجيب `packaging\test_data_form.py` على سؤال "remove completely?"، ويتحقق من أن استمارة البيانات تُفتح ومربعها غير محدد، ويحدده في حالة `-DeleteData`، ويضغط OK، ويحفظ صورة الاستمارة ويغلق الرسالة الأخيرة. إنه يرسل رسائل إلى النوافذ ولا يحرّك الفأرة أبدًا، وإن ظهرت النوافذ للحظة. في النهاية يقارن السكربت إعداداتك الحقيقية بنسخة أُخذت في البداية ويفشل إن تغيّرت. ويبقى السجل وصورة الاستمارة في المجلد المؤقت. ويختبر `-Soundfont light|standard|best` أيضًا تنزيل ملف SoundFont.

## جولة على الوحدات

إضافة ميزة تمسّ عادةً، بالترتيب:

1. `core/`: منطق المجال، مع اختبارات الوحدات والخصائص.
2. `services/`: حالة الاستخدام التي تركّبه، مع بدائل وهمية في الاختبارات.
3. `adapters/`: الجهاز أو البرنامج الحقيقي، مع اختبارات عقود مقابل البديل الوهمي.
4. `ui/`: عناصر الواجهة، مُختبَرة خارج الشاشة.
5. `docs/` و`CHANGELOG.md`.

راجع [البنية](architecture.md).
