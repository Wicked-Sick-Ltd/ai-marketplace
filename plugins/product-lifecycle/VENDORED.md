# Published copy: product-lifecycle

Claude and Codex each had a copy of this plugin. Those copies were diffed and merged into this directory.
Shared procedures are the skill files (Codex named them `$skill`; Claude named the same procedures `/skill` or a command).
Published commands use the plugin namespace: Claude and Copilot `/product-lifecycle:<skill>`, Codex `$<skill>`, Cursor the skill name.
Slash-command files that repeated a skill were not copied again.

- Content source: Claude checkout `fdea66a23473481e5a11d9ba178ec6850014d3e0` and Codex checkout `06f5c0a19808e91ccc53bba9111346fdbb86ee23`, merged here and scrubbed before publish.
- Concrete 1Password references and vault names were removed. The text tells the reader to supply their own.
- Host manifests in this directory are the public copies. Catalog entries point at `./plugins/product-lifecycle`.
