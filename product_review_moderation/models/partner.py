from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    product_review_ids = fields.One2many('product.review', 'partner_id', string='Product reviews')
    product_review_count = fields.Integer(string='Reviews', compute='_compute_product_review_count')

    def _compute_product_review_count(self):
        data = self.env['product.review'].sudo()._read_group(
            [('partner_id', 'in', self.ids)], ['partner_id'], ['__count'])
        counts = {partner.id: n for partner, n in data}
        for p in self:
            p.product_review_count = counts.get(p.id, 0)

    def action_view_product_reviews(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('product_review_moderation.action_reviews_all')
        action.update({'domain': [('partner_id', '=', self.id)], 'context': {}})
        return action
