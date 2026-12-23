<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.png">
    <img src="docs/cover-light.png" alt="Invictus Prospect Template. A list of local businesses, ready to call.">
  </picture>
</p>

[Documentação em português](README.md)

This MIT-licensed template turns local B2B prospect research into a static Kanban CRM. Track leads, record follow-ups and review evidence behind outreach drafts. The CRM stores changes in the browser and supports optional Supabase sync.

## Try the demo

Run `python build_html_v2.py --demo` from the repository root, then open `examples/index.html`. The demo includes six fictional businesses and requires no API keys.

## Optional outreach drafts

OpenAI is the default provider. To use Grok, set `OUTREACH_PROVIDER=xai` and configure `XAI_API_KEY` locally. Both providers generate three variants for human review. Use `--dry-run` to validate inputs without calling either API.

See the [Portuguese guide](README.md) for setup and the [code of conduct](CODE_OF_CONDUCT.md) for community guidelines.

<!-- outros-projetos -->
