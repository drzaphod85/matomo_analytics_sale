# Matomo Analytics — eCommerce

Adds Matomo's eCommerce tracking to an Odoo 19 webshop. Extends
[`matomo_analytics`](https://github.com/drzaphod85/matomo_analytics).

## Supported versions

| Odoo version | Branch |
| --- | --- |
| 19.0 | `19.0` |

## What it sends

**Product views.** `setEcommerceView` on every product page, with the SKU, name,
public category and — importantly — the price *this visitor* is quoted rather
than the list price. For a distributor with tiered pricing that is the
difference between meaningful revenue figures and fiction.

**Orders.** `addEcommerceItem` per line plus `trackEcommerceOrder` on the
confirmation page, read from the same session key website_sale itself uses to
render that page, so the order tracked is exactly the order shown.

**Pricelist dimension.** The tier the visitor is on, as a visit-scope custom
dimension. Configure its ID under Website → Configuration → Settings →
Tracking & SEO, alongside the dimensions from `matomo_analytics`.

Enable **Ecommerce** on the Matomo site, or the data is accepted and ignored.

## Installation

Nothing to do: the module is `auto_install`, so it installs itself as soon as
both `matomo_analytics` and `website_sale` are present.

## Not covered: abandoned carts

`trackEcommerceCartUpdate` is deliberately absent. Odoo's cart updates over JS,
and hooking them reliably is most of the work in the module for the last slice
of the value. Orders without cart updates gives you what sold; it does not give
you what nearly sold.

## Site search needs nothing

Odoo uses `search` as its search parameter, which Matomo detects on its own once
Site Search is enabled on the site. No code involved — see the
`matomo_analytics` README.

## Design notes

**The product comes from `request.params`, not the URL.** The route
`/shop/<model("product.template"):product>` resolves the slug into a record
before the page renders, so it is already there to be read.

**Everything is queued before `trackPageView`.** Matomo requires that of
`setEcommerceView` and `trackEcommerceOrder`. This is why the commands go
through `matomo_analytics`'s `_matomo_get_extra_commands()` hook, which feeds
the `<head>` snippet, rather than being appended by a later template — that
would race the tracker script's load.

**The SKU never goes out empty.** Matomo keys its ecommerce reports on it, so a
product without an internal reference falls back to `odoo-<id>`.

**Price lookup fails soft.** If `_get_combination_info` raises for an odd
product, it falls back to the list price and logs. A tracker is never worth a
500.

**An empty pricelist is a legitimate answer.** Pricelists can be switched off
entirely, or none may apply to the website; the dimension is then simply not
sent, and Matomo reports "not set".

## Tests

```
odoo -d <db> -i matomo_analytics_sale --test-enable --stop-after-init
```

Covers the product view and its SKU fallback, that non-product pages emit
nothing, the order commands on the confirmation page, a stale order id in the
session, and the wiring into the base module's hook.

## License

AGPL-3, inherited from `matomo_analytics`. See [LICENSE](LICENSE).
