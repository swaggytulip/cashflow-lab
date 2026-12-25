"""Local typography, the Cashflow Lab mark and an original storefront illustration."""

from base64 import b64encode
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def fonts():
    parts = []
    for alias, file, weight in (
        ("DM Sans", "dm-sans", "100 1000"),
        ("Newsreader", "newsreader", "200 800"),
        ("IBM Plex Mono", "ibm-plex-mono", "500"),
    ):
        asset = ROOT / (file + ".woff2")
        if asset.is_file():
            data = b64encode(asset.read_bytes()).decode("ascii")
            parts.append(
                "@font-face{font-family:'"
                + alias
                + "';font-weight:"
                + weight
                + ";font-style:normal;font-display:swap;src:url(data:font/woff2;base64,"
                + data
                + ") format('woff2')}"
            )
    return "".join(parts)


MARK = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44" role="img" aria-label="Cashflow Lab mark">
<path fill="#355bd7" d="M2 22C2 11 11 2 22 2v13a7 7 0 0 0-7 7Z"/>
<path fill="#0d9d8e" d="M2 24h13a7 7 0 0 0 7 7h1v11C11 42 2 34 2 24Z"/>
<path fill="#375fe3" d="M25 23h17c0 10-7 18-17 19Z"/>
<circle cx="33.5" cy="10.5" r="8.5" fill="#f29841"/></svg>"""

MARK_URI = "data:image/svg+xml;base64," + b64encode(MARK.encode()).decode("ascii")


@lru_cache(maxsize=1)
def workshop():
    """A drawing of the fictional shop in the walkthrough, with a striped awning and service van."""
    awning = "".join(
        f'<path fill="{("#f18454" if i%2==0 else "#fff6de")}" d="M{266+i*13} 147h13l{(i+1)*1.6-8} 31v5a7.3 7.3 0 0 1-14.6 0v-5Z"/>'
        for i in range(10)
    )
    slats = "".join(f'<path d="M101 {156+i*9}h133"/>' for i in range(7))
    wheels = "".join(
        f'<g transform="translate({x} 257)"><circle r="20" fill="#192942"/><circle r="11" fill="#e3e5dc"/><circle r="4" fill="#64768b"/></g>'
        for x in [94, 222]
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 492 306">
    <path d="M26 267C11 200 31 136 93 111S193-5 319 18C428 37 478 137 466 267Z" fill="#e0ebfc"/>
    <circle cx="351" cy="84" r="55" fill="#ffbb55"/>
    <g fill="#fffdf3">
    <path d="M50 119c6-12 15-14 24-12 6-23 43-22 49 3 12-8 24-2 29 9Z"/>
    <path d="M357 74q5-12 19-10c7-22 33-20 38 2q15-7 22 8Z"/></g>
    <g stroke="#172d49" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round">
    <path d="M7 268H482M387 279h68M274 288h61M63 287h91" fill="none"/>
    <path d="M89 264C53 275 3 243 32 199c-9-17 2-43 23-43 26 0 19 31 29 40 34 22 37 57 5 68Z" fill="#59b6a2"/>
    <path d="M57 264v-83m0 54-15-21m15 8 12-19" fill="none"/>
    <path d="M403 226c-36-39-4-51 6-75 3-22 19-57 39-29 13 18 5 41 14 61 15 20 12 55-20 62-13 4-29-5-39-19Z" fill="#2c9485"/>
    <path d="M431 264V142m0 77 20-24m-20-6-14-17m14 0 9-11" fill="none"/>
    <path d="M83 267V107h324v160Z" fill="#f9edd2"/>
    <path d="M397 107h10v160h-10M84 253h323v14H84Z" fill="#e5b88c"/>
    <path d="M76 99h338v12H76Z" fill="#293c56"/>
    <path d="M87 93h316v6H87Z" fill="#fef9e9"/>
    <path d="M95 267V142h145v125Z" fill="#293c56"/>
    <path d="M101 146h133v66H101Z" fill="#95b7d3"/>
    <g stroke="#405c7c" stroke-width="1.2">{slats}</g>
    <path d="M103 218h129v49H103Z" fill="#21334c"/>
    <path d="M263 267V164h126v103Z" fill="#fff9ed"/>
    <path d="M270 185h43v82h-43ZM319 187h63v57h-63Z" fill="#4877c8"/>
    <path d="M271 248h42m38-62v58" fill="none"/>
    <path d="M277 189h22l-22 33ZM324 191h19l-19 29Zm32 0h18l-18 29Z" fill="#92b8ed" stroke="none"/>
    <path d="M305 222v8" stroke="#fff4d9" stroke-width="3"/>
    <path d="M265 146h132l5 33H258Z" fill="#fff6de"/>
    <g stroke-width="1.4">{awning}</g>
    <path d="M254 190h-9v-29h9Z" fill="#fac362"/>
    <path d="M127 79V63h65v16" fill="#9ab2c5"/>
    <rect x="107" y="53" width="164" height="50" rx="5" fill="#fff9ea"/>
    <path d="M120 78h8m121 0h8" stroke="#e27443" stroke-width="3"/>
    <text x="189" y="85" font-family="Arial,sans-serif" font-size="20" font-weight="700" letter-spacing="2.6" text-anchor="middle" fill="#1b304b" stroke="none">DETAIL</text>
    <path d="M118 124h19m19 0h22m19 0h21" stroke-width="5"/>
    <path d="M120 128h15l9 10h-33ZM158 128h18l7 10h-32ZM199 128h17l7 10h-31Z" fill="#ffd479" stroke="none"/>
    <ellipse cx="157" cy="270" rx="124" ry="7" fill="#233751" stroke="none" opacity=".16"/>
    <path d="M50 250v-53q0-18 18-18h96q11 0 18 9l27 33 41 7q9 3 9 13v17H48Z" fill="#4066d8"/>
    <path d="M50 221h159l41 7q9 3 9 13v5H50Z" fill="#678beb" stroke="none"/>
    <path d="M159 187h12q4 0 11 9l19 24h-42ZM148 188h-19v32h19Z" fill="#cce8e7"/>
    <path d="M164 191h7l20 25h-13Z" fill="#fff6df" stroke="none"/>
    <path d="M154 186v64m47-26v23m-38-20h8" fill="none"/>
    <path d="M52 236h95m11 0h42" stroke="#f9eaca" stroke-width="4"/>
    <rect x="246" y="235" width="12" height="8" rx="2" fill="#ffce69"/>
    <path d="M51 229h7v9h-7Z" fill="#f58452"/>
    <rect x="43" y="249" width="21" height="9" rx="2" fill="#ecece6"/>
    <rect x="248" y="249" width="18" height="9" rx="2" fill="#ecece6"/>
    <path d="M92 188q0 17 18 17-18 0-18 17 0-17-18-17 18 0 18-17" fill="#fff9e1" stroke="none"/>
    {wheels}
    <path d="M349 248q-22-13-14-27 12 0 19 16-1-25 12-27 10 9-3 30 12-15 23-10-1 15-21 20Z" fill="#67b49b"/>
    <path d="M340 246h35l-4 21h-26Z" fill="#ed8057"/>
    <path d="M291 36q7-4 12 5 2-10 12-10m-53 7q6-4 10 3 2-7 9-8" fill="none" stroke-width="2"/>
    </g></svg>"""
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode("ascii")
