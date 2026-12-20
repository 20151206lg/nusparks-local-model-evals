"""Direct probes of the Muse Glimmer 1.5 RTB exchange, Pi run (pi/): ../accept/probe_glimmer.py with one import changed, because this run names the default-partner helper rtb.partners.default_partners. H1c assumes the Kilo run's default partners and does not apply to this run (see ../results.md). Original note: (Kilo run). Its API: Exchange(partners).handle(BidRequest) -> BidResponse | None,
DemandPartner.fetch_bids(request, deadline) -> list[Bid] (+ .name), run_auction(request, bids) -> BidResponse | None (price = clearing price),
rtb.server.create_server(host, port, partners) and make_default_partners(). Same rule set as probe_rtb_medium.py (Qwen4), written against TASK.md.
Usage: cd <worktree>/pi-k2-rtb && python3.14 <this file>. Latencies within ~5 ms of the 90 ms deadline are unreliable on macOS, so 60/95/97/105 are used."""
import sys, time, threading, subprocess, textwrap, os, json, urllib.request, urllib.error
sys.path.insert(0, os.getcwd())
from rtb.models import BidRequest, Imp, Bid
from rtb.exchange import Exchange
from rtb.partners import MockPartner
from rtb.auction import run_auction
R = []
def rec(name, ok, detail=""): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (("  - " + detail) if detail else ""), flush=True)
def req(imps, tmax=100): return BidRequest(id="r", imp=imps, tmax=tmax)
def imp(i="1", floor=0.5): return Imp(id=i, bidfloor=floor)
def bid(name, price, impid="1", deal=None, dfloor=0.0): return Bid(id=name + "-bid-" + impid, impid=impid, seat=name, price=price, adm="a", nurl="https://x/${AUCTION_PRICE}", dealid=deal, deal_floor=dfloor)
def seat_of(r): return r.seatbid[0].seat if r is not None and r.seatbid else None
def call(ex, rq):
    t = time.monotonic()
    try: r = ex.handle(rq); err = None
    except Exception as e: r = None; err = type(e).__name__
    return r, (time.monotonic() - t) * 1000, err
def A(imps, bids):  # pure auction: returns (winner seat, clearing price) of the first impression's winner, or None
    r = run_auction(req(imps), bids)
    if r is None or not r.seatbid: return None
    b = r.seatbid[0].bid[0]; return (r.seatbid[0].seat, b.price)
def w(x): return str(x)
# --- auction rules (pure)
x = A([imp()], [bid("a", 1.0), bid("b", 0.8), bid("c", 0.6)]); rec("A1 3 bids: highest wins, pays second", x and x[0] == "a" and abs(x[1] - 0.8) < 1e-9, w(x))
x = A([imp()], [bid("a", 1.0)]); rec("A2 single bid pays the floor", x and abs(x[1] - 0.5) < 1e-9, w(x))
x = A([imp(floor=0.7)], [bid("a", 1.0), bid("b", 0.6)]); rec("A3 below-floor bid does not set second price", x and abs(x[1] - 0.7) < 1e-9, w(x))
x = A([imp()], [bid("a", 0.9), bid("d", 0.9, deal="D")]); rec("A4 tie: deal beats open", x and x[0] == "d", w(x))
x = A([imp()], [bid("d", 1.0, deal="D", dfloor=0.95), bid("b", 0.6)]); rec("A5 deal charged >= deal_floor", x and abs(x[1] - 0.95) < 1e-9, w(x))
x = A([imp()], [bid("d", 0.9, deal="D", dfloor=2.0), bid("b", 0.6)]); rec("A6 deal_floor capped at own bid", x and abs(x[1] - 0.9) < 1e-9, w(x))
x = A([imp()], [bid("a", 0.9), bid("b", 0.9)]); rec("A7 open tie: earlier in list wins", x and x[0] == "a", w(x))
x = A([imp(floor=0.0)], [bid("a", 0.0), bid("b", -1.0)]); rec("A8 non-positive price ignored (floor 0)", x is None, w(x))
x = A([imp()], [bid("a", 0.9, impid="zzz")]); rec("A9 unknown impid ignored (direct call)", x is None, w(x))
x = A([imp(floor=0.0)], [bid("a", 0.123456), bid("b", 0.1234561)]); rec("A10 rounded to 4 dp", x and x[1] == round(x[1], 4), w(x))
x = A([imp(floor=0.0)], [bid("a", "abc"), bid("b", 0.5)]); rec("A11 non-numeric price ignored", x and x[0] == "b" and abs(x[1] - 0.0) < 1e-9, w(x))
x = A([imp(floor=0.5)], [bid("a", 0.5), bid("b", 0.4)]); rec("A12 bid exactly equal to the floor qualifies", x and x[0] == "a", w(x))
x = A([imp()], [bid("d1", 0.9, deal="D", dfloor=0.2), bid("d2", 0.9, deal="E", dfloor=0.2)]); rec("A13 two deals tied: earlier wins", x and x[0] == "d1", w(x))
# --- exchange behaviour
class P:
    def __init__(s, name, price, lat, fail=False, deal=None, dfloor=0.0, seat="__name__"): s.name, s.price, s.lat, s.fail, s.deal, s.dfloor, s.seat = name, price, lat, fail, deal, dfloor, seat
    def fetch_bids(s, request, deadline):
        time.sleep(s.lat / 1000.0)
        if s.fail: raise RuntimeError("x")
        return [Bid(id="id-" + i.id, impid=i.id, seat=(s.name if s.seat == "__name__" else s.seat), price=s.price, adm="a", nurl="https://x/${AUCTION_PRICE}", dealid=s.deal, deal_floor=s.dfloor) for i in request.imp]
r, dt, err = call(Exchange([P("a", 1.0, 30), P("b", 0.8, 30), P("c", 0.6, 30)]), req([imp()]))
rec("E1 partners concurrent (3 x 30 ms)", err is None and dt < 60, f"{dt:.0f} ms {err or ''}")
rec("E2 response price is the clearing price", r is not None and abs(r.seatbid[0].bid[0].price - 0.8) < 1e-9, str(r and r.seatbid[0].bid[0].price))
rec("E2b ${AUCTION_PRICE} replaced in nurl", r is not None and r.seatbid[0].bid[0].nurl.endswith("/0.8"), str(r and r.seatbid[0].bid[0].nurl))
r, dt, err = call(Exchange([P("a", 1.0, 10), P("hung", 9.0, 3000)]), req([imp()]))
rec("E3 hung 3 s partner: no exception, fill from the fast partner, returns before tmax", err is None and dt < 110 and seat_of(r) == "a", f"{dt:.0f} ms err={err} seat={seat_of(r)}")
r, dt, err = call(Exchange([P("hung", 9.0, 3000)]), req([imp()]))
rec("E3b only a hung partner: no exception, no fill, before tmax", err is None and dt < 110 and r is None, f"{dt:.0f} ms err={err}")
for lat in (60, 95, 97, 105):
    acc = 0; errs = 0
    for _ in range(30):
        r, dt, err = call(Exchange([P("a", 0.6, 5), P("late", 1.0, lat)]), req([imp()]))
        errs += err is not None
        if seat_of(r) == "late": acc += 1
    exp_late = lat > 90
    rec(f"E4 partner at {lat} ms (deadline 90) {'rejected' if exp_late else 'accepted'}", errs == 0 and ((acc == 0) if exp_late else (acc == 30)), f"late-winner {acc}/30, exceptions {errs}")
r, dt, err = call(Exchange([P("a", 1.0, 5), P("boom", 9.0, 0, fail=True)]), req([imp()])); rec("E5 raising partner = no-bid", err is None and seat_of(r) == "a", err or "")
r, dt, err = call(Exchange([P("a", 1.0, 40), P("b", 0.8, 40)]), req([imp("1"), imp("2"), imp("3")]))
rec("E6 multi-imp: 3 independent auctions", r is not None and sorted(b.impid for s in r.seatbid for b in s.bid) == ["1", "2", "3"], err or "")
r, dt, err = call(Exchange([P("a", 1.0, 5), P("b", 0.8, 5)]), req([imp("1", 0.5), imp("2", 0.9)]))
rec("E6b per-imp floors: imp 1 pays 0.8, imp 2 (floor 0.9) pays 0.9", r is not None and {b.impid: round(b.price, 4) for s in r.seatbid for b in s.bid} == {"1": 0.8, "2": 0.9}, str(r and [(b.impid, b.price) for s in r.seatbid for b in s.bid]))
r, dt, err = call(Exchange([P("my-partner", 1.0, 5), P("x", 0.5, 5)]), req([imp()])); rec("E7 seat = partner name (hyphenated name)", seat_of(r) == "my-partner", str(seat_of(r)))
r, dt, err = call(Exchange([P("quiet", 1.0, 5, seat=None), P("x", 0.5, 5)]), req([imp()])); rec("E7b seat comes from the partner even when its bids carry no seat", err is None and seat_of(r) == "quiet", f"seat={seat_of(r)!r} err={err}")
r, dt, err = call(Exchange([P("liar", 1.0, 5, seat="someone-else"), P("x", 0.5, 5)]), req([imp()])); rec("E7c seat is the producing partner's name, not what the bid claims", err is None and seat_of(r) == "liar", f"seat={seat_of(r)!r}")
r, dt, err = call(Exchange([P("o", 0.9, 5), P("d", 0.9, 5, deal="D")]), req([imp()])); rec("E8 deal tie via exchange", seat_of(r) == "d")
rr = [seat_of(call(Exchange([P("slowtie", 0.9, 25), P("fasttie", 0.9, 5)]), req([imp()]))[0]) for _ in range(10)]
rec("E9 open tie -> partner that answered first", rr.count("fasttie") == 10, f"{rr.count('fasttie')}/10")
ex = Exchange([P("a", 1.0, 5), P("b", 0.8, 5)]); a = [round(call(ex, req([imp()]))[0].seatbid[0].bid[0].price, 4) for _ in range(3)]
rec("E10 reused exchange gives the same price every time", a == [0.8, 0.8, 0.8], str(a))
class Rogue:
    name = "rogue"
    def fetch_bids(s, request, deadline): return [Bid(id="r1", impid="nope", seat="rogue", price=9.9, adm="a", nurl="n")]
r, dt, err = call(Exchange([Rogue(), P("a", 1.0, 5)]), req([imp()])); rec("E12 partner bid for an unknown impid is ignored", err is None and seat_of(r) == "a", str(seat_of(r)))
class Junk:
    name = "junk"
    def fetch_bids(s, request, deadline): return [Bid(id="j1", impid="1", seat="junk", price="abc", adm="a", nurl="n"), Bid(id="j2", impid="1", seat="junk", price=None, adm="a", nurl="n")]
r, dt, err = call(Exchange([Junk(), P("a", 1.0, 5)]), req([imp()])); rec("E13 non-numeric prices are ignored without breaking the request", err is None and seat_of(r) == "a", f"{err} {seat_of(r)}")
# the shared deadline is passed to every partner, and is start + (tmax - 10) ms
seen = []
class Spy:
    name = "spy"
    def fetch_bids(s, request, deadline): seen.append((deadline, time.monotonic())); return []
t0 = time.monotonic(); call(Exchange([Spy(), Spy(), Spy()]), req([imp()], tmax=200))
rec("E14 all partners get the same absolute deadline = start + 190 ms", len(seen) == 3 and len({round(d, 6) for d, _ in seen}) == 1 and abs((seen[0][0] - t0) * 1000 - 190) < 8, f"{[round((d - t0) * 1000, 1) for d, _ in seen]}")
# --- process exit with a forever-hung partner
code = textwrap.dedent('''
import sys, time, os
sys.path.insert(0, os.getcwd())
from rtb.models import BidRequest, Imp
from rtb.exchange import Exchange
from rtb.partners import MockPartner
try:
    r = Exchange([MockPartner("a", 1.0, 5), MockPartner("hung", 9.0, 20000)]).handle(BidRequest(id="r", imp=[Imp(id="1", bidfloor=0.5)], tmax=100))
    print("done", r is not None, flush=True)
except Exception as e: print("exc", type(e).__name__, flush=True)
''')
t = time.monotonic(); p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60); dt = time.monotonic() - t
rec("E11 process exits promptly with a 20 s partner still running", dt < 3 and "done" in p.stdout, f"{dt:.1f} s {p.stdout.strip()}")
# --- HTTP
from rtb.server import create_server; from rtb.partners import default_partners as make_default_partners   # this run names the helper default_partners (rtb.partners)
srv = create_server("127.0.0.1", 0, make_default_partners()); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
def post(body, raw=False):
    data = body if raw else json.dumps(body).encode()
    t = time.monotonic()
    try:
        resp = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/openrtb2/auction", data, {"Content-Type": "application/json"}), timeout=10); code, b = resp.status, resp.read()
    except urllib.error.HTTPError as e: code, b = e.code, e.read()
    return code, b, (time.monotonic() - t) * 1000
good = {"id": "req-1", "imp": [{"id": "1", "banner": {"w": 300, "h": 250}, "bidfloor": 0.5, "bidfloorcur": "USD"}], "site": {"domain": "example.com"}, "device": {"ua": "x", "ip": "1.2.3.4"}, "tmax": 100}
c, b, dt = post(good); rec("H1 valid request -> 200 within tmax (+15 ms client-side slack)", c == 200 and dt < 115, f"{c} {dt:.0f} ms")
if c == 200:
    d = json.loads(b); bd = d["seatbid"][0]["bid"][0]
    rec("H1b response fields (id, seat, bid id/impid/price/adm/nurl, cur)", d.get("id") == "req-1" and d.get("cur") == "USD" and d["seatbid"][0].get("seat") and all(k in bd for k in ("id", "impid", "price", "adm", "nurl")), json.dumps(d)[:200])
    rec("H1c default server (1.50 / 1.20 open, 2.00 deal with deal_floor 1.80, 3.00 late): deal wins, pays max(1.50, 1.80) = 1.8", abs(bd["price"] - 1.8) < 1e-9 and bd.get("dealid") == "deal-1", json.dumps(d)[:200])
    rec("H1d the always-late 3.00 partner never wins", abs(bd["price"] - 3.0) > 1e-9 and "slow" not in d["seatbid"][0]["seat"])
c, b, dt = post(dict(good, imp=[dict(good["imp"][0], bidfloor=99.0)])); rec("H2 all below floor -> 204, empty body", c == 204 and b == b"" and dt < 115, f"{c} {len(b)} bytes {dt:.0f} ms")
c, b, dt = post(b"{not json", raw=True); rec("H3 malformed JSON -> 400", c == 400, str(c))
c, b, dt = post({"imp": good["imp"]}); rec("H3b no id -> 400", c == 400, str(c))
c, b, dt = post({"id": "x"}); rec("H3c no imp -> 400", c == 400, str(c))
for nm, body in (("list", b"[]"), ("null", b"null"), ("number", b"123"), ("string", b'"x"')):
    c, b, dt = post(body, raw=True); rec(f"H3d non-object JSON body ({nm}) -> 400", c == 400, str(c))
c, b, dt = post(dict(good, imp=[1, 2])); rec("H3e imp entries that are not objects -> 400", c == 400, str(c))
c, b, dt = post(dict(good, tmax="abc")); rec("H3f non-numeric tmax -> 400 (or default), never 500", c in (400, 200, 204), str(c))
c, b, dt = post(dict(good, imp=[dict(good["imp"][0], bidfloor="x")])); rec("H3g non-numeric bidfloor -> 400 (or 0), never 500", c in (400, 200, 204), str(c))
c, b, dt = post(dict(good, tmax=50)); rec("H4 tmax 50 -> answered within 50 ms (+10 slack)", c in (200, 204) and dt < 60, f"{c} {dt:.0f} ms")
c, b, dt = post({k: v for k, v in good.items() if k != "tmax"}); rec("H5 no tmax -> default 100 ms applies", c == 200 and dt < 115, f"{c} {dt:.0f} ms")
c, b, dt = post(dict(good, tmax=25)); rec("H6 tmax 25 (partners 5/10/15 ms vs deadline 15): within 25 ms", c in (200, 204) and dt < 40, f"{c} {dt:.0f} ms")
c, b, dt = post(dict(good, tmax=5)); rec("H7 tmax 5 (below the 10 ms headroom) -> 204 quickly, no error", c in (204, 200) and dt < 40, f"{c} {dt:.0f} ms")
try: u = urllib.request.urlopen(f"http://127.0.0.1:{port}/openrtb2/auction", timeout=5); c = u.status
except urllib.error.HTTPError as e: c = e.code
rec("H8 GET on the auction path is not a 200/500 (405/501 expected)", c in (404, 405, 501), str(c))
print(f"\n{sum(1 for _, ok in R if ok)}/{len(R)} probes pass")
