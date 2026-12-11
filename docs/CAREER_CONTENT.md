# Career content: GameScope

Personal, independent project. Replace `<LIVE_DEMO_URL>` after deploying.

## CV (English)

**GameScope: Steam Market Analytics**, personal project · Python, SQL, XGBoost, K-Means, PCA, Streamlit
- Analysed 122,940 Steam games. The top 1% of titles hold 80% of all reviews, and hit rate peaks at $20–40
  (18.8%) before falling to 4.9% above $40.
- Built a pre-launch hit model with a temporal split (train 2014–2021, test 2023). XGBoost reached ROC-AUC
  0.909 and precision@100 of 0.70 against a 4.7% base rate. A leakage check without snapshot-sensitive fields
  gives a conservative 0.888.
- Segmented 19,246 established games with K-Means (silhouette 0.22), and showed that adding PCA genre
  components halved cluster quality.
- Designed a SQLite star schema with bridge tables and 10 analytical queries (window functions, CTEs); shipped
  a bilingual Streamlit app with 22 automated tests.

## السيرة الذاتية (عربي)

**GameScope: تحليلات سوق Steam**، مشروع شخصي · Python، SQL، XGBoost، K-Means، PCA، Streamlit
- تحليل 122,940 لعبة. أعلى 1% تستحوذ على 80% من المراجعات، ونسبة النجاح تبلغ ذروتها عند 20–40 دولارًا (18.8%).
- نموذج للتنبؤ بالنجاح قبل الإطلاق بتقسيم زمني (تدريب 2014–2021، واختبار 2023). حقق ROC-AUC بقيمة 0.909
  وPrecision@100 بقيمة 0.70 مقابل معدل أساسي 4.7%. فحص التسرب أعطى تقديرًا متحفظًا بقيمة 0.888.
- تقسيم 19,246 لعبة إلى شرائح بـ K-Means، وإثبات أن إضافة مكونات PCA للفئات تخفض جودة التجميع إلى النصف.
- قاعدة SQLite بنموذج النجمة مع جداول ربط و10 استعلامات تحليلية، وتطبيق Streamlit ثنائي اللغة مع 22 اختبارًا آليًا.

## LinkedIn: Projects (English)

**GameScope: Steam Market Analytics**
Nearly 25,000 games launched on Steam in 2025, and 1% of titles collect 80% of player reviews. I analysed
122,940 games to see what separates hits from the rest, and built a model that ranks game concepts using only
pre-launch information. Trained on 2014–2021 and tested on 2023, its top 100 picks contained 70 hits against
a 4.7% base rate. I also measured how much of that performance comes from store data updated after launch
(ROC-AUC 0.909 vs 0.888 strict). The project includes a SQL star schema, statistical testing, K-Means
segmentation and a bilingual Streamlit app.
Skills: Python · SQL · Machine Learning · XGBoost · Clustering · PCA · Statistics · Streamlit · Plotly
Links: https://github.com/AAhmed339/GameScope-Analytics · <LIVE_DEMO_URL>

## LinkedIn: المشاريع (عربي)

**GameScope: تحليلات سوق Steam**
حللت 122,940 لعبة على Steam لفهم ما يميز الألعاب الناجحة. أعلى 1% من الألعاب تستحوذ على 80% من المراجعات.

بنيت نموذجًا يرتب أفكار الألعاب بمعلومات ما قبل الإطلاق فقط. دُرب على 2014–2021 واختُبر على 2023:
- من أعلى 100 لعبة رشحها، كانت 70 ناجحة، مقابل معدل أساسي 4.7%.
- قست أثر البيانات المحدّثة بعد الإطلاق على النتيجة (0.909 مقابل 0.888).

## LinkedIn Featured post (EN)

"Steam got almost 25,000 new games in 2025, and 1% of titles hold 80% of reviews. I built GameScope to rank
game concepts with pre-launch data only, tested on a later year than it was trained on, and to measure how
much of the score comes from data leakage. Code and app: <GitHub link>"

## Skills to add

Machine Learning · XGBoost · K-Means Clustering · Principal Component Analysis · SQL · Window Functions ·
Statistical Analysis · Data Leakage Prevention · Streamlit · Plotly · Market Analysis

## Portfolio card

**GameScope.** Steam market analytics and a pre-launch hit model (122,940 games, temporal test on 2023,
precision@100 = 0.70 vs 4.7% base rate). Python · SQL · XGBoost · K-Means · Streamlit ·
[Code](https://github.com/AAhmed339/GameScope-Analytics) · [Demo](<LIVE_DEMO_URL>)

## GitHub profile line

- **[GameScope](https://github.com/AAhmed339/GameScope-Analytics)**: Steam market analytics, K-Means
  segments and a temporally validated pre-launch hit model with a leakage check.
