# Part of matomo_analytics_sale. See LICENSE file for full copyright
# and licensing details.
{
    "name": "Matomo Analytics — eCommerce",
    "version": "19.0.1.0.0",
    "summary": "Track product views, orders and pricelists in Matomo",
    "description": """
Matomo Analytics — eCommerce
============================
Adds Matomo's eCommerce tracking to an Odoo webshop.

* **Product views** — ``setEcommerceView`` on every product page, with the SKU,
  name, public category and the price *this visitor* is quoted, not the list
  price.
* **Orders** — ``addEcommerceItem`` per line plus ``trackEcommerceOrder`` on the
  confirmation page, read from the same order website_sale renders there.
* **Pricelist dimension** — the price tier the visitor is on, as a visit-scope
  custom dimension, so reports can be split by tier.

Enable Ecommerce on the Matomo site, or the data is accepted and ignored.

Site search needs nothing from this module: Odoo uses ``search`` as its search
parameter, which Matomo detects on its own once Site Search is enabled.

Not covered: abandoned carts. Odoo's cart updates over JS, and hooking them is
most of the work for the last slice of the value.

Installs itself as soon as both dependencies are present.
""",
    "category": "Website/eCommerce",
    "author": "Nowire Nordic AB",
    "maintainer": "Nowire Nordic AB",
    "website": "https://github.com/drzaphod85/matomo_analytics_sale",
    "license": "AGPL-3",
    "depends": [
        "matomo_analytics",
        "website_sale",
    ],
    "data": [
        "views/res_config_settings_views.xml",
    ],
    "auto_install": True,
    "installable": True,
    "application": False,
}
