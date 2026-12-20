"""Mutation check for the exchange written by Muse Glimmer 1.5 (Kilo run, round-1 code layout): copy the worktree's pi-k2-rtb, put one bug
back, run the suite (discover -s tests); a suite that does not gain a failing test cannot guard that rule. Tied to this model's code.
Usage: python3.14 mutate_glimmer.py <path to pi-k2-rtb> [python]"""
import shutil, subprocess, sys, os, tempfile
SRC = os.path.abspath(sys.argv[1]); PY = sys.argv[2] if len(sys.argv) > 2 else sys.executable
M = [
 ("M1 non-daemon partner threads (exit hang)", "rtb/exchange.py", "daemon=True", "daemon=False"),
 ("M2 no deadline wait limit (join without timeout)", "rtb/exchange.py", "thread.join(timeout=remaining)", "thread.join()"),
 ("M3 partners called one after another", "rtb/exchange.py", "        for thread in threads:\n            thread.start()\n", "        for thread in threads:\n            thread.start()\n            thread.join()\n"),
 ("M4 late bids accepted (no arrival check)", "rtb/exchange.py", "if time.monotonic() > deadline or not isinstance(result, list):", "if not isinstance(result, list):"),
 ("M5 no 10 ms headroom", "rtb/exchange.py", "HEADROOM_MS = 10", "HEADROOM_MS = 0"),
 ("M6 arrival order reversed (later arrivals first)", "rtb/exchange.py", "collected.extend(b for b in result if isinstance(b, Bid))", "collected[:0] = [b for b in result if isinstance(b, Bid)]"),
 ("M7 default tmax 1000 instead of 100", "rtb/exchange.py", "DEFAULT_TMAX_MS = 100", "DEFAULT_TMAX_MS = 1000"),
 ("M8 deadline not shared (each partner gets start+budget at its own start)", "rtb/exchange.py", "partner.fetch_bids(request, deadline)", "partner.fetch_bids(request, time.monotonic() + budget_ms / 1000.0)"),
 ("A1 floor-first removed", "rtb/auction.py", " or bid.price < imp.bidfloor:", ":"),
 ("A2 single bid pays its bid, not the floor", "rtb/auction.py", "    else:\n        clearing = floor\n", "    else:\n        clearing = winner.price\n"),
 ("A3 deal does not beat open on a tie", "rtb/auction.py", "0 if b.dealid else 1", "1"),
 ("A4 deal_floor ignored", "rtb/auction.py", "clearing = max(clearing, winner.deal_floor)", "clearing = clearing"),
 ("A5 deal price not capped at own bid", "rtb/auction.py", "clearing = min(clearing, winner.price)", "clearing = clearing"),
 ("A6 non-positive price accepted", "rtb/auction.py", "math.isfinite(price) and price > 0", "math.isfinite(price)"),
 ("A7 bid exactly at the floor dropped", "rtb/auction.py", "bid.price < imp.bidfloor", "bid.price <= imp.bidfloor"),
 ("A8 first-price (pays own bid with 2+ bids)", "rtb/auction.py", "clearing = max(floor, second_price)", "clearing = max(floor, winner.price)"),
 ("A9 rounding to 2 dp instead of 4", "rtb/auction.py", "round(float(clearing), 4)", "round(float(clearing), 2)"),
 ("A10 ${AUCTION_PRICE} not substituted", "rtb/auction.py", 'nurl = nurl.replace("${AUCTION_PRICE}", str(clearing))', "nurl = nurl"),
 ("A11 response price is the bid, not the clearing price", "rtb/auction.py", "replace(winner, price=clearing, nurl=nurl)", "replace(winner, nurl=nurl)"),
 ("A12 ties go to the later bid", "rtb/auction.py", "ranked = sorted(\n            candidates,", "ranked = sorted(\n            reversed(candidates),"),
 ("A13 bool/non-number price accepted", "rtb/auction.py", "if isinstance(price, bool) or not isinstance(price, (int, float)):\n        return False", "if False:\n        return False"),
 ("S1 no-fill answers 200 instead of 204", "rtb/server.py", "self.send_response(204)", "self.send_response(200)"),
 ("S2 malformed JSON answers 500 instead of 400", "rtb/server.py", '_send_json(400, {"error": "malformed JSON"})', '_send_json(500, {"error": "malformed JSON"})'),
 ("S3 request without id/imp accepted (400 -> 200 path)", "rtb/server.py", "except ValueError as exc:\n                self._send_json(400, {\"error\": str(exc)})", "except ValueError as exc:\n                self._send_json(200, {\"error\": str(exc)})"),
]
def run(d):
    try:
        p = subprocess.run([PY, "-m", "unittest"], cwd=d, capture_output=True, text=True, timeout=90)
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
