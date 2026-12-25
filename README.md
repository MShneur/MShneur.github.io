# SavingsFor.me

The site at https://savingsfor.me. Plain HTML, CSS and JavaScript, with no build step: anything merged to `main` is live.

- `index.html` is the whole site.
- `d-*.js` and `d-*.json` are the lists it shows. The "Refresh deals" job rebuilds them about four times a day with the scripts in `tools/`: it looks every hour, because GitHub skips many scheduled starts, and works when the lists are 5½ hours old. Do not edit them by hand.
- The front page runs from the biggest savings down: Home Depot clearance, price drops, member finds, the week's top ten, free things, groceries, gas and cards, store deals, online deals, discounts. A section whose list is missing or old stays away. Two parts repeat down the page:
  - A shelf holds products. Every picture gets the same size of box and hangs a yellow tag (`it` and `fit` in the code).
  - A ticket holds an offer. The left side is the other side's own picture or logo, and the yellow stub on the right says what you get (`tick`). Logos and their colors are in `MARK`; a name without a logo is set in large letters.
- `d-groceries.json` holds average prices from store ads, by region, from the US Department of Agriculture's weekly reports. They do not name the store. `d-games.json` holds free games from GamerPower, which asks for a visible link. The free trials are in `tools/discounts.py`; each one is checked against its own page every day.
- Gas, card, bank and weekday offers are also in `tools/discounts.py` (`GAS`, `CARDS`, `BANKS`, `DAYS`). Each row carries the words that must still be on the company's own page. When they are gone, the offer leaves the site. Use only the company's page as the source.
- `d-gas.json` holds the government's average gas prices by region (`tools/gas.py`). They come out once a week.
- `tools/week.py` runs last and picks the week's top ten from the other lists. It keeps the same ten from Monday to Sunday and swaps one only if its offer ends. It also draws the two pictures in `week/` and writes `week/index.html`, the page to share: Facebook reads its picture and title, and people land on the Top ten page. It stops if a line names a locked find or another deal site.
- `d-posts.json` holds the short posts under "Worth knowing". They are written and checked outside this repository, so the job here does not touch them. Each one names the offers it is about (`rows`) and leaves when one of those offers does, or after `keep` days.
- `img/logo/` holds small store icons. They belong to the stores and only name whose deal it is. A store without one shows its first letter.
- A section still waiting for its list keeps its space (`data-wait` in the page, `space` in the code), so the page does not jump. If a section's height changes a lot, update its `min-height`.
- `img/food/` holds the food photos. `SOURCES.md` there says where each one came from.
- `receipts.js` is the Receipts page. It loads when someone opens it. A photo sends itself as soon as it is taken; if the person has not joined yet, it waits on their device until they do. Photos go through `auth.js` to the member's private folder, into the same queue Penny Clearance already reads, and the points come from there too. When it changes, raise its `?v=` number in `index.html`.
- `auth.js` is Google sign-in. Google sends people back to `auth/callback.html` on this site, and `auth.js` trades Google's proof for a session at Supabase. Only this file knows about Supabase, so a move to another service changes one file. When it changes, raise the `?v=` number where the pages load it.
- `privacy.html` says what is kept and where. Update it whenever sign-in or storage changes. `terms.html` holds the terms, with the notice about paid links.
- Amazon links: `onA` in `index.html` makes the button, `AMZ` holds the tag, and `wanted` turns a deal's title into a search (it returns nothing for trips, services, memberships and store-wide sales). Every link must keep the tag, the words "paid link" beside it, `rel="sponsored noopener"` and its own `referrerpolicy`; the rest of the site hides the referrer and Amazon needs it. The sentence "As an Amazon Associate I earn from qualifying purchases." stands in the footer, `privacy.html` and `terms.html`. It is Amazon's wording, so leave it as it is. Amazon trials and sign-ups in `tools/discounts.py` carry the tag too, and the page adds "paid link" by itself.
- Amazon's other rules: a site may only show the prices Amazon's own program sends it. So a deal sold by Amazon is never listed (`NOT_OURS` in `tools/stores.py`, `ownPrice` in the page), and Amazon's own plans name a share off or say that the price comes first. No points or rewards for using an Amazon link, no Amazon logo or picture that Amazon has not provided, and no shortened or hidden links.
- Other partner links: `PAID` in `tools/stores.py` is on since December 25, 2026, when this site was confirmed in the partner account. Online deals use the owner's partner links and the page marks every one as a paid link. A new partner link written into the page by hand needs `rel="sponsored noopener"`, the same `referrerpolicy` as the others and the words "paid link" beside it.
- `scan/` reads barcodes on the visitor's own device.
- `d.html` sends old links to the homepage.

The earlier layouts (A, B, C and G) are in the history, last at commit `104f64a`.
