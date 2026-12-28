from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged

from ..models.review import author_name, plain_text
from ..models.service import AUTO_APPROVE_KEY, EXCLUDED_KEY, REQUIRE_PURCHASE_KEY


@tagged('post_install', '-at_install')
class TestProductReview(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.icp = cls.env['ir.config_parameter'].sudo()
        cls.icp.set_param(AUTO_APPROVE_KEY, '0')
        cls.icp.set_param(REQUIRE_PURCHASE_KEY, False)
        cls.icp.set_param(EXCLUDED_KEY, False)
        cls.product = cls.env['product.product'].create({'name': 'Test Cream', 'list_price': 10})
        cls.customer = cls.env['res.partner'].create({'name': 'Jane Doe', 'mobile': '0910000000'})
        cls.api_user = new_test_user(cls.env, login='review_api', groups='base.group_user,product_review_moderation.group_review_api')
        cls.moderator = new_test_user(
            cls.env, login='review_mod', groups='base.group_user,product_review_moderation.group_review_moderator')
        cls.viewer = new_test_user(
            cls.env, login='review_view', groups='base.group_user,product_review_moderation.group_review_viewer')
        cls.service = cls.env['product.review.service'].with_user(cls.api_user)

    def _submit(self, rating=5, comment=None, partner=None):
        return self.service.submit((partner or self.customer).id, self.product.id, rating, 'Nice', comment)

    def test_submit_waits_for_moderation_then_publish(self):
        res = self._submit(4, 'Good <b>cream</b>')
        self.assertTrue(res['ok'])
        self.assertIs(res['error'], False)  # XML-RPC callers cannot receive None
        self.assertNotIn(None, res.values())
        self.assertEqual(res['state'], 'pending')
        review = self.env['product.review'].browse(res['id'])
        self.assertEqual(review.comment, 'Good cream')
        self.assertEqual(review.author_name, 'Jane D.')
        tmpl = self.product.product_tmpl_id
        self.assertEqual((tmpl.review_count, tmpl.review_pending_count), (0, 1))
        review.with_user(self.moderator).action_approve()
        self.assertEqual(review.state, 'approved')
        self.assertTrue(review.website_published)
        self.assertEqual((tmpl.review_count, tmpl.review_rating_avg, tmpl.review_pending_count), (1, 4.0, 0))

    def test_edit_goes_back_to_moderation(self):
        review = self.env['product.review'].browse(self._submit(5)['id'])
        review.with_user(self.moderator).action_approve()
        res = self._submit(2, 'Changed my mind')
        self.assertEqual(res['id'], review.id, 'one review per customer and product')
        self.assertEqual(review.state, 'pending')
        self.assertTrue(review.edited)
        self.assertTrue(review.is_low)

    def test_auto_approve_short_praise_only(self):
        self.icp.set_param(AUTO_APPROVE_KEY, '4')
        self.assertEqual(self._submit(5)['state'], 'approved')
        other = self.env['res.partner'].create({'name': 'John Roe'})
        self.assertEqual(self._submit(5, 'A comment', other)['state'], 'pending')
        third = self.env['res.partner'].create({'name': 'Max Poe'})
        self.assertEqual(self._submit(3, None, third)['state'], 'pending')

    def test_errors(self):
        self.assertEqual(self._submit(6)['error'], 'review_bad_rating')
        self.assertEqual(self._submit('x')['error'], 'review_bad_rating')
        self.assertEqual(self.service.submit(self.customer.id, 0, 5)['error'], 'review_product_unknown')
        self.assertEqual(self._submit(5, 'x' * 1501)['error'], 'review_too_long')

    def test_require_purchase_and_excluded_partners(self):
        self.icp.set_param(REQUIRE_PURCHASE_KEY, 'True')
        self.assertEqual(self._submit(5)['error'], 'review_not_purchased')
        order = self.env['sale.order'].create({
            'partner_id': self.customer.id,
            'order_line': [(0, 0, {'product_id': self.product.id, 'product_uom_qty': 1})]})
        order.action_confirm()
        res = self._submit(5)
        self.assertTrue(res['ok'])
        self.assertEqual(self.env['product.review'].browse(res['id']).order_id, order)
        self.icp.set_param(EXCLUDED_KEY, '%d' % self.customer.id)
        self.assertEqual(self._submit(5)['error'], 'review_not_purchased')

    def test_access_rules(self):
        with self.assertRaises(AccessError):
            self.env['product.review.service'].with_user(self.viewer).submit(self.customer.id, self.product.id, 5)
        review = self.env['product.review'].browse(self._submit(1)['id'])
        with self.assertRaises(UserError):
            review.with_user(self.viewer).action_approve()
        with self.assertRaises(UserError):
            review.with_user(self.moderator).action_reject()  # no reason yet
        review.with_user(self.moderator).write({'reject_reason': 'Spam', 'reply': '<p>Thank you</p>'})
        review.with_user(self.moderator).action_reject()
        self.assertEqual(review.state, 'rejected')
        self.assertEqual(review.reply, 'Thank you')
        self.assertEqual(review.reply_user_id, self.moderator)

    def test_helpers(self):
        self.assertIsNone(plain_text('  <br/> ', 10))
        self.assertEqual(plain_text('a\r\n\r\n\r\n\r\nb', 10), 'a\n\nb')
        self.assertEqual(author_name(self.env['res.partner'].new({'name': 'Ann 0910000000'})), 'Ann')
