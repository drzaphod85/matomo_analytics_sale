# Part of matomo_analytics_sale. See LICENSE file for full copyright
# and licensing details.

from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests.common import TransactionCase

REQUEST_PATH = "odoo.addons.matomo_analytics_sale.models.website.request"


class TestMatomoAnalyticsSale(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].create(
            {
                "name": "Shop Site",
                "domain": "https://shop.matomo.invalid",
                "matomo_enabled": True,
                "matomo_server_url": "https://matomo.example.com",
                "matomo_site_id": 1,
                "matomo_track_ecommerce": True,
            }
        )
        cls.category = cls.env["product.public.category"].create({"name": "Routers"})
        cls.product = cls.env["product.template"].create(
            {
                "name": "Vigor 2928",
                "default_code": "V2928",
                "list_price": 4995.0,
                "is_published": True,
                "public_categ_ids": [(6, 0, cls.category.ids)],
            }
        )

    def _request(self, path="/", params=None, session=None):
        """Fake a request. `new=` because odoo.http.request is a LocalProxy."""
        return patch(
            REQUEST_PATH,
            new=SimpleNamespace(
                httprequest=SimpleNamespace(path=path),
                params=params or {},
                session=session or {},
            ),
        )

    # --- product views ----------------------------------------------------

    def test_product_page_emits_an_ecommerce_view(self):
        with self._request(params={"product": self.product}):
            command = self.website._matomo_get_ecommerce_view()
        self.assertEqual(command[0], "setEcommerceView")
        self.assertEqual(command[1], "V2928")
        self.assertEqual(command[2], "Vigor 2928")
        self.assertEqual(command[3], "Routers")

    def test_a_page_without_a_product_emits_nothing(self):
        with self._request(path="/shop"):
            self.assertIsNone(self.website._matomo_get_ecommerce_view())

    def test_a_non_product_param_is_ignored(self):
        """The param name is generic enough that its type must be checked."""
        with self._request(params={"product": self.category}):
            self.assertIsNone(self.website._matomo_get_ecommerce_view())

    def test_sku_falls_back_when_the_product_has_no_reference(self):
        """Matomo keys ecommerce reports on the SKU, so it must never be blank."""
        self.product.default_code = False
        self.assertEqual(
            self.website._matomo_product_sku(self.product), "odoo-%s" % self.product.id
        )

    # --- orders -----------------------------------------------------------

    def _confirmed_order(self):
        partner = self.env["res.partner"].create({"name": "Buyer"})
        order = self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "website_id": self.website.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.product_variant_id.id,
                            "product_uom_qty": 2,
                            "price_unit": 4995.0,
                        },
                    )
                ],
            }
        )
        return order

    def test_confirmation_page_emits_items_and_the_order(self):
        order = self._confirmed_order()
        with self._request(
            path="/shop/confirmation", session={"sale_last_order_id": order.id}
        ):
            commands = self.website._matomo_get_ecommerce_order()
        self.assertEqual([c[0] for c in commands], ["addEcommerceItem", "trackEcommerceOrder"])
        item = commands[0]
        self.assertEqual(item[1], "V2928")
        self.assertEqual(item[3], "Routers")
        self.assertEqual(item[4], 4995.0)
        self.assertEqual(item[5], 2)
        tracked = commands[1]
        self.assertEqual(tracked[1], order.name)
        self.assertEqual(tracked[2], order.amount_total)
        self.assertEqual(tracked[3], order.amount_untaxed)

    def test_other_pages_emit_no_order(self):
        order = self._confirmed_order()
        with self._request(path="/shop", session={"sale_last_order_id": order.id}):
            self.assertEqual(self.website._matomo_get_ecommerce_order(), [])

    def test_confirmation_without_an_order_in_session_emits_nothing(self):
        with self._request(path="/shop/confirmation", session={}):
            self.assertEqual(self.website._matomo_get_ecommerce_order(), [])

    def test_a_stale_order_id_emits_nothing(self):
        """A deleted order must not raise on the confirmation page."""
        order = self._confirmed_order()
        order_id = order.id
        order.unlink()
        with self._request(
            path="/shop/confirmation", session={"sale_last_order_id": order_id}
        ):
            self.assertEqual(self.website._matomo_get_ecommerce_order(), [])

    # --- wiring -----------------------------------------------------------

    def test_the_view_reaches_the_extra_commands_hook(self):
        with self._request(params={"product": self.product}):
            commands = self.website._matomo_get_extra_commands()
        self.assertEqual([c[0] for c in commands], ["setEcommerceView"])

    def test_no_request_means_no_commands(self):
        with patch(REQUEST_PATH, new=None):
            self.assertEqual(self.website._matomo_get_extra_commands(), [])

    def test_pricelist_dimension_is_omitted_when_unconfigured(self):
        self.website.matomo_dimension_pricelist = 0
        with self._request():
            self.assertNotIn("4", self.website._matomo_get_custom_dimensions())
