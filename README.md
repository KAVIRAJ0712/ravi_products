# Ravi Products website

Frappe app **ravi_products** (module *Ravi Products*): the product catalogue website for **Ravi Products – Karnataka's Pride since 1966**, built with **Frappe Builder** on top of **ERPNext**. It holds only the website; the ERPNext customisations and reports stay in their own apps.

- The website pages are Builder pages (editable in `/builder`), stored as standard pages in this app under `ravi_products/builder_files/`.
- Products are ERPNext **Items**: every Item with *Show on Website* ticked is listed on the Products page under its **Item Group**, following ERPNext's Item Group tree. Each product's **Buy on Amazon** button sends shoppers to its Amazon India page. There is no cart, checkout, payment or customer account on the website.
- The website has no link into ERPNext. Staff open the ERP's own address (`/desk`, or `/login` first), where ERPNext's own login and role permissions apply.
- One site can answer on two domains: on the ERP domain `/` is the ERPNext login and website pages redirect to the website's domain (see [Two domains, one site](#two-domains-one-site)).

Requires `frappe` v16, `erpnext` and `builder` (v1.35 or newer).

## Pages

| Route | Page |
|---|---|
| `/` (Builder home page `home`) | Home: hero, Our Story, featured products, benefits, Our Products (the Best Sellers row), Karnataka heritage, testimonials, trusted by, what's trending, Instagram |
| `/about` | The About Us banner only, for now (Our Story is on the home page) |
| `/shop`, `/shop?show=<featured\|best-sellers\|new>&q=<search>` | A running row of the top product groups, then the products grouped by Item Group (a heading and a row of products per group), all of them or with **Show** only Featured, Best Sellers or New Products; search |
| `/shop/<slug>` | Product: gallery, sizes (ERPNext variants), description, ingredients / specifications, Buy on Amazon, related products |
| `/contact` | Enquiry form and store contact details / map |
| `/blog`, `/blog/<slug>` | News, blog posts and recipes |

The header has Home, About, Products and Contact. The footer has the brand text, social icons (shown once a link is set in Ravi Shop Settings) and the same links.

Builder routes take priority over other website routes, so `/about` and `/contact` replace Frappe's default pages on this site. `/login`, `/desk` and `/builder` are untouched.

The website once had an online shop. Its old addresses redirect: `/cart`, `/checkout` and `/wishlist` go to `/shop`, and `/account` and everything under it go to the home page. Old category and sort links (`/shop?category=…`, `/shop?sort=…`) show all products.

## Categories (Item Groups)

ERPNext's **Item Group** tree is the website's only list of categories: nothing about categories is kept in the pages, so a new Item or Item Group shows up on the next page load.

- **Which groups show:** a group shows as soon as one Item in it, or in any group below it, has *Show on Website* ticked (and is enabled and not a variant: the same rule as every other listing). Other groups (Raw Material, Packing Material and the like) never appear, and neither does the tree's root, *All Item Groups*.
- **Products page:** one section per Item Group that has products, headed by the group's name, in tree order, so a group's subgroups sit together. Product cards, the product page and the footer show no category names. Search still matches an Item Group's name.
- **Running row above the list:** the top groups (those under the only top-level group, *Finished Goods*, or the top-level groups when there are several) scroll past like a ticker and stop under the mouse or keyboard focus; each links to the first of its sections below (`#category-<group-name>`). A group with nothing listed after a search or a Show choice is left out. With reduced motion the groups sit in a still, wrapping row.
- **Order:** siblings follow the group's **Website Display Order** (Item Group → Website section; unnumbered groups after the numbered ones, A to Z), in the sections and in the running row alike; products inside a group follow the Items' *Website Display Order* the same way.
- The home page lists products by their ticks only (Featured slider, Best Sellers row), not by group.

## Buy on Amazon

- **Where the link lives:** Item → **Website** tab → **Buy on Amazon** → *Amazon Product URL* (`ravi_amazon_url`). For a product with sizes, each size (variant) can have its own link; a size without one uses the product's link.
- **Which links are accepted:** only Amazon India pages: `https://` links on `amazon.in`, `www.amazon.in` or `amzn.in` (the Amazon app's share links). An `http://` link is saved as `https://`. A product link copied from Amazon (up to 1,000 characters, search and tracking parts included) is saved short, as `https://www.amazon.in/dp/<product code>`; `amzn.in` share links and other Amazon pages are kept as pasted. Anything else (another site, a look-alike domain, a link with a user name, port, spaces or backslashes) is refused when the Item is saved, and checked again whenever a page is built, so it can never become clickable.
- **What shoppers see:** with a link, an orange **Buy on Amazon** button that opens the Amazon page in a new tab (`rel="noopener noreferrer"`). Without one, the same button greyed out and disabled, with "Coming soon on Amazon" under it. Picking another size on the product page or in quick view switches the button to that size's link.
- Pages are not cached, so a saved, changed or removed link shows on the next page load.

## Staff access (ERPNext)

The website has no staff icon or other way into ERPNext, so visitors never see a login prompt. Staff go to the ERP's address themselves; the website holds no passwords, tokens or permission checks of its own.

- Not logged in: `/desk` sends the visitor to `/login?redirect-to=/desk`, then to the desk after signing in.
- Logged in as staff (a System User): the desk opens, showing only what that user's roles allow.
- A Website User (for example a customer account from the old shop) cannot open the desk: Frappe answers "You are not permitted to access this page". Sign out at `/logout` first.

The login page shows the Ravi name and logo (Website Settings → App Name / App Logo).

## Two domains, one site

Every domain of a Frappe site shares its Website Settings and Builder Settings, so Builder's pages, home page included, would show on all of them. Name the ERP domain(s) and the website's domain in site config:

```json
"ravi_products_erp_domains": ["v16.raviproducts.in"],
"ravi_products_website_domain": "raviproducts.m.frappe.cloud"
```

| | ERP domain (`v16.raviproducts.in`) | Any other domain (`raviproducts.m.frappe.cloud`) |
|---|---|---|
| `/`, `/index` – not signed in | ERPNext login page | Website home page |
| `/`, `/index` – signed-in staff | sent on to `/desk` | Website home page |
| `/`, `/index` – signed-in customer account | Website home page | Website home page |
| Website pages (`/shop`, `/about`, `/blog/…`: any route Builder serves) | permanent redirect (301) to the same path and query on the website domain | Website page |
| `/login`, `/desk`, `/logout`, `/builder`, `/printview`, `/api/*`, `/assets/*`, `/files/*`, any other path | unchanged | unchanged |

- The hook (`website/domain_routing.py`, `before_request`) sets Frappe's per-request home page; it never touches the home page Frappe caches per user, which is shared by all domains.
- A path is a website page when Builder's own page renderer serves it, so a page added in the Builder editor is covered without a code change. Only GET and HEAD requests are redirected.
- Only an exact match on a listed domain changes anything, so an unknown or forged `Host` header gets the website, as without this app. With `ravi_products_erp_domains` missing, both domains show the whole website. With `ravi_products_website_domain` missing (or naming the ERP domain itself), only `/` changes and website pages stay on the ERP domain.
- Browsers remember a permanent redirect: if the website later moves to another domain, change `ravi_products_website_domain` and keep the old website domain serving the website.
- Sessions are per domain (Frappe's `sid` cookie has no `Domain`): signing in on one domain does not sign you in on the other.
- `/login` stays Frappe's standard login on every domain; the website never links to it.

## Screen sizes

The design is drawn at 1920px wide and scales with the window below that (tablet layout up to 1023px, phone layout up to 576px). Wider windows, which include browsers zoomed out below about 70%, show the same 1920px layout centred: the shared CSS (`Ravi Core CSS`) gives each page section transparent side borders, so the content and its artwork stay in the 1920px column while the section's background colour still runs edge to edge, and the header lines up with that column. Desktop sizes in block styles are written as `clamp(min, Nvw, max)` or `min(Nvw, max)` with the max being the size at 1920px; keep to that when adding blocks, or a block keeps growing on wide screens while the rest stops.

## How it fits together

```
ravi_products/
├── ravi_products/        module "Ravi Products": the website's DocTypes and the Ravi Website workspace
├── shop/                 catalogue logic (catalog, categories: the Item Group tree, settings, utils)
├── api/                  whitelisted endpoints used by the page scripts (/api/method/ravi_products.api.*)
├── website/builder_data.py   Builder `builder_page_data` hook: page data read in bindings as `ravi_products.<key>`
├── website/domain_routing.py `before_request` hook: on the ERP domain, `/` is the login and website pages redirect
├── builder_files/        exported Builder pages, components, client scripts and colour tokens
├── public/images/        design assets extracted from the original Illustrator file
├── setup/custom_fields.py    website fields on Item, and the website order on Item Group
└── install.py            custom fields, login page name and logo (after install and after migrate)
```

- `shop.catalog.Catalog` loads variants and their size labels for a whole listing at once and reuses them for the request, so a page costs a fixed number of queries whatever the catalogue size.
- The home page shows products by the ticks on the Item's Website tab: *Featured Product* in the big Featured slider (up to 8), *Best Seller* in the Best Sellers row under Our Products (up to 24), and *New Product* as the green New badge on the product's Featured slide (new products get no row of their own: tick *Featured Product* too to highlight one). The Best Sellers row is left out while no product has the tick, and its View all link opens the same list on the Products page (`/shop?show=best-sellers`); the Products page's Show box still lists New Products (`/shop?show=new`). Each list is one query, whatever the catalogue size.
- `shop.categories.CategoryTree` builds the Item Group tree of the listed products' groups from one Item Group query; the Products page takes its sections' order, titles and anchors, and its running row of groups, from it. The page costs one product query and one Item Group query, whatever the catalogue size.
- The Products page shows one section per Item Group, each a heading and a carousel row like the home page's. The **Show** box lists all products (the default) or only the ones with the *Featured Product*, *Best Seller* or *New Product* tick, and a search stays inside the chosen list; a section left with no products is hidden. Inside a section, products follow the Items' *Website Display Order* (lowest first, unnumbered items after them A to Z); New Products lists the newest first. The whole page costs a fixed number of queries.
- Bound text is HTML-escaped in `builder_data.py`; Text Editor content (product descriptions, posts) is sanitised by Frappe on save.
- The website shows no prices or stock. Item Prices, stock and every ERPNext sales document are untouched and still used inside ERPNext.

## Installing

Requires `erpnext` and `builder` on the bench (`required_apps`). Installing the app creates the DocTypes and the website fields, sets the login page name and logo where none is set, and Builder imports the pages, components, client scripts and colour tokens from `builder_files/`.

**Frappe Cloud**

1. Take a backup of the site.
2. Bench → Apps → **Add App**: Builder (from the marketplace; its `master` branch supports Frappe 15 to 17), then this app's GitHub repository and branch.
3. Deploy the bench, updating only the apps just added.
4. Site → Config: add `ravi_products_erp_domains` and `ravi_products_website_domain` (see [Two domains, one site](#two-domains-one-site)).
5. Site → Apps → **Install App**: Builder, then Ravi Products.
6. Check that `/` on the ERP domain still shows the login page and `/shop` there opens the website domain, then work through the steps below.

**Self-hosted bench**

```bash
bench get-app <this repository's URL> --branch <branch>
bench --site <site> set-config ravi_products_erp_domains '["erp.example.com"]' --parse
bench --site <site> set-config ravi_products_website_domain www.example.com
bench --site <site> install-app ravi_products    # installs builder first if the bench has it
```

Then:

1. In **Builder Settings**, set **Home Page** to `home` and tick **Disable Auto Dark Mode** (the design is light only).
2. Work through the configuration checklist below.

## Configuration checklist (before going live)

- [ ] **Products** – Item → **Website** tab: tick *Show on Website*, add images, pack size, short description, ingredients / specifications and the gallery. Use item variants for multiple sizes.
- [ ] **Home page products** – on the same tab, tick *Featured Product* or *Best Seller* to show a product in the home page's slider or Best Sellers row, and *New Product* to give its Featured slide the New badge.
- [ ] **Amazon links** – Item → Website tab → *Amazon Product URL*, on each product or each size.
- [ ] **Outgoing email** – add a default outgoing **Email Account**, or enquiry notifications cannot be sent (failures are written to Error Log).
- [ ] **Contact details and map** – Ravi Shop Settings → Contact Details & Social Links (email, phone, address, Google Maps embed URL starting with `https://www.google.com/maps/embed`).
- [ ] **Social links** – Instagram, Facebook, X and YouTube URLs. Footer icons only appear for configured links.
- [ ] **Home page content** – add testimonials, Trusted By logos, Instagram tiles and posts (**Ravi Testimonial**, **Ravi Trusted Brand**, **Ravi Instagram Post**, **Ravi Post**). Installing the app creates none, and each home page section stays hidden until it has at least one.
- [ ] **Staff login security** – in System Settings, turn on two-factor authentication for staff roles and shorten *Session Expiry*.

## Managing the site (admin guide)

Desk → **Ravi Website** workspace (module *Ravi Products* of ravi_products):

| What | Where |
|---|---|
| Products, images, gallery, featured / best seller / new (home page), display order, Amazon link | **Item** → Website tab (tick *Show on Website*) |
| Order of the categories (Products page sections and its running row of groups) | **Item Group** → Website section → *Website Display Order* |
| Blogs and recipes | **Ravi Post**, **Ravi Post Category** |
| Testimonials, Trusted By logos, Instagram tiles | **Ravi Testimonial**, **Ravi Trusted Brand**, **Ravi Instagram Post** |
| Contact form enquiries | **Ravi Contact Enquiry** |
| Contact details, social links | **Ravi Shop Settings** (shortcut *Website Settings*) |
| Page text, banners, images, layout | **Builder** (`/builder`, project folder *ravi_products*) |

Roles: content DocTypes are editable by *Website Manager*; enquiries by *Sales Manager* / *Sales User*; settings by *System Manager* / *Website Manager*.

## API

All endpoints are under `/api/method/ravi_products.api.`:

| Module | Methods |
|---|---|
| `catalog` | `get_products`, `get_product`, `quick_view` (GET) |
| `content` | `submit_enquiry` (POST, rate limited) |

Logged-in sessions get a CSRF token when a page renders, so Frappe enforces the `X-Frappe-CSRF-Token` header on their POSTs.

## Development

- Edit pages, components, client scripts and tokens in Builder. With developer mode on, every save re-exports them to `builder_files/`. On another site, `bench migrate` or installing the app imports them.
- The page data each route receives is in `website/builder_data.py` (`PROVIDERS`).

## Known limitations

- The headings use Grenze, the body Livvic, and the two hand-lettered banners are images from the original artwork. The design's licensed fonts (Lansdowne, Andes, Douglas Aaronade Script) can be uploaded in Builder if the brand holds web licences.
- The product page's "Ships in 24/48 hr" badge and the About page's "Shipping within 24/48 hr" are fixed text in Builder; edit them there if delivery is now Amazon's.
