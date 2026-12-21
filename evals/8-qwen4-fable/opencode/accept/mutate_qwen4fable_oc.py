"""ADAPTER COPY for the OpenCode run (its own code layout; same 23 rules). Mutation check for the exchange written by the Qwen4 Fable-5 distill (round-2 code layout): copy the worktree's pi-k2-rtb, put one bug
back, run the suite (discover -s tests); a suite that does not gain a failing test cannot guard that rule. Tied to this model's code.
Usage: python3.14 mutate_qwen4fable.py <path to pi-k2-rtb> [python]"""
import shutil, subprocess, sys, os, tempfile
SRC = os.path.abspath(sys.argv[1]); PY = sys.argv[2] if len(sys.argv) > 2 else sys.executable
M = [
 ("M1 non-daemon partner threads (exit hang)", "rtb/exchange.py", "daemon=True", "daemon=False"),
 ("M2 no deadline wait limit (acquire without timeout)", "rtb/exchange.py", "all_arrived.acquire(timeout=remaining)", "all_arrived.acquire()"),
 ("M3 partners called one after another (join right after start)", "rtb/exchange.py", "    for t in threads:\n            t.start()\n", "    for t in threads:\n            t.start()\n            t.join()\n"),
 ("M4 late bids accepted (no arrival check)", "rtb/exchange.py", "            if arrived > deadline:\n                continue\n", ""),
 ("M5 no 10 ms headroom", "rtb/exchange.py", "max(0, tmax - 10)", "max(0, tmax - 0)"),
 ("M6 arrival order reversed in ties (later arrivals first)", "rtb/exchange.py", "for arrived, _, seat, bids in snapshot:", "for arrived, _, seat, bids in reversed(snapshot):"),
 ("M7 seat is a constant", "rtb/exchange.py", "SeatBid(seat=winner.seat, bids=[winner])", 'SeatBid(seat="seat", bids=[winner])'),
 ("M8 ${AUCTION_PRICE} not substituted", "rtb/auction.py", 'nurl=winner.nurl.replace("${AUCTION_PRICE}", str(price)),', "nurl=winner.nurl,"),
 ("M9 response price is the bid, not the clearing price", "rtb/auction.py", "        price=price,\n", "        price=winner.price,\n"),
 ("M10 every imp's auction sees all bids", "rtb/exchange.py", "bids_by_imp.get(imp.id, [])", "[x for l in bids_by_imp.values() for x in l]"),
 ("M11 default tmax 1000 instead of 100", "rtb/models.py", 'int(obj.get("tmax", 100) or 100)', 'int(obj.get("tmax", 1000) or 1000)'),
 ("M12 bids for an unknown impid accepted by the exchange", "rtb/exchange.py", "if b.impid not in imps:", "if False:"),
 ("A1 floor-first removed", "rtb/auction.py", "and b.price >= floor", "and True"),
 ("A2 single bid pays its bid, not the floor", "rtb/auction.py", "    else:\n        price = floor", "    else:\n        price = eligible[0].price"),
 ("A3 deal does not beat open on a tie", "rtb/auction.py", "0 if b.dealid is not None else 1", "1"),
 ("A4 deal_floor ignored", "rtb/auction.py", "price = min(max(price, winner.deal_floor), winner.price)", "price = min(price, winner.price)"),
 ("A5 deal price not capped at own bid", "rtb/auction.py", "price = min(max(price, winner.deal_floor), winner.price)", "price = max(price, winner.deal_floor)"),
 ("A6 non-positive price accepted", "rtb/auction.py", "and p > 0", "and True"),
 ("A7 bid exactly at the floor dropped", "rtb/auction.py", "and b.price >= floor", "and b.price > floor"),
 ("A8 first-price (pays own bid with 2+ bids)", "rtb/auction.py", "price = max(floor, eligible[1].price)", "price = max(floor, eligible[0].price)"),
 ("A10 rounding to 2 dp instead of 4", "rtb/auction.py", "round(price, 4)", "round(price, 2)"),
 ("S1 no-fill answers 200 instead of 204", "rtb/server.py", "self._send_empty(204)", "self._send_empty(200)"),
 ("S2 malformed JSON answers 200 instead of 400", "rtb/server.py", "self._send_empty(400)", "self._send_empty(200)"),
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
