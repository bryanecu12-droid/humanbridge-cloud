"""Immutable release policy for the informational preview. Not regulatory approval."""
from types import MappingProxyType
# No environment variable or public request can turn on a live feature in this build.
GATES=MappingProxyType({k:False for k in (
    "registration","payments","donations","lending","investment","property_transactions",
    "custody","wallet_connections","token_issuance","trading","commercial_requests","external_ai")})
def public_status():
    return {"version":"6.7","mode":"information_only","legal_approval":False,
            "independent_audit_completed":False,"financial_operations_enabled":False,
            "gates":dict(GATES),
            "review_required":["activity_classification","authorized_providers","privacy","applicable_aml",
            "independent_audit","incident_recovery","liquidity_review"],
            "notice":"Technical tests are not regulatory authorization or independent assurance."}
def assert_closed():
    if any(GATES.values()):
        raise RuntimeError("Information-only release policy violated")
assert_closed()
