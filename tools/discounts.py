#!/usr/bin/env python3
"""Rebuild d-discounts.json: discounts for who you are, who sells refurbished with what warranty, and what is free.

Each line below was read on the page it links to. Every run opens those pages again and looks for the words that back
the claim. Found: the line gets today's date. The page opens but the words are gone for three days: the figure comes
off the site and only the link stays. A page that turns automatic visits away keeps the date a person last read
it, and the site drops the figure once that is 90 days old. So nothing here needs looking after, it only gets shorter.

  python3 tools/discounts.py            write the file
  python3 tools/discounts.py --look     only print what each page says
"""
import concurrent.futures as cf, datetime as dt, html, json, os, re, sys, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'd-discounts.json')
READ = '2026-12-24'  # the day a person last read every page below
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
# id, name, t a free trial, f free for good or k for kids, figure, what, the catch, page, words. A trial always says what it costs afterwards.
FREE = [
    ('spotify-t', 'Spotify Premium', 't', '3 months', 'Then $12.99 a month.', 'If you have not had Premium before.', 'https://www.spotify.com/us/premium/', [r'\$0 for 3 months, then \$12\.99 per month', r"haven't tried Premium before"]),
    ('apple-music', 'Apple Music', 't', '3 months', 'Then $11.99 a month.', 'For a limited time.', 'https://www.apple.com/apple-music/', [r'For a limited time, get 3 months of Apple Music free', r'\$11\.99 per month after your free trial']),
    ('prime-t', 'Amazon Prime', 't', '30 days', 'Then $14.99 a month.', 'Cancel any time.', 'https://www.amazon.com/amazonprime', [r'free 30-day trial of Prime', r'\$14\.99 per month']),
    ('strava-t', 'Strava', 't', '30 days', 'Then $79.99 a year, plus tax.', 'You get a reminder two days before.', 'https://www.strava.com/subscribe', [r'30-day trial for \$0', r'\$79\.99/year', r'2 days before Get a reminder']),
    ('instacart-t', 'Instacart+', 't', '14 days', 'Then $99 a year.', 'Grocery delivery. Service fees still apply.', 'https://www.instacart.com/instacart-plus', [r'Try free for (?:14 days|2 weeks)', r'\$99/year']),
    ('calm-t', 'Calm Premium', 't', '14 days', 'Then $79.99 a year.', 'Sleep and meditation.', 'https://www.calm.com/', [r'14-Day Free Trial', r'yearly subscription is \$79\.99']),
    ('appletv-t', 'Apple TV', 't', '7 days', 'Then $14.99 a month.', 'For new subscribers.', 'https://www.apple.com/apple-tv/', [r'\$14\.99 per month after a free 7-day trial']),
    ('philo-t', 'Philo', 't', '7 days', 'Then from $25 a month.', 'Live TV, with 70 or more channels.', 'https://www.philo.com/', [r'free 7 ?-day trial', r'\$ ?25']),
    ('britbox-t', 'BritBox', 't', '7 days', 'Then $10.99 a month.', 'British shows, without ads.', 'https://www.britbox.com/us/', [r'\$10\.99/month After 7-day free trial']),
    ('dolly', 'Dolly Parton’s Imagination Library', 'k', 'A book every month', 'Mailed to your child from birth to age five.', 'Where a local partner takes part.', 'https://imaginationlibrary.com/', [r'mails free books to children from birth', r'each month']),
    ('lowes-k', 'Lowe’s Kids Club', 'k', 'A workshop every month', 'Build something together at the store.', 'Usually the third Saturday. Sign up first.', 'https://www.lowes.com/events', [r'free monthly DIY workshops', r'typically on the third Saturday']),
    ('outdoors', 'Every Kid Outdoors', 'k', 'A park pass for a year', 'Hundreds of parks, for fourth graders and their family.', 'Get the pass on their site.', 'https://everykidoutdoors.gov/index.htm', [r'fourth graders', r'free access to hundreds of parks']),
    ('libby', 'Libby', 'f', 'Ebooks and audiobooks', 'Borrow them from your own library, on your phone.', 'You need a library card.', 'https://www.overdrive.com/apps/libby', [r'free ebooks and audiobooks from your library']),
    ('hoopla', 'hoopla', 'f', 'Movies, music and comics', 'Stream them through your library.', 'If your library takes part.', 'https://www.hoopladigital.com/', [r'offers free streaming']),
    ('pluto', 'Pluto TV', 'f', 'Live TV and movies', 'No subscription.', 'Watch online or in the app.', 'https://pluto.tv/', [r'Pay Never']),
    ('credit', 'AnnualCreditReport.com', 'f', 'Your credit reports', 'From all three bureaus, every week.', 'No credit card needed.', 'https://www.annualcreditreport.com/index.action', [r'free once every week', r'no credit card']),
    ('freefile', 'IRS Free File', 'f', 'Your federal tax return', 'Guided tax software, at no cost.', 'For incomes of $95,000 or less.', 'https://www.irs.gov/filing/irs-free-file-do-your-taxes-for-free', [r'\$95,000 adjusted gross income \(AGI\) or less']),
]


def page(url):
    """The words on a page, or None when it would not open."""
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; feed reader)', 'Accept-Language': 'en-US'}), timeout=20)
        s = r.read(6_000_000).decode('utf8', 'replace')
    except Exception as e:
        print('did not open:', url, type(e).__name__, str(e)[:40], file=sys.stderr)
        return None
    head = ' '.join(re.findall(r'<meta[^>]+name="description"[^>]+content="([^"]*)', s))
    text = re.sub(r'\s+', ' ', html.unescape(head + ' ' + re.sub('<[^>]+>', ' ', re.sub(r'<(script|style|svg)\b.*?</\1>', '', s, flags=re.S))))
    # an empty shell, a robot check or a trip back to the front page says nothing about the offer
    if len(text) < 500 or 'blocked?' in r.url or re.search(r'Robot or human|Access Denied|Page Not Found', text[:400]):
        print('nothing to read:', url, len(text), file=sys.stderr)
        return None
    return text


def main():
    look, was = '--look' in sys.argv, {}
    if os.path.exists(OUT):
        j = json.load(open(OUT))
        was = {x[0]: x[-2:] for x in j['who'] + j['again'] + j.get('free', [])}
    urls = sorted({x[-2] for x in WHO + AGAIN + FREE})
    with cf.ThreadPoolExecutor(12) as p:
        text = dict(zip(urls, p.map(page, urls)))
    opened = sum(t is not None for t in text.values())
    rows, gone = {'who': [], 'again': [], 'free': []}, []
    for part, l in (('who', WHO), ('again', AGAIN), ('free', FREE)):
        for x in l:
            *keep, url, words = x
            seen, lost_on = was.get(x[0], [READ, ''])
            seen = max(seen, READ)
            t = text[url]
            lost = [] if t is None else [w for w in words if not re.search(w, t, re.I)]
            if t is not None and not lost:
                seen, lost_on = TODAY, ''
            elif lost:
                gone.append(f'{x[0]}: {lost}')
                lost_on = lost_on or TODAY
            rows[part].append([*keep, url, seen, lost_on])
    print(f'{opened} of {len(urls)} pages opened,', len(gone), 'claims not found', *gone, sep='\n  ')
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
