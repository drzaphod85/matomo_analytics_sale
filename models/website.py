# Part of matomo_analytics_sale. See LICENSE file for full copyright
# and licensing details.

import logging

from odoo import fields, models
from odoo.http import request

_logger = logging.getLogger(__name__)

CONFIRMATION_PATH = "/shop/confirmation"


class Website(models.Model):
    _inherit = "website"

    matomo_dimension_pricelist = fields.Integer(
        string="Pricelist dimension",
        help="Matomo custom dimension ID (visit scope) to receive the pricelist "
        "the visitor is being quoted, so reports can be split by price tier. "
        "0 disables it.",
    )

    # --- eCommerce tracker commands --------------------------------------

    def _matomo_get_extra_commands(self):
        commands = super()._matomo_get_extra_commands()
        view = self._matomo_get_ecommerce_view()
        if view:
            commands.append(view)
        commands.extend(self._matomo_get_ecommerce_order())
        return commands

    def _matomo_get_ecommerce_view(self):
        """Return a setEcommerceView command when a product page is rendering.

        The product comes from ``request.params``: the route
        ``/shop/<model("product.template"):product>`` resolves the slug into a
        record before the page renders, so it is already there to be read —
        no need to re-parse the URL.
        """
        self.ensure_one()
        if not request:
            return None
        product = (request.params or {}).get("product")
        if not product or getattr(product, "_name", None) != "product.template":
            return None
        return [
            "setEcommerceView",
            self._matomo_product_sku(product),
            product.name or "",
            self._matomo_product_category(product),
            self._matomo_product_price(product),
        ]

    def _matomo_get_ecommerce_order(self):
        """Return the order commands when the confirmation page is rendering.

        Read from the same session key website_sale uses to render that page,
        so the order tracked is exactly the order shown.
        """
        self.ensure_one()
        if not request or request.httprequest.path != CONFIRMATION_PATH:
            return []
        order_id = request.session.get("sale_last_order_id")
        if not order_id:
            return []
        order = self.env["sale.order"].sudo().browse(order_id).exists()
        if not order:
            return []
        commands = []
        for line in order.order_line.filtered(lambda line: not line.display_type):
            product = line.product_id.product_tmpl_id
            commands.append(
                [
                    "addEcommerceItem",
                    self._matomo_product_sku(product),
                    line.product_id.display_name or "",
                    self._matomo_product_category(product),
                    line.price_unit,
                    line.product_uom_qty,
                ]
            )
        commands.append(
            [
                "trackEcommerceOrder",
                order.name,
                order.amount_total,
                order.amount_untaxed,
                order.amount_tax,
                self._matomo_order_shipping(order),
                0.0,
            ]
        )
        return commands

    # --- dimensions -------------------------------------------------------

    def _matomo_get_custom_dimensions(self):
        dimensions = super()._matomo_get_custom_dimensions()
        if self.matomo_dimension_pricelist > 0:
            pricelist = self._matomo_get_pricelist_name()
            if pricelist:
                dimensions[str(self.matomo_dimension_pricelist)] = pricelist
        return dimensions

    def _matomo_get_pricelist_name(self):
        """Return the pricelist this visitor is being quoted, or "".

        Empty is a legitimate answer: pricelists can be switched off entirely,
        in which case the dimension is simply not sent.
        """
        self.ensure_one()
        if not request:
            return ""
        try:
            return self._get_and_cache_current_pricelist().name or ""
        except Exception:  # pragma: no cover - defensive
            _logger.warning("Matomo: could not resolve the current pricelist", exc_info=True)
            return ""

    # --- product helpers --------------------------------------------------

    def _matomo_product_sku(self, product):
        """Matomo keys its ecommerce reports on the SKU, so it must not be empty."""
        return product.default_code or "odoo-%s" % product.id

    def _matomo_product_category(self, product):
        return product.public_categ_ids[:1].name or ""

    def _matomo_product_price(self, product):
        """The price this visitor sees, not the list price.

        _get_combination_info reads the pricelist off the session, which is
        what makes a reseller's price arrive as a reseller's price. It needs a
        request to do that; fall back rather than break the page if anything
        goes wrong, since a tracker is never worth a 500.
        """
        try:
            return product._get_combination_info(only_template=True)["price"]
        except Exception:  # pragma: no cover - defensive
            _logger.warning(
                "Matomo: falling back to the list price for product %s",
                product.id,
                exc_info=True,
            )
            return product.list_price

    def _matomo_order_shipping(self, order):
        delivery_lines = order.order_line.filtered("is_delivery")
        return sum(delivery_lines.mapped("price_unit")) if delivery_lines else 0.0
