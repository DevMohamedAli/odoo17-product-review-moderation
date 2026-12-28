from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    review_ids = fields.One2many('product.review', 'product_tmpl_id', string='Reviews')
    review_count = fields.Integer(string='Published reviews', compute='_compute_review_stats', store=True)
    review_rating_avg = fields.Float(string='Average rating', digits=(3, 2), compute='_compute_review_stats',
                                     store=True, group_operator='avg')
    review_pending_count = fields.Integer(string='Reviews waiting for moderation', compute='_compute_review_stats',
                                          store=True)

    @api.depends('review_ids.state', 'review_ids.rating')
    def _compute_review_stats(self):
        for tmpl in self:
            published = tmpl.review_ids.filtered(lambda r: r.state == 'approved')
            tmpl.review_count = len(published)
            tmpl.review_rating_avg = round(sum(published.mapped('rating')) / len(published), 2) if published else 0.0
            tmpl.review_pending_count = len(tmpl.review_ids.filtered(lambda r: r.state == 'pending'))

    def action_view_reviews(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('product_review_moderation.action_reviews_all')
        action.update({'domain': [('product_tmpl_id', '=', self.id)],
                       'context': {'search_default_group_state': 1}})
        return action
