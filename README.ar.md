<div dir="rtl">

# GameScope: تحليلات سوق ألعاب Steam

[English](README.md)

يحلل المشروع 122,940 لعبة على Steam: نمو السوق، والأسعار، والفئات، وتركّز انتباه اللاعبين، وشرائح السوق.
ويبني نموذجًا يرتب أفكار الألعاب حسب فرصة نجاحها، باستخدام معلومات متاحة قبل الإطلاق فقط، ويُقيَّم على سنة لاحقة لسنوات التدريب.

**تعريف النجاح:** 500 مراجعة على الأقل، وتقييم إيجابي لا يقل عن 75%.

<!-- media:start -->
**التوثيق:** [English](README.md) · العربية

![عرض توضيحي للتطبيق](assets/demo/gamescope-demo.gif)

فيديو العرض الكامل بدقة 1080p (‏MP4): [assets/demo/gamescope-demo.mp4](assets/demo/gamescope-demo.mp4)

**التطبيق المباشر:** [gamescope-analytics.streamlit.app](https://gamescope-analytics.streamlit.app) (على Streamlit Community Cloud، ولا يتطلب تسجيل دخول). تدخل الخطة المجانية في وضع السكون بعد فترة دون زيارات، فقد يستغرق التحميل الأول نحو دقيقة.
<!-- media:end -->

## أهم النتائج

- **سوق مزدحم:** ارتفعت الإصدارات من 10,969 لعبة في 2021 إلى 24,861 في 2025.
- **انتباه شديد التركّز:** أعلى 1% من الألعاب تستحوذ على 80% من كل المراجعات، و33% من الألعاب بلا أي مراجعة.
- **نسبة النجاح حسب السعر:** تبلغ ذروتها في شريحة 20–40 دولارًا (18.8%)، وتنخفض إلى 4.9% فوق 40 دولارًا.
- **الخبرة تساعد بعائد متناقص:** نسبة النجاح 5.9% للإصدار الأول، و10.4% لمن سبق له إصدار 3–5 ألعاب.
- **دعم العربية:** يرتبط بنسبة نجاح 10.1% مقابل 6.3%، لكن هذه الألعاب تدعم 47 لغة في المتوسط. الأثر إذن مختلط بعوامل أخرى، وليس سببيًا.

## النموذج (اختبار على إصدارات 2023، والمعدل الأساسي 4.7%)

| النموذج | ROC-AUC | PR-AUC | Precision@100 |
|---|---|---|---|
| الانحدار اللوجستي | 0.878 | 0.326 | 0.49 |
| الانحدار اللوجستي + PCA | 0.861 | 0.300 | 0.48 |
| الغابة العشوائية | 0.897 | 0.413 | 0.67 |
| **XGBoost (المختار)** | **0.909** | **0.439** | **0.70** |
| XGBoost بخصائص صارمة (فحص التسرب) | 0.888 | 0.372 | 0.61 |

**فحص التسرب:**

- البيانات لقطة حالية للمتجر. عدد اللغات والإنجازات والصور هي قيم اليوم، لا قيم يوم الإطلاق.
- لذلك دربنا نسخة "صارمة" بدونها. هذه النسخة هي التقدير المتحفظ للقدرة الحقيقية قبل الإطلاق.

## الشرائح (K-Means، k = 5، معامل Silhouette = 0.22)

خمس شرائح: نجاحات كاسحة، سوق متوسطة جيدة التقييم، سوق متوسطة، جلسات قصيرة، وضعيفة التقييم.

استبعدنا مكونات PCA للفئات من التجميع، لأنها خفضت معامل Silhouette إلى 0.11.

<!-- gallery:start -->
## صور التطبيق

صور حقيقية من التطبيق بعرض 1920 بكسل، مأخوذة بأداة Playwright.

### الواجهة العربية

<table>
<tr><td width="50%"><img src="assets/screenshots/ar/01_market.png" alt="نظرة على السوق: الإصدارات والأسعار والتقييمات"><br><sub>نظرة على السوق: الإصدارات والأسعار والتقييمات</sub></td><td width="50%"><img src="assets/screenshots/ar/01_market_filtered.png" alt="السوق بعد التصفية حسب النوع"><br><sub>السوق بعد التصفية حسب النوع</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/02_genres_pricing.png" alt="الأنواع والتسعير"><br><sub>الأنواع والتسعير</sub></td><td width="50%"><img src="assets/screenshots/ar/03_segments.png" alt="شرائح السوق (K-Means)"><br><sub>شرائح السوق (K-Means)</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/04_success_estimator.png" alt="مقدّر النجاح قبل الإطلاق"><br><sub>مقدّر النجاح قبل الإطلاق</sub></td><td width="50%"><img src="assets/screenshots/ar/04_success_estimator_result.png" alt="نتيجة المقدّر لفكرة لعبة"><br><sub>نتيجة المقدّر لفكرة لعبة</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/05_explorer.png" alt="مستكشف الألعاب"><br><sub>مستكشف الألعاب</sub></td><td width="50%"><img src="assets/screenshots/ar/05_explorer_search.png" alt="البحث في المستكشف"><br><sub>البحث في المستكشف</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/ar/06_method.png" alt="المنهجية وبطاقة النموذج"><br><sub>المنهجية وبطاقة النموذج</sub></td><td></td></tr>
</table>

### الواجهة الإنجليزية

<table>
<tr><td width="50%"><img src="assets/screenshots/en/01_market.png" alt="نظرة على السوق: الإصدارات والأسعار والتقييمات"><br><sub>نظرة على السوق: الإصدارات والأسعار والتقييمات</sub></td><td width="50%"><img src="assets/screenshots/en/01_market_filtered.png" alt="السوق بعد التصفية حسب النوع"><br><sub>السوق بعد التصفية حسب النوع</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/02_genres_pricing.png" alt="الأنواع والتسعير"><br><sub>الأنواع والتسعير</sub></td><td width="50%"><img src="assets/screenshots/en/03_segments.png" alt="شرائح السوق (K-Means)"><br><sub>شرائح السوق (K-Means)</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/04_success_estimator.png" alt="مقدّر النجاح قبل الإطلاق"><br><sub>مقدّر النجاح قبل الإطلاق</sub></td><td width="50%"><img src="assets/screenshots/en/04_success_estimator_result.png" alt="نتيجة المقدّر لفكرة لعبة"><br><sub>نتيجة المقدّر لفكرة لعبة</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/05_explorer.png" alt="مستكشف الألعاب"><br><sub>مستكشف الألعاب</sub></td><td width="50%"><img src="assets/screenshots/en/05_explorer_search.png" alt="البحث في المستكشف"><br><sub>البحث في المستكشف</sub></td></tr>
<tr><td width="50%"><img src="assets/screenshots/en/06_method.png" alt="المنهجية وبطاقة النموذج"><br><sub>المنهجية وبطاقة النموذج</sub></td><td></td></tr>
</table>

<p><img src="assets/screenshots/ar/mobile_home.png" width="260" alt="الجوال"><br><sub>العرض على الجوال</sub></p>

<!-- gallery:end -->

## التشغيل

```bash
pip install -r requirements-dev.txt
python scripts/run_pipeline.py
streamlit run app/streamlit_app.py
pytest
```

الشرح الكامل وأسئلة المقابلات في [docs/GUIDE_AR.md](docs/GUIDE_AR.md).

## النشر

يعمل التطبيق على Streamlit Community Cloud مجانًا:
- الملف الرئيسي `app/streamlit_app.py`، وإصدار Python ‏3.12.
- البيانات المعالجة (`data/processed/games.csv.gz`) والنماذج موجودة في المستودع، فيعمل التطبيق دون تنزيل البيانات الخام.

## القيود

- **الأسعار:** الأسعار الحالية لا أسعار الإطلاق، ولا يوجد سجل للخصومات.
- **المراجعات بديل تقريبي للمبيعات.**
- **تحيز البقاء:** الألعاب المحذوفة من المتجر غائبة عن البيانات.
- **درجات النموذج للترتيب** وليست احتمالات معايرة.

**أحمد مسفر الجابري**: محلل بيانات · ذكاء أعمال · ذكاء اصطناعي

## Power BI

المجلد `dashboards/powerbi/` **حزمة بناء وليس ملف PBIX**، ويضم مقاييس DAX وكود Power Query ومخطط الصفحات. صدّر الجداول بالأمر `python scripts/export_powerbi.py`.

</div>

