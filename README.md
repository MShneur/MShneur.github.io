# SavingsFor.me

The site at https://savingsfor.me. Plain HTML, CSS and JavaScript, with no build step: anything merged to `main` is live.

- `index.html` is the whole site.
- `d-*.js` and `d-*.json` are the lists it shows. The "Refresh deals" job rebuilds them four times a day with the scripts in `tools/`. Do not edit them by hand.
- The front page opens with a banner of three picks that change daily: a grocery price, an online deal and one clearance item. The clearance item is never first unless the other two are missing. Under it are four tiles: a store deal, a free trial, a student price and a free game. If a list is missing or old, its slide is left out and another store deal takes its tile.
- `d-groceries.json` holds average prices from store ads, by region, from the US Department of Agriculture's weekly reports. They do not name the store. `d-games.json` holds free games from GamerPower, which asks for a visible link. The free trials are in `tools/discounts.py`; each one is checked against its own page every day.
- `img/food/` holds the food photos. `SOURCES.md` there says where each one came from.
- `receipts.js` is the Receipts page. It loads when someone opens it. A photo sends itself as soon as it is taken; if the person has not joined yet, it waits on their device until they do. Photos go through `auth.js` to the member's private folder, into the same queue Penny Clearance already reads, and the points come from there too. When it changes, raise its `?v=` number in `index.html`.
- `auth.js` is Google sign-in. Google sends people back to `auth/callback.html` on this site, and `auth.js` trades Google's proof for a session at Supabase. Only this file knows about Supabase, so a move to another service changes one file. When it changes, raise the `?v=` number where the pages load it.
- `privacy.html` says what is kept and where. Update it whenever sign-in or storage changes.
- `scan/` reads barcodes on the visitor's own device.
- `d.html` sends old links to the homepage.

The earlier layouts (A, B, C and G) are in the history, last at commit `104f64a`.
