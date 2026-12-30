# lulu-ebooks

Private native skill. Start with SKILL.md; use `scripts/lulu.py` as its single command entrypoint and read supporting references for the requested workflow. The entrypoint routes to the skill's existing internal validation and production modules; `config/quality-control.json` controls command routing, scope and quality policy. Do not generate Python files inside book directories. The skill has no persistent memory, autonomous learning, or automatic self-update mechanism. Project outputs belong in the user's chosen project directory.

Version: 3.3.2. Normal tasks do not rebuild or export the skill. Export a ZIP only when requested, with scripts/package_skill.py --output <destination.zip>. Source updates are reviewed and versioned in the private repository.
