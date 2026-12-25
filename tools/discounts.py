#!/usr/bin/env python3
"""Rebuild d-discounts.json: discounts for who you are, who sells refurbished with what warranty, what is free,
gas station rewards, cards and bank accounts that pay, and offers that come back on the same day of the week.

Each line below was read on the page it links to. Every run opens those pages again and looks for the words that back
the claim. A page that is empty to a simple reader is opened once more in a normal browser. Found: the line gets today's date. The page opens but the words are gone for three days: the figure comes
off the site and only the link stays. A page that turns automatic visits away keeps the date a person last read
it, and the site drops the figure once that is 90 days old. A new line shows up only after its page has said the same thing
once. So nothing here needs looking after, it only gets shorter.

  python3 tools/discounts.py            write the file
  python3 tools/discounts.py --look     only print what each page says
"""
import concurrent.futures as cf, datetime as dt, gzip, html, json, os, re, shutil, subprocess, sys, tempfile, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'd-discounts.json')
READ = '2026-12-24'  # the day every page below was last read through
TODAY = f'{dt.datetime.now(dt.timezone.utc):%Y-%m-%d}'
VZ, TM, IDME, SAM = 'https://www.verizon.com/', 'https://www.t-mobile.com/', 'https://shop.id.me/stores/', 'https://www.samsung.com/us/shop/offer-program/'
PLAN = 'Your phone plan, every month. Fios home internet has a discount too.'
TRADE = 'Galaxy phones and watches, on top of the trade-in offer. Some items are more.'
# s students, t teachers, n nurses and medical, f first responders, m military and veterans, o 55 and over, l SNAP, WIC or Medicaid, p phone and internet customers
# n phone and internet, c computers and phones, a music TV and apps, s shopping and gas, w clothes and shoes, h home improvement, o days out, p comes with a phone plan
# id, store, who, kind, figure, what, how to get it, page, words that must be on the page
WHO = [
    ('verizon-s', 'Verizon', 's', 'n', '10% off', PLAN, 'Verify enrollment with Verizon.', VZ + 'featured/students', [r'mobile plan 10% off', r'Student discount']),
    ('verizon-t', 'Verizon', 't', 'n', '10% off', PLAN, 'Verify with Verizon.', VZ + 'featured/teachers', [r'mobile plan 10% off', r'teachers']),
    ('verizon-n', 'Verizon', 'n', 'n', '10% off', PLAN, 'For RNs, LPNs, LVNs and nurse practitioners.', VZ + 'featured/nurses', [r'mobile plan 10% off', r'RNs, LPNs, LVNs and nurse practitioners']),
    ('verizon-f', 'Verizon', 'f', 'n', '10% off', PLAN, 'Verify with Verizon.', VZ + 'featured/first-responders', [r'mobile plan 10% off', r'first responders']),
    ('verizon-m', 'Verizon', 'm', 'n', '10% off', PLAN, 'For service members, veterans and their families.', VZ + 'military/', [r'mobile plan 10% off', r'veterans and their families']),
    ('att-s', 'AT&T', 's', 'n', 'Up to 20% off', 'Unlimited phone plans. Many employers and unions count too.', 'Check your school or work email with AT&T.', 'https://www.att.com/signature/', [r'up to a 20% discount', r'students']),
    ('att-x', 'AT&T', 'tmf', 'n', 'Up to 20% off', 'Unlimited phone plans, for you and your family.', 'For teachers, troops, veterans and retired responders.', 'https://www.att.com/offers/discount-program/appreciation/', [r'Save up to 20%', r'Military, Retired Responders']),
    ('tmobile-o', 'T-Mobile', 'o', 'n', '$30 a line', 'T-Mix Saver with 55+ Savings, up to two lines, plus taxes and fees.', 'With AutoPay. One person must be 55 or over.', TM + 'cell-phone-plans/unlimited-55-senior-discount-plans', [r'\$30/month per line with T-Mix Saver w/55\+', r'Minimum age 55']),
    ('tmobile-m', 'T-Mobile', 'm', 'n', '$25 a line', 'Four lines with AutoPay, plus taxes and fees.', 'The Military Savings plan. The account must be in the service member’s name.', TM + 'cell-phone-plans/military-discount-plans', [r'4 lines for \$25/month per line on a T-Mix with Military Savings']),
    ('tmobile-f', 'T-Mobile', 'f', 'n', '$25 a line', 'Four lines with AutoPay, plus taxes and fees.', 'The T-Priority plan. Not for federal employees.', TM + 'cell-phone-plans/first-responder-discounts', [r'4 lines for \$25/month per line on a T-Mix with T-Priority']),
    ('lifeline', 'Lifeline', 'l', 'n', 'Up to $9.25 off', 'Your phone or internet bill, every month. This is a federal program.', 'SNAP, Medicaid, SSI and some other programs count.', 'https://www.lifelinesupport.org/', [r'up to \$9\.25']),
    ('verizon-l', 'Verizon Forward', 'l', 'n', 'From $20 a month', 'Home internet.', 'SNAP, WIC, Medicaid, Lifeline or a lower income count.', VZ + 'discounts/verizon-forward/', [r'as low as \$20/mo', r'SNAP']),
    ('spectrum-l', 'Spectrum Internet Assist', 'l', 'n', '$15 a month', 'Home internet.', 'For homes with SSI or the National School Lunch Program.', 'https://www.spectrum.com/internet/spectrum-internet-assist', [r'\$15/mo', r'National School Lunch Program']),
    ('apple-e', 'Apple', 'st', 'c', 'Education price', 'Macs and iPads.', 'For college students, their parents, and school staff.', 'https://www.apple.com/us-edu/store', [r'education savings']),
    ('apple-m', 'Apple', 'm', 'c', '10% off', 'For service members, veterans, and family in the same home.', 'Verify with ID.me.', 'https://www.apple.com/shop/browse/home/veterans_military', [r'10% discount', r'Veteran members']),
    ('dell', 'Dell', 'st', 'c', 'Extra 10% off', 'Everything on Dell.com, with some exclusions.', 'Verify with SheerID.', 'https://www.dell.com/en-us/shop/member/lp/students', [r'Students & teachers get an extra 10% off']),
    ('microsoft-365', 'Microsoft 365', 's', 'c', '50% off', 'Word, Excel, PowerPoint and Copilot.', 'Use your college email.', 'https://www.microsoft.com/en-us/education/students', [r'save 50% on Microsoft 365']),
    ('microsoft', 'Microsoft Store', 's', 'c', '10% off', 'Surface and some other devices. Parents count too.', 'Shop through the student page.', 'https://www.microsoft.com/en-us/education/students', [r'Students and parents can get 10% off']),
    ('samsung-e', 'Samsung', 'st', 'c', 'Extra 5% off', TRADE, 'Verify with a school email.', SAM + 'education/', [r'extra 5% off', r'Education Offer Program']),
    ('samsung-m', 'Samsung', 'm', 'c', 'Extra 5% off', TRADE, 'Verify with a .mil email or ID.me.', SAM + 'military/', [r'extra 5% off', r'Military Offer Program']),
    ('samsung-f', 'Samsung', 'f', 'c', 'Extra 5% off', TRADE, 'Verify with ID.me.', SAM + 'first-responders/', [r'extra 5% off', r'First Responders Offer Program']),
    ('lg', 'LG', 'stnfm', 'c', 'At least 10% off', 'Compared with the sale prices on LG.com.', 'Verify, then sign in to the LG Partner Store.', 'https://www.lg.com/us/appreciation-program', [r'minimum guaranteed discount of 10%', r'Medical Personnel', r'teachers']),
    ('spotify', 'Spotify', 's', 'a', '$6.99 a month', 'Premium Student, with Hulu (With Ads) included. The first month is free.', 'Prove enrollment every year.', 'https://www.spotify.com/us/student/', [r'\$6\.99/month after', r'Hulu \(With Ads\)']),
    ('peacock', 'Peacock', 's', 'a', '$6.99 a month', 'Premium, instead of $12.99, for 12 months.', 'Prove enrollment every year.', 'https://www.peacocktv.com/student', [r'\$12\.99 \$6\.99/mo']),
    ('headspace', 'Headspace', 's', 'a', '85% off', 'The meditation and sleep app.', 'Verify with SheerID.', 'https://www.headspace.com/studentplan', [r'85% off, just for students']),
    ('headspace-t', 'Headspace', 't', 'a', 'Free', 'The meditation and sleep app.', 'For K-12 teachers and school staff.', 'https://www.headspace.com/educators', [r'free Headspace access to K-12 educators']),
    ('prime-s', 'Amazon Prime', 's', 's', '$7.49 a month', 'Prime for Young Adults, instead of $14.99.', 'Prove your age or enrollment.', 'https://www.amazon.com/amazonprime/student', [r'Prime for Young Adults \$7\.49']),
    ('prime-l', 'Amazon Prime', 'l', 's', '$6.99 a month', 'Prime Access, instead of $14.99, with everything in Prime.', 'SNAP, Medicaid, WIC and some other programs count.', 'https://www.aboutamazon.com/news/retail/amazon-prime-access-discounted-membership', [r'\$6\.99 per month', r'government assistance']),
    ('walmart-l', 'Walmart+', 'l', 's', '50% off', 'Walmart+ Assist, with everything in Walmart+.', 'SNAP, WIC, Medicaid and some other programs count.', 'https://www.walmart.com/plus/assist', [r'50% off|half', r'Assist']),
    ('walgreens-o', 'Walgreens', 'o', 's', '20% off', 'Seniors Day, the first Tuesday of the month. Regular-price items.', 'For myWalgreens members 55 and over.', 'https://www.walgreens.com/topic/promotion/seniorday.jsp', [r'20 ?% OFF', r'once a month on the first Tuesday', r'55\+']),
    ('7eleven', '7-Eleven', 'stnfm', 's', '5¢ off a gallon', 'Extra, on up to 25 gallons a fill-up.', 'Verify in the 7-Eleven app.', IDME + '12748-7-eleven', [r'5¢/gal for Nurses', r'5¢/gal for Teachers', r'up to 25 gallons']),
    ('thrive', 'Thrive Market', 'stnfm', 's', 'Free for a year', 'Membership in the online grocery store.', 'Verify with ID.me.', IDME + '1744-thrive-market', [r'Free One-Year Membership for Nurses', r'Free One-Year Membership for Students', r'Free One-Year Membership for Teachers']),
    ('figs', 'FIGS', 's', 'w', '15% off', 'Scrubs, for students at US schools. Most items.', 'Verify on the FIGS page.', 'https://www.wearfigs.com/pages/students', [r'15% OFF FOR STUDENTS']),
    ('homedepot-m', 'Home Depot', 'm', 'h', '10% off', 'Up to $400 off a year. Lumber, appliances and some other items are left out.', 'For service members, veterans and spouses.', IDME + '2465-the-home-depot', [r'save 10% off qualifying purchases', r'up to \$400']),
    ('lowes-m', "Lowe's", 'm', 'h', '10% off', 'Eligible items, every day.', 'Verify with ID.me and a Lowe’s account.', 'https://www.lowes.com/military', [r'10%']),
    ('nike-t', 'Nike', 't', 'w', '10% off', 'Most items on Nike.com and in the app.', 'Verify on Nike’s page.', 'https://www.nike.com/help/a/teacher-discount', [r'Teacher Discount: 10% Off']),
    ('nike-n', 'Nike', 'nf', 'w', '10% off', 'Most items on Nike.com and in the app.', 'For first responders and medical professionals.', 'https://www.nike.com/help/a/first-responder-discount', [r'10% discount off most items', r'medical professionals']),
    ('nike-m', 'Nike', 'm', 'w', '10% off', 'Most items, online and in stores.', 'For service members, veterans and some family.', 'https://www.nike.com/help/a/military-discount', [r'10% discount off most items', r'veteran']),
    ('underarmour', 'Under Armour', 'stnfm', 'w', '20% off', 'Online and in the app. It is 10% at Factory House stores.', 'Verify with ID.me. No other codes with it.', IDME + '2538-under-armour', [r'20% off for Nurses', r'20% off for Teachers', r'20% off for Students', r'20% off for Military', r'20% off for First Responders']),
    ('purple', 'Purple', 'm', 'h', '10% off', 'Mattresses, pillows and anything else in one order.', 'For service members, veterans, spouses and dependents.', 'https://www.purple.com/military-discount', [r'Military members get 10% off']),
    ('parks-o', 'National parks', 'o', 'o', '$20 a year', 'Or $80 for life, plus order fees. Covers entrance to every national park.', 'For US citizens and residents 62 and over.', 'https://store.usgs.gov/recreational-passes', [r'\$20 for the Senior Annual Pass', r'\$80 for the Senior Lifetime Pass']),
    ('parks-m', 'National parks', 'm', 'o', 'Free pass', 'Entrance to every national park. Ordering online adds a small fee.', 'For service members and veterans.', 'https://store.usgs.gov/recreational-passes', [r'Military Lifetime Pass Price: Free']),
    ('museums', 'Museums for All', 'l', 'o', 'Free to $5', 'Tickets for up to four people at more than 1,600 museums.', 'Show an EBT card and a photo ID.', 'https://museums4all.org/about/', [r'free to \$5\.00', r'up to four individuals per EBT card']),
    ('verizon-p', 'Verizon', 'p', 'p', '$12 a month', 'YouTube Premium. Cancel any YouTube Premium you already pay for first, so you don’t pay twice.', 'For most mobile and home internet plans, 18 and over.', VZ + 'support/youtube-premium-perk-legal/', [r'\$12/mo YouTube Premium']),
    ('tmobile-p', 'T-Mobile', 'p', 'p', 'Netflix included', 'Netflix Standard with ads, at no extra cost on eligible plans.', 'Turn it on in your T-Mobile benefits.', TM + 'tv-streaming/netflix', [r'at no extra cost as part of your eligible plan']),
    ('tmobile-tue', 'T-Mobile Tuesdays', 'p', 'p', 'New every week', 'Freebies and discounts such as movie tickets.', 'Claim them in the T-Life app.', TM + 'offers/t-mobile-tuesdays', [r'T-Mobile Tuesdays', r'movie ticket']),
    ('cricket-p', 'Cricket', 'p', 'p', 'HBO Max included', 'HBO Max Basic with Ads, on the Supreme Unlimited plan.', 'Turn it on in your Cricket account.', 'https://www.cricketwireless.com/plans/phone', [r'50 GB Hotspot Data HBO Max Basic with Ads']),
]
# name, m the maker or p a marketplace, what they sell, warranty, page, words
AGAIN = [
    ('Apple', 'm', 'iPhones, iPads, Macs and watches', '1 year', 'https://www.apple.com/shop/refurbished', [r'one.year warranty']),
    ('Bose', 'm', 'Headphones, earbuds and speakers', '1 year', 'https://www.bose.com/c/refurbished', [r'1 year warranty']),
    ('Ring', 'm', 'Doorbells and cameras', '1 year', 'https://ring.com/collections/certified-refurbished', [r'one-year limited warranty']),
    ('PlayStation', 'm', 'PS5 consoles', '1 year', 'https://direct.playstation.com/en-us/certified-refurbished', [r'1-year warranty']),
    ('Philips', 'm', 'Personal care', '1 year', 'https://www.usa.philips.com/c-e/general/generic-articles/refurbished-products', [r'1-year warranty']),
    ('Sonos', 'm', 'Speakers', 'Same as new', 'https://www.sonos.com/en-us/shop/certified-refurbished', [r'same warranty as brand new']),
    ('Microsoft', 'm', 'Surface, and Xbox with 90 days', '1 year', 'https://www.microsoft.com/en-us/store/b/certified-refurbished-products', [r'12 months for Surface', r'90 days for XBOX']),
    ('Dyson', 'm', 'Vacuums and fans, and hair tools with 1 year', '6 months', 'https://www.dyson.com/outlet', [r'6-month parts and labor', r'1-year warranty']),
    ('KitchenAid', 'm', 'Stand mixers and small appliances', '6 months or 1 year', 'https://www.kitchenaid.com/refurbished.html', [r'warranty']),
    ('Netgear', 'm', 'Routers and mesh Wi-Fi', '90 days', 'https://www.netgear.com/hub/network/netgear-certified-refurbished-program/', [r'90-day warranty']),
    ('Dell Outlet', 'm', 'Laptops, desktops and monitors', '', 'https://www.dell.com/en-us/shop/dell-outlet/scr/laptop', [r'Certified Refurbished']),
    ('Lenovo Outlet', 'm', 'ThinkPads and other laptops', '', 'https://www.lenovo.com/us/outletus/en/laptops/', [r'Lenovo Certified Refurbished']),
    ('Nikon', 'm', 'Cameras, lenses and binoculars', '', 'https://www.nikonusa.com/refurbished-cameras', [r'refurbished Nikon']),
    ('Direct Tools Factory Outlet', 'm', 'Ryobi and other tools, some with blemishes', '', 'https://www.directtoolsoutlet.com/', [r'Factory Blemished']),
    ('eBay Refurbished', 'p', 'Many brands', '1 or 2 years', 'https://pages.ebay.com/refurbished/', [r'one- or two-year warranty']),
    ('Back Market', 'p', 'Phones, laptops and game consoles', '1 year', 'https://www.backmarket.com/en-us', [r'1-year warranty']),
    ('Reebelo', 'p', 'Phones, laptops and home', '1 year', 'https://reebelo.com/', [r'12-Month Warranty']),
    ('Amazon Renewed', 'p', 'Many brands', '90 days', 'https://www.amazon.com/b/?node=12653393011', [r'within 90 days of receipt']),
]
# id, name, t a free trial, d nearly free, f free for good or k for kids, figure, what, the catch, page, words. A trial always says what it costs afterwards.
FREE = [
    ('spotify-t', 'Spotify Premium', 't', '3 months', 'Then $12.99 a month.', 'If you have not had Premium before.', 'https://www.spotify.com/us/premium/', [r'\$0 for 3 months, then \$12\.99 per month', r"haven't tried Premium before"]),
    ('apple-music', 'Apple Music', 't', '3 months', 'Then $11.99 a month.', 'For a limited time.', 'https://www.apple.com/apple-music/', [r'For a limited time, get 3 months of Apple Music free', r'\$11\.99 per month after your free trial']),
    ('prime-t', 'Amazon Prime', 't', '30 days', 'Then $14.99 a month.', 'Cancel any time.', 'https://www.amazon.com/amazonprime', [r'free 30-day trial of Prime', r'\$14\.99 per month']),
    ('music-t', 'Amazon Music Unlimited', 't', '3 months', 'Then $12.99 a month, or $11.99 with Prime.', 'For new subscribers, until January 11.', 'https://www.amazon.com/music/unlimited', [r'\$0 for 3 months', r'\$12\.99/mo \(\$11\.99/mo for Prime']),
    ('prime-y', 'Prime for Young Adults', 't', '6 months', 'Then $7.49 a month.', 'For ages 18 to 24 and college students.', 'https://www.amazon.com/joinyoungadult', [r'6-month trial for \$0', r'auto-renews at \$7\.49']),
    ('prime-a', 'Prime Access', 't', '30 days', 'Then $6.99 a month.', 'With SNAP, Medicaid, WIC and some other programs.', 'https://www.amazon.com/qualify', [r'Prime Access free for 30 days', r'\$6\.99/month']),
    ('audible-d', 'Audible Standard', 'd', '99¢ a month', 'For 4 months, then $8.99 a month.', 'Until January 3. Comes with $20 to spend at Audible.', 'https://www.amazon.com/hz/audible/arya/mlp', [r'4 months of Audible Standard for \$0\.99 a month', r'renews at \$8\.99/mo']),
    ('strava-t', 'Strava', 't', '30 days', 'Then $79.99 a year, plus tax.', 'You get a reminder two days before.', 'https://www.strava.com/subscribe', [r'30-day trial for \$0', r'\$79\.99/year', r'2 days before Get a reminder']),
    ('instacart-t', 'Instacart+', 't', '14 days', 'Then $99 a year.', 'Grocery delivery. Service fees still apply.', 'https://www.instacart.com/instacart-plus', [r'Try free for (?:14 days|2 weeks)', r'\$99/year']),
    ('calm-t', 'Calm Premium', 't', '14 days', 'Then $79.99 a year.', 'Sleep and meditation.', 'https://www.calm.com/', [r'14-Day Free Trial', r'yearly subscription is \$79\.99']),
    ('appletv-t', 'Apple TV', 't', '7 days', 'Then $14.99 a month.', 'For new subscribers.', 'https://www.apple.com/apple-tv/', [r'\$14\.99 per month after a free 7-day trial']),
    ('philo-t', 'Philo', 't', '7 days', 'Then from $25 a month.', 'Live TV, with 70 or more channels.', 'https://www.philo.com/', [r'free 7 ?-day trial', r'\$ ?25']),
    ('britbox-t', 'BritBox', 't', '7 days', 'Then $10.99 a month.', 'British shows, without ads.', 'https://www.britbox.com/us/', [r'\$10\.99/month After 7-day free trial']),
    ('uber-t', 'Uber One', 't', '4 weeks', 'Then $9.99 a month.', 'For first-time members.', 'https://www.uber.com/us/en/uber-one/', [r'4.week free trial', r'\$9\.99']),
    ('walmart-t', 'Walmart+', 't', '30 days', 'Then $12.95 a month, plus tax.', 'One trial for each customer.', 'https://www.walmart.com/plus', [r'free 30-day trial', r'\$12\.95']),
    ('youtube-t', 'YouTube Premium', 't', '1 month', 'Then $15.99 a month.', 'For new members.', 'https://www.youtube.com/premium', [r'1.month trial for \$0', r'\$15\.99']),
    ('dolly', 'Dolly Parton’s Imagination Library', 'k', 'A book every month', 'Mailed to your child from birth to age five.', 'Where a local partner takes part.', 'https://imaginationlibrary.com/', [r'mails free books to children from birth', r'each month']),
    ('lowes-k', 'Lowe’s Kids Club', 'k', 'A workshop every month', 'Build something together at the store.', 'Usually the third Saturday. Sign up first.', 'https://www.lowes.com/events', [r'free monthly DIY workshops', r'typically on the third Saturday']),
    ('outdoors', 'Every Kid Outdoors', 'k', 'A park pass for a year', 'Hundreds of parks, for fourth graders and their family.', 'Get the pass on their site.', 'https://everykidoutdoors.gov/index.htm', [r'fourth graders', r'free access to hundreds of parks']),
    ('libby', 'Libby', 'f', 'Ebooks and audiobooks', 'Borrow them from your own library, on your phone.', 'You need a library card.', 'https://www.overdrive.com/apps/libby', [r'free ebooks and audiobooks from your library']),
    ('hoopla', 'hoopla', 'f', 'Movies, music and comics', 'Stream them through your library.', 'If your library takes part.', 'https://www.hoopladigital.com/', [r'offers free streaming']),
    ('pluto', 'Pluto TV', 'f', 'Live TV and movies', 'No subscription.', 'Watch online or in the app.', 'https://pluto.tv/', [r'Pay Never']),
    ('credit', 'AnnualCreditReport.com', 'f', 'Your credit reports', 'From all three bureaus, every week.', 'No credit card needed.', 'https://www.annualcreditreport.com/index.action', [r'free once every week', r'no credit card']),
    ('freefile', 'IRS Free File', 'f', 'Your federal tax return', 'Guided tax software, at no cost.', 'For incomes of $95,000 or less.', 'https://www.irs.gov/filing/irs-free-file-do-your-taxes-for-free', [r'\$95,000 adjusted gross income \(AGI\) or less']),
]

# id, station, n for new members or e for every fill-up, cents off a gallon, how many fill-ups (0 for all), what, how to get it, page, words
GAS = [
    ('circlek', 'Circle K', 'n', 25, 5, 'On each of your first 5 fuel visits, up to 35 gallons each time.', 'Join Inner Circle. Not in Wisconsin.', 'https://www.circlek.com/inner-circle', [r'Save 25¢ per gallon on your first 5 fuel visits', r'up to 35 gallons per transaction']),
    ('chevron', 'Chevron and Texaco', 'n', 25, 5, 'On your next 5 fill-ups, up to 25 gallons each time, within 90 days.', 'Join Chevron Texaco Rewards.', 'https://www.chevrontexacorewards.com/', [r'save 25¢/gal on (?:their|your) next 5 fill.ups', r'maximum of 25 gallons with one vehicle per']),
    ('citgo-n', 'Citgo', 'n', 20, 1, 'On your first fill-up, up to 30 gallons.', 'Join Club Citgo.', 'https://www.clubcitgo.com/benefits.html', [r'20¢ off per gallon\*? on your first fill-up \(up to 30 gallons\)']),
    ('phillips-n', 'Phillips 66, Conoco and 76', 'n', 20, 1, 'On your first fill-up.', 'Pay with the Fuel Forward app.', 'https://www.phillips66gas.com/', [r'20¢/gal(?:lon)?\* on your first fill-up']),
    ('seven-n', '7-Eleven', 'n', 11, 7, 'On your first 7 trips.', 'Join 7Rewards and turn on Fuel Savings.', 'https://www.7-eleven.com/7rewards', [r'save 11¢/gal on your first 7 trips']),
    ('sinclair', 'Sinclair', 'e', 10, 0, 'Every fill-up, up to 35 gallons.', 'Pay with a credit card in the DinoPay app.', 'https://www.sinclairoil.com/dinopay', [r'10¢ per gallon up to 35 gallons', r'with any credit card']),
    ('racetrac', 'RaceTrac', 'e', 10, 0, 'Every visit, for $2.49 a month. It pays for itself after 25 gallons.', 'Join as a RaceTrac VIP.', 'https://www.racetrac.com/rewards', [r'\$2\.49 a month and save 10¢/gal']),
    ('marathon', 'Marathon', 'e', 5, 0, 'Every gallon, as rewards for a later fill-up.', 'Join Marathon Rewards.', 'https://www.marathonrewards.com/', [r'at least 5¢ in Rewards on every gallon']),
    ('arco', 'ARCO', 'e', 5, 0, 'Every gallon, as rewards.', 'Join ARCO Rewards.', 'https://www.arco.com/', [r'at least 5 cents in Rewards on every gallon']),
    ('citgo-e', 'Citgo', 'e', 3, 0, 'Every day. One Tuesday a month it is 9¢, and one Friday it is 5¢.', 'Join Club Citgo.', 'https://www.clubcitgo.com/benefits.html', [r'3¢ per gallon every day, 5¢ on Fridays once per month and 9¢ on Tuesdays once per month']),
    ('sunoco', 'Sunoco', 'e', 3, 0, 'Every fill-up.', 'Pay with the Sunoco app.', 'https://www.sunoco.com/go-rewards', [r'Save 3¢ per gallon when you pay for fuel through the Sunoco app']),
    ('upside', 'Upside', 'e', 0, 0, 'Cash back at gas stations, grocery stores and restaurants. It changes by place.', 'Check the free app before you fill up. Works with any station’s rewards.', 'https://www.upside.com/', [r'cash back on gas, groceries, and dining']),
]
# id, card, b pays a bonus, q a category for the season or e every day, figure, for what, what else, interest rate, page, words
CARDS = [
    ('chase-q', 'Chase Freedom Flex', 'q', '5% back', 'at grocery stores and top streaming', 'January to March, on up to $1,500. Turn it on by March 14. Not Walmart or Target.', '18.49% to 27.99%', 'https://www.chasebonus.com/', [r'January-March categories GROCERY STORES TOP STREAMING', r'Activate by March 14, 2027']),
    ('freedom-u', 'Chase Freedom Unlimited', 'b', '$200', 'after you spend $500 in 3 months', '1.5% back or more on everything.', '18.49% to 27.99%', 'https://creditcards.chase.com/cash-back-credit-cards/freedom/unlimited', [r'\$200 bonus after you spend \$500 on purchases in the first 3 months', r'variable APR of 18\.49', r'27\.99', r'ANNUAL FEE \$0']),
    ('freedom-f', 'Chase Freedom Flex', 'b', '$200', 'after you spend $500 in 3 months', '5% back in places that change every season.', '18.49% to 27.99%', 'https://creditcards.chase.com/cash-back-credit-cards/freedom/flex', [r'\$200 bonus after you spend \$500 on purchases in the first 3 months', r'variable APR of 18\.49', r'27\.99', r'ANNUAL FEE \$0']),
    ('savor', 'Capital One Savor', 'b', '$200', 'after you spend $500 in 3 months', '3% back on groceries, eating out and streaming.', '18.99% to 28.99%', 'https://www.capitalone.com/credit-cards/savor/', [r'\$200 cash bonus once you spend \$500 on purchases within the first 3 months', r'\$0 annual fee', r'18\.99% - 28\.99% variable APR']),
    ('quicksilver', 'Capital One Quicksilver', 'b', '$200', 'after you spend $500 in 3 months', '1.5% back on everything.', '18.99% to 28.99%', 'https://www.capitalone.com/credit-cards/quicksilver/', [r'\$200', r'\$500', r'no annual', r'18\.99% - 28\.99% variable APR']),
    ('cashplus', 'U.S. Bank Cash+', 'b', '$200', 'after you spend $1,000 in 90 days', '5% back in two categories you pick, on up to $2,000 a season.', '', 'https://www.usbank.com/credit-cards/cash-plus-visa-signature-credit-card.html', [r'\$200 rewards bonus after you spend \$1,000 in eligible purchases within the first 90 days', r'no annual fee']),
    ('discover', 'Discover it Cash Back', 'b', '2 for 1', 'on your first year of cash back', 'They match what you earned when the year ends. 5% back in places that change every season.', '18.99% to 28.99%', 'https://www.discover.com/credit-cards/cash-back/it-card.html', [r'match all the cash back you earn at the end of your first year', r'18\.99% to 28\.99%', r'No annual fee']),
    ('amex-blue', 'Amex Blue Cash Everyday', 'e', '3% back', 'on gas, groceries and online shopping', 'On up to $6,000 a year in each, then 1%.', '', 'https://www.americanexpress.com/us/credit-cards/card/blue-cash-everyday/', [r'3% Cash Back on Gas at U\.S\. Gas Stations', r'3% cash back at U\.S\. supermarkets', r'has no annual fee']),
    ('double', 'Citi Double Cash', 'e', '2% back', 'on everything', '1% when you buy and 1% when you pay it off.', '', 'https://www.citi.com/credit-cards/citi-double-cash-credit-card', [r'1% cash back when you buy, plus an additional 1% as you pay', r'no annual fee']),
    ('circle', 'Target Circle Card', 'e', '5% off', 'at Target', 'The debit version has no credit check.', '', 'https://www.target.com/circlecard', [r'Save 5% ?1? ?every ?day', r'No bills, no credit check', r'no monthly or annual fees']),
]
# id, account, figure, for what, what else, page, words
BANKS = [
    ('truist', 'Truist checking', '$500', 'for $2,000 in direct deposits', 'New checking customers only. From at least two paychecks, plus 20 debit purchases, in 120 days. Open by February 2 with their code. The $12 monthly fee can be waived.', 'https://www.truist.com/checking', [r'7/14/26 through 2/2/27 and earn \$500', r'at least two qualifying direct deposits\* totaling \$2,000', r'at least 20 qualifying debit card purchases', r'new checking clients only', r'\$12 or \$0']),
    ('sofi', 'SoFi checking', '$400', 'for $5,000 in direct deposits', 'Within 25 days of the first one. It is $50 for $1,000 or more.', 'https://www.sofi.com/banking/', [r'\$1,000\.00 - \$4,999\.99 \$50', r'\$5,000\.00 or more \$400', r'within 25 calendar days']),
    ('td', 'TD Beyond Checking', '$300', 'with qualifying activities', 'Their page lists what counts. The $25 monthly fee can be waived.', 'https://www.td.com/us/en/personal-banking/checking-accounts', [r'enjoy a \$300 bonus with qualifying activities', r'Monthly maintenance fee: \$25']),
    ('chase-b', 'Chase Secure Banking', '$175', 'with qualifying transactions', 'For new Chase customers. The $4.95 monthly fee can be waived.', 'https://www.chase.com/personal/checking', [r'get \$175 when you open a Chase Secure Banking', r'\$4\.95 or \$0']),
]
# id, place, days (0 is Sunday), which one of the month (blank every week, 1 to 4, m once a month on a day they pick), figure, what, how, page, words
DAYS = [
    ('mainevent', 'Main Event', '1', '', '$12.99', 'All you can play after 4 pm, for each person.', 'Activities or games.', 'https://www.mainevent.com/specials', [r'\$12\.99 per person after 4pm on Mondays']),
    ('beef-1', 'Beef ‘O’ Brady’s', '1', '', '$8.99', 'Burger Mondays.', 'Check your own restaurant first.', 'https://www.beefobradys.com/', [r'\$8\.99 Burger Mondays']),
    ('cinemark', 'Cinemark', '2', '', 'Less all day', 'Cheaper movie tickets, all day.', 'The price depends on the theater.', 'https://www.cinemark.com/discounts', [r'discounted movie tickets all day Tuesday']),
    ('uno', 'Uno Pizzeria', '2', '', 'Kids free', 'Kids eat free.', 'Ask about the grown-up order it needs.', 'https://www.unos.com/', [r'Kids Eat Free on Tuesdays']),
    ('chuck-2', 'Chuck E. Cheese', '2', '', '50% off', 'The second large pizza when you buy one.', 'Topping Tuesday.', 'https://www.chuckecheese.com/deals', [r'Topping Tuesday \(buy 1 large pizza, get 1 at 50% off\)']),
    ('tmo-2', 'T-Mobile Tuesdays', '2', '', 'New perks', 'Movie tickets, food and other savings that change each week.', 'For T-Mobile customers, in the T-Life app.', TM + 'offers/t-mobile-tuesdays', [r'T-Mobile Tuesdays', r'movie ticket']),
    ('amc', 'AMC', '23', '', '50% off', 'Movie tickets, from the adult evening price.', 'For AMC Stubs members. The Insider level costs nothing. Some holidays are left out.', 'https://www.amctheatres.com/discount-tuesdays', [r'50% Off', r'Tuesdays? (?:&|and) Wednesdays?']),
    ('regal', 'Regal', '2', '', '50% off', 'Popcorn, plus cheaper tickets.', 'For Regal Rewards members.', 'https://www.regmovies.com/promotions/regal-value-days', [r'50% off (?:of )?popcorn', r'Tuesday']),
    ('phillips-2', 'Phillips 66, Conoco and 76', '2', '1', '10¢ off', 'Every gallon, on top of other offers.', 'Pay with the Fuel Forward app.', 'https://www.phillips66gas.com/', [r'extra 10¢/gal every first Tuesday']),
    ('citgo-2', 'Citgo', '2', 'm', '9¢ off', 'Every gallon.', 'The Club Citgo app shows which Tuesday.', 'https://www.clubcitgo.com/benefits.html', [r'9¢ on Tuesdays once per month']),
    ('walgreens-2', 'Walgreens', '2', '1', '20% off', 'Regular-price items, for ages 55 and over.', 'For myWalgreens members.', 'https://www.walgreens.com/topic/promotion/seniorday.jsp', [r'20 ?% OFF', r'once a month on the first Tuesday', r'55\+']),
    ('wholefoods', 'Whole Foods', '25', '', 'Prime prices', 'Easy dinners on Tuesday, and sushi and pizza on Friday.', 'For Prime members.', 'https://www.wholefoodsmarket.com/amazon', [r'every Tuesday and Friday']),
    ('wendys-3', 'Wendy’s', '3', '', 'Free with $5', 'Six nuggets with a $5 purchase.', 'Claim it in the Wendy’s app.', 'https://www.wendys.com/deals', [r'Wednesday - Free 6pc Nuggs w/ \$5 Purchase']),
    ('chuck-3', 'Chuck E. Cheese', '3', '', '30% off', '60 minutes of all you can play.', 'Winning Wednesday.', 'https://www.chuckecheese.com/deals', [r'Winning Wednesday \(30% off 60 min']),
    ('daves', 'Dave & Buster’s', '03', '', '50% off', 'Games, in the store.', 'Virtual reality and a few others are left out.', 'https://www.daveandbusters.com/', [r'1/2 Price Games Sunday & Wednesday']),
    ('beef-4', 'Beef ‘O’ Brady’s', '4', '', '$12.99', 'A Philly cheesesteak with fries.', 'Check your own restaurant first.', 'https://www.beefobradys.com/', [r'\$12\.99 Philly Cheesesteak Thursdays plus fries']),
    ('wendys-5', 'Wendy’s', '5', '', 'Free with $5', 'Fries in any size with a $5 purchase.', 'Claim it in the Wendy’s app.', 'https://www.wendys.com/deals', [r'Fryday - Free Any Size Fry w/ \$5 Purchase']),
    ('citgo-5', 'Citgo', '5', 'm', '5¢ off', 'Every gallon.', 'The Club Citgo app shows which Friday.', 'https://www.clubcitgo.com/benefits.html', [r'5¢ on Fridays once per month']),
    ('lowes-6', 'Lowe’s Kids Club', '6', '3', 'Free', 'Kids build something at the store.', 'Usually the third Saturday. Sign up first.', 'https://www.lowes.com/events', [r'free monthly DIY workshops', r'typically on the third Saturday']),
    ('beef-6', 'Beef ‘O’ Brady’s', '6', '', '$12.99', 'A cheeseburger, three wings and fries.', 'Check your own restaurant first.', 'https://www.beefobradys.com/', [r'\$12\.99 Cheeseburger and Wings Saturdays']),
    ('beef-0', 'Beef ‘O’ Brady’s', '0', '', '$2.99', 'A kids’ meal with a side, a drink and a treat.', 'Ages 12 and under, with a grown-up’s meal.', 'https://www.beefobradys.com/', [r'\$2\.99 Kids Combo Sundays', r'Dine-in only with adult entree purchase']),
]
# id, company, kind, figure, what, how to get it, about how many dollars it saves (only used to rate it), page, words
JOIN = [
    ('krispy', 'Krispy Kreme', 'Food', 'Free', 'A doughnut of your choice after you join.', 'Join Krispy Kreme Rewards.', 2, 'https://www.krispykreme.com/rewards', [r'free doughnut of (?:your )?choice']),
    ('panera', 'Panera', 'Food', 'Free', 'A bakery treat or bagel with any purchase.', 'Join MyPanera. For people who never had an account.', 4, 'https://www.panerabread.com/en-us/mypanera/meet-mypanera.html', [r'free individual bakery (?:treat|item)', r'any purchase']),
    ('sonic', 'Sonic', 'Food', 'Free', 'A burger, or medium tots or fries, with a purchase.', 'Join SONIC Rewards.', 5, 'https://www.sonicdrivein.com/', [r'free [^.]{0,40}burger', r'medium tots or fries']),
    ('popeyes', 'Popeyes', 'Food', 'Free', 'A chicken sandwich, tenders or nuggets with your first $10 order.', 'Register, then order in the app or on their site.', 6, 'https://www.popeyes.com/always-on-offer-terms/', [r'One free chicken sandwich per Account', r'\$10']),
    ('culvers', 'Culver’s', 'Food', '25% off', 'Your first order after you join.', 'Join Delicious Rewards.', 4, 'https://www.culvers.com/delicious-rewards', [r'25% off (?:your )?(?:first|next) order']),
    ('chipotle', 'Chipotle', 'Food', 'Free', 'Chips and guac with a $5 order.', 'Join Chipotle Rewards.', 5, 'https://www.chipotle.com/rewards', [r'free chips (?:and|&) guac', r'\$5']),
    ('ulta', 'Ulta Beauty', 'Shopping', '$5 off', 'A purchase of $10 or more after you join.', 'Join Ulta Beauty Rewards.', 5, 'https://www.ulta.com/rewards/all', [r'\$5 off (?:any |a |your )?\$10']),
    ('sephora', 'Sephora', 'Shopping', 'Free', 'A birthday gift when you spend $25.', 'Join Beauty Insider.', 10, 'https://www.sephora.com/BeautyInsider', [r'free birthday gift', r'\$25']),
    ('bbw', 'Bath & Body Works', 'Shopping', '$10 off', 'A purchase of $30 or more.', 'For new members of their rewards program.', 10, 'https://customercare.bathandbodyworks.com/hc/en-us/articles/11721642973971-I-m-a-new-Rewards-member-When-should-I-expect-my-Welcome-Offer', [r'\$10 off (?:a |your )?\$30']),
    ('chewy', 'Chewy', 'Shopping', '35% off', 'Your first Autoship order, up to $20 off.', 'For new customers. Autoship sends it again until you stop it.', 20, 'https://www.chewy.com/customer-care/autoship/autoship-overview/autoship-overview', [r'35% off (?:your )?first Autoship', r'\$20']),
    ('petco', 'Petco', 'Shopping', '35% off', 'Your first repeat delivery, up to $20 off.', 'It comes again until you stop it. Some brands are left out.', 20, 'https://www.petco.com/s/autoship', [r'35% off', r'\$20']),
    ('ikea', 'IKEA', 'Shopping', '$20 off', 'Your first store purchase after you join.', 'Join IKEA Family. Their page says which purchases count.', 20, 'https://www.ikea.com/us/en/ikea-family/', [r'\$20 off']),
    ('dsw', 'DSW', 'Shopping', '20% off', 'Your second purchase as a member.', 'Join DSW VIP.', 12, 'https://www.dsw.com/vip', [r'20% off (?:your )?(?:second|2nd)']),
    ('rakuten', 'Rakuten', 'Shopping', '$10 back', 'After you spend $25 through Rakuten within 90 days.', 'For new members.', 10, 'https://www.rakuten.com/', [r'\$10 bonus', r'at least \$25', r'90 days']),
    ('mint', 'Mint Mobile', 'Phone plans', '$15 a month', 'Any 3, 6 or 12-month plan, paid up front.', 'For new customers. The price goes up after that.', 60, 'https://www.mintmobile.com/plans/', [r'\$15 ?/ ?mo', r'new customer', r'up.?front payment']),
    ('tello', 'Tello', 'Phone plans', '$15 a month', 'The unlimited plan for 3 months, then $25 a month.', 'For new lines, until December 28.', 30, 'https://tello.com/', [r'\$15', r'Dec(?:ember)? 28', r'new lines?']),
    ('metro', 'Metro by T-Mobile', 'Phone plans', '$15 a month', 'One unlimited line for 3 months, then $25 a month.', 'For new customers, with AutoPay.', 30, 'https://www.metrobyt-mobile.com/deals/one-line-for-25-phone-plan', [r'\$15/mo', r'first 3 months', r'\$25/mo']),
]
# the last day of an offer that says when it ends
ENDS = {'music-t': '2027-01-10', 'audible-d': '2027-01-03', 'chase-q': '2027-03-31', 'truist': '2027-02-02', 'sofi': '2027-12-31', 'tello': '2026-12-28'}
# Amazon links carry our tag and go to the page Amazon names for each plan. The site marks them as paid links.
TAG = '?tag=mstep0a-20'
GO = {'prime-t': 'https://www.amazon.com/prime' + TAG, 'prime-y': 'https://www.amazon.com/joinyoungadult' + TAG, 'prime-s': 'https://www.amazon.com/joinyoungadult' + TAG,
      'prime-a': 'https://amazon.com/qualify' + TAG, 'prime-l': 'https://amazon.com/qualify' + TAG, 'music-t': 'https://www.amazon.com/music/unlimited' + TAG,
      'audible-d': 'https://www.amazon.com/hz/audible/arya/mlp' + TAG}
PARTS = [('who', WHO), ('again', AGAIN), ('free', FREE), ('gas', GAS), ('cards', CARDS), ('banks', BANKS), ('days', DAYS), ('join', JOIN)]


def words(s, url, at=''):
    """The words on a page, or None when there is nothing on it worth reading."""
    head = ' '.join(re.findall(r'<meta[^>]+name="description"[^>]+content="([^"]*)', s))
    text = re.sub(r'\s+', ' ', html.unescape(head + ' ' + re.sub('<[^>]+>', ' ', re.sub(r'<(script|style|svg)\b.*?</\1>', '', s, flags=re.S))))
    # an empty shell, a robot check or a trip back to the front page says nothing about the offer
    if len(text) < 500 or 'blocked?' in at or re.search(r'Robot or human|Access Denied|Page Not Found|Just a moment', text[:400]):
        print('nothing to read:', url, len(text), file=sys.stderr)
        return None
    return text


def page(url):
    """Read a page the simple way."""
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)', 'Accept-Language': 'en-US'}), timeout=20)
        s = r.read(6_000_000)
        s = (gzip.decompress(s) if s[:2] == b'\x1f\x8b' else s).decode('utf8', 'replace')  # some stores send it packed without being asked
    except Exception as e:
        print('did not open:', url, type(e).__name__, str(e)[:40], file=sys.stderr)
        return None
    return words(s, url, r.url)


CHROME = next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chrome'))), os.environ.get('CHROME', ''))


def browser(url):
    """Open a page once in plain Chrome, for the ones that stay empty without it. Chrome says what it is and nothing is
    disguised, so a company that does not want automatic visits can still say no, and then we leave it."""
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            s = subprocess.run([CHROME, '--headless=new', *['--no-sandbox'] * (os.geteuid() == 0), '--disable-gpu', '--mute-audio', '--lang=en-US', f'--user-data-dir={d}', '--virtual-time-budget=9000', '--timeout=20000', '--dump-dom', url],
                               capture_output=True, timeout=35).stdout.decode('utf8', 'replace')
    except Exception as e:
        print('browser could not open:', url, type(e).__name__, file=sys.stderr)
        return None
    t = words(s, url)
    if t:
        print('read in the browser:', url, file=sys.stderr)
    return t


def main():
    look, was = '--look' in sys.argv, {}
    if os.path.exists(OUT):
        j = json.load(open(OUT))
        was = {x[0]: x[-2:] for k, _ in PARTS for x in j.get(k, [])}
    urls = sorted({x[-2] for _, l in PARTS for x in l})
    with cf.ThreadPoolExecutor(12) as p:
        text = dict(zip(urls, p.map(page, urls)))
    again = [u for u in urls if text[u] is None] if CHROME else []
    with cf.ThreadPoolExecutor(4) as p:
        text.update(zip(again, p.map(browser, again)))
    opened = sum(t is not None for t in text.values())
    rows, gone, wait = {}, [], []
    for part, l in PARTS:
        rows[part] = []
        for x in l:
            *keep, url, words = x
            if TODAY > ENDS.get(x[0], TODAY):
                continue
            seen, lost_on = was.get(x[0], ['', ''])
            seen = max(seen, READ) if seen else ''
            t = text[url]
            lost = [] if t is None else [w for w in words if not re.search(w, t, re.I)]
            if t is not None and not lost:
                seen, lost_on = TODAY, ''
            elif lost:
                gone.append(f'{x[0]}: {lost}')
                gone += ['    it says: ' + m.strip() for m in re.findall(r'[^.!?]{0,110}(?:\bfree\b|\$\d|\d%)[^.!?]{0,110}', t, re.I)[:7]]
                lost_on = lost_on or TODAY
            if not seen:  # a new line stays out until its own page has said the same thing once
                wait.append(x[0])
                continue
            rows[part].append([*keep, GO.get(x[0], url), seen, lost_on])
    print(f'{opened} of {len(urls)} pages opened, {len(again)} of them tried in the browser. Claims not found:', *gone, sep='\n  ')
    print('waiting for their page to say it once:', ' '.join(wait) or 'none')
    if look:
        return
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    text = ('{"made":' + J(f'{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%MZ}') + ',' + ',\n'.join(J(k) + ':[\n' + ',\n'.join(map(J, v)) + '\n]' for k, v in rows.items()) + '}\n')
    json.loads(text)
    open(OUT, 'w').write(text)
    if opened < len(urls) / 3:
        sys.exit('most pages did not open today, so most dates stay as they were')


if __name__ == '__main__':
    main()
