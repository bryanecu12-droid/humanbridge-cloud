#!/usr/bin/env bash
# Isolated local Anvil only. Never accepts external RPCs or a wallet secret.
set -euo pipefail
cd "$(dirname "$0")/.."
RPC=http://127.0.0.1:18545
TMP=$(mktemp -d)
anvil --host 127.0.0.1 --port 18545 --chain-id 84532 --silent >"$TMP/anvil.log" 2>&1 &
PID=$!
trap 'kill "$PID" 2>/dev/null || true; rm -rf "$TMP"' EXIT
for i in $(seq 1 50); do
  kill -0 "$PID" || exit 1
  if cast chain-id --rpc-url "$RPC" 2>/dev/null | grep -qx 84532; then break; fi
  sleep 0.2
done
test "$(cast chain-id --rpc-url "$RPC")" = 84532
cast rpc --rpc-url "$RPC" eth_accounts > "$TMP/accounts.json"
# Anvil's default unlocked accounts are test fixtures, never use on public networks.
readarray -t ACC < <(python3 -c 'import json,sys; print(*json.load(open(sys.argv[1]))[:6],sep="\n")' "$TMP/accounts.json")
test "${#ACC[@]}" = 6
RECIPIENTS="[${ACC[1]},${ACC[2]},${ACC[3]},${ACC[4]},${ACC[5]}]"
forge create src/HumanToken.sol:HumanToken --rpc-url "$RPC" --from "${ACC[0]}" --unlocked --broadcast --json --constructor-args "$RECIPIENTS" > "$TMP/deploy.json"
readarray -t DEP < <(python3 -c 'import json,sys; x=json.load(open(sys.argv[1])); print(x["deployedTo"],x["transactionHash"],sep="\n")' "$TMP/deploy.json")
TOKEN="${DEP[0]}"
TX="${DEP[1]}"
cast receipt "$TX" --rpc-url "$RPC" --json > "$TMP/receipt.json"
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert int(r["status"],16)==1' "$TMP/receipt.json"
test "$(cast code "$TOKEN" --rpc-url "$RPC")" != "0x"
call() { cast call "$TOKEN" "$@" --rpc-url "$RPC"; }
test "$(call 'symbol()(string)' | tr -d '"')" = HUMTEST
test "$(call 'decimals()(uint8)' | awk '{print $1}')" = 18
test "$(call 'totalSupply()(uint256)' | awk '{print $1}')" = 100000000000000000000000000
ALLOC=(35000000 25000000 20000000 10000000 10000000)
for i in $(seq 0 4); do
  WALLET=$(call 'vestingWallets(uint256)(address)' "$i")
  test "$(cast code "$WALLET" --rpc-url "$RPC")" != "0x"
  BENEFICIARY=$(cast call "$WALLET" 'beneficiary()(address)' --rpc-url "$RPC")
  test "${BENEFICIARY,,}" = "${ACC[i+1],,}"
  BAL=$(call 'balanceOf(address)(uint256)' "$WALLET" | awk '{print $1}')
  test "$BAL" = "${ALLOC[i]}000000000000000000"
done
printf 'LOCAL ANVIL ONLY | chain-id 84532 | receipt success | code present | HUMTEST | 18 decimals | 100000000 tokens | five vesting wallets verified\n'
printf 'Local deployment address: %s\nLocal transaction: %s\n' "$TOKEN" "$TX"
printf 'NOT A PUBLIC BASE SEPOLIA TRANSACTION. No external RPC, keys or real ETH used.\n'
