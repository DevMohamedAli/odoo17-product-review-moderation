import logging

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from .review import COMMENT_MAX, TITLE_MAX, plain_text

_logger = logging.getLogger(__name__)

AUTO_APPROVE_KEY = 'product_review_moderation.auto_approve_min_rating'
REQUIRE_PURCHASE_KEY = 'product_review_moderation.require_purchase'
EXCLUDED_KEY = 'product_review_moderation.excluded_partner_ids'


class ProductReviewService(models.AbstractModel):
    """The website's only way to write a review (call it over XML-RPC / JSON-RPC as the integration user).

    The website proves who the partner is; this service checks the purchase, the limits and
    the one-review-per-product rule, and leaves every new or edited review for moderation.
    """
    _name = 'product.review.service'
    _description = 'Website product review service'

    @staticmethod
    def _result(ok=False, error=None, **values):
        return dict({'ok': ok, 'error': error or False}, **values)  # False, not None: XML-RPC cannot marshal None

    def _check_api(self):
        if not (self.env.su or self.env.user.has_group('product_review_moderation.group_review_api')):
            raise AccessError(_('Only the website integration may submit reviews.'))

    @api.model
    def _excluded_partner_ids(self):
        raw = self.env['ir.config_parameter'].sudo().get_param(EXCLUDED_KEY, '')
        return {int(x) for x in (raw or '').replace(' ', '').split(',') if x.isdigit()}

    @api.model
    def _purchase_order(self, partner, tmpl):
        """Latest confirmed order of the partner (or its company) that contains the product."""
        # raw SQL below: write pending ORM changes (e.g. an order confirmed in the same transaction) first
        self.env['sale.order'].flush_model(['state', 'partner_id', 'date_order'])
        self.env['sale.order.line'].flush_model(['order_id', 'product_id'])
        self.env.cr.execute("""
            SELECT so.id FROM sale_order so
              JOIN sale_order_line sol ON sol.order_id = so.id
              JOIN product_product pp ON pp.id = sol.product_id
             WHERE pp.product_tmpl_id = %s
               AND so.state IN ('sale', 'done')
               AND so.partner_id IN (SELECT id FROM res_partner WHERE id = %s OR commercial_partner_id = %s)
             ORDER BY so.date_order DESC, so.id DESC LIMIT 1""",
                            (tmpl.id, partner.id, partner.commercial_partner_id.id))
        row = self.env.cr.fetchone()
        return self.env['sale.order'].browse(row[0]) if row else None

    @api.model
    def submit(self, partner_id, product_id, rating, title=None, comment=None):
        """Create or update the partner's review of the product's template (state pending)."""
        self._check_api()
        try:
            rating = int(rating)
        except (TypeError, ValueError):
            return self._result(error='review_bad_rating')
        if rating < 1 or rating > 5:
            return self._result(error='review_bad_rating')
        if (title and len(title) > TITLE_MAX) or (comment and len(comment) > COMMENT_MAX):
            return self._result(error='review_too_long')
        try:
            product = self.env['product.product'].sudo().browse(int(product_id)).exists()
            partner = self.env['res.partner'].sudo().browse(int(partner_id)).exists()
        except (TypeError, ValueError):
            product = partner = None
        if not product or not partner:
            return self._result(error='review_product_unknown')
        tmpl = product.product_tmpl_id
        if {partner.id, partner.commercial_partner_id.id} & self._excluded_partner_ids():
            return self._result(error='review_not_purchased')  # own accounts: not a customer opinion
        # Any customer may review any product unless require_purchase is True; a review linked to one
        # of the reviewer's orders can be shown as "verified purchase" by the website.
        order = self._purchase_order(partner, tmpl)
        require = (self.env['ir.config_parameter'].sudo().get_param(
            REQUIRE_PURCHASE_KEY, 'False') or '').lower() == 'true'
        if require and not order:
            return self._result(error='review_not_purchased')

        try:
            auto_min = int(self.env['ir.config_parameter'].sudo().get_param(
                AUTO_APPROVE_KEY, '0') or 0)
        except ValueError:
            auto_min = 0
        title, comment = plain_text(title, TITLE_MAX), plain_text(comment, COMMENT_MAX)
        # auto-publish only short praise: a written comment always waits for a person
        auto = bool(auto_min) and rating >= auto_min and not comment
        vals = {'rating': rating, 'title': title or False, 'comment': comment or False, 'product_id': product.id,
                'order_id': order.id if order else False, 'state': 'approved' if auto else 'pending', 'reject_reason': False}
        if auto:
            vals['approved_date'] = fields.Datetime.now()
        Review = self.env['product.review'].sudo()
        review = Review.search([('partner_id', '=', partner.id), ('product_tmpl_id', '=', tmpl.id)], limit=1)
        if review:
            review.write(dict(vals, edited=True))
            review.message_post(body=_('The customer edited the review on the website.'))
        else:
            review = Review.create(dict(vals, partner_id=partner.id, product_tmpl_id=tmpl.id))
            review.message_post(body=_('New review from the website.'))
        _logger.info('product_review_moderation: review %s partner %s template %s rating %s state %s',
                     review.id, partner.id, tmpl.id, rating, review.state)
        return self._result(ok=True, id=review.id, state=review.state)
