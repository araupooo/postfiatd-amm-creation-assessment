# Postfiatd AMM creation safety assessment

Pinned upstream: postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line citations are at this commit, verified in a local checkout of the pinned commit.

Labels: [source-derived] = read directly from pinned source; [modelled] = deterministic harness model of that source, not a live node run; [unsupported] = not established by this pack.

## Source inventory [source-derived]
- `include/xrpl/protocol/AMMCore.h#L31` TRADING_FEE_THRESHOLD=1000.
- `src/xrpld/app/tx/detail/AMMCreate.cpp#L34-L38` checkExtraFeatures requires ammEnabled.
- `AMMCreate.cpp#L41-L72` preflight: same issue temBAD_AMM_TOKENS; invalid amounts rejected; TradingFee over threshold temBAD_FEE.
- `AMMCreate.cpp#L74-L79` base fee is one owner reserve.
- `AMMCreate.cpp#L82-L215` preclaim: existing pool tecDUPLICATE; requireAuth both assets; frozen tecFROZEN; issuer without DefaultRipple terNO_RIPPLE; LP trustline reserve tecINSUF_RESERVE_LINE; insufficient funds tecUNFUNDED_AMM (issuer exempt for own asset); LP-token asset tecAMM_INVALID_TOKENS; pseudo-address collision terADDRESS_COLLISION under featureSingleAssetVault; clawback-enabled issuer tecNO_PERMISSION unless featureAMMClawback.
- `AMMCreate.cpp#L218-L340` applyCreate: pseudo-account creation, LP issue derivation, initial LP via ammLPTokens, creator gets auction+voting slots (initializeFeeAuctionVote), LP sent to creator, assets sent to AMM with transfer fee waived, AMM trustlines flagged lsfAMMNode with zero credit limit, order books added both directions.

## Harness cases [modelled]
Deterministic model in `harness/ammcreate.py`, unedited output in `evidence/harness.log`, fresh-clone transcript in `evidence/transcript.txt`. Cases cover preflight, preclaim duplicate/auth/freeze/ripple/reserve/funding/LP-token/collision/clawback gates, initial LP geometric mean and price, and manifest guards (full SHA-256 digests printed).

## Findings
1. **HIGH** [modelled] Creator sets initial price and fee and receives auction+voting slots: first-mover advantage over later LPs/traders. Remediation: traders check pool age, fee and slot holder before routing.
2. **MEDIUM** [source-derived] Clawback-enabled issuers blocked pre-featureAMMClawback, allowed after — pool creation eligibility flips at amendment. Remediation: check amendment status when assessing issuer risk.
3. **MEDIUM** [source-derived] DefaultRipple requirement (terNO_RIPPLE) blocks pools for issuers who never enabled rippling. Remediation: issuers enable DefaultRipple before expecting AMM creation.
4. **LOW** [source-derived] Duplicate/LP-token/fee bounds fail closed. Remediation: none.
5. **INFO** [unsupported] Live ammEnabled/featureAMMClawback/featureSingleAssetVault activation and ammLPTokens rounding are not measured here.

## Claim-to-evidence index
- Amendments: [source-derived] AMMCreate.cpp#L34-L38, L188-L215; cases clawback-issuer-pre-amendment, clawback-issuer-post-amendment, address-collision.
- Preflight: [source-derived] AMMCreate.cpp#L41-L72; cases preflight-valid, same-issue, fee-over-threshold.
- Preclaim gates: [source-derived] AMMCreate.cpp#L82-L215; cases duplicate-pool, frozen-asset, no-default-ripple, no-reserve, unfunded, lp-token-asset.
- Initial LP/price: [modelled] geometric mean; cases initial-lp-100-400, initial-lp-skewed, initial-price.
- Reserve / account-deletion interaction: [source-derived] AMMCreate.cpp#L74-L79, L218-L260 pseudo-account; cases no-reserve, creator-auction-vote-slots.
- Resource exhaustion: [modelled] one AMM object + pseudo-account per pair, duplicate prevented; case duplicate-pool.
- Manifest guards: [modelled] cases shrunk-manifest, manifest-tamper, full digests in evidence/harness.log. Live CI tamper-abort: the `tamper-abort` job in `.github/workflows/ci.yml` tampers report.md, expects `sha256sum -c evidence/SHA256SUMS` to fail with output "ABORT before regeneration: manifest verification failed as expected", then restores and re-verifies; the `verify` job step "Verify committed manifest before regeneration" gates harness/regeneration the same way.

## Reproduction
`git clone <repo> && cd <repo> && sha256sum -c evidence/SHA256SUMS && bash run_all.sh; echo exit=$?` — see `evidence/transcript.txt`. CI verifies the committed manifest before regeneration and runs a live tamper-abort job. Exit 0, `harness=PASS`.
