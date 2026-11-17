# التطوير

## الإعداد

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(على Linux وmacOS: `.venv/bin/pip`.)

يلزم Python 3.12 أو أحدث. يُثبّت كل شيء داخل `.venv`، ولا يُثبّت شيء في Python الخاص بالنظام.

## التشغيل

```
.venv\Scripts\python -m euterpes
```

## الفحوصات

شغّل جميع هذه الفحوصات قبل كل إيداع؛ إذ يشغّل CI المجموعة نفسها تماماً.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: اختبارات الوحدات والخصائص (Hypothesis) والنتائج المرجعية والبنية والعقود، مع تغطية الفروع (الحد الأدنى: 85% إجمالاً، و90% في `core`).
- ruff: فحص الأسلوب، بما في ذلك قواعد سلاسل التوثيق وحد أقصى للتعقيد قدره 10 لكل دالة.
- mypy: فحص صارم على `euterpes/core` و`euterpes/services`.

علامات الاختبار: لا تعمل اختبارات `lilypond` إلا حيث يكون LilyPond مثبتاً؛ أما اختبارات `hardware` فتحتاج جهازاً فعلياً ولا تعمل إلا عند اختيارها باستخدام `-m hardware`.

مصدر التوثيق موجود في `docs/`، ويُنشأ موقع Rational Web الثابت انطلاقاً من صفحات Markdown هذه. أعد توليده بالأمر `.venv\Scripts\python -m tools.build_site`، وأودع شجرة `website/` الناتجة مع تغييرات التوثيق أو الموقع. لا تعدّل HTML المولّد يدوياً. ينشر سير عمل Pages محتويات `website/` بعد إعادة بنائها. ينبغي أن تقتصر مساهمات التوثيق على ادعاءات تؤكدها الشيفرة والاختبارات؛ فخطة المشروع ليست قائمة بالميزات.

## التخطيط

راجع [البنية](architecture.md). القاعدة الأهم للمساهمين الجدد: يجب أن تعتمد `core/` على المكتبة القياسية فقط، ولا يجوز لكل طبقة استيراد إلا ما تسمح به `tests/test_architecture.py`.

## جولة على الوحدات

عادةً ما يمر تنفيذ ميزة جديدة على الترتيب التالي:

1. `core/` — منطق المجال، مع اختبارات الوحدات والخصائص.
2. `services/` — حالة الاستخدام التي تجمع مكوناته، مع بدائل وهمية في الاختبارات.
3. `adapters/` — الجهاز الفعلي أو البرنامج الخارجي، مع اختبارات عقود مقابل البديل الوهمي.
4. `ui/` — عناصر الواجهة، مع اختبارها في وضع بلا شاشة.
5. `docs/` و`CHANGELOG.md`.

## إنشاء حزم Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

ينتج مجلد PyInstaller، وملف zip محمولاً، ومثبّت Inno Setup، وحزمة MSIX؛ ويُتحقق من كل منها بواسطة الخيار `--self-test` في البرنامج المعبأ.
