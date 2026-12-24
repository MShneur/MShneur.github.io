# SavingsFor.me

The site at https://savingsfor.me. Plain HTML, CSS and JavaScript, with no build step: anything merged to `main` is live.

- `index.html` is the whole site.
- `d-*.js` and `d-*.json` are the lists it shows. The "Refresh deals" job rebuilds them four times a day with the scripts in `tools/`. Do not edit them by hand.
- `scan/` reads barcodes on the visitor's own device.
- `d.html` sends old links to the homepage.

The earlier layouts (A, B, C and G) are in the history, last at commit `104f64a`.
