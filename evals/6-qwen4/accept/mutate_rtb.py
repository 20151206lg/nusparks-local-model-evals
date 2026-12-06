"""Mutation check for the exchange written by Qwen4-35B-A3B (round-2 code layout): copy the worktree's pi-k2-rtb, put one bug back, run the suite
(discover -s tests); a suite that does not gain a failing test cannot guard that rule. Tied to this model's code; adapt for another model.
Usage: python3 mutate_rtb.py <path to pi-k2-rtb> [python]"""
import shutil, subprocess, sys, os, tempfile
SRC = os.path.abspath(sys.argv[1]); PY = sys.argv[2] if len(sys.argv) > 2 else sys.executable
M = [
 ("M1 non-daemon partner threads (exit hang)", "rtb/exchange.py", "t.daemon = True", "t.daemon = False"),
 ("M2 no deadline wait limit (join without timeout)", "rtb/exchange.py", "t.join(timeout=remaining)", "t.join()"),
 ("M3 partners called one after another (join right after start)", "rtb/exchange.py", "            t.start()\n", "            t.start()\n            t.join()\n"),
 ("M4 late bids accepted (arrival time not compared with the deadline)", "rtb/exchange.py", "and c.arrived_at < deadline", "and True"),
 ("M5 no 10 ms headroom (partners get the full tmax)", "rtb/exchange.py", "budget_ms = max(0, request.tmax - self.headroom_ms)", "budget_ms = max(0, request.tmax)"),
 ("M6 arrival order ignored in ties", "rtb/exchange.py", "on_time.sort(key=lambda c: c.arrived_at)", "on_time.sort(key=lambda c: 0)"),
 ("M7 seat is a constant", "rtb/exchange.py", "return entry.seat or entry.bid.seat", 'return "seat"'),
 ("M8 ${AUCTION_PRICE} not substituted", "rtb/exchange.py", "winner.nurl = substitute_auction_price(winner.nurl, clearing_price)", "pass"),
 ("M9 response price is the bid, not the clearing price", "rtb/exchange.py", "price=clearing_price,", "price=winner.price,"),
 ("M10 partner exception breaks the request", "rtb/exchange.py", "bids = partner.get_bids(imp_list, deadline) or []\n        except Exception:\n            return", "bids = partner.get_bids(imp_list, deadline) or []\n        except Exception:\n            raise SystemExit"),
 ("A1 floor-first removed", "rtb/auction.py", "if bid.price < imp.bidfloor:", "if False:"),
 ("A2 single bid pays its bid, not the floor", "rtb/auction.py", "        clearing_price = imp.bidfloor\n    else:", "        clearing_price = valid_bids[0].price\n    else:"),
 ("A3 deal does not beat open on a tie", "rtb/auction.py", "return (-bid.price, not is_deal)", "return (-bid.price, 0)"),
 ("A4 deal_floor ignored", "rtb/auction.py", "clearing_price = max(clearing_price, winner.deal_floor)", "pass"),
 ("A5 deal price not capped at own bid", "rtb/auction.py", "clearing_price = min(clearing_price, winner.price)", "pass"),
 ("A6 non-positive price accepted", "rtb/auction.py", "if bid.price <= 0:", "if False:"),
 ("A7 unknown impid accepted", "rtb/auction.py", "if bid.impid != imp.id:", "if False:"),
 ("A8 first-price (pays own bid with 2+ bids)", "rtb/auction.py", "second_price = valid_bids[1].price", "second_price = valid_bids[0].price"),
 ("A9 floor not used as lower bound with 2+ bids", "rtb/auction.py", "clearing_price = max(imp.bidfloor, second_price)", "clearing_price = second_price"),
 ("A10 rounding to 2 dp instead of 4", "rtb/auction.py", "clearing_price = round(clearing_price, 4)", "clearing_price = round(clearing_price, 2)"),
 ("S1 no-fill answers 200 instead of 204", "rtb/server.py", "self.send_response(204)", "self.send_response(200)"),
 ("S2 missing id accepted", "rtb/server.py", 'if "id" not in data or not data["id"]:', "if False:"),
 ("S3 missing imp accepted", "rtb/server.py", 'if "imp" not in data or not data["imp"]:', "if False:"),
]
def run(d):
    try:
        p = subprocess.run([PY, "-m", "unittest", "discover", "-s", "tests"], cwd=d, capture_output=True, text=True, timeout=90)
        return p.returncode, frozenset(l.split(" ", 1)[1].strip() for l in p.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:")))
    except subprocess.TimeoutExpired: return 124, frozenset(["TIMEOUT/hang"])
base = tempfile.mkdtemp(); d0 = os.path.join(base, "base"); shutil.copytree(SRC, d0, ignore=shutil.ignore_patterns("__pycache__")); B0 = run(d0)[1]; print("baseline failing tests:", sorted(B0))
ran = caught = 0; surv = []
for name, f, a, b in M:
    d = os.path.join(base, "m"); shutil.rmtree(d, ignore_errors=True); shutil.copytree(SRC, d, ignore=shutil.ignore_patterns("__pycache__"))
    s = open(os.path.join(d, f)).read()
    if a not in s: print(f"SKIP {name}: pattern not found"); continue
    open(os.path.join(d, f), "w").write(s.replace(a, b, 1)); rc, names = run(d); new = sorted(names - B0); ran += 1; caught += bool(new)
    if not new: surv.append(name)
    print(f"{'CAUGHT  ' if new else 'SURVIVED'} {name}  (new failing: {', '.join(n.split()[0] for n in new)[:90] or 'none'})")
print(f"{caught} caught of {ran} run; survivors: {surv}"); shutil.rmtree(base, ignore_errors=True)
