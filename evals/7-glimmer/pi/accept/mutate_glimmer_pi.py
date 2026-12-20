"""Mutation check for the exchange written by Muse Glimmer 1.5 through Pi (run pi-20261220-131204, round-2 code layout; the same 24 rules as
mutate_glimmer.py, patterns rewritten for this code): copy the worktree's pi-k2-rtb, put one bug
back, run the suite (discover -s tests); a suite that does not gain a failing test cannot guard that rule. Tied to this model's code.
Exit status: 2 if the unmodified code does not pass its own suite (or runs zero tests: for example when the sandbox forbids sockets, which breaks the server tests), 3 if a mutation's search pattern is not found in the code (a skipped mutation would hide a gap), 0 otherwise (survivors are findings, not errors).
Usage: python3.14 mutate_glimmer_pi.py <path to pi-k2-rtb> [python]"""
import shutil, subprocess, sys, os, tempfile
SRC = os.path.abspath(sys.argv[1]); PY = sys.argv[2] if len(sys.argv) > 2 else sys.executable
M = [
 ("M1 non-daemon partner threads (exit hang)", "rtb/exchange.py", "daemon=True", "daemon=False"),
 ("M2 no deadline wait limit (join without timeout)", "rtb/exchange.py", "thread.join(timeout=remaining)", "thread.join()"),
 ("M3 partners called one after another", "rtb/exchange.py", "        for thread in threads:\n            thread.start()\n", "        for thread in threads:\n            thread.start()\n            thread.join()\n"),
 ("M4 late bids accepted (no arrival check)", "rtb/exchange.py", "            if arrival > deadline:\n                continue", "            if False:\n                continue"),
 ("M5 no 10 ms headroom", "rtb/exchange.py", "HEADROOM_MS = 10", "HEADROOM_MS = 0"),
 ("M6 arrival order reversed (later arrivals first)", "rtb/exchange.py", "arrived.sort(key=lambda item: (item[0], item[1]))", "arrived.sort(key=lambda item: (item[0], item[1]), reverse=True)"),
 ("M7 default tmax 1000 instead of 100", "rtb/models.py", "DEFAULT_TMAX_MS = 100", "DEFAULT_TMAX_MS = 1000"),
 ("M8 deadline not shared (each partner gets start+budget at its own start)", "rtb/exchange.py", "bids = partner.fetch_bids(request, deadline)", "bids = partner.fetch_bids(request, self._clock() + (deadline - self._clock()) + 0.0005 * index)"),
 ("A1 floor-first removed", "rtb/auction.py", "        if float(bid.price) < floor:\n            continue\n", ""),
 ("A2 single bid pays its bid, not the floor", "rtb/auction.py", "    else:\n        charge = floor\n", "    else:\n        charge = float(winner.price)\n"),
 ("A3 deal does not beat open on a tie", "rtb/auction.py", "0 if getattr(b, \"dealid\", None) else 1", "1"),
 ("A4 deal_floor ignored", "rtb/auction.py", "charge = max(charge, _deal_floor_for(winner))", "charge = charge"),
 ("A5 deal price not capped at own bid", "rtb/auction.py", "charge = min(charge, float(winner.price))", "charge = charge"),
 ("A6 non-positive price accepted", "rtb/auction.py", "        and float(value) > 0\n", ""),
 ("A7 bid exactly at the floor dropped", "rtb/auction.py", "if float(bid.price) < floor:", "if float(bid.price) <= floor:"),
 ("A8 first-price (pays own bid with 2+ bids)", "rtb/auction.py", "charge = max(floor, float(qualifying[1].price))", "charge = max(floor, float(winner.price))"),
 ("A9 rounding to 2 dp instead of 4", "rtb/auction.py", "return round(charge, 4)", "return round(charge, 2)"),
 ("A10 ${AUCTION_PRICE} not substituted", "rtb/auction.py", "nurl = nurl.replace(AUCTION_PRICE_TOKEN, str(clearing))", "nurl = nurl"),
 ("A11 response price is the bid, not the clearing price", "rtb/auction.py", "dataclasses.replace(winner, price=clearing, nurl=nurl)", "dataclasses.replace(winner, nurl=nurl)"),
 ("A12 ties go to the later bid", "rtb/auction.py", "    qualifying.sort(key=", "    qualifying.reverse()\n    qualifying.sort(key="),
 ("A13 bool/non-number price accepted", "rtb/auction.py", "        and not isinstance(value, bool)\n        and math.isfinite", "        and math.isfinite"),
 ("S1 no-fill answers 200 instead of 204", "rtb/server.py", "self.send_response(204)", "self.send_response(200)"),
 ("S2 malformed JSON answers 500 instead of 400", "rtb/server.py", '_send_json(400, {"error": "malformed JSON"})', '_send_json(500, {"error": "malformed JSON"})'),
 ("S3 request without id/imp accepted (400 -> 200 path)", "rtb/server.py", "        except ValueError as exc:\n            self._send_json(400, {\"error\": str(exc)})", "        except ValueError as exc:\n            self._send_json(200, {\"error\": str(exc)})"),
]
def run(d):
    try:
        p = subprocess.run([PY, "-m", "unittest"], cwd=d, capture_output=True, text=True, timeout=90)
        import re; m = re.search(r"^Ran (\d+) tests?", p.stderr, re.M)
        return p.returncode, frozenset(l.split(" ", 1)[1].strip() for l in p.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))), int(m.group(1)) if m else 0
    except subprocess.TimeoutExpired: return 124, frozenset(["TIMEOUT/hang"]), 0
base = tempfile.mkdtemp(); d0 = os.path.join(base, "base"); shutil.copytree(SRC, d0, ignore=shutil.ignore_patterns("__pycache__")); rc0, B0, n0 = run(d0); print("baseline: exit", rc0, "tests run", n0, "failing", sorted(B0))
if rc0 != 0 or n0 == 0: print("ABORT: the unmodified code must pass its own suite (and run at least one test) before mutations mean anything"); shutil.rmtree(base, ignore_errors=True); sys.exit(2)
ran = caught = 0; surv = []; missing = []
for name, f, a, b in M:
    d = os.path.join(base, "m"); shutil.rmtree(d, ignore_errors=True); shutil.copytree(SRC, d, ignore=shutil.ignore_patterns("__pycache__"))
    s = open(os.path.join(d, f)).read()
    if isinstance(a, list):   # alternatives: the same change for each layout the code has had
        i = next((k for k, x in enumerate(a) if x in s), None)
        if i is None: print(f"MISSING {name}: none of its search patterns is in {f}"); missing.append(name); continue
        a, b = a[i], b[i]
    if a not in s: print(f"MISSING {name}: pattern not found in {f}"); missing.append(name); continue
    open(os.path.join(d, f), "w").write(s.replace(a, b, 1)); rc, names, _n = run(d); new = sorted(names - B0); ran += 1; caught += bool(new)
    if not new: surv.append(name)
    print(f"{'CAUGHT  ' if new else 'SURVIVED'} {name}  (new failing: {', '.join(n.split()[0] for n in new)[:90] or 'none'})")
print(f"{caught} caught of {ran} run ({len(M)} defined); survivors: {surv}; missing patterns: {missing}"); shutil.rmtree(base, ignore_errors=True); sys.exit(3 if missing else 0)
