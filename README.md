# Product Review Moderation

Product ratings and reviews sent by an external website: moderation queue, public reply, reports.

Odoo 17.0 Community · technical name `product_review_moderation` · license LGPL-3

## What it does

For shops whose website is not Odoo's own *Website* app. The website sends customer reviews
(1-5 stars, optional title and comment) to Odoo through one RPC method; every new or edited review waits in a
moderation queue. A moderator publishes it, rejects it with an internal reason, or writes a public reply.
Sales and marketing see the average rating on the product, the reviews on the customer, and reports by product,
category, rating and month.

The website then reads the published reviews (`product.review` with `website_published = True`) and the
product averages through RPC. The module has no website pages of its own.

## Features

- Own *Reviews* app: *To Review* queue, *All Reviews* (kanban by status, list, form, pivot, graph), reports *Review Analysis* and *Product Ratings*.
- One review per customer and product; an edit from the website sends the review back to moderation and marks it *Edited*.
- RPC method `product.review.service.submit(partner_id, product_id, rating, title, comment)` returning `{ok, error, id, state}`; error codes `review_bad_rating`, `review_too_long`, `review_product_unknown`, `review_not_purchased`.
- HTML is stripped from title, comment and reply; title max 80, comment max 1500 characters.
- Display name for the website built as first name + initial ("Jane D."), never a phone number or e-mail.
- Link to the latest confirmed sales order that contains the product (proof of purchase).
- Low ratings (1-2 stars) highlighted; public reply with author and date; chatter on each review.
- Stat buttons on the product (average / count) and on the customer (number of reviews).
- Settings: auto-publish short praise from N stars, only buyers may review, contacts that may not review.
- Groups: *Viewer* (Sales managers get it), *Moderator* (Administrators get it), *Website integration (technical)*.

## Screenshots

![Moderation queue (kanban by status)](product_review_moderation/static/description/screenshot_1.png)
![Review form with public reply](product_review_moderation/static/description/screenshot_2.png)
![Product ratings report](product_review_moderation/static/description/screenshot_3.png)

## Installation

1. Copy the `product_review_moderation` folder into your addons path.
2. Update the apps list and install **Product Review Moderation**.
3. Give the user your website connects with the group *Product Reviews / Website integration (technical)*.
4. Give moderators the group *Product Reviews / Moderator*.

## Configuration

*Sales > Configuration > Settings > Product reviews*:
- **Auto-publish from (stars)**: 0 (default) = every review waits for a moderator; 4 = 4-5 star reviews
  without a comment are published at once. A review with a comment always waits.
- **Only buyers may review**: refuse reviews from customers without a confirmed order containing the product.
- **Partners that may not review**: comma-separated contact IDs, e.g. your own ordering accounts.

## Usage

From the website (as the integration user), for example with XML-RPC:

```python
models.execute_kw(db, uid, key, 'product.review.service', 'submit',
                  [partner_id, product_id, 5, 'Great', 'Soft and light'])
# {'ok': True, 'error': None, 'id': 12, 'state': 'pending'}
```

In Odoo: *Reviews > To Review*, open a review, then **Publish**, or write a reason in the *Moderation* tab
and **Reject**. Write a public answer in the *Public Reply* tab.

## Dependencies

`sale`, `mail` (Odoo Community).

## Known limitations

- No website pages: your website must call the RPC method and read the published reviews itself.
- The website is trusted to identify the customer (`partner_id`); the module does not authenticate end customers.
- Reviews are per product template; the variant is stored for information only.
- Not connected to Odoo's own `rating.rating` / eCommerce reviews.

## License

LGPL-3. See the `LICENSE` file or <https://www.gnu.org/licenses/lgpl-3.0.html>.

## Contributing

Issues and pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## Author

Mohamed Ali Abohsan - <https://github.com/DevMohamedAli>

---

<div dir="rtl">

# مراجعة تقييمات المنتجات

## ماذا تفعل

للمتاجر التي يكون موقعها خارج تطبيق *الموقع الإلكتروني* في Odoo. يرسل الموقع تقييمات العملاء
(من 1 إلى 5 نجوم مع عنوان وتعليق اختياريين) إلى Odoo عبر دالة RPC واحدة، وكل تقييم جديد أو معدّل ينتظر في قائمة
المراجعة. المشرف ينشره، أو يرفضه مع سبب داخلي، أو يكتب رداً علنياً. ويرى فريق المبيعات والتسويق متوسط التقييم في
المنتج، وتقييمات كل عميل، وتقارير حسب المنتج والفئة وعدد النجوم والشهر.

ثم يقرأ الموقع التقييمات المنشورة ومتوسطات المنتجات عبر RPC. لا تحتوي الوحدة على صفحات في الموقع.

## المزايا

- تطبيق *التقييمات*: قائمة *للمراجعة*، و*كل التقييمات* (كانبان حسب الحالة، قائمة، نموذج، جدول محوري، رسم بياني)، وتقارير.
- تقييم واحد لكل عميل ومنتج، والتعديل من الموقع يعيد التقييم للمراجعة ويُعلَّم *معدّل*.
- دالة RPC `product.review.service.submit` تعيد `{ok, error, id, state}` مع رموز أخطاء واضحة.
- حذف HTML من العنوان والتعليق والرد، والعنوان حتى 80 حرفاً والتعليق حتى 1500.
- اسم ظاهر في الموقع من الاسم الأول والحرف الأول من الثاني، ولا يظهر هاتف أو بريد أبداً.
- ربط بآخر أمر بيع مؤكد فيه المنتج كدليل على الشراء.
- تمييز التقييمات المنخفضة (نجمة أو نجمتان)، ورد علني مع كاتبه وتاريخه، وسجل محادثة لكل تقييم.
- أزرار في المنتج (المتوسط والعدد) وفي العميل (عدد التقييمات).
- إعدادات: النشر التلقائي للمديح القصير، التقييم للمشترين فقط، جهات اتصال لا يُقبل منها تقييم.
- مجموعات: *اطلاع*، *مشرف*، *ربط الموقع (تقني)*.

## صور الشاشة

![قائمة المراجعة (كانبان حسب الحالة)](product_review_moderation/static/description/screenshot_1.png)
![نموذج التقييم مع الرد العلني](product_review_moderation/static/description/screenshot_2.png)
![تقرير تقييم المنتجات](product_review_moderation/static/description/screenshot_3.png)

## التثبيت

1. انسخ مجلد `product_review_moderation` إلى مسار الإضافات.
2. حدّث قائمة التطبيقات وثبّت **Product Review Moderation**.
3. أعطِ المستخدم الذي يتصل به الموقع مجموعة *ربط الموقع (تقني)*.
4. أعطِ المشرفين مجموعة *مشرف*.

## الإعداد

*المبيعات > الإعدادات > الإعدادات > تقييمات المنتجات*:
- **النشر التلقائي من (نجوم)**: 0 (الافتراضي) = كل تقييم ينتظر مشرفاً.
- **التقييم للمشترين فقط**: رفض تقييم من لا يملك طلباً مؤكداً فيه المنتج.
- **جهات لا يُقبل تقييمها**: أرقام جهات الاتصال مفصولة بفواصل.

## الاستخدام

من الموقع (بمستخدم الربط) تُستدعى الدالة `submit` كما في المثال الإنجليزي أعلاه.
في Odoo: *التقييمات > للمراجعة*، افتح التقييم ثم **نشر**، أو اكتب السبب في تبويب *المراجعة* ثم **رفض**.
والرد العلني يُكتب في تبويب *الرد العلني*.

## المتطلبات

`sale` و`mail` (من Odoo Community).

## حدود معروفة

- لا توجد صفحات في الموقع: على موقعك استدعاء الدالة وقراءة التقييمات المنشورة.
- الموقع هو المسؤول عن التحقق من هوية العميل (`partner_id`).
- التقييم على قالب المنتج، والمتغيّر يُحفظ للمعلومة فقط.
- غير مرتبطة بتقييمات Odoo الأصلية (`rating.rating`) في المتجر الإلكتروني.

## الترخيص

LGPL-3.

## المساهمة

نرحب بالبلاغات وطلبات الدمج. اقرأ [CONTRIBUTING.md](CONTRIBUTING.md) أولاً.

## المؤلف

محمد علي أبوحصان - <https://github.com/DevMohamedAli>

</div>

---

<sub>Icon based on [Lucide](https://lucide.dev) (ISC licence). Odoo is a trademark of Odoo S.A.; this module is not affiliated with Odoo S.A.</sub>
