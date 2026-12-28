from odoo import fields, models

from .service import AUTO_APPROVE_KEY, EXCLUDED_KEY, REQUIRE_PURCHASE_KEY


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    review_auto_approve_min_rating = fields.Integer(
        'Auto-publish from (stars)', config_parameter=AUTO_APPROVE_KEY,
        help='0 = every review waits for a moderator. 4 = reviews of 4 or 5 stars without a comment are published '
             'at once. A review with a written comment always waits for a moderator.')
    review_require_purchase = fields.Boolean(
        'Only buyers may review', config_parameter=REQUIRE_PURCHASE_KEY,
        help='Refuse reviews from customers who have no confirmed order containing the product.')
    review_excluded_partner_ids = fields.Char(
        'Partners that may not review', config_parameter=EXCLUDED_KEY,
        help='Comma-separated contact IDs (e.g. your own ordering accounts). Their reviews, and those of their '
             'contacts, are refused.')
