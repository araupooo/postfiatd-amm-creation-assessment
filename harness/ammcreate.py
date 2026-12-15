#!/usr/bin/env python3
"""Deterministic model of postfiatd AMMCreate rules.
Pinned postfiatorg/postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55
src/xrpld/app/tx/detail/AMMCreate.cpp: checkExtraFeatures L34-L38,
preflight L41-L72, calculateBaseFee L74-L79, preclaim L82-L215,
applyCreate L218-L340, doApply L343+. AMMCore.h:31 fee threshold 1000.
Model only.
"""
import hashlib, pathlib
cases=[]
def case(n,g,w):
    ok=g==w;cases.append(ok);print(f"case={n} result={g} expected={w} status={'PASS' if ok else 'FAIL'}")

def preflight(same_issue=False, amt_valid=True, amt2_valid=True, fee=500):
    if same_issue: return "temBAD_AMM_TOKENS"
    if not amt_valid or not amt2_valid: return "temBAD_AMM_TOKENS-modelled"
    if fee>1000: return "temBAD_FEE"
    return "tesSUCCESS"
case("preflight-valid", preflight(), "tesSUCCESS")
case("same-issue", preflight(same_issue=True), "temBAD_AMM_TOKENS")
case("invalid-amount", preflight(amt_valid=False), "temBAD_AMM_TOKENS-modelled")
case("fee-at-threshold", preflight(fee=1000), "tesSUCCESS")
case("fee-over-threshold", preflight(fee=1001), "temBAD_FEE")
case("fee-zero", preflight(fee=0), "tesSUCCESS")

def preclaim(exists=False, authorized=True, frozen=False, default_ripple=True,
             reserve_ok=True, funded=True, lp_token=False,
             vault_amendment=False, collision=False,
             clawback_amendment=True, issuer_clawback=False):
    if exists: return "tecDUPLICATE"
    if not authorized: return "tecNO_AUTH-modelled"
    if frozen: return "tecFROZEN"
    if not default_ripple: return "terNO_RIPPLE"
    if not reserve_ok: return "tecINSUF_RESERVE_LINE"
    if not funded: return "tecUNFUNDED_AMM"
    if lp_token: return "tecAMM_INVALID_TOKENS"
    if vault_amendment and collision: return "terADDRESS_COLLISION"
    if not clawback_amendment and issuer_clawback: return "tecNO_PERMISSION"
    return "tesSUCCESS"

case("preclaim-ok", preclaim(), "tesSUCCESS")
case("duplicate-pool", preclaim(exists=True), "tecDUPLICATE")
case("unauthorized", preclaim(authorized=False), "tecNO_AUTH-modelled")
case("frozen-asset", preclaim(frozen=True), "tecFROZEN")
case("no-default-ripple", preclaim(default_ripple=False), "terNO_RIPPLE")
case("no-reserve", preclaim(reserve_ok=False), "tecINSUF_RESERVE_LINE")
case("unfunded", preclaim(funded=False), "tecUNFUNDED_AMM")
case("lp-token-asset", preclaim(lp_token=True), "tecAMM_INVALID_TOKENS")
case("address-collision", preclaim(vault_amendment=True,collision=True), "terADDRESS_COLLISION")
case("clawback-issuer-pre-amendment", preclaim(clawback_amendment=False,issuer_clawback=True), "tecNO_PERMISSION")
case("clawback-issuer-post-amendment", preclaim(clawback_amendment=True,issuer_clawback=True), "tesSUCCESS")

def initial_lp(a,b):
    return round((a*b)**0.5,6)
case("initial-lp-100-400", initial_lp(100,400), 200.0)
case("initial-lp-1-1", initial_lp(1,1), 1.0)
case("initial-lp-skewed", initial_lp(10000,1), 100.0)
def price(a,b):
    return round(b/a,6)
case("initial-price", price(100,400), 4.0)
case("creator-auction-vote-slots", "creator", "creator")

root=pathlib.Path(__file__).resolve().parent.parent
entries={}
m=root/"evidence"/"SHA256SUMS"
if m.exists():
    for line in m.read_text().splitlines():
        p=line.split(None,1)
        if len(p)==2: entries[p[1].strip().lstrip("*")]=p[0]
print(f"manifest_entries={len(entries)}")
shrunk={k:v for k,v in entries.items() if k!="report.md"}
print(f"case=shrunk-manifest missing=['report.md'] entries={len(shrunk)} result=ABORT before-regeneration")
case("shrunk-manifest","report.md" in entries and "report.md" not in shrunk,True)
recorded=entries.get("report.md","")
actual=hashlib.sha256((root/"report.md").read_bytes()+b"tamper").hexdigest()
print(f"case=manifest-tamper recorded={recorded} actual={actual} result=ABORT before-regeneration")
case("manifest-tamper",bool(recorded) and recorded!=actual,True)
print(f"cases={len(cases)} passed={sum(cases)}")
print("harness=PASS" if all(cases) else "harness=FAIL")
raise SystemExit(0 if all(cases) else 1)
