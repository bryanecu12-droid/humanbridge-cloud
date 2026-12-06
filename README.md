# HumanBridge Cloud v6.7

Public information-only portal. /integration and /api/v1/demo/snapshot expose only fictional campaigns and department metadata from a scoped read-only Neon role. Configure HB_DEMO_DATABASE_URL via Render's secret environment, never in the repository. TLS verification, bounded static queries, short connection/statement timeouts, in-process cache (300 seconds, 60 seconds on failure), no fallback invented data. Core site works independently of DB. No real accounts, admin writes, payments or financial operations. HUMTEST is a historical local test; no public token address.

The owner-only hb_internal schema contains three non-login test accounts, six role/permission fixtures, and three simulated activity events. These are preparation for a private administration area, not real authentication or a publicly exposed admin API. The web service never queries this schema. Startup logs report a sanitized connection result without credentials.

HumanPartners: /partners and /api/v1/demo/partners expose six fictional directory entries with commercial_enabled=false. No companies are enrolled. The separate owner-only partner_review_rules table contains internal review criteria. No public submissions or commercial operations. Unit tests use mocked snapshots, not a live Render-to-Neon connection.

HumanCompliance: immutable closed-by-default release policy (12 disabled features), transparency page, internal risk/control register in Neon, regression tests. No actual legal approval, audit, AML screening, incident recovery exercise or liquidity assurance. No production authorization. The private register is not exposed through the public API. The internal review entries are planning data only; the portal does not use them to enable any feature.
