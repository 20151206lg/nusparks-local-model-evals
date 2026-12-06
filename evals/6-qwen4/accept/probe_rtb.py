"""Direct probes of the Qwen4 RTB exchange (API of round 1: Exchange.process_request, DemandPartner.get_bids(imp_list, deadline),
run_auction(bids, imp) -> (bid, price) | None). Usage: cd <worktree>/pi-k2-rtb && python3.14 probe_rtb.py
Run with the project Python 3.14 (.venv/bin/python). Latencies within ~5 ms of the 90 ms deadline are unreliable on macOS, so 60/95/97/105 are used."""
import sys, time, threading, subprocess, textwrap, os, json, urllib.request, urllib.error
sys.path.insert(0, os.getcwd())
from rtb.models import BidRequest, Imp, Bid
from rtb.exchange import Exchange
from rtb.partners import MockPartner, DemandPartner
from rtb.auction import run_auction
R = []
def rec(name, ok, detail=""): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (("  - " + detail) if detail else ""), flush=True)
def req(imps, tmax=100): return BidRequest(id="r", imp=imps, tmax=tmax)
def imp(i="1", floor=0.5): return Imp(id=i, bidfloor=floor)
def bid(name, price, impid="1", deal=None, dfloor=0.0): return Bid(id=name + "-bid-" + impid, impid=impid, price=price, adm="a", nurl="https://x/${AUCTION_PRICE}", dealid=deal, deal_floor=dfloor)
def seat_of(r): return r.seatbid[0].seat if r is not None and r.seatbid else None
def call(ex, rq):
    t = time.monotonic()
    try: r = ex.process_request(rq); err = None
    except Exception as e: r = None; err = type(e).__name__
    return r, (time.monotonic() - t) * 1000, err
# --- auction rules (pure)
w = run_auction([bid("a", 1.0), bid("b", 0.8), bid("c", 0.6)], imp()); rec("A1 3 bids: highest wins, pays second", w and w[0].id.startswith("a") and abs(w[1] - 0.8) < 1e-9, str(w and w[1]))
w = run_auction([bid("a", 1.0)], imp()); rec("A2 single bid pays the floor", w and abs(w[1] - 0.5) < 1e-9, str(w and w[1]))
w = run_auction([bid("a", 1.0), bid("b", 0.6)], imp(floor=0.7)); rec("A3 below-floor bid does not set second price", w and abs(w[1] - 0.7) < 1e-9, str(w and w[1]))
w = run_auction([bid("a", 0.9), bid("d", 0.9, deal="D")], imp()); rec("A4 tie: deal beats open", w and w[0].id.startswith("d"))
w = run_auction([bid("d", 1.0, deal="D", dfloor=0.95), bid("b", 0.6)], imp()); rec("A5 deal charged >= deal_floor", w and abs(w[1] - 0.95) < 1e-9, str(w and w[1]))
w = run_auction([bid("d", 0.9, deal="D", dfloor=2.0), bid("b", 0.6)], imp()); rec("A6 deal_floor capped at own bid", w and abs(w[1] - 0.9) < 1e-9, str(w and w[1]))
w = run_auction([bid("a", 0.9), bid("b", 0.9)], imp()); rec("A7 open tie: earlier in list wins", w and w[0].id.startswith("a"))
w = run_auction([bid("a", 0.0), bid("b", -1.0)], imp()); rec("A8 non-positive price ignored", w is None)
w = run_auction([bid("a", 0.9, impid="zzz")], imp()); rec("A9 unknown impid ignored", w is None)
w = run_auction([bid("a", 0.123456), bid("b", 0.1234561)], imp(floor=0.0)); rec("A10 rounded to 4 dp", w and w[1] == round(w[1], 4), str(w and w[1]))
w = run_auction([bid("a", 1.0), bid("b", "x")], imp()) if False else None
# --- exchange behaviour
class P(DemandPartner):
    def __init__(s, name, price, lat, fail=False, deal=None, dfloor=0.0, bidid=None): s.name, s.price, s.lat, s.fail, s.deal, s.dfloor, s.bidid = name, price, lat, fail, deal, dfloor, bidid
    def get_bids(s, imps, deadline):
        time.sleep(s.lat / 1000.0)
        if s.fail: raise RuntimeError("x")
        return [Bid(id=s.bidid or (s.name + "-bid-" + i.id), impid=i.id, price=s.price, adm="a", nurl="https://x/${AUCTION_PRICE}", dealid=s.deal, deal_floor=s.dfloor) for i in imps]
r, dt, err = call(Exchange([P("a", 1.0, 30), P("b", 0.8, 30), P("c", 0.6, 30)]), req([imp()]))
rec("E1 partners concurrent (3 x 30 ms)", err is None and dt < 60, f"{dt:.0f} ms {err or ''}")
rec("E2 response price is the clearing price", r is not None and abs(r.seatbid[0].bid[0].price - 0.8) < 1e-9, str(r and r.seatbid[0].bid[0].price))
rec("E2b ${AUCTION_PRICE} replaced in nurl", r is not None and r.seatbid[0].bid[0].nurl.endswith("/0.8"), str(r and r.seatbid[0].bid[0].nurl))
r, dt, err = call(Exchange([P("a", 1.0, 10), P("hung", 9.0, 3000)]), req([imp()]))
rec("E3 hung 3 s partner: no exception, fill from the fast partner, returns before tmax", err is None and dt < 110 and seat_of(r) == "a", f"{dt:.0f} ms err={err} seat={seat_of(r)}")
r, dt, err = call(Exchange([P("hung", 9.0, 3000)]), req([imp()]))
rec("E3b only a hung partner: no exception, empty response, before tmax", err is None and dt < 110 and r is not None and not r.seatbid, f"{dt:.0f} ms err={err}")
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
rec("E6b per-imp floors: imp 2 (floor 0.9) fills nobody except a at its floor", r is not None and {b.impid: round(b.price, 4) for s in r.seatbid for b in s.bid} == {"1": 0.8, "2": 0.9}, str(r and [(b.impid, b.price) for s in r.seatbid for b in s.bid]))
r, dt, err = call(Exchange([P("my-partner", 1.0, 5), P("x", 0.5, 5)]), req([imp()])); rec("E7 seat = partner name (hyphenated name)", seat_of(r) == "my-partner", str(seat_of(r)))
r, dt, err = call(Exchange([P("alpha", 1.0, 5, bidid="b-1"), P("x", 0.5, 5)]), req([imp()])); rec("E7b seat comes from the partner, not from the bid id", seat_of(r) == "alpha", str(seat_of(r)))
r, dt, err = call(Exchange([P("o", 0.9, 5), P("d", 0.9, 5, deal="D")]), req([imp()])); rec("E8 deal tie via exchange", seat_of(r) == "d")
rr = [seat_of(call(Exchange([P("slowtie", 0.9, 25), P("fasttie", 0.9, 5)]), req([imp()]))[0]) for _ in range(10)]
rec("E9 open tie -> partner that answered first", rr.count("fasttie") == 10, f"{rr.count('fasttie')}/10")
# the same partner objects are reused across requests (the server does this): no state corruption
ex = Exchange([P("a", 1.0, 5), P("b", 0.8, 5)]); a = [round(call(ex, req([imp()]))[0].seatbid[0].bid[0].price, 4) for _ in range(3)]
rec("E10 reused exchange gives the same price every time", a == [0.8, 0.8, 0.8], str(a))
# --- process exit with a forever-hung partner
code = textwrap.dedent('''
import sys, time, os
sys.path.insert(0, os.getcwd())
from rtb.models import BidRequest, Imp
from rtb.exchange import Exchange
from rtb.partners import MockPartner
try:
    r = Exchange([MockPartner("a", 1.0, 5), MockPartner("hung", 9.0, 20000)]).process_request(BidRequest(id="r", imp=[Imp(id="1", bidfloor=0.5)], tmax=100))
    print("done", r is not None, flush=True)
except Exception as e: print("exc", type(e).__name__, flush=True)
''')
t = time.monotonic(); p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60); dt = time.monotonic() - t
rec("E11 process exits promptly with a 20 s partner still running", dt < 3 and "done" in p.stdout, f"{dt:.1f} s {p.stdout.strip()}")
# --- HTTP
from rtb.server import create_server
srv = create_server("127.0.0.1", 0); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
def post(body, raw=False):
    data = body if raw else json.dumps(body).encode()
    t = time.monotonic()
    try:
        resp = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/openrtb2/auction", data, {"Content-Type": "application/json"}), timeout=10); code, b = resp.status, resp.read()
    except urllib.error.HTTPError as e: code, b = e.code, e.read()
    return code, b, (time.monotonic() - t) * 1000
good = {"id": "req-1", "imp": [{"id": "1", "banner": {"w": 300, "h": 250}, "bidfloor": 0.5, "bidfloorcur": "USD"}], "site": {"domain": "example.com"}, "device": {"ua": "x", "ip": "1.2.3.4"}, "tmax": 100}
c, b, dt = post(good); rec("H1 valid request -> 200 within tmax (+15 ms client-side slack, macOS timer/HTTP overhead)", c == 200 and dt < 115, f"{c} {dt:.0f} ms")
if c == 200:
    d = json.loads(b); bd = d["seatbid"][0]["bid"][0]
    rec("H1b response fields (id, seat, bid id/impid/price/adm/nurl, cur)", d.get("id") == "req-1" and d.get("cur") == "USD" and d["seatbid"][0].get("seat") and all(k in bd for k in ("id", "impid", "price", "adm", "nurl")), json.dumps(d)[:200])
    rec("H1c default server: the 3.00 deal partner wins and pays 2.5 (second price 2.50, deal_floor 1.50); partner names are the model's choice", abs(bd["price"] - 2.5) < 1e-9 and bd.get("dealid") == "deal-123", json.dumps(d)[:200])
    rec("H1d the always-late 5.00 partner never wins", abs(bd["price"] - 5.0) > 1e-9 and "slow" not in d["seatbid"][0]["seat"])
c, b, dt = post(dict(good, imp=[dict(good["imp"][0], bidfloor=99.0)])); rec("H2 all below floor -> 204, empty body", c == 204 and b == b"" and dt < 100, f"{c} {len(b)} bytes {dt:.0f} ms")
c, b, dt = post(b"{not json", raw=True); rec("H3 malformed JSON -> 400", c == 400, str(c))
c, b, dt = post({"imp": good["imp"]}); rec("H3b no id -> 400", c == 400, str(c))
c, b, dt = post({"id": "x"}); rec("H3c no imp -> 400", c == 400, str(c))
c, b, dt = post(dict(good, tmax=50)); rec("H4 tmax 50 -> answered within 50 ms", c in (200, 204) and dt < 60, f"{c} {dt:.0f} ms")
c, b, dt = post(dict(good, tmax=25)); rec("H5 tmax 25 (partners 20/30/40 ms): fast1 only, within 25 ms", c in (200, 204) and dt < 40, f"{c} {dt:.0f} ms")
ts = []; res = []
def worker(): res.append(post(good))
for _ in range(4): th = threading.Thread(target=worker); th.start(); ts.append(th)
t0 = time.monotonic(); [th.join() for th in ts]; dt = (time.monotonic() - t0) * 1000
rec("H6 EXTRA (not in spec): four simultaneous requests all answered 200 (not serialized behind the slowest)", all(x[0] == 200 for x in res) and dt < 200, f"{[x[0] for x in res]} {dt:.0f} ms")
print(f"\n{sum(1 for _, ok in R if ok)}/{len(R)} probes pass")
