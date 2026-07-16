# Part of matomo_analytics_sale. See LICENSE file for full copyright
# and licensing details.

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    matomo_dimension_pricelist = fields.Integer(
        related="website_id.matomo_dimension_pricelist",
        readonly=False,
    )
