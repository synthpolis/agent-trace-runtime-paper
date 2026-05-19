# Privacy

The proxy and replay harness do not log raw content by default. They keep structural telemetry only:

- token counts
- message counts
- role counts
- tool-call counts
- salted content hashes
- prefix hashes
- latency
- time to first token
- cache-hit state
- routing decision
- task outcome

Things the proxy does **not** log:

- raw prompts
- raw model responses
- emails, messages, chat threads
- private repo contents
- command output
- API keys or secrets

## Training data

The runtime policy model trains on:

- synthetic agent traces
- metadata-only traces
- public/open-source coding traces after sanitization
- replay-generated policy labels

It does not train on raw personal prompts or raw responses.

## Debugging exception

Raw content capture is off by default. If a debugging session needs it:

1. enable explicitly for that run only,
2. store outside the public artifact,
3. delete before any dashboard, report, or training step,
4. exclude from commits and shareable outputs.
