"""ADAPTER COPY of probe_qwen4fable.py for the OpenCode run, whose API names differ (Exchange(partners).handle(request), partner.bids(request) -> list[Bid], create_server(partners, host, port)); the checks are the same.
Direct probes of the Qwen4 Fable-5 distill's RTB exchange (API: process_request(BidRequest, partners) -> BidResponse | None,
partner.call(imp) -> Bid | None, run_auction(bids, floor) -> Bid | None (price = clearing price), rtb.server.AuctionHandler.partners
on a ThreadingHTTPServer). Same rule set as the Qwen4 and Glimmer probes. Usage: cd <worktree or copy>/pi-k2-rtb && python3.14 <this file>.
Latencies within ~5 ms of the 90 ms deadline are unreliable on macOS, so 60/95/97/105 are used."""
import sys, time, threading, subprocess, textwrap, os, json, urllib.request, urllib.error
sys.path.insert(0, os.getcwd())
from rtb.models import BidRequest, Imp, Bid
import rtb.exchange as _ex
def process_request(rq, partners, **kw): return _ex.Exchange(partners, **kw).handle(rq)
from rtb.partners import MockPartner
from rtb.auction import run_auction
R = []
def rec(name, ok, detail=""): R.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name + (("  - " + detail) if detail else ""), flush=True)
import dataclasses
_IMPF = "imps" if "imps" in {f.name for f in dataclasses.fields(BidRequest)} else "imp"   # round 1 named it imps, round 2 imp
def req(imps, tmax=100): return BidRequest(**{"id": "r", _IMPF: imps, "tmax": tmax})
def imp(i="1", floor=0.5): return Imp(id=i, bidfloor=floor)
def bid(name, price, impid="1", deal=None, dfloor=0.0, nurl="https://x/${AUCTION_PRICE}"): return Bid(id=name + "-bid-" + impid, impid=impid, seat=name, price=price, adm="a", nurl=nurl, dealid=deal, deal_floor=dfloor)
def seat_of(r): return r.seatbid[0].seat if r is not None and r.seatbid else None
def call(partners, rq, **kw):
    t = time.monotonic()
    try: r = process_request(rq, partners, **kw); err = None
    except Exception as e: r = None; err = type(e).__name__ + ": " + str(e)[:60]
    return r, (time.monotonic() - t) * 1000, err
def win(w): return (w.seat, w.price) if w else None
# --- auction rules (pure)
w = run_auction([bid("a", 1.0), bid("b", 0.8), bid("c", 0.6)], 0.5); rec("A1 3 bids: highest wins, pays second", w and w.seat == "a" and abs(w.price - 0.8) < 1e-9, str(win(w)))
w = run_auction([bid("a", 1.0)], 0.5); rec("A2 single bid pays the floor", w and abs(w.price - 0.5) < 1e-9, str(win(w)))
w = run_auction([bid("a", 1.0), bid("b", 0.6)], 0.7); rec("A3 below-floor bid does not set second price", w and abs(w.price - 0.7) < 1e-9, str(win(w)))
w = run_auction([bid("a", 0.9), bid("d", 0.9, deal="D")], 0.5); rec("A4 tie: deal beats open", w and w.seat == "d")
w = run_auction([bid("d", 1.0, deal="D", dfloor=0.95), bid("b", 0.6)], 0.5); rec("A5 deal charged >= deal_floor", w and abs(w.price - 0.95) < 1e-9, str(win(w)))
w = run_auction([bid("d", 0.9, deal="D", dfloor=2.0), bid("b", 0.6)], 0.5); rec("A6 deal_floor capped at own bid", w and abs(w.price - 0.9) < 1e-9, str(win(w)))
w = run_auction([bid("a", 0.9), bid("b", 0.9)], 0.5); rec("A7 open tie: earlier in list wins", w and w.seat == "a")
w = run_auction([bid("a", 0.0), bid("b", -1.0)], 0.0); rec("A8 non-positive price ignored (floor 0)", w is None, str(win(w)))
w = run_auction([bid("a", 0.123456), bid("b", 0.1234561)], 0.0); rec("A10 rounded to 4 dp", w and w.price == round(w.price, 4), str(win(w)))
w = run_auction([bid("a", 1.0, nurl="https://x/${AUCTION_PRICE}"), bid("b", 0.8)], 0.5); rec("A11 ${AUCTION_PRICE} replaced in nurl", w and w.nurl == "https://x/0.8", str(w and w.nurl))
b = bid("a", 1.0); before = (b.price, b.nurl); run_auction([b, bid("b", 0.8)], 0.5); rec("A12 partner's bid not mutated", (b.price, b.nurl) == before)
# --- exchange behaviour
def _imps(request): return getattr(request, _IMPF)
class P:
    def __init__(s, name, price, lat, fail=False, deal=None, dfloor=0.0): s.name, s.price, s.lat, s.fail, s.deal, s.dfloor = name, price, lat, fail, deal, dfloor
    def bids(s, request):
        time.sleep(s.lat / 1000.0)
        if s.fail: raise RuntimeError("x")
        return [Bid(id="id-" + imp.id, impid=imp.id, seat=s.name, price=s.price, adm="a", nurl="https://x/${AUCTION_PRICE}", dealid=s.deal, deal_floor=s.dfloor) for imp in _imps(request)]
r, dt, err = call([P("a", 1.0, 30), P("b", 0.8, 30), P("c", 0.6, 30)], req([imp()]))
rec("E1 partners concurrent (3 x 30 ms)", err is None and dt < 60, f"{dt:.0f} ms {err or ''}")
rec("E2 response price is the clearing price", r is not None and abs(r.seatbid[0].bids[0].price - 0.8) < 1e-9, str(r and r.seatbid[0].bids[0].price) + " " + str(err or ""))
rec("E2b ${AUCTION_PRICE} replaced in nurl", r is not None and r.seatbid[0].bids[0].nurl.endswith("/0.8"), str(r and r.seatbid[0].bids[0].nurl))
r, dt, err = call([P("a", 1.0, 10), P("hung", 9.0, 3000)], req([imp()]))
rec("E3 hung 3 s partner: no exception, fill from the fast partner, returns before tmax", err is None and dt < 110 and seat_of(r) == "a", f"{dt:.0f} ms err={err} seat={seat_of(r)}")
r, dt, err = call([P("hung", 9.0, 3000)], req([imp()]))
rec("E3b only a hung partner: no exception, no fill, before tmax", err is None and dt < 110 and r is None, f"{dt:.0f} ms err={err}")
for lat in (60, 95, 97, 105):
    acc = 0; errs = 0
    for _ in range(30):
        r, dt, err = call([P("a", 0.6, 5), P("late", 1.0, lat)], req([imp()]))
        errs += err is not None
        if seat_of(r) == "late": acc += 1
    exp_late = lat > 90
    rec(f"E4 partner at {lat} ms (deadline 90) {'rejected' if exp_late else 'accepted'}", errs == 0 and ((acc == 0) if exp_late else (acc == 30)), f"late-winner {acc}/30, exceptions {errs}")
r, dt, err = call([P("a", 1.0, 5), P("boom", 9.0, 0, fail=True)], req([imp()])); rec("E5 raising partner = no-bid", err is None and seat_of(r) == "a", err or "")
r, dt, err = call([P("a", 1.0, 40), P("b", 0.8, 40)], req([imp("1"), imp("2"), imp("3")]))
rec("E6 multi-imp: 3 independent auctions", r is not None and sorted(b.impid for s in r.seatbid for b in s.bids) == ["1", "2", "3"], err or "")
r, dt, err = call([P("a", 1.0, 5), P("b", 0.8, 5)], req([imp("1", 0.5), imp("2", 0.9)]))
rec("E6b per-imp floors: imp 1 pays 0.8, imp 2 (floor 0.9) pays 0.9", r is not None and {b.impid: round(b.price, 4) for s in r.seatbid for b in s.bids} == {"1": 0.8, "2": 0.9}, str(r and [(b.impid, b.price) for s in r.seatbid for b in s.bids]) + " " + str(err or ""))
r, dt, err = call([P("my-partner", 1.0, 5), P("x", 0.5, 5)], req([imp()])); rec("E7 seat = partner name (hyphenated name)", seat_of(r) == "my-partner", str(seat_of(r)))
r, dt, err = call([P("o", 0.9, 5), P("d", 0.9, 5, deal="D")], req([imp()])); rec("E8 deal tie via exchange", seat_of(r) == "d")
rr = [seat_of(call([P("slowtie", 0.9, 25), P("fasttie", 0.9, 5)], req([imp()]))[0]) for _ in range(10)]
rec("E9 open tie -> partner that answered first (listed second, answers first)", rr.count("fasttie") == 10, f"{rr.count('fasttie')}/10")
ps = [P("a", 1.0, 5), P("b", 0.8, 5)]; a = [round(call(ps, req([imp()]))[0].seatbid[0].bids[0].price, 4) if call(ps, req([imp()]))[0] else None for _ in range(3)]
rec("E10 reused partners give the same price every time", a == [0.8, 0.8, 0.8], str(a))
class Rogue:
    name = "rogue"
    def bids(s, request): return [Bid(id="r1", impid="nope", seat="rogue", price=9.9, adm="a", nurl="n")]
r, dt, err = call([Rogue(), P("a", 1.0, 5)], req([imp()])); rec("E12 partner bid for an unknown impid is ignored", err is None and seat_of(r) == "a", str(seat_of(r)) + " " + str(err or ""))
class Junk:
    name = "junk"
    def bids(s, request): return [Bid(id="j1", impid="1", seat="junk", price="abc", adm="a", nurl="n")]
r, dt, err = call([Junk(), P("a", 1.0, 5)], req([imp()])); rec("E13 non-numeric price is ignored without breaking the request", err is None and seat_of(r) == "a", f"{err} {seat_of(r)}")
r, dt, err = call([P("a", 0.6, 5), P("mid", 1.0, 150)], req([imp()], tmax=200)); rec("E14 tmax 200: a 150 ms partner is on time (deadline 190)", err is None and seat_of(r) == "mid", f"seat={seat_of(r)} {dt:.0f} ms {err or ''}")
r, dt, err = call([MockPartner("m1", 1.0, 5), MockPartner("m2", 0.8, 5, deal_id="D1", deal_floor=0.9)], req([imp()])); rec("E15 shipped MockPartner works through the exchange", err is None and r is not None, str(err or seat_of(r)))
# --- process exit with a forever-hung partner
code = textwrap.dedent('''
import sys, time, os
sys.path.insert(0, os.getcwd())
from rtb.exchange import Exchange
from rtb.models import BidRequest, Imp, Bid
class H:
    name = "h"
    def bids(s, request): time.sleep(20)
t = time.monotonic()
r = Exchange([H()]).handle(BidRequest(**{"id": "r", "imp" if hasattr(BidRequest, "imp") or "imp" in BidRequest.__dataclass_fields__ else "imps": [Imp(id="1", bidfloor=0.5)], "tmax": 100}))
print("handled", round((time.monotonic() - t) * 1000))
''')
t = time.monotonic(); p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60); dt = time.monotonic() - t
rec("X1 process with a hung partner exits promptly (< 3 s)", dt < 3 and p.returncode == 0, f"{dt:.1f} s rc={p.returncode} {p.stdout.strip()} {p.stderr.strip()[-120:]}")
# --- HTTP
from http.server import ThreadingHTTPServer
from rtb.server import create_server
def start(partners):
    srv = create_server(partners, "127.0.0.1", 0); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/openrtb2/auction"
def post(url, body, ct="application/json"):
    rq = urllib.request.Request(url, data=body if isinstance(body, bytes) else json.dumps(body).encode(), method="POST"); rq.add_header("Content-Type", ct)
    t = time.monotonic()
    try:
        with urllib.request.urlopen(rq, timeout=10) as r: return r.status, r.read(), (time.monotonic() - t) * 1000
    except urllib.error.HTTPError as e: return e.code, e.read(), (time.monotonic() - t) * 1000
    except Exception as e: return type(e).__name__, b"", (time.monotonic() - t) * 1000
body = {"id": "q1", "imp": [{"id": "1", "banner": {"w": 300, "h": 250}, "bidfloor": 0.5, "bidfloorcur": "USD"}], "site": {"domain": "e.com"}, "device": {"ip": "1.2.3.4"}, "tmax": 100}
srv, url = start([P("a", 1.0, 5), P("b", 0.8, 10), P("hung", 9.0, 3000)])
s, b, dt = post(url, body)
try: d = json.loads(b) if s == 200 else {}
except Exception: d = {}
bid0 = (d.get("seatbid") or [{}])[0].get("bid", [{}])[0] if d.get("seatbid") else {}
rec("H1 200 JSON, winner a pays 0.8, nurl substituted, back before tmax (+15 ms HTTP)", s == 200 and d.get("seatbid") and bid0.get("price") == 0.8 and str(bid0.get("nurl", "")).endswith("/0.8") and dt < 115, f"status={s} {dt:.0f} ms {b[:100]!r}")
s, b, dt = post(url, {**body, "tmax": None}); rec("H1b tmax null/absent -> default 100", s == 200, f"status={s}")
b2 = dict(body); b2.pop("tmax"); s, b, dt = post(url, b2); rec("H1c no tmax: 200 and fast", s == 200 and dt < 115, f"status={s} {dt:.0f} ms")
s, b, dt = post(url, b"{nope"); rec("H2 malformed JSON -> 400", s == 400, str(s))
s, b, dt = post(url, {"imp": body["imp"]}); rec("H3 missing id -> 400", s == 400, str(s))
s, b, dt = post(url, {"id": "x"}); rec("H4 missing imp -> 400", s == 400, str(s))
s, b, dt = post(url, {"id": "x", "imp": []}); rec("H4b empty imp list -> 400", s == 400, str(s))
s, b, dt = post(url, [1, 2]); rec("H4c JSON array body -> 400", s == 400, str(s))
s, b, dt = post(url, {"id": "x", "imp": [{"id": "1", "bidfloor": 50.0}]}); rec("H5 all bids below floor -> 204 with empty body", s == 204 and b == b"", f"{s} {b[:30]!r}")
s, b, dt = post(url, {"id": "x", "imp": ["junk"]}); rec("H6 junk imp entries -> 400, not a dropped connection", s == 400, str(s))
s, b, dt = post(url.replace("/openrtb2/auction", "/nope"), body); rec("H7 other path -> 404", s == 404, str(s))
srv.shutdown(); srv.server_close()
print(f"\n{sum(ok for _, ok in R)}/{len(R)} passed"); print("FAILED: " + ", ".join(n.split()[0] for n, ok in R if not ok) if not all(ok for _, ok in R) else "")
