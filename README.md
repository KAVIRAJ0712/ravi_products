# Ravi Products website

Frappe app **ravi_products** (module *Ravi Products*): the product catalogue website for **Ravi Products – Karnataka's Pride since 1966**, built with **Frappe Builder** on top of **ERPNext**. It holds only the website; the ERPNext customisations and reports stay in their own apps.

- The website pages are Builder pages (editable in `/builder`), stored as standard pages in this app under `ravi_products/builder_files/`.
- Products are **Website Products**, kept apart from ERPNext: one product with its package sizes (varieties), each size with its own image and **Buy on Amazon** link to its Amazon India page. The website reads no ERPNext Items, Item Groups or stock, and creates none. There is no cart, checkout, payment or customer account on the website.
- The website has no link into ERPNext. Staff open the ERP's own address (`/desk`, or `/login` first), where ERPNext's own login and role permissions apply.
- One site can answer on two domains: on the ERP domain `/` is the ERPNext login and website pages redirect to the website's domain (see [Two domains, one site](#two-domains-one-site)).

Requires `frappe` v16, `erpnext` and `builder` (v1.35 or newer).

## Pages

| Route | Page |
|---|---|
| `/` (Builder home page `home`) | Home: hero, Our Story, featured products, benefits, Our Products (the Best Sellers row), Karnataka heritage, testimonials, trusted by, what's trending, Instagram |
| `/about` | The About Us banner, then the About Us Content from Ravi Shop Settings (just the banner while that is empty; Our Story is on the home page) |
| `/shop`, `/shop?segment=<category>&show=<featured,best-sellers,new>&q=<search>` | A sidebar (search, **Categories**, **Filter**) beside the product cards (image, name, short description; a click anywhere on a card opens the product) grouped by category, each group under the category's name, with the product count above them: all products shown on the website, or only one category's, narrowed by the Featured, Best Sellers and New Products filters |
| `/product/<slug>` | Product: the selected size's images, name, package sizes, Buy on Amazon, short description, Traditional Recipes / Hygienically Processed / Ships in 24/48 Hours, description, related products |
| `/contact` | Enquiry form on the left; on the right the email addresses, then each office's address, phone numbers and (with a Map Location) map |
| `/blog`, `/blog/<slug>` | News, blog posts and recipes |

The header has Home, About, Products and Contact. The footer has the brand text, social icons (shown once a link is set in Ravi Shop Settings) and the same links.

Builder routes take priority over other website routes, so `/about` and `/contact` replace Frappe's default pages on this site. `/login`, `/desk` and `/builder` are untouched.

The website once had an online shop. Its old addresses redirect: `/cart`, `/checkout` and `/wishlist` go to `/shop`, and `/account` and everything under it go to the home page. Old category and sort links (`/shop?category=…`, `/shop?sort=…`) show all products. Product pages moved from `/shop/<slug>` to `/product/<slug>`, and the old addresses redirect (301).

## Website Products

Desk → **Ravi Website** → **Website Products** (DocType *Website Product*, with the child table *Website Product Variety*). Saving one never creates or changes an ERPNext Item, Item Group, stock entry or account.

- **A product** has a *Product Name*, a *URL Slug* (`/product/<slug>`, made from the name when left empty), a *Main Product Image*, a *Short Description* (the card text; when empty the cards use the start of the description) and a *Product Description*.
- **Publishing:** a product is on the website only while *Show on Website* is ticked; a new product starts unticked. The listing, the product page, quick view and the API all filter on it, so nothing about any other product leaves the server, and its address shows "Product not found".
- **Varieties** (the *Product Varieties* table): a row per package size, with *Package Size* (the button label, such as `100gm`; two enabled sizes of a product cannot share one), *Amazon URL*, *Display Order*, *Enabled* and any number of images. Open a row and use **Add Images** in its Images section to upload several at once; drag the thumbnails (or use ← →) to set their order, and ✕ to take one off. The row keeps them as a list of file URLs (the hidden *Image List* field, drawn by `website_product.js`), and the table shows how many each size has. Untick *Enabled* to hide a size without deleting it. Sizes follow *Display Order* (lowest first; unnumbered rows after them, in table order), and the first enabled one is selected when the page opens. A size without images shows the main image.
- **Product page:** picking a size highlights it and switches the main image to the size's first image, the thumbnails under it to the size's images (a size with one image has none), and the Amazon button, without reloading the page. Clicking a thumbnail shows that image. The sizes are a radio group, so the arrow keys move between them.
- **Order and highlights:** products follow their *Display Order* (lowest first; unnumbered ones after them, A to Z). The Highlights ticks put a product in the home page's lists: *Featured Product* in the Featured slider, *Best Seller* in the Best Sellers row, and *New Product* gives its Featured slide the New badge. The Products page's sidebar **Filter** offers the same three as filters.
- **Segments (categories):** set a product's *Segment* to list it under that category in the Products page's **Categories** list (`/shop?segment=blended-masalas`; the link is made from the name). Segments are a plain list kept in **Website Product Segment** (shortcut *Product Segments* in the Catalogue card): *Segment Name*, *Display Order* (lowest first; unnumbered ones after them, A to Z) and *Enabled*. The list shows only the enabled segments that hold a product shown on the website; a product without a segment, or in a disabled one, still shows under All Categories and in search, so *Show on Website* alone decides whether a product is visible. On the Products page the products are grouped by segment, each group under the segment's name, in the Categories list's order; products without a listed segment come last, under *Other Products* (no heading when no segment is in use). A category combines with **Filter** and the search. A segment that products use cannot be deleted (disable it instead), and renaming one keeps its products. Installing the app, or the migration that adds segments, creates Blended Masalas, Hair Care Products & Others, Pickles & Pastes, Straight Powders, Whole Spices, Consumables and Traded Items when there are none yet.
- **Images** must be public files: a private one is refused on save, because website visitors could not open it.

## Online store (while selling through another shop)

- **Setting:** Ravi Shop Settings → *Online Store URL*, e.g. `https://mydukaan.io/raviproducts1`. Only a full `https://` link is accepted (no spaces, quotes or angle brackets).
- **While it is set:** **Products** in the header (and the phone menu) and footer, and **View all** under Best Sellers, open that store in a new tab (`rel="noopener noreferrer"`). The home page's Featured slider and Best Sellers row show their products for display only: no link, no quick view, no hover effect.
- **What stays:** the Products page (`/shop`), product pages and their cards work as before for anyone who opens them directly.
- **Clear the field** to go back: every link returns to this site's Products page and product pages, with no code change. Changes show on the next page load.

## About page

- **Where the text lives:** Ravi Shop Settings → *About Us Page* → *About Us Content*, a text editor: headings, bold and italic, lists, quotes, tables, links, alignment, colours and pictures (the editor's image button).
- **What visitors see:** the content as typed, under the About Us banner, in the site's fonts: headings in orange Grenze small caps, text in Livvic, in a centred column. The editor's *Heading 1* shows as a section heading, because the banner's "About Us" is the page's main heading. While the field is empty (blank lines count as empty) the page shows only the banner.
- **Pictures** added in the editor are saved as public files attached to Ravi Shop Settings (the DocType makes its attachments public), so every visitor can see them. Resize a large photo before adding it; the page shows it at up to the column's width.
- **Safety:** Frappe cleans Text Editor content when it is saved (scripts, event handlers and other unsafe markup are removed), and the page shows nothing else from the settings.
- **Changes** show on the next page load, with no deploy or cache clearing. Content is site data, not code: text typed on one site (such as a local copy) does not travel with a deploy, so type it on the live site.

## Buy on Amazon

- **Where the link lives:** Website Product → *Product Varieties* → *Amazon URL*: each package size has its own link.
- **Which links are accepted:** only Amazon India pages: `https://` links on `amazon.in`, `www.amazon.in` or `amzn.in` (the Amazon app's share links). An `http://` link is saved as `https://`. A product link copied from Amazon (up to 1,000 characters, search and tracking parts included) is saved short, as `https://www.amazon.in/dp/<product code>`; `amzn.in` share links and other Amazon pages are kept as pasted. Anything else (another site, a look-alike domain, a link with a user name, port, spaces or backslashes) is refused when the Website Product is saved, and checked again whenever a page is built, so it can never become clickable.
- **What shoppers see:** with a link, an orange **Buy on Amazon** button that opens the Amazon page in a new tab (`rel="noopener noreferrer"`). Without one, a greyed-out, disabled **Coming Soon on Amazon** button. Picking another size on the product page or in quick view switches the button to that size's link.
- Pages are not cached, so a saved, changed or removed link shows on the next page load.

## Contact page

- **Details:** Ravi Shop Settings → *General Enquiries Email* and *Customer Care Email* (shown as `mailto:` links), and the **Offices** table: a row per office, shown in that order under the email addresses in the right-hand **Reach us** panel (below the form on phones and tablets), each with its address, *Phone Numbers* (separated by `/` or a comma; each one becomes a `tel:` link) and, when it has a *Map Location*, a Google Map and **Open in Google Maps** link under them. Installing the app, or the migration that adds the table, fills in the Corporate Office / Factory, the Registered Office / Wholesale Outlet and both email addresses; anything already set is kept.
- **Maps:** Google's keyless embed (`https://maps.google.com/maps?q=…&output=embed`), searching for the office's *Map Location*; an office without one (such as the Registered Office / Wholesale Outlet) shows only its address. It needs no API key. Visitors can move and zoom the map; Google's card on it and the **Open in Google Maps** link under it open the place in Google Maps (the app, on phones) in a new tab. The Corporate Office's Map Location is the business name with its address, so the pin and card are Google's own "Ravi Products" listing.
- **Form:** full name, email, phone, message and the reCAPTCHA box are required; the subject is optional. A phone number needs 10 to 15 digits (spaces, dashes, brackets and a leading `+` are allowed). The server checks every field again, verifies the reCAPTCHA with Google, then saves a **Ravi Contact Enquiry**, which only System Manager, Website Manager, Sales Manager and Sales User can read. The same message from the same email within 10 minutes is not saved again, the send button is disabled while a message is sending, and each IP address can send 5 messages an hour.
- **reCAPTCHA keys:** Google reCAPTCHA v2, *"I'm not a robot" Checkbox*. Both keys are in site config, never in the database or the code; the secret key never leaves the server:

  ```bash
  bench --site <site> set-config ravi_products_recaptcha_site_key "<site key>"
  bench --site <site> set-config ravi_products_recaptcha_secret_key "<secret key>"
  ```

  Until both are set the form is switched off: the page says so, and the server refuses every enquiry. A change takes up to a minute to apply.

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
├── shop/                 catalogue logic (catalog: Website Products, their varieties and segments; captcha, settings, utils)
├── api/                  whitelisted endpoints: the page scripts' (quick view, contact form) and the product listing API (/api/method/ravi_products.api.*)
├── website/builder_data.py   Builder `builder_page_data` hook: page data read in bindings as `ravi_products.<key>`
├── website/domain_routing.py `before_request` hook: on the ERP domain, `/` is the login and website pages redirect
├── builder_files/        exported Builder pages, components, client scripts and colour tokens
├── public/images/        design assets extracted from the original Illustrator file
└── install.py            login page name and logo (after install and migrate), contact details and product segments (after install)
```

- `shop.catalog.Catalog` loads the enabled varieties of a whole listing in one query and reuses them for the request, so a listing costs two queries whatever the number of products. Text leaves it as plain text, and `builder_data.py` escapes it once.
- The home page shows products by their Highlights ticks: *Featured Product* in the big Featured slider (up to 8, with another image of the product beside the main one when there is one; a click anywhere on a slide opens the product), *Best Seller* in the Best Sellers row under Our Products (up to 24), and *New Product* as the green New badge on the product's Featured slide (new products get no row of their own: tick *Featured Product* too to highlight one). The Best Sellers row is left out while no product has the tick, and its View all link opens the same list on the Products page (`/shop?show=best-sellers`); the Products page's sidebar Filter still has New Products (`/shop?show=new`). Each list is one query, whatever the catalogue size.
- The Products page shows every listed product as one card, grouped by segment: each group is the segment's name and a grid of its products (four across on a wide desktop, two on phones) in *Display Order*. The **Categories** list narrows it to one segment's products (the list costs two small queries). The sidebar's **Filter**, under Categories, has tick boxes for the *Featured Product*, *Best Seller* and *New Product* ticks. With several ticked, a product with any of them is listed; with none, all are. A tick reloads the list at once (with JavaScript off, an Apply button shows instead), and Clear all drops the filters. Categories, Filter and the search each keep the others. Below desktop width the sidebar's Categories and Filter fold under a button.
- Bound text is HTML-escaped in `builder_data.py`; Text Editor content (product descriptions, posts) is sanitised by Frappe on save.
- The website shows no prices or stock. ERPNext Items, Item Prices, stock and every sales and accounting document are untouched and still used inside ERPNext.
- Earlier versions of this app kept the catalogue on ERPNext Items, in fields it added (Item → *Website* tab, fieldnames `ravi_*`, and *Website Display Order* on Item Group, with the *Ravi Product Image* table for the Item gallery). The app no longer reads them, and the migration `remove_item_website_fields` deletes those fields and the table. Frappe keeps a deleted field's database column with its values until `bench trim-tables` is run.

## Installing

Requires `erpnext` and `builder` on the bench (`required_apps`). Installing the app creates the DocTypes, sets the login page name and logo where none is set, and Builder imports the pages, components, client scripts and colour tokens from `builder_files/`.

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

- [ ] **Products** – **Website Product**: name, main image, *Segment*, short description and description, then a *Product Varieties* row per package size with its image. Tick *Show on Website* when it is ready.
- [ ] **Product segments** – check the list in **Website Product Segment** (rename, reorder or disable to suit) and give every product its *Segment*.
- [ ] **Home page products** – in the product's Highlights section, tick *Featured Product* or *Best Seller* to show it in the home page's slider or Best Sellers row, and *New Product* to give its Featured slide the New badge.
- [ ] **Amazon links** – each variety's *Amazon URL*.
- [ ] **Outgoing email** – add a default outgoing **Email Account**, or enquiry notifications cannot be sent (failures are written to Error Log).
- [ ] **Contact page** – check the email addresses and **Offices** in Ravi Shop Settings, and set the two reCAPTCHA keys (see Contact page): without them the contact form is switched off.
- [ ] **About page** – type the *About Us Content* in Ravi Shop Settings; until then `/about` shows only its banner.
- [ ] **Social links** – Instagram, Facebook, X and YouTube URLs. Footer icons only appear for configured links.
- [ ] **Home page content** – add testimonials, Trusted By logos, Instagram tiles and posts (**Ravi Testimonial**, **Ravi Trusted Brand**, **Ravi Instagram Post**, **Ravi Post**). Installing the app creates none, and each home page section stays hidden until it has at least one.
- [ ] **Staff login security** – in System Settings, turn on two-factor authentication for staff roles and shorten *Session Expiry*.

## Managing the site (admin guide)

Desk → **Ravi Website** workspace (module *Ravi Products* of ravi_products):

| What | Where |
|---|---|
| Products, package sizes, images, Amazon links, featured / best seller / new (home page), display order, segment, publishing | **Website Product** (shortcut *Website Products*) |
| Products page categories | **Website Product Segment** (link *Product Segments*) |
| Blogs and recipes | **Ravi Post**, **Ravi Post Category** |
| Testimonials, Trusted By logos, Instagram tiles | **Ravi Testimonial**, **Ravi Trusted Brand**, **Ravi Instagram Post** |
| Contact form enquiries | **Ravi Contact Enquiry** |
| Contact details, social links, online store link, About page text | **Ravi Shop Settings** (shortcut *Website Settings*) |
| Page text, banners, images, layout | **Builder** (`/builder`, project folder *ravi_products*) |

Roles: content DocTypes are editable by *Website Manager*; enquiries by *Sales Manager* / *Sales User*; settings by *System Manager* / *Website Manager*.

## API

All endpoints are under `/api/method/ravi_products.api.`:

| Module | Methods |
|---|---|
| `catalog` | `get_products`, `get_product` (GET, guests allowed) |
| `content` | `submit_enquiry` (POST, guests allowed, rate limited) |

- `get_products(search, flag, sort, page, page_length, segment)`: a page of the listing, each product with its enabled varieties. `flag` is `featured`, `best-sellers` or `new`, or several of them comma-separated, listing a product with any of them (anything else is refused); `sort` is `featured`, `name` or `newest`; `segment` is a category's slug from the Products page's links (one the Categories list does not show is refused).
- `get_product(route, related=1)`: a product by its URL slug, with its varieties and, unless `related=0`, up to four other products (as cards: no varieties). An unknown slug, or one of a product with *Show on Website* unticked, gets "Product not found" (`DoesNotExistError`, HTTP 404).
- Both return only products with *Show on Website* ticked, and only their enabled varieties.
- `submit_enquiry(full_name, email, phone, message, captcha_token, subject=None)`: saves a Ravi Contact Enquiry once every field is valid and Google accepts the reCAPTCHA token (each token works once). Returns `{"ok": true}`, with `"duplicate": true` when the same message from the same email arrived in the last 10 minutes and was not saved again.

Logged-in sessions get a CSRF token when a page renders, so Frappe enforces the `X-Frappe-CSRF-Token` header on their POSTs.

## Development

- Edit pages, components, client scripts and tokens in Builder. With developer mode on, every save re-exports them to `builder_files/`. On another site, `bench migrate` or installing the app imports them.
- The page data each route receives is in `website/builder_data.py` (`PROVIDERS`).

## Known limitations

- The headings use Grenze, the body Livvic, and the two hand-lettered banners are images from the original artwork. The design's licensed fonts (Lansdowne, Andes, Douglas Aaronade Script) can be uploaded in Builder if the brand holds web licences.
- The product page's "Ships in 24/48 Hours" badge and the home page's "Shipping within 24/48 hr" are fixed text in Builder; edit them there if delivery is now Amazon's.
- The address of an unknown or hidden product shows the page's "Product not found" message with the site's header and footer, but with HTTP status 200: Builder's page data cannot set the status.
