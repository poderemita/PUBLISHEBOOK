---
name: clube-ebooks
description: "Internal compatibility profile for existing Brazilian Portuguese Clube de Autores projects."
metadata:
  version: "1.12.4"
---

# Internal Brazilian edition adapter

The public entry point is PUBLISHEBOOK. This module preserves the historical pt-BR structured project contract only. It does not select a publisher by language. For other languages use the unified production workflow.

Use [platform rules](references/platform-standard.md), [production](references/production.md), [Brazilian editing](references/ptbr-editorial-standard.md), [accessibility](references/accessibility.md), and [delivery](references/delivery-organization.md). Keep source and release history outside the installation. Record actual project settings, hashes, provenance, and outstanding checks in MASTER.json.

Keep review and approval independent by product. A missing ISBN or physical proof does not prevent local editing. Include cataloging data only on request. Never claim a proof, payment, upload, or site review based on a local file. Do not infer author biography permission, spine orientation, or publication approval from available metadata.

If an explicitly authorized combined upload reports a missing book file when EPUB is uploaded first, check the current editor and try the interior PDF before EPUB once. This is a recovery observation, not an official requirement. Stop on a persistent error and document it.
