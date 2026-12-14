# Security policy

Report a vulnerability privately through GitHub's
[security advisories](https://github.com/jzx05/PaperHarness/security/advisories/new),
not in a public issue. Include what an attacker can do, the steps to
reproduce it, and the Figo commit you tested.

Figo handles API keys for image models, judges, and pi's model relay. They
belong only in `config.toml` and `~/.pi/agent/models.json`, both outside git.
If a key appears in a log, a report, a pack, or a commit, treat it as a
vulnerability and report it; rotate the key at its provider first.
