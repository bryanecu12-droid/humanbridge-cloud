# HumanBlockchain v6.3 – public test-only source

Only HUMTEST and its vesting tests are in this branch. No financing contracts, keys or deployments. The website remains on main. The contract is not issued and has no price. Compilation and local EVM tests do not constitute an audit. No real transfers or broadcast.

Install Foundry v1.3.6, clone OpenZeppelin v5.2.0 and forge-std v1.9.7 in blockchain/lib (see workflow), and run forge build and forge test from blockchain/. Only chain IDs 31337 and 84532 are permitted by the constructor.
