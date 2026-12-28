import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError

TITLE_MAX = 80
COMMENT_MAX = 1500
STATES = [('pending', 'Pending review'), ('approved', 'Published'), ('rejected', 'Rejected')]


def plain_text(value, limit):
    """Website text: no HTML tags, at most one blank line in a row, trimmed. None when empty."""
    if not value:
        return None
    text = re.sub(r'<[^>]*>', '', str(value))
    text = re.sub(r'\r\n?', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    return text[:limit] or None


def author_name(partner):
    """"Jane D.": the first name and the initial of the next word; never a phone, e-mail or code."""
    words = [w for w in (partner.name or '').split() if not re.search(r'[\d@]', w)]
    if not words:
        return _('Customer')
    if len(words) == 1:
        return words[0]
    return '%s %s.' % (words[0], words[1][0])


class ProductReview(models.Model):
    _name = 'product.review'
    _description = 'Product review'
    _inherit = ['mail.thread']
    _order = 'create_date desc, id desc'
    _rec_name = 'display_title'

    product_tmpl_id = fields.Many2one('product.template', string='Product', required=True, index=True,
                                      ondelete='cascade', tracking=True)
    product_id = fields.Many2one('product.product', string='Variant', index=True, ondelete='set null')
    categ_id = fields.Many2one(related='product_tmpl_id.categ_id', string='Product category', store=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Customer', required=True, index=True, ondelete='cascade')
    partner_ref = fields.Char(related='partner_id.ref', string='Customer reference')
    partner_phone = fields.Char(related='partner_id.mobile', string='Mobile')
    order_id = fields.Many2one('sale.order', string='Sales order', ondelete='set null',
                               help='Latest confirmed order of the customer that contains the product: proof of purchase.')
    rating = fields.Integer(string='Rating', required=True, tracking=True, group_operator='avg')
    stars = fields.Char(string='Stars', compute='_compute_stars', store=True)
    is_low = fields.Boolean(string='Low rating', compute='_compute_stars', store=True,
                            help='One or two stars: worth a follow-up.')
    title = fields.Char(string='Title')
    comment = fields.Text(string='Comment')
    state = fields.Selection(STATES, string='Status', required=True, default='pending', index=True, tracking=True)
    website_published = fields.Boolean(string='Published on the website', compute='_compute_published', store=True,
                                       index=True)
    reject_reason = fields.Text(string='Rejection reason (internal)', tracking=True)
    reply = fields.Text(string='Public reply (shown on the website)', tracking=True)
    reply_date = fields.Datetime(string='Reply date', readonly=True)
    reply_user_id = fields.Many2one('res.users', string='Replied by', readonly=True)
    approved_date = fields.Datetime(string='Published on', readonly=True)
    approved_user_id = fields.Many2one('res.users', string='Published by', readonly=True)
    author_name = fields.Char(string='Display name on website', help='Shown on the website instead of the full name.')
    edited = fields.Boolean(string='Edited by the customer', readonly=True)
    display_title = fields.Char(compute='_compute_display_title')
    review_count = fields.Integer(string='Count', default=1, readonly=True, group_operator='sum')

    _sql_constraints = [
        ('partner_product_unique', 'unique(partner_id, product_tmpl_id)', 'A customer can review a product only once.'),
        ('rating_range', 'CHECK(rating BETWEEN 1 AND 5)', 'The rating must be between 1 and 5.'),
    ]

    @api.depends('rating')
    def _compute_stars(self):
        for r in self:
            n = max(0, min(5, r.rating or 0))
            r.stars = '★' * n + '☆' * (5 - n)
            r.is_low = 0 < n <= 2

    @api.depends('state')
    def _compute_published(self):
        for r in self:
            r.website_published = r.state == 'approved'

    @api.depends('product_tmpl_id', 'stars', 'author_name')
    def _compute_display_title(self):
        for r in self:
            r.display_title = '%s · %s · %s' % (r.product_tmpl_id.display_name or '', r.stars or '',
                                                r.author_name or r.partner_id.display_name or '')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('partner_id') and not vals.get('author_name'):
                vals['author_name'] = author_name(self.env['res.partner'].browse(vals['partner_id']))
        return super().create(vals_list)

    def write(self, vals):
        if 'reply' in vals:
            text = plain_text(vals['reply'], COMMENT_MAX)
            vals = dict(vals, reply=text or False,
                        reply_date=fields.Datetime.now() if text else False,
                        reply_user_id=self.env.uid if text else False)
        return super().write(vals)

    # -- moderation ------------------------------------------------------------------------------
    def _check_moderator(self):
        if not (self.env.su or self.env.user.has_group('product_review_moderation.group_review_moderator')):
            raise UserError(_('Only review moderators can publish, reject or reset reviews.'))

    def action_approve(self):
        self._check_moderator()
        self.write({'state': 'approved', 'approved_date': fields.Datetime.now(), 'approved_user_id': self.env.uid,
                    'reject_reason': False})

    def action_reject(self):
        self._check_moderator()
        if self.filtered(lambda r: not (r.reject_reason or '').strip()):
            raise UserError(_('Write the rejection reason first (it is not shown to the customer).'))
        self.write({'state': 'rejected'})

    def action_reset(self):
        self._check_moderator()
        self.write({'state': 'pending'})

    def action_open_product(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': 'product.template',
                'res_id': self.product_tmpl_id.id, 'view_mode': 'form', 'target': 'current'}
