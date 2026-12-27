"""Build English topic hubs from the shared catalogue: 7 guides, country hubs (>=4 entries) and city hubs.

Every list on these pages is generated from the atlas registry (no duplicated place data);
only the editorial intros and framing are written here. Outputs:
- en/guides.html + en/guides/<slug>.html (7)
- en/countries/<slug>.html (19, countries with >=4 entries)
- en/cities/<slug>.html (11 curated cities with >=2 entries)
- assets/share/guide-<slug>.jpg, country-<slug>.jpg, city-<slug>.jpg

Run from the repository root:  python tools/build_topics.py
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_runtime import ROOT, read_atlas  # noqa: E402
from build_places import footer_html, header_html, clip  # noqa: E402
from build_stay_pages import SITE, load_entries as load_stay_entries  # noqa: E402
from place_registry import (  # noqa: E402
    GUIDE_ORDER, GUIDE_TITLES, REGION_ORDER, build_registry, city_hubs, country_groups, country_hubs,
)
from share_card import keep_existing, make_card  # noqa: E402

TODAY = '2026-12-25'
SHARE = ROOT / 'assets' / 'share'
IMAGE_MANIFEST = ROOT / 'data' / 'place-images.json'

REGION_ZH = {'Europe': '欧洲', 'North America': '北美', 'East Asia': '东亚', 'Southeast Asia': '东南亚',
             'Oceania': '大洋洲', 'West Asia': '西亚', 'South Asia': '南亚', 'South America': '南美洲',
             'Africa': '非洲', 'Central Asia': '中亚'}


def esc(value):
    return html.escape(str(value or ''), quote=True)


def p(text):
    return f'<p>{esc(text)}</p>'


def h2(text):
    return f'<h2>{esc(text)}</h2>'


def h3(text):
    return f'<h3>{esc(text)}</h3>'


def link(url, label):
    return f'<a href="{url}">{esc(label)}</a>'


class Ctx:
    def __init__(self, entries, by_id, manifest, stays, hub_slugs, cities, groups):
        self.entries = entries
        self.by_id = by_id
        self.manifest = manifest
        self.stays = stays
        self.hub_slugs = hub_slugs
        self.cities = cities
        self.groups = groups

    def pick(self, ids):
        return [self.by_id[i] for i in ids if i in self.by_id]

    def dims(self, e):
        return self.manifest.get(str(e['id']))


def card(e, ctx, text=None, more='Read the guide →', eyebrow=None):
    name, country, kind = e['name_en'], e['country_en'], e['type_en']
    if text is None:
        text = clip(e['desc_en'] or e['travel_en'], 132)
    eb = eyebrow or f'{country} · {kind}'
    dims = ctx.dims(e)
    img = ''
    if dims:
        alt = f'{name} — {kind.lower()} in {country}'
        img = (f'<img src="/assets/places/{e["id"]}.webp" alt="{esc(alt)}" loading="lazy" decoding="async" '
               f'width="{dims[0]}" height="{dims[1]}">')
    return (f'<li class="pcard">{img}<div class="pcard-body"><p class="pcard-eyebrow">{esc(eb)}</p>'
            f'<h3><a href="{e["en_path"]}">{esc(name)}</a></h3><p>{esc(text)}</p>'
            f'<p class="pcard-more"><a href="{e["en_path"]}">{more}</a></p></div></li>')


def cards(items, ctx, **kw):
    return '<ul class="cards">' + ''.join(card(e, ctx, **kw) for e in items) + '</ul>'


def compact(items, ctx):
    rows = []
    for e in items:
        desc = clip(e['desc_en'] or e['travel_en'], 128)
        rows.append(f'<li><a class="dir-name" href="{e["en_path"]}">{esc(e["name_en"])}</a>'
                    f'<span class="dir-meta">{esc(e["type_en"])} · {esc(e["country_en"])}</span>'
                    f'<p class="dir-desc">{esc(desc)}</p></li>')
    return '<ul class="dir-list">' + ''.join(rows) + '</ul>'


def note(paragraphs):
    return '<div class="note-box">' + ''.join(p(t) for t in paragraphs) + '</div>'


def note_html(raw_html):
    return f'<div class="note-box">{raw_html}</div>'


def stay_card_text(ctx, mid):
    s = ctx.stays.get(mid)
    if s:
        return f"{s['city_en']} · {s['country_en']} — {s['lead_en']}"
    e = ctx.by_id[mid]
    return e['desc_en'] or e['travel_en']


# --------------------------------------------------------------------------- guides

def body_hotels(ctx):
    stays = [ctx.by_id[i] for i in [219, 226, 204, 173, 175, 174, 183, 106, 112, 143, 140, 78, 148, 185, 192, 187, 184, 74, 120, 118, 280, 273, 282, 267, 28] if i in ctx.by_id]
    extra = ctx.pick([186, 160, 121])
    out = [h2('What a prison hotel actually is')]
    out.append(p('Most properties in this guide occupy real prisons, remand centres or courthouses with detention rooms. Developers usually keep the outer walls, landings and cell doors and rebuild the interiors as rooms; a few preserve whole wings as they were. What changes is everything else — lighting, plumbing, mattress, breakfast.'))
    out.append(p('A small number of places borrow the look without the history. Alcatraz Jail Hostel in Tbilisi, listed further down, is prison-themed rather than a former prison, and the catalogue marks it that way.'))
    out.append(h2(f'25 stays in former prisons'))
    cards_html = []
    for e in stays:
        s = ctx.stays.get(e['id'])
        text = clip(s['lead_en'], 128) if s else clip(e['desc_en'], 128)
        cards_html.append(card(e, ctx, text=text, more='Stay details →', eyebrow=f"{s['city_en']} · {s['country_en']}" if s else None))
    out.append('<ul class="cards">' + ''.join(cards_html) + '</ul>')
    out.append(h2('More lodging in old detention buildings'))
    out.append(p('Three further lodging entries sit in the catalogue outside the 25 reviewed stays above: two converted institutions and one themed hostel.'))
    out.append(cards(extra, ctx))
    out.append(h2('What to check before you book'))
    out.append('<ul class="steps">'
               '<li><strong>Rates are a snapshot.</strong> Every stay page shows the price recorded in the catalogue at its research date; live rates and room types need checking with the property.</li>'
               '<li><strong>Ask which part of the building you are booking.</strong> Original cells, converted wings and modern annexes are often priced differently and feel very different to sleep in.</li>'
               '<li><strong>Allow time for the history.</strong> Several stays sit inside or beside museums and heritage tours — Fremantle Prison, Karosta, Långholmen and FÆNGSLET in Horsens among them — so the building is more than a bed.</li>'
               '<li><strong>Check the status label.</strong> A few entries are marked Closed or To confirm; the label is on every stay and place page.</li></ul>')
    out.append(note_html(
        f'<p>Browse all 25 stays with prices and research dates in the {link("/en/stays.html", "staying-in-prison guide")}, '
        f'see {link("/en/guides/former-prisons-reimagined.html", "how former prisons are reused")} or read '
        f'{link("/en/guides/prison-experiences.html", "prison experiences beyond sleeping")}. '
        f'The full catalogue sits in the {link("/en/places.html", "A–Z place directory")}.</p>'))
    return ''.join(out), [e['id'] for e in stays]


def body_museums(ctx):
    museums = [e for e in ctx.entries if e['type'] == 'museum']
    out = [h2('How this list is organised')]
    out.append(p(f'The atlas classifies {len(museums)} of its {len(ctx.entries)} places as museums: dedicated prison museums, memorial museums and national collections housed in former jails or detention centres. Some are large state institutions; others are a few rooms kept going by volunteers. They are grouped by region below, and every entry links to a full page with address, coordinates and recorded visiting details.'))
    out.append(note([ 'The atlas is deliberately broad. A site qualifies when a former prison building, or the history of imprisonment, is open to the public in some form. That is why a national museum in a former panopticon appears alongside a single-cell village jail.']))
    for region in REGION_ORDER:
        items = [e for e in museums if e['region_en'] == region]
        if not items:
            continue
        out.append(h2(f'{region}: {len(items)} museum entries'))
        out.append(compact(items, ctx))
    out.append(h2('Reading the labels'))
    counts = {s: sum(1 for e in ctx.entries if e['status'] == s) for s in ('verified', 'unconfirmed', 'closed')}
    out.append(p(f'Across the whole atlas, {counts["verified"]} entries are marked Verified (visitor information checked against an official or field source, with a date), {counts["unconfirmed"]} are To confirm (catalogue record not yet independently rechecked) and {counts["closed"]} are Closed (shut, under construction or no longer standing). Treat hours and prices as leads, not promises, and confirm with the museum before travelling.'))
    out.append(note_html(
        f'<p>Related: {link("/en/guides/prison-tourism-guide.html", "Prison Tourism Guide")} · '
        f'{link("/en/guides/former-prisons-you-can-visit.html", "Former Prisons You Can Visit")} · '
        f'{link("/en/guides/prison-architecture.html", "Prison Architecture")} · '
        f'{link("/en/places.html", "All 295 places by country")}</p>'))
    return ''.join(out), [233, 241, 43, 24, 138, 102]


def body_tourism(ctx):
    c = {s: sum(1 for e in ctx.entries if e['status'] == s) for s in ('verified', 'unconfirmed', 'closed')}
    out = []
    out.append(h2('What counts as prison tourism'))
    out.append(p('Prison tourism is not one thing. The catalogue groups it into five kinds of visit, and most trips mix several of them.'))
    out.append('<ul class="steps">'
               f'<li><strong>Prison museums and memorials</strong> — exhibitions inside former jails, from Alcatraz to Tuol Sleng. Start with {link("/en/guides/prison-museums.html", "Prison Museums Around the World")}.</li>'
               f'<li><strong>Former prisons kept as heritage sites</strong> — ruins, cell blocks and official historic sites you walk through at your own pace. See {link("/en/guides/former-prisons-you-can-visit.html", "Former Prisons You Can Visit")}.</li>'
               f'<li><strong>Stays in converted cell blocks</strong> — hotels and hostels where the gallery is your corridor. See {link("/en/guides/prison-hotels.html", "Prison Hotels Around the World")}.</li>'
               f'<li><strong>Prison experiences</strong> — rodeos, evening tours, inmate-run restaurants and massage programmes. See {link("/en/guides/prison-experiences.html", "Prison Experiences")}.</li>'
               f'<li><strong>Adaptive reuse</strong> — prisons turned into arts centres, archives, film sets and creative parks. See {link("/en/guides/former-prisons-reimagined.html", "Former Prisons Reimagined")}.</li></ul>')
    out.append(h2('How to use the atlas'))
    out.append('<ol class="steps">'
               f'<li><strong>Find places by country or region</strong> in the {link("/en/places.html", "place directory")}, or open the interactive map at {link("/en/atlas.html", "the atlas")} and filter by purpose.</li>'
               '<li><strong>Read the status label</strong> on every place page before you plan around it.</li>'
               '<li><strong>Check the visiting line.</strong> Each entry records admission and hours where the catalogue has them, and says plainly when access has not been confirmed.</li>'
               '<li><strong>Open the place page</strong> for the address, coordinates, nearby places in the same country and a direct link into the map.</li></ol>')
    out.append(h2('Understanding the three labels'))
    out.append(f'<div class="badge-legend"><span><span class="stay-badge" data-status="verified">Verified</span> checked against an official or field source, with a date</span>'
               f'<span><span class="stay-badge" data-status="unconfirmed">To confirm</span> catalogue record not independently rechecked</span>'
               f'<span><span class="stay-badge" data-status="closed">Closed</span> shut, under construction or no longer standing</span></div>')
    out.append(p(f'At the time of writing the atlas holds {c["verified"]} verified entries, {c["unconfirmed"]} marked to confirm and {c["closed"]} closed. Those numbers describe the editorial process, not the quality of the sites: a small county jail museum may be perfectly open while its record is still unconfirmed.'))
    out.append(h2('Working prisons are not attractions'))
    out.append(p('Some entries are connected to prisons that still operate, or to places where access is restricted. San Quentin Prison Museum sits beside a working California prison; Nusa Kambangan in Indonesia is a prison island where the catalogue explicitly advises against independent visits; boat trips to Gorgona or the Îles du Salut need local arrangements. Treat these records as documentation first and invitations second.'))
    out.append(h2('Visiting memorial sites with care'))
    out.append(p('Several entries are memorials to atrocity: Tuol Sleng and Choeung Ek in Cambodia, Mauthausen and Auschwitz-Birkenau, Robben Island, the Kolyma sites of the Gulag. Keep voices low, ask before photographing people or exhibits, and leave time afterwards. These are not backdrops.'))
    out.append(h2('When to go and what to confirm'))
    out.append(p('Many sites close on Mondays, shorten hours in winter or admit visitors by timed or advance booking only. That pattern shows up again and again in the catalogue — from the Nara Prison Museum’s timed reservations to Kilmainham Gaol’s online-only booking. Check the operator’s own channel for the day you plan to travel; the visiting line on each place page tells you whether a time or price was ever confirmed.'))
    out.append(h2('Plan a route'))
    out.append(p('Once you have two or three places in mind, look at the related places at the bottom of each page to build a short chain within one country. For longer trips, the site’s itineraries collect thematic routes across several countries, and the essays cover the history behind individual sites.'))
    out.append(h2('Six places to start'))
    out.append(p('Eastern State Penitentiary and Alcatraz in the United States, Robben Island in South Africa, Tuol Sleng in Cambodia, Hỏa Lò in Hanoi and The Liberty Hotel in Boston cover the range: a vast cell block museum, an island prison, a memorial, a city jail and a hotel room in a former jail.'))
    out.append(cards(ctx.pick([233, 241, 197, 43, 53, 219]), ctx))
    out.append(note_html(
        f'<p>Next: {link("/en/places.html", "browse all 295 places")} · '
        f'{link("/en/routes.html", "prison travel itineraries")} · '
        f'{link("/en/stories.html", "field notes and prison architecture essays")} · '
        f'{link("/en/guides.html", "all guides")}</p>'))
    return ''.join(out), [233, 241, 197, 43, 53, 219]


def body_visit(ctx):
    featured = ctx.pick([241, 233, 138, 197, 43, 24, 32, 21, 176, 102, 137, 274, 285, 208, 225, 203, 206, 269])
    out = [h2('Where to start: 18 former prisons worth planning a trip around')]
    out.append(p('This short list spans six continents and several kinds of site: a federal penitentiary on a rocky island, a Pennsylvania reformatory that became a museum of punishment, a Dublin gaol tied to Irish independence, a Nazi camp memorial, a Cambodian security prison, Meiji-era brick cell wings in Japan and a Tasmanian convict station. Each links to its place page for address, coordinates and recorded visiting details.'))
    out.append(cards(featured, ctx))
    out.append(h2('Browse all 295 places by region and country'))
    out.append(p('Every country in the catalogue is listed below with its number of entries. Countries with four or more places have their own guide; the rest open at their section of the directory.'))
    by_region = {}
    for g in ctx.groups:
        by_region.setdefault(g['region_en'], []).append(g)
    for region in REGION_ORDER:
        if region not in by_region:
            continue
        out.append(h3(region))
        chips = []
        for g in by_region[region]:
            unit = 'place' if g['count'] == 1 else 'places'
            if g['slug'] in ctx.hub_slugs:
                chips.append(f'<li><a href="/en/countries/{g["slug"]}.html">{esc(g["en"])} <span>{g["count"]}</span></a></li>')
            else:
                chips.append(f'<li><a href="/en/places.html#country-{g["slug"]}">{esc(g["en"])} <span>{g["count"]}</span></a></li>')
        out.append('<ul class="chip-row">' + ''.join(chips) + '</ul>')
    out.append(h2('Closed or restricted sites in the catalogue'))
    out.append(p('Not every story ends at a ticket desk. Five entries are marked Closed — among them the former Bogambara Prison in Kandy (again an operating prison since 2026, so closed to visitors), Napier Prison in New Zealand and the Jusovača prison in Podgorica — because the site is shut, under construction or no longer standing. Others are exterior-only or restricted: the former Penjara in Surabaya is not publicly open, Nusa Kambangan is a working prison island, and the Presidio Modelo advises confirming access. Check the badge on each place page before you build a day around it.'))
    out.append(note_html(
        f'<p>Go deeper: {link("/en/guides/prison-museums.html", "Prison Museums Around the World")} · '
        f'{link("/en/guides/prison-architecture.html", "Prison Architecture")} · '
        f'{link("/en/guides/prison-hotels.html", "Prison Hotels Around the World")} · '
        f'{link("/en/places.html", "the full A–Z directory")}</p>'))
    return ''.join(out), [e['id'] for e in featured]


def body_architecture(ctx):
    out = []
    out.append(h2('The radial plan and the panopticon'))
    out.append(p('The most recognisable prison plan is a circle with a guard at its centre. Jeremy Bentham’s panopticon was never built in its pure form, but its logic — seeing without being seen — shaped prisons from Havana province to Haarlem and Mexico City. The atlas holds several buildings where you can still read that geometry.'))
    out.append(cards(ctx.pick([208, 189, 209, 233]), ctx))
    out.append(p('Presidio Modelo on the Isla de la Juventud was commissioned in 1926 and is known for its circular cell blocks inspired by the panopticon. De Koepel in Haarlem, designed by Willem Metzelaar from 1899, is a circular prison now reused as a public cultural venue. Mexico City’s Palacio de Lecumberri — the Black Palace — operated as a radial prison from 1900 to 1976 and is now the national archives. And Eastern State Penitentiary in Philadelphia pairs radial architecture with the Pennsylvania system of separate confinement, the idea that each prisoner should be isolated in a cell lit only from above.'))
    out.append(h2('Rotary jails: architecture as mechanism'))
    out.append(p('A handful of American county jails took the control problem literally: the cell block rotated so that a single jailer could face every cell from one station. Two survive in the catalogue, both in the Midwest.'))
    out.append(cards(ctx.pick([220, 239]), ctx))
    out.append(p('The Squirrel Cage Jail in Council Bluffs, Iowa, is a rare three-level rotary jail that operated from 1885 to 1969. The Rotary Jail Museum in Crawfordsville, Indiana, preserves another nineteenth-century rotary jail, where the rotating mechanism was an attempt to control access to cells mechanically rather than through corridors and doors.'))
    out.append(h2('Castles, fortresses and palaces turned prisons'))
    out.append(p('Before purpose-built penitentiaries, states jailed people in whatever was already solid: castle keeps, city gates, fortresses and the basements of palaces. Many of these buildings are now among the most visited historic sites in Europe and beyond, and their prison rooms are often a small, easily missed part of the visit.'))
    out.append(cards(ctx.pick([176, 157, 113, 115, 116, 128]), ctx))
    out.append(compact(ctx.pick([73, 139, 294, 117]), ctx))
    out.append(p('The Tower of London served as a royal fortress and a place of imprisonment for prominent figures; Lancaster Castle combines Norman fortress, courthouse and prison, closed as a prison only in 2011; Castel Sant’Angelo began as Hadrian’s mausoleum before becoming fortress and prison; the Doge’s Palace in Venice contains the prisons and judicial rooms of the Venetian Republic; the Mamertine Prison is an ancient Roman jail near the Forum; and Château d’If, an island fortress off Marseille, became a prison in the sixteenth century. Similar layers survive at Sinop’s Ottoman-era fortress prison on the Black Sea, Patarei in Tallinn — an imperial fortress later used as a prison — and Gjirokastër Castle in Albania.'))
    out.append(h2('Islands, colonies and landscapes of confinement'))
    out.append(p('Isolation is the oldest security technology. Island prisons and convict colonies put distance to work, and their remains are often as much landscape as building.'))
    out.append(compact(ctx.pick([241, 197, 96, 130, 261, 276, 270, 269, 285, 271, 98, 37]), ctx))
    out.append(p('Alcatraz and Robben Island are the best known; Solovetsky in the White Sea became an early Soviet camp; the Îles du Salut off French Guiana and Gorgona off Colombia preserve traces of penal colonies; Cockatoo Island, St Helena Island, Trial Bay, Port Arthur, Kingston and Arthur’s Vale, Goli Otok and Buru Island show how varied the island-prison form is. Some are national parks or UNESCO-listed convict sites; others remain restricted or barely accessible.'))
    out.append(h2('Octagonal plans, Gothic façades and reformatories'))
    out.append(p('Not every prison is radial. The Huron Historic Gaol in Goderich, Ontario, was built in 1841 on an octagonal plan. Gothic Revival and castellated façades gave nineteenth-century prisons an intimidating public face — and later made them irresistible to film crews.'))
    out.append(cards(ctx.pick([206, 231, 225, 234, 238]), ctx))
    out.append(p('Ohio State Reformatory in Mansfield is celebrated for its imposing architecture and appeared in The Shawshank Redemption. Old Joliet Prison in Illinois, a Gothic-style prison open from 1858 to 2002, has featured in The Blues Brothers and Prison Break. West Virginia Penitentiary at Moundsville is a Gothic Revival state prison that operated from 1866 to 1995, and Missouri State Penitentiary ran from 1836 to 2004 behind extensive limestone walls.'))
    out.append(h2('What to look for on a visit'))
    out.append('<ul class="steps">'
               '<li><strong>The hub.</strong> In a radial prison, stand at the centre and count the wings; in a panopticon-inspired block, look for the observation point.</li>'
               '<li><strong>Light.</strong> Separate-system cells were designed to admit light only from above. Look up.</li>'
               '<li><strong>Doors and locks.</strong> Original cell doors survive at many adapted buildings, including hotels and museums.</li>'
               '<li><strong>Hardware with a past.</strong> Beaumaris Gaol on Anglesey preserves a rare original punishment treadmill.</li>'
               '<li><strong>The later layers.</strong> Prisons were rebuilt, expanded and reused; at Eastern State and Alcatraz the different building phases are part of the story.</li></ul>')
    out.append(note_html(
        f'<p>Related: {link("/en/guides/prison-museums.html", "Prison Museums Around the World")} · '
        f'{link("/en/guides/former-prisons-you-can-visit.html", "Former Prisons You Can Visit")} · '
        f'{link("/en/guides/former-prisons-reimagined.html", "Former Prisons Reimagined")} · '
        f'{link("/en/places.html", "all places by country")}</p>'))
    return ''.join(out), [208, 189, 209, 233, 220, 239, 176, 157, 206, 231, 225]


def body_experiences(ctx):
    out = []
    out.append(h2('Sleep in a former prison'))
    out.append(p('The most immersive option is a night in the building itself. These stays keep original galleries, cell doors or whole wings while adding modern rooms and bathrooms; each has a full page with recorded prices and research dates.'))
    stays = []
    for i in [219, 204, 118, 148, 140, 106]:
        e = ctx.by_id[i]
        s = ctx.stays.get(i)
        stays.append(card(e, ctx, text=clip(s['lead_en'], 128) if s else None, more='Stay details →', eyebrow=f"{s['city_en']} · {s['country_en']}" if s else None))
    out.append('<ul class="cards">' + ''.join(stays) + '</ul>')
    out.append(h2('Eat and drink in old detention buildings'))
    out.append(p('Food has become one of the most visible ways former prisons re-enter city life. In Kuala Lumpur the surviving gate of Pudu Prison frames a modern bakery and café, CHEF KECIK, at LaLaport — the prison itself was largely demolished for the mall, and the prisoners’ original long mural no longer survives. In Boston, the Liberty Hotel keeps the central atrium and ironwork of the former Charles Street Jail, with the old jail’s iron bars framing its restaurant. Several other stays, including Het Arresthuis in Roermond and The Fallon in Alkmaar, retain cell doors and galleries around their public rooms. In Kandy, Prison Park by Laksam sits outside the walls of Bogambara Prison, which returned to service as a working prison in 2026, so the restaurant can be visited without entering the prison.'))
    out.append(cards(ctx.pick([55, 219, 296]), ctx))
    out.append(h2('Tours that go beyond the display case'))
    out.append(p('A number of sites programme visits that differ from the standard walk-through. Hỏa Lò Prison Museum in Hanoi lists an evening tour on Fridays to Sundays, with advance booking. The White Terror Jing-Mei Memorial Park in New Taipei runs guided tours at fixed times. The Former Nara Prison now holds both the Nara Prison Museum, opened on 27 April 2026 with timed reservations for its central guard station, and HOSHINOYA Nara Prison, a 48-suite hotel that opened on 25 June 2026. At Karosta Prison Hotel in Liepāja you can book staged prison-themed experiences alongside accommodation, and Iksan Prison Film Set in Korea, built in 2005 for the film Holiday, rents costumes for about KRW 2,000.'))
    out.append(compact(ctx.pick([53, 20, 28, 118, 33]), ctx))
    out.append(h2('Rodeos, massage and prison-made goods'))
    out.append(p('Some of the best-known prison experiences are public programmes rather than heritage displays. The Angola Prison Rodeo in Louisiana is a public event held at the operating Louisiana State Penitentiary, listed at about USD 20 per person in the catalogue; it is an event, not a museum, and visitors should think about its context in correctional labour and prison life. In Chiang Mai, the Women’s Correctional Massage Programme began in 2008 as vocational training for women in custody and formerly offered a walk-in service — confirm current arrangements before you go. In Tokyo, the CAPIC Prison Products Shop sells woodwork, textiles and household goods made in Japanese prisons.'))
    out.append(cards(ctx.pick([253, 45, 25]), ctx))
    out.append(h2('A reality check before booking'))
    out.append(p('Prison experiences range from the documentary to the theatrical. Iksan’s film set was purpose-built; Alcatraz Jail Hostel in Tbilisi is a themed hostel, not a former prison; the Angola rodeo happens inside a working prison. Others are genuine heritage buildings whose programmes come and go. Check the status label on each place page, book through the operator where possible, and treat any schedule as provisional.'))
    out.append(note_html(
        f'<p>Related: {link("/en/guides/prison-hotels.html", "Prison Hotels Around the World")} · '
        f'{link("/en/guides/former-prisons-reimagined.html", "Former Prisons Reimagined")} · '
        f'{link("/en/guides/prison-tourism-guide.html", "Prison Tourism Guide")} · '
        f'{link("/en/stays.html", "all 25 reviewed stays")}</p>'))
    return ''.join(out), [219, 204, 118, 148, 55, 53, 253, 45, 33, 296]


def body_reimagined(ctx):
    out = []
    out.append(h2('Hotels and hostels'))
    out.append(p('The most commercially visible reuse turns cell blocks into rooms. Some conversions keep the whole plan — galleries, doors, even the central hall — so that the building’s former purpose is impossible to miss.'))
    out.append(cards(ctx.pick([219, 204, 106, 118, 140, 148]), ctx))
    out.append(h2('Arts centres and creative hubs'))
    out.append(p('Across Asia and Europe, former prisons have been handed to arts organisations, community groups and creative industries. The results vary from fully restored heritage complexes to buildings still waiting for their second life.'))
    out.append(cards(ctx.pick([23, 11, 147, 57, 184, 189]), ctx))
    out.append(compact(ctx.pick([295, 99]), ctx))
    out.append(p('Tai Kwun in Hong Kong restored the former Central Police Station, Central Magistracy and Victoria Prison as an arts and heritage complex. Hechai 1972 in Hefei turned a former prison site into an industrial heritage and arts district, and Kota Jail in Johor Bahru reopened an 1883 prison as a creative hub for art, heritage and community events. In Vilnius, Lukiškės Prison 2.0 is listed as a cultural venue; in Leeuwarden, the former Blokhuispoort prison became a cultural complex with a hostel. Two entries show how long reuse can take: the Jusovača prison in Podgorica was derelict and under construction when the author visited, and the status of Reykjavík’s Hegningarhúsið remains unconfirmed.'))
    out.append(h2('Museums in reused prison buildings'))
    out.append(p('Museum reuse is the most established form: the building is preserved, interpreted and opened to the public. What differs is how much of the prison fabric survives and how directly the exhibition addresses it.'))
    out.append(cards(ctx.pick([209, 212, 260, 203, 281, 225]), ctx))
    out.append(p('Mexico City’s Palacio de Lecumberri became the national archives; the Yellowstone Art Museum in Billings, Montana, opened in 1964 in the former 1884 county jail; Colombia’s National Museum occupies a former panoptic prison in Bogotá. Montréal’s Pied-du-Courant prison is tied to the Lower Canada Rebellion, while Sydney’s Hyde Park Barracks, built by convict labour and opened in 1819, is part of the UNESCO Australian Convict Sites. Old Joliet Prison in Illinois now runs tours of a Gothic complex that also served as a film set.'))
    out.append(h2('Film sets, shops and cafés'))
    out.append(p('Popular culture has its own kind of reuse. Prisons with strong atmospheres attract film crews, and some of those sets are themselves visitor attractions; elsewhere a single surviving fragment of a demolished prison has been kept as a backdrop for everyday city life.'))
    out.append(cards(ctx.pick([33, 55, 231, 225]), ctx))
    out.append(h2('What reuse does to a prison'))
    out.append(p('Reuse is never neutral. A hotel turns a cell into a room; an arts centre asks visitors to walk the same corridors for pleasure; a mall can leave only a gate standing. Between Tai Kwun’s restored prison blocks and Pudu’s solitary gate lies the whole range of what cities choose to keep. The atlas records what remains at each place — and how much of the prison a visitor can still read.'))
    out.append(note_html(
        f'<p>Related: {link("/en/guides/prison-hotels.html", "Prison Hotels Around the World")} · '
        f'{link("/en/guides/prison-architecture.html", "Prison Architecture")} · '
        f'{link("/en/guides/prison-experiences.html", "Prison Experiences")} · '
        f'{link("/en/places.html", "browse all places")}</p>'))
    return ''.join(out), [23, 11, 147, 57, 219, 106, 209, 212, 55, 33]


GUIDES = {
    'prison-hotels': {
        'title': 'Prison Hotels Around the World: Sleep in a Former Jail | Prison Planet',
        'h1': 'Prison Hotels Around the World',
        'meta': "From Boston's Charles Street Jail to Helsinki's county prison, 25 hotels and hostels let you stay in original cell blocks. See where they are and what to check.",
        'lead': 'Sleeping in a former prison is one of the most direct ways to feel the scale of these buildings: the galleries, the cell doors and the long corridors are still there, even if the mattress and the bathroom are new.',
        'eyebrow': 'Prison stays · Guide',
        'body': body_hotels,
    },
    'prison-museums': {
        'title': 'Prison Museums Around the World: 168 Places to Visit | Prison Planet',
        'h1': 'Prison Museums Around the World',
        'meta': 'Explore 168 prison museums and museum collections in former jails worldwide, from Alcatraz and Eastern State to Tuol Sleng, Robben Island and Abashiri.',
        'lead': 'A prison museum does two things at once: it preserves a building built for control, and it asks visitors to think about who was held there and why. This guide lists every museum entry in the atlas by region.',
        'eyebrow': 'Prison museums · Guide',
        'body': body_museums,
    },
    'prison-tourism-guide': {
        'title': 'Prison Tourism Guide: How to Visit Former Prisons & Museums | Prison Planet',
        'h1': 'Prison Tourism Guide',
        'meta': 'A practical guide to prison tourism: what counts, how to read verification labels, plan a route and visit memorial sites with care.',
        'lead': 'Prison tourism covers everything from a museum in a colonial jail to a night in a converted cell block. What links these places is a building built for confinement — and the responsibility that comes with walking through it.',
        'eyebrow': 'Planning · Guide',
        'body': body_tourism,
    },
    'former-prisons-you-can-visit': {
        'title': 'Former Prisons You Can Visit: 295 Sites Around the World | Prison Planet',
        'h1': 'Former Prisons You Can Visit',
        'meta': 'From Alcatraz and Eastern State to Kilmainham Gaol, Robben Island and Port Arthur: browse 295 former prisons, museums and memorials by region and country.',
        'lead': 'Hundreds of former prisons are open to the public in some form — as museums, memorials, ruins you can walk around, or hotels and arts centres. This page picks out places to start and shows where to browse the rest.',
        'eyebrow': 'Heritage sites · Guide',
        'body': body_visit,
    },
    'prison-architecture': {
        'title': 'Prison Architecture: Radial Jails, Rotaries & Fortress Prisons | Prison Planet',
        'h1': 'Prison Architecture',
        'meta': 'How prison architecture shaped punishment: radial panopticons, separate-system cell blocks, rotary jails, fortress prisons and island colonies you can still visit.',
        'lead': 'A prison’s plan is its argument. Radial wings put a guard at the centre; separate cells isolate the prisoner; a fortress or an island makes escape a matter of geography. These buildings survive as some of the most legible monuments of state power.',
        'eyebrow': 'Architecture · Guide',
        'body': body_architecture,
    },
    'prison-experiences': {
        'title': 'Prison Experiences: Sleep, Eat and Tour Behind Bars | Prison Planet',
        'h1': 'Prison Experiences',
        'meta': 'From sleeping in a cell block and eating in former jails to Angola’s prison rodeo, Hanoi’s evening tour and Chiang Mai’s inmate massage programme.',
        'lead': 'Not every prison visit is a walk through a museum. Some places let you stay overnight, eat in a former cell block, watch a rodeo or take a tour after dark — each with its own ethical questions.',
        'eyebrow': 'Experiences · Guide',
        'body': body_experiences,
    },
    'former-prisons-reimagined': {
        'title': 'Former Prisons Reimagined: Hotels, Art Spaces and Museums | Prison Planet',
        'h1': 'Former Prisons Reimagined',
        'meta': 'How former prisons get a second life: hotels and hostels in cell blocks, arts centres such as Tai Kwun and Hechai 1972, museums, film sets and cultural venues.',
        'lead': 'What should happen to a prison once it closes? Across the atlas, former cell blocks have become hotels, art centres, museums, film sets, archives and creative parks — each reuse keeps some of the old plan and changes what the building asks of you.',
        'eyebrow': 'Adaptive reuse · Guide',
        'body': body_reimagined,
    },
}

# --------------------------------------------------------------------------- countries

COUNTRY_COPY = {
    'united-states': {
        'h1': 'Prison Museums and Former Prisons in the United States',
        'meta': '49 prison museums, former penitentiaries and jail museums across the United States, from Eastern State and Alcatraz to county jails in the Midwest and South.',
        'paras': [
            'No country in the atlas has more entries than the United States: 49 sites spread from a colonial-era copper mine turned prison in Connecticut to Alcatraz Island in San Francisco Bay. The range is unusually wide. Alongside landmark penitentiaries such as Eastern State in Philadelphia, Ohio State Reformatory in Mansfield and Old Joliet in Illinois, dozens of entries are small county-jail museums kept by local historical societies, often in striking nineteenth-century buildings.',
            'A few practical notes. Many of the county museums open only a few days a week or seasonally, and some are run by volunteers, so check the visiting line on each place page before making a detour. Texas, Ohio, Pennsylvania and Indiana each appear several times, alongside small museums from New England to the Pacific coast. One entry, the Angola Prison Rodeo, takes place at an operating prison and is an event rather than a museum; San Quentin’s museum likewise sits beside a working prison.',
        ],
    },
    'united-kingdom': {
        'h1': 'Prison Museums and Former Prisons in the United Kingdom',
        'meta': '34 former prisons, castle gaols and prison museums across England, Scotland, Wales and Northern Ireland, from the Tower of London to Crumlin Road Gaol.',
        'paras': [
            'The UK’s 34 entries trace almost a thousand years of detention. Medieval fortresses such as the Tower of London, Lancaster Castle and Edinburgh Castle held prisoners of war, debtors and political rivals; Georgian and Victorian gaols followed, including Beaumaris Gaol on Anglesey (1829), Inveraray Jail, Oxford Castle and Prison, and the vast Crumlin Road Gaol in Belfast, which operated until 1996.',
            'Several sites now combine heritage with hospitality: Malmaison Oxford occupies the former Oxford prison, Clink78 Hostel in London is a converted magistrates’ court, and the Courthouse Hotel London keeps detention rooms inside a former court. London alone has five entries, tracked in our London city guide. Local museums such as Ruthin Gaol, Hexham Old Gaol, Derby Gaol and Shepton Mallet Prison show how varied the local jail was, while Dartmoor and Bodmin interpret larger convict prisons.',
        ],
    },
    'china': {
        'h1': 'Prison Museums and Former Prisons in China',
        'meta': '21 prison museums, historic jails and memorial sites across mainland China, from Qingdao’s colonial prison to the county yamen of Xinmi and Chongqing’s Baigongguan.',
        'paras': [
            'The 21 entries from mainland China cover an unusual breadth of penal history. The earliest are imperial: the county yamen at Xinmi in Henan and the Ming-era mausoleum of Prince Lujian in Xinxiang show how local justice and detention were organised before modern prisons. Colonial-era institutions survive along the coast, most prominently the castle-like Qingdao German Prison Museum and the Lüshun Russo-Japanese Prison Museum in Dalian.',
            'Twentieth-century history is represented by the Shenyang WWII Allied POW Camp Museum, the Weihsien internment camp site in Weifang, and the memorial complexes at Shangrao, Xifeng and Chongqing’s Baigongguan and Zhazidong. A different trajectory appears in Hefei, where the Hechai 1972 Creative Park turned a former prison site into an arts district. Entries for Taiwan, China and Hong Kong, China are listed separately in this catalogue.',
        ],
    },
    'australia': {
        'h1': 'Prison Museums and Former Prisons in Australia',
        'meta': '17 convict sites, gaols and island prisons across Australia, including Port Arthur, Fremantle Prison, Old Melbourne Gaol, Cockatoo Island and Trial Bay Gaol.',
        'paras': [
            'Australia’s 17 entries are dominated by the convict era. Tasmania holds some of the oldest and most intact sites — Richmond Gaol (1825), the Ross Female Factory and the Port Arthur Historic Site — while New South Wales and Queensland contribute island prisons such as Cockatoo Island in Sydney Harbour, St Helena Island in Moreton Bay and the ruins of Trial Bay Gaol.',
            'In Melbourne, Old Melbourne Gaol sits beside historic justice buildings, and the former Pentridge Prison now includes hotel accommodation at Adina Apartment Hotel Pentridge. Fremantle Prison in Western Australia is both a major heritage site and a hostel (Fremantle Prison YHA). Several sites are seasonal or have changed hands in recent years, so confirm hours before travelling.',
        ],
    },
    'russia': {
        'h1': 'Prison Museums and Gulag Sites in Russia',
        'meta': '15 Gulag memorial sites, prison museums and historic jails across Russia, from Solovetsky and the Kolyma Highway to St Petersburg’s Kresty and Perm-36.',
        'paras': [
            'Russia’s 15 entries are largely about the Soviet camp system. They range from museum institutions — Perm-36 in Perm Krai and the Trubetskoy Bastion Prison in St Petersburg’s Peter and Paul Fortress — to memorial landscapes spread across the north and far east: Solovetsky in the White Sea, Vorkuta, Inta and Ukhta in Komi, the White Sea–Baltic Canal sites in Karelia, and the Kolyma Highway and camp ruins in Magadan Oblast.',
            'Many of these places are remote, and several entries record that visitor access has not been confirmed. Treat each visiting line as a starting point and confirm locally.',
        ],
    },
    'germany': {
        'h1': 'Prison Museums and Memorial Sites in Germany',
        'meta': '10 memorial sites and prison museums in Germany, including Dachau, Sachsenhausen, Buchenwald, Ravensbrück, Hohenschönhausen and the Wilmina Hotel in Berlin.',
        'paras': [
            'Germany’s ten entries are mostly memorial sites at former Nazi concentration camps: Dachau near Munich, Sachsenhausen in Oranienburg, Buchenwald near Weimar, Flossenbürg, Ravensbrück and Bergen-Belsen. They are places of remembrance first and visitor attractions a distant second; expect quiet, documentation and restrained presentation.',
            'Two entries address East German repression: the Berlin-Hohenschönhausen Memorial, in the Stasi’s former central remand prison, and the Andreasstraße Memorial in Erfurt. A very different kind of reuse appears at Wilmina Hotel in Berlin, a former women’s prison and courthouse in use from 1896 to 1985 and now a hotel that keeps its ironwork and galleries visible.',
        ],
    },
    'netherlands': {
        'h1': 'Prison Museums and Former Prisons in the Netherlands',
        'meta': '9 prison museums, historic jails and prison hotels in the Netherlands, from Museum de Gevangenpoort and Veenhuizen to Alibi Hostel and Het Arresthuis.',
        'paras': [
            'The Dutch entries mix old and new. Museum de Gevangenpoort in The Hague is one of the oldest surviving Dutch prison buildings; the National Prison Museum at Veenhuizen occupies a former poor-relief and detention complex; De Koepel in Haarlem is a circular prison designed by Willem Metzelaar from 1899 and now used as a cultural venue; and Historisch Museum Den Briel keeps a local collection in a historic civic building.',
            'The Netherlands is also the densest cluster of prison-hotel conversions in the atlas. Alibi Hostel in Leeuwarden (the former Blokhuispoort), The Fallon in Alkmaar, Hotel Huis van Bewaring in Almelo, Het Arresthuis in Roermond and Lloyd Hotel in Amsterdam each represent a different generation of detention architecture adapted for overnight stays.',
        ],
    },
    'japan': {
        'h1': 'Prison Museums and Former Prisons in Japan',
        'meta': '8 entries in Japan: Abashiri Prison Museum, Meiji-Mura, the former Nara Prison — now a hotel and prison museum — and Tokyo’s Tenmachō site.',
        'paras': [
            'Japan’s eight entries span the Meiji era to the present. Abashiri Prison Museum in Hokkaido reassembles historic prison buildings near Lake Abashiri and recalls the role of penal labour in settling the north; Museum Meiji-Mura in Aichi preserves Kanazawa Prison’s central guardhouse and cells among relocated Meiji architecture.',
            'The Former Nara Prison, completed in 1908 with red-brick walls and five radiating cell wings, reopened in 2026: the Nara Prison Museum opened on 27 April with timed reservations, and on 25 June the building also became HOSHINOYA Nara Prison, a 48-suite hotel. In Tokyo, the Former Tenmachō Prison Site marks the Tokugawa shogunate’s Edo prison in Nihonbashi, while the CAPIC shop in Nakano sells goods made in Japanese prisons. Smaller records include the Former Miike wall in Omuta, murals at the Hiroshima Detention House and the Urakami site in Nagasaki.',
        ],
    },
    'poland': {
        'h1': 'Prison Museums and Memorial Sites in Poland',
        'meta': '7 prison museums and memorial sites in Poland: Pawiak and Mokotów in Warsaw, and the Auschwitz-Birkenau, Majdanek, Treblinka, Sobibór and Bełżec memorials.',
        'paras': [
            'Poland’s seven entries are divided between city prisons and Holocaust memorials. In Warsaw, the Pawiak Prison Museum and the Former Mokotów Prison — now the Museum of Cursed Soldiers and Political Prisoners — document political imprisonment under occupation and the communist era.',
            'The other five are memorials at former Nazi camps: Auschwitz-Birkenau in Oświęcim, Majdanek on the edge of Lublin, Treblinka, Sobibór and Bełżec. Admission is free at several of them, but they are sites of memory rather than sightseeing stops; plan enough time and check opening days, which vary by season and religious holiday.',
        ],
    },
    'canada': {
        'h1': 'Prison Museums and Former Prisons in Canada',
        'meta': '6 former prisons and jail museums in Canada, from Kingston Penitentiary and Ottawa Jail Hostel to the octagonal Huron Historic Gaol and Pied-du-Courant.',
        'paras': [
            'Canada’s six entries range from the best-known penitentiary to a hostel and a small-town gaol. Kingston Penitentiary, beside Lake Ontario, operated from 1835 to 2013 and runs seasonal tours. Ottawa Jail Hostel occupies the former Carleton County Gaol (built 1862, closed 1972), where original cells and doors remain central to the experience.',
            'In Ontario, the Huron Historic Gaol in Goderich was built in 1841 on an octagonal plan, and the former Peel County Jail is incorporated into the Peel Art Gallery, Museum and Archives in Brampton. In Montréal, Pied-du-Courant Prison opened in 1836 and is tied to the Lower Canada Rebellion. A sixth entry, Dorchester Jail Accommodation in New Brunswick, is a small lodging record whose visitor details remain to be confirmed.',
        ],
    },
    'indonesia': {
        'h1': 'Prison Museums and Former Prisons in Indonesia',
        'meta': '6 prison-history sites in Indonesia, from Jakarta’s old city hall and Banceuy Prison Memorial to Buru Island and the restricted prison island of Nusa Kambangan.',
        'paras': [
            'Indonesia’s entries show how colonial, political and present-day penal systems overlap. The Jakarta History Museum in the old Batavia city hall is listed for its detention history; the Banceuy Prison Memorial in Bandung remembers Sukarno’s imprisonment under Dutch colonial rule; the former Penjara in Surabaya is recorded but not publicly open; and at Wirogunan Prison in Yogyakarta, murals painted in 2022 are visible from the public exterior of a working prison.',
            'Two island entries need care. Buru Island in Maluku was a place of political exile under the New Order between 1969 and the late 1970s. Nusa Kambangan off Cilacap has a long penal history and still operates prisons; the catalogue explicitly advises against independent visits.',
        ],
    },
    'france': {
        'h1': 'Prison Museums and Former Prisons in France',
        'meta': '5 former prisons and prison museums in France, including the Conciergerie in Paris, Château d’If in Marseille, Montluc in Lyon and Saint-Michel in Toulouse.',
        'paras': [
            'France’s five mainland entries stretch from the Middle Ages to the twentieth century. The Conciergerie on the Île de la Cité was a royal palace before becoming a revolutionary prison; Château d’If off Marseille is the island fortress made famous by Dumas; the Montluc National Memorial in Lyon preserves a former prison as a site of memory for the Second World War and the Algerian War.',
            'In Toulouse, the former Saint-Michel Prison combines a central hall with radiating wings and is recorded as a heritage site that may not be regularly open. At Pont-l’Évêque in Normandy, the small La Joyeuse prison is open by booking. France’s overseas penal colonies — New Caledonia and the Îles du Salut off French Guiana — appear as separate entries in the catalogue.',
        ],
    },
    'philippines': {
        'h1': 'Prison Museums and Former Prisons in the Philippines',
        'meta': '5 former jails and prison-history sites in the Philippines, including Fort Santiago in Manila, Old Vigan Jail and the provincial prison museums of Cebu, Iloilo and Sorsogon.',
        'paras': [
            'The Philippine entries are mostly provincial jails that were later converted into museums. Fort Santiago in Intramuros, Manila, is the best known: a colonial fortress whose detention spaces are associated with José Rizal. In Cebu, Museo Sugbo occupies a Spanish-era provincial prison dating to 1869; in Iloilo, the National Museum’s Western Visayas branch is housed in the former provincial jail built in 1911; and in Sorsogon, a 1916 jail and courthouse now hold provincial museum galleries.',
            'Further north, the Old Vigan Jail in Ilocos Sur became part of the National Museum’s regional complex. Visiting details vary widely across the five — Fort Santiago lists daily hours, Sorsogon opens weekdays only and Vigan’s current arrangements are recorded as unconfirmed.',
        ],
    },
    'india': {
        'h1': 'Prison Museums and Former Prisons in India',
        'meta': '4 prison museums and former jails in India, including Cellular Jail in the Andaman Islands, Dagshai, Birsa Munda Memorial Park and Sangareddy.',
        'paras': [
            'India’s four entries each represent a different idea of the prison museum. Cellular Jail in Port Blair, known as Kala Pani, is the great memorial of British colonial exile in the Andaman Islands, with its original wings, museum and evening light show. Dagshai Central Jail Museum in Himachal Pradesh preserves a colonial hill-station jail built in 1849.',
            'In Jharkhand, the former central prison at Ranchi became the Birsa Munda Memorial Park and Freedom Fighters Museum, honouring Birsa Munda and other independence figures. In Telangana, the colonial-era Sangareddy jail opened as a heritage museum in 2016 and later added a prison-life experience, making it one of the few places in the country where visitors can try a simulated cell.',
        ],
    },
    'italy': {
        'h1': 'Prison Museums and Former Prisons in Italy',
        'meta': '4 historic prisons in Italy: Castel Sant’Angelo and the Mamertine Prison in Rome, the Doge’s Palace prisons in Venice and Forte di San Leo.',
        'paras': [
            'Italy’s four entries are all historic buildings where imprisonment was only one chapter. In Rome, Castel Sant’Angelo began as Hadrian’s mausoleum and later served as fortress and prison, while the Mamertine Prison near the Forum preserves an ancient Roman jail. In Venice, the Doge’s Palace includes the prisons and judicial rooms of the Venetian Republic.',
            'Forte di San Leo, a hilltop fortress overlooking the Valmarecchia valley, was used as a prison and is now open to visitors. These are not modern prison museums; their value lies in seeing how detention worked in pre-modern states.',
        ],
    },
    'lithuania': {
        'h1': 'Prison Museums and Former Prisons in Lithuania',
        'meta': '4 prison museums and former prisons in Lithuania: Ninth Fort in Kaunas, the Museum of Occupations and Freedom Fights, Lukiškės Prison 2.0 and Macikai.',
        'paras': [
            'Lithuania’s four entries share a twentieth-century history of occupation. The Ninth Fort Museum in Kaunas preserves part of the imperial fortress used during the Holocaust and Soviet period; the Museum of Occupations and Freedom Fights in Vilnius is housed in the former Soviet security headquarters where the KGB detained and interrogated prisoners. In Šilutė district, Macikai records a site used for prisoners of war and later for Soviet repressions.',
            'A different kind of memory is at work in Vilnius at Lukiškės Prison 2.0, a former prison recast as a cultural venue with tours and events. Check the programme before visiting, as access runs through specific events rather than general admission.',
        ],
    },
    'south-korea': {
        'h1': 'Prison Museums and Former Prison Sites in South Korea',
        'meta': '4 former prison sites in South Korea: Seodaemun Prison History Hall, Iksan Prison Film Set, Geoje POW Camp and May 18 Liberty Park.',
        'paras': [
            'South Korea’s four entries mix colonial history, war and film. Seodaemun Prison History Hall in Seoul preserves a prison built during Japanese colonial rule and now serves as a museum in Independence Park. The Geoje POW Camp Historic Park remembers the camp built for prisoners of the Korean War, and May 18 Liberty Park in Gwangju preserves military detention cells connected with the 1980 uprising.',
            'Iksan Prison Film Set offers a lighter counterpart: a purpose-built prison set constructed in 2005 for the film Holiday, now used for films and television and open to visitors, with costume rental available.',
        ],
    },
    'serbia': {
        'h1': 'Prison Memorials and Former Prisons in Serbia',
        'meta': '4 former prisons and camp memorials in Serbia: Sremska Mitrovica, Crveni Krst in Niš, Banjica in Belgrade and Niš Fortress.',
        'paras': [
            'Serbia’s entries are memorial sites. The Crveni Krst concentration camp memorial in Niš and the Banjica concentration camp museum in Belgrade document detention and atrocities under German occupation in the Second World War. Sremska Mitrovica’s prison museum is associated with the suffering of Serbs, Roma and Jews.',
            'Niš Fortress adds an Ottoman-era layer, where detention history survives within the fortress walls. Visitor arrangements are modest — some sites list short hours or group visits — so check ahead.',
        ],
    },
    'sri-lanka': {
        'h1': 'Prison Museums and Former Prisons in Sri Lanka',
        'meta': '5 entries in Sri Lanka: Bogambara Prison in Kandy, again a working prison, the Prison Park restaurant just outside its walls, and three prison-history leads.',
        'paras': [
            'Sri Lanka’s five entries mix a working prison, a restaurant and visitor sites. The Former Bogambara Prison in Kandy opened in 1876 under British rule and closed in 2014; in July 2026 a gazette re-established it as a working prison and transfers began on 27 September, so the prison itself is closed to visitors. Just outside its walls, Prison Park by Laksam serves Sri Lankan and Western dishes and needs no prison visit. The Ehelepola Walawwa Wax Museum in Kandy occupies an aristocratic residence later used as a remand prison.',
            'In Colombo, the Rajasinha Guard / King’s Prison Cell in the Fort district and the Port Maritime Museum are both recorded as prison-history leads whose detailed history and visiting arrangements remain unconfirmed.',
        ],
    },
}

# --------------------------------------------------------------------------- cities

CITY_COPY = {
    'london': 'London’s prison history is not concentrated in one building. The Tower of London on the Thames held royal prisoners for centuries, while the Clink Prison Museum interprets the historic Southwark prison site on the south bank. Westminster contributes the site of the pioneering Millbank Penitentiary, which operated in the nineteenth century. Two of the five entries are places to stay or eat in converted justice buildings: Clink78 Hostel in a former Clerkenwell magistrates’ court of 1847, and the Courthouse Hotel London in a former magistrates’ court with detention rooms near Oxford Street.',
    'sydney': 'Sydney holds three very different convict-era entries. Cockatoo Island in the harbour preserves convict structures alongside later industrial layers. The Justice and Police Museum near Circular Quay occupies two nineteenth-century courthouses and a water police station. Hyde Park Barracks, opened in 1819 and built with convict labour, is part of the UNESCO Australian Convict Sites and now a museum of convict history.',
    'melbourne': 'Melbourne pairs a classic gaol museum with an ambitious reuse project. Old Melbourne Gaol on Russell Street sits beside the city’s historic justice buildings and interprets Victoria’s penal past in surviving cells and courtyards. North of the centre, Pentridge — which operated as a prison from 1851 to 1997 — has been partly redeveloped, with Adina Apartment Hotel Pentridge offering accommodation inside the former prison complex.',
    'warsaw': 'Warsaw’s two entries document political imprisonment across the twentieth century. The Pawiak Prison Museum near the old town remembers the site of a prison used by the Russian partition authorities and later by the Gestapo. The Former Mokotów Prison in southern Warsaw is today the Museum of Cursed Soldiers and Political Prisoners, preserving a site associated with communist-era political repression.',
    'berlin': 'Berlin’s entries contrast a notorious remand prison with a quiet hotel conversion. Berlin-Hohenschönhausen Memorial preserves the Stasi’s former central remand prison, where the East German security service held and interrogated prisoners; guided tours explain how the building worked. In Charlottenburg, Wilmina Hotel occupies a former women’s prison and courthouse in use from 1896 to 1985, where preserved ironwork and galleries keep the building’s previous life visible.',
    'stockholm': 'Stockholm’s prison heritage sits on the island of Långholmen. The Långholmen Prison Museum occupies the former island prison, and the adjoining Långholmen Hotel uses prison buildings that were in use until 1972. Both can be visited in one trip, with the museum and the hotel sharing the same historic complex.',
    'tokyo': 'Tokyo’s two entries are about the everyday side of the Tokugawa prison system and its afterlife. The Former Tenmachō Prison Site in Nihonbashi marks the shogunate’s major Edo prison, which operated from 1613 to 1875; the site is now around Jisshi Park. In Nakano, the CAPIC Prison Products Shop sells woodwork, textiles and household goods made in Japanese prisons — a very different kind of prison visitor experience.',
    'rome': 'Rome’s two entries span antiquity and the Renaissance. The Mamertine Prison near the Forum and Capitoline Hill is an ancient Roman jail that preserves a rare material reminder of the city’s earliest detention system. Castel Sant’Angelo began life as Emperor Hadrian’s mausoleum, later became a fortress and prison, and now serves as a national museum with successive layers of Roman, medieval and Renaissance history.',
    'vilnius': 'Vilnius has two entries on opposite sides of the same story. The Museum of Occupations and Freedom Fights occupies the former Soviet security services headquarters, where political prisoners were held and interrogated. Lukiškės Prison 2.0, a former prison, is now a cultural venue with tours and events — check its programme before visiting.',
    'tbilisi': 'Tbilisi’s two entries are different in kind. The Museum of Soviet Occupation, part of the Georgian National Museum, documents the Soviet occupation and repression. Alcatraz Jail Hostel is a prison-themed hostel rather than an actual former prison — listed in the catalogue for its use of confinement imagery in hospitality.',
    'tehran': 'Tehran’s two entries both involve the Pahlavi era. Qasr Prison, one of Iran’s early modern prisons, is now a museum set inside a public garden. Ebrat Museum occupies a former detention centre used by the Pahlavi-era security apparatus.',
}

GUIDES_INDEX_META = ('Seven practical guides to prison travel: hotels in former cell blocks, museums by region, architecture, '
                     'experiences, adaptive reuse and visiting former prisons with care.')


def page_shell(title, meta, share, body_html, crumbs, graph_nodes, lang='en'):
    url = crumbs[-1]['item']
    graph = {'@context': 'https://schema.org', '@graph': graph_nodes}
    crumb_items = [{'@type': 'ListItem', 'position': i, 'name': c['name'], 'item': c['item']} for i, c in enumerate(crumbs, start=1)]
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Prison Planet">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(meta)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{share}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(meta)}">
<meta name="twitter:image" content="{share}">
<script type="application/ld+json">
{json.dumps(graph, ensure_ascii=False, indent=1)}
</script>
<link rel="stylesheet" href="/places/place.css">
</head>
<body>
<a class="stay-skip" href="#hub-main">Skip to content</a>
{header_html('en')}
<main id="hub-main" class="hub">
{body_html}
</main>
{footer_html('en')}
</body>
</html>
'''


def crumbs_html(crumbs):
    parts = []
    for c in crumbs[:-1]:
        parts.append(f'<a href="{c["item"].replace(SITE, "") or "/"}">{esc(c["name"])}</a>')
    parts.append(f'<span aria-current="page">{esc(crumbs[-1]["name"])}</span>')
    return '<nav class="place-crumbs" aria-label="Breadcrumb">' + ' / '.join(parts) + '</nav>'


def related_guides_html(current=None):
    chips = []
    for g in GUIDE_ORDER:
        if g == current:
            continue
        chips.append(f'<li><a href="/en/guides/{g}.html">{esc(GUIDE_TITLES[g][0])}</a></li>')
    chips.append('<li><a href="/en/guides.html">All guides</a></li>')
    return '<nav class="guide-nav" aria-label="More guides">' + ''.join(chips) + '</nav>'


def write_guide(slug, spec, ctx, cards_made):
    body, featured = spec['body'](ctx)
    url = f'{SITE}/en/guides/{slug}.html'
    share_rel = f'assets/share/guide-{slug}.jpg'
    share = f'{SITE}/{share_rel}'
    crumbs = [{'name': 'Prison Planet', 'item': SITE + '/en/'},
              {'name': 'Guides', 'item': SITE + '/en/guides.html'},
              {'name': spec['h1'], 'item': url}]
    page_url = url + '#webpage'
    nodes = [
        {
            '@type': 'Article', '@id': url + '#article', 'headline': spec['h1'], 'description': spec['meta'],
            'inLanguage': 'en', 'datePublished': TODAY, 'dateModified': TODAY,
            'author': {'@type': 'Organization', 'name': 'Prison Planet', 'url': SITE + '/en/'},
            'publisher': {'@type': 'Organization', 'name': 'Prison Planet', 'url': SITE + '/en/',
                          'logo': {'@type': 'ImageObject', 'url': SITE + '/prison-planet-logo.webp'}},
            'image': share, 'mainEntityOfPage': {'@id': page_url}, 'articleSection': 'Prison travel guide',
            'isPartOf': {'@id': SITE + '/en/#website'},
        },
        {
            '@type': 'WebPage', '@id': page_url, 'url': url, 'name': spec['title'], 'description': spec['meta'],
            'inLanguage': 'en', 'isPartOf': {'@id': SITE + '/en/#website'}, 'breadcrumb': {'@id': url + '#breadcrumb'},
            'primaryImageOfPage': share, 'mainEntity': {'@id': url + '#article'},
            'publisher': {'@id': SITE + '/#organization'},
        },
        {
            '@type': 'BreadcrumbList', '@id': url + '#breadcrumb',
            'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': c['name'], 'item': c['item']}
                                for i, c in enumerate(crumbs, start=1)],
        },
    ]
    if featured:
        nodes.append({
            '@type': 'ItemList', '@id': url + '#places', 'name': 'Places in this guide',
            'numberOfItems': len(featured),
            'itemListElement': [{'@type': 'ListItem', 'position': i, 'url': ctx.by_id[mid]['en_url'],
                                 'name': ctx.by_id[mid]['name_en']} for i, mid in enumerate(featured, start=1)],
        })
    main_html = (
        crumbs_html(crumbs) +
        f'<p class="stay-eyebrow">{esc(spec["eyebrow"])}</p>'
        f'<h1>{esc(spec["h1"])}</h1>'
        f'<p class="hub-lead">{esc(spec["lead"])}</p>'
        + body +
        related_guides_html(slug) +
        f'<div class="stay-actions"><a href="/en/places.html">← All 295 places</a>'
        f'<a href="/en/guides.html">All guides</a></div>'
    )
    html_out = page_shell(spec['title'], spec['meta'], share, main_html, crumbs, nodes)
    out = ROOT / 'en' / 'guides' / f'{slug}.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_out, encoding='utf-8', newline='\n')
    if not keep_existing(SHARE / f'guide-{slug}.jpg', f'guide:{slug}'):
        make_card(SHARE / f'guide-{slug}.jpg', 'PRISON TRAVEL GUIDE · PRISON PLANET', spec['h1'], 'Prison Planet · map.prison-art.cn')
    cards_made.append(slug)


def write_guides_index(ctx, cards_made):
    url = f'{SITE}/en/guides.html'
    share_rel = 'assets/share/guides.jpg'
    share = f'{SITE}/{share_rel}'
    title = 'Prison Travel Guides: Hotels, Museums & Visiting Former Prisons | Prison Planet'
    meta = GUIDES_INDEX_META
    crumbs = [{'name': 'Prison Planet', 'item': SITE + '/en/'}, {'name': 'Guides', 'item': url}]
    cards_html = []
    for g in GUIDE_ORDER:
        spec = GUIDES[g]
        cards_html.append(
            f'<li class="pcard"><img src="/assets/share/guide-{g}.jpg" alt="{esc(spec["h1"])} guide cover" loading="lazy" decoding="async" width="1200" height="630">'
            f'<div class="pcard-body"><p class="pcard-eyebrow">Guide</p><h3><a href="/en/guides/{g}.html">{esc(spec["h1"])}</a></h3>'
            f'<p>{esc(clip(spec["meta"], 130))}</p><p class="pcard-more"><a href="/en/guides/{g}.html">Read the guide →</a></p></div></li>')
    hubs = country_hubs(ctx.entries)
    hub_chips = ''.join(f'<li><a href="/en/countries/{g["slug"]}.html">{esc(g["en"])} {g["count"]}</a></li>' for g in hubs)
    city_chips = ''.join(f'<li><a href="/en/cities/{c["slug"]}.html">{esc(c["name"])} {len(c["entries"])}</a></li>' for c in ctx.cities)
    body = (
        crumbs_html(crumbs) +
        '<p class="stay-eyebrow">Guides · Prison Planet</p>'
        '<h1>Prison Travel Guides</h1>'
        '<p class="hub-lead">Seven editorial guides to prison travel, each built on the same 295-place catalogue: where to sleep in a former prison, which museums to prioritise, how prisons are designed, and how to visit with care.</p>'
        '<h2>Theme guides</h2>'
        '<ul class="cards">' + ''.join(cards_html) + '</ul>'
        '<h2>Country guides</h2>'
        '<p>Countries with four or more catalogue entries have their own guide. Smaller ones open at their section of the <a href="/en/places.html">A–Z directory</a>.</p>'
        '<ul class="chip-row">' + hub_chips + '</ul>'
        '<h2>City guides</h2>'
        '<p>Short guides to cities with at least two entries in the atlas.</p>'
        '<ul class="chip-row">' + city_chips + '</ul>'
        '<div class="stay-actions"><a href="/en/places.html">← All 295 places</a><a href="/en/atlas.html">Open the map</a></div>'
    )
    nodes = [
        {'@type': 'CollectionPage', '@id': url + '#webpage', 'url': url, 'name': title, 'description': meta,
         'inLanguage': 'en', 'isPartOf': {'@id': SITE + '/en/#website'}, 'breadcrumb': {'@id': url + '#breadcrumb'},
         'primaryImageOfPage': share, 'publisher': {'@id': SITE + '/#organization'},
         'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(GUIDE_ORDER), 'itemListElement': [
             {'@type': 'ListItem', 'position': i, 'url': f'{SITE}/en/guides/{g}.html', 'name': GUIDE_TITLES[g][0]}
             for i, g in enumerate(GUIDE_ORDER, start=1)]}},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb',
         'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': c['name'], 'item': c['item']} for i, c in enumerate(crumbs, start=1)]},
    ]
    html_out = page_shell(title, meta, share, body, crumbs, nodes)
    (ROOT / 'en' / 'guides.html').write_text(html_out, encoding='utf-8', newline='\n')
    if not keep_existing(SHARE / 'guides.jpg'):
        make_card(SHARE / 'guides.jpg', 'PRISON TRAVEL GUIDES · PRISON PLANET', 'Prison Travel Guides', 'Hotels · Museums · Architecture · Experiences')
    cards_made.append('guides-index')


def write_country(group, ctx, cards_made):
    slug = group['slug']
    url = f'{SITE}/en/countries/{slug}.html'
    share_rel = f'assets/share/country-{slug}.jpg'
    share = f'{SITE}/{share_rel}'
    copy = COUNTRY_COPY[slug]
    items = group['entries']
    n = len(items)
    title = f'Prison Museums & Former Prisons in {group["en"]} | Prison Planet'
    meta = copy['meta']
    crumbs = [{'name': 'Prison Planet', 'item': SITE + '/en/'},
              {'name': 'All places', 'item': SITE + '/en/places.html'},
              {'name': group['en'], 'item': url}]
    cards_made_ids = [e['id'] for e in items]
    body = (
        crumbs_html(crumbs) +
        '<p class="stay-eyebrow">Country guide · {}</p>'.format(esc(group['en'])) +
        f'<h1>{esc(copy["h1"])}</h1>' +
        f'<p class="hub-lead">{esc(copy["paras"][0])}</p>' +
        ''.join(f'<p>{esc(t)}</p>' for t in copy['paras'][1:]) +
        f'<p class="meta-line">{n} places in the atlas · {esc(group["region_en"])}</p>' +
        '<h2>All {} places in {}</h2>'.format(n, esc(group['en'])) +
        cards(items, ctx) +
        '<h2>Related guides</h2>' +
        '<ul class="chip-row">' +
        ''.join(f'<li><a href="/en/guides/{g}.html">{esc(GUIDE_TITLES[g][0])}</a></li>' for g in GUIDE_ORDER) +
        '</ul>' +
        '<div class="stay-actions"><a href="/en/places.html">← All 295 places</a><a href="/en/places.html#country-' + slug + '">Directory entry</a></div>'
    )
    nodes = [
        {'@type': 'CollectionPage', '@id': url + '#webpage', 'url': url, 'name': copy['h1'], 'description': meta,
         'inLanguage': 'en', 'isPartOf': {'@id': SITE + '/en/#website'}, 'breadcrumb': {'@id': url + '#breadcrumb'},
         'primaryImageOfPage': share, 'publisher': {'@id': SITE + '/#organization'},
         'about': {'@type': 'Place', 'name': group['en']},
         'mainEntity': {'@type': 'ItemList', 'numberOfItems': n, 'itemListElement': [
             {'@type': 'ListItem', 'position': i, 'url': e['en_url'], 'name': e['name_en']} for i, e in enumerate(items, start=1)]}},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb',
         'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': c['name'], 'item': c['item']} for i, c in enumerate(crumbs, start=1)]},
    ]
    out = ROOT / 'en' / 'countries' / f'{slug}.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page_shell(title, meta, share, body, crumbs, nodes), encoding='utf-8', newline='\n')
    if not keep_existing(SHARE / f'country-{slug}.jpg', f'country:{slug}'):
        make_card(SHARE / f'country-{slug}.jpg', f'{group["en"].upper()} · PRISON PLANET', copy['h1'], f'{n} places in the atlas')
    cards_made.append(f'country-{slug}')


def write_city(city, ctx, cards_made):
    slug = city['slug']
    url = f'{SITE}/en/cities/{slug}.html'
    share_rel = f'assets/share/city-{slug}.jpg'
    share = f'{SITE}/{share_rel}'
    items = city['entries']
    n = len(items)
    copy = CITY_COPY[slug]
    country = next(g for g in ctx.groups if g['slug'] == city['country_slug'])
    h1 = f'Prison Museums and Former Prisons in {city["name"]}'
    title = f'Prison Museums & Former Prisons in {city["name"]} | Prison Planet'
    meta = f'{n} prison-related places in {city["name"]}: ' + '; '.join(e['name_en'] for e in items) + '. Addresses, visiting details and map links.'
    meta = clip(meta, 158)
    crumbs = [{'name': 'Prison Planet', 'item': SITE + '/en/'},
              {'name': 'All places', 'item': SITE + '/en/places.html'}]
    if country['slug'] in ctx.hub_slugs:
        crumbs.append({'name': country['en'], 'item': f'{SITE}/en/countries/{country["slug"]}.html'})
    crumbs.append({'name': city['name'], 'item': url})
    body = (
        crumbs_html(crumbs) +
        f'<p class="stay-eyebrow">City guide · {esc(city["name"])}, {esc(country["en"])}</p>' +
        f'<h1>{esc(h1)}</h1>' +
        f'<p class="hub-lead">{esc(copy)}</p>' +
        f'<p class="meta-line">{n} places in {esc(city["name"])}</p>' +
        f'<h2>Places in {esc(city["name"])}</h2>' +
        cards(items, ctx) +
        '<h2>Keep exploring</h2>' +
        '<ul class="chip-row">' +
        (f'<li><a href="/en/countries/{country["slug"]}.html">{esc(country["en"])} guide</a></li>' if country['slug'] in ctx.hub_slugs else '') +
        ''.join(f'<li><a href="/en/cities/{c["slug"]}.html">{esc(c["name"])}</a></li>' for c in ctx.cities if c['slug'] != slug) +
        '</ul>' +
        '<div class="stay-actions"><a href="/en/places.html">← All 295 places</a><a href="/en/guides.html">All guides</a></div>'
    )
    nodes = [
        {'@type': 'CollectionPage', '@id': url + '#webpage', 'url': url, 'name': h1, 'description': meta,
         'inLanguage': 'en', 'isPartOf': {'@id': SITE + '/en/#website'}, 'breadcrumb': {'@id': url + '#breadcrumb'},
         'primaryImageOfPage': share, 'publisher': {'@id': SITE + '/#organization'},
         'about': {'@type': 'Place', 'name': f'{city["name"]}, {country["en"]}'},
         'mainEntity': {'@type': 'ItemList', 'numberOfItems': n, 'itemListElement': [
             {'@type': 'ListItem', 'position': i, 'url': e['en_url'], 'name': e['name_en']} for i, e in enumerate(items, start=1)]}},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb',
         'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': c['name'], 'item': c['item']} for i, c in enumerate(crumbs, start=1)]},
    ]
    out = ROOT / 'en' / 'cities' / f'{slug}.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page_shell(title, meta, share, body, crumbs, nodes), encoding='utf-8', newline='\n')
    if not keep_existing(SHARE / f'city-{slug}.jpg', f'city:{slug}'):
        make_card(SHARE / f'city-{slug}.jpg', f'{city["name"].upper()} · PRISON PLANET', h1, f'{n} places in {city["name"]}')
    cards_made.append(f'city-{slug}')


def main():
    data = read_atlas()
    entries, by_id = build_registry(data)
    manifest = json.loads(IMAGE_MANIFEST.read_text(encoding='utf-8')) if IMAGE_MANIFEST.exists() else {}
    stays = {s['id']: s for s in load_stay_entries()}
    groups = country_groups(entries)
    hubs = country_hubs(entries)
    hub_slugs = {g['slug'] for g in hubs}
    cities = city_hubs(entries, by_id)
    ctx = Ctx(entries, by_id, manifest, stays, hub_slugs, cities, groups)
    made = []
    for slug in GUIDE_ORDER:
        write_guide(slug, GUIDES[slug], ctx, made)
    write_guides_index(ctx, made)
    missing = [g['slug'] for g in hubs if g['slug'] not in COUNTRY_COPY]
    assert not missing, missing
    for g in hubs:
        write_country(g, ctx, made)
    missing_city = [c['slug'] for c in cities if c['slug'] not in CITY_COPY]
    assert not missing_city, missing_city
    for c in cities:
        write_city(c, ctx, made)
    print(f'guides={len(GUIDE_ORDER) + 1}; country hubs={len(hubs)}; city hubs={len(cities)}; share cards={len(made)}')


if __name__ == '__main__':
    main()
