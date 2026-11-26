# ikanos-telecom-poc

[![M8ven Score](https://m8ven.ai/badge/mcp/saiflayouni-ikanos-telecom-poc-xog8ct?v=0b8eff50e72ef473692a6e16c2378edb&variant=verified)](https://m8ven.ai/mcp/saiflayouni-ikanos-telecom-poc-xog8ct?s=readme)

A legacy **XML** subscriber API and a **REST JSON** billing API, fused into **one MCP tool** with [Ikanos](https://github.com/naftiko/ikanos) `1.0.0-beta8`, with no glue code.

## The scenario (fictional telecom)

A telecom operator has two systems that don't talk to each other. All data here is invented and served by local mocks.

**Source 1: legacy subscriber API (XML)**, `GET /subscribers/{id}` on port 8081, API key in `X-Api-Key`:

```xml
<subscriber>
  <id>SUB-1001</id>
  <name>Alice Example</name>
  <plan>Fiber 1G</plan>
  <status>active</status>
</subscriber>
```

**Source 2: billing API (REST JSON)**, `GET /billing` on port 8082, bearer token:

```json
[
  { "subscriberId": "SUB-1001", "balance": 0.0,
    "lastInvoice": { "invoiceId": "INV-88001", "amount": 49.99, "currency": "EUR", "date": "2026-10-31" } },
  ...
]
```

**The MCP tool `get-subscriber-profile`** takes a `subscriberId` and returns one clean JSON object:

```json
{
  "id": "SUB-1001",
  "name": "Alice Example",
  "plan": "Fiber 1G",
  "status": "active",
  "billing": {
    "balance": 0.0,
    "lastInvoice": { "invoiceId": "INV-88001", "amount": 49.99, "currency": "EUR", "date": "2026-10-31" }
  }
}
```

## Architecture

```
  +------------------------+                         +------------------------+
  | Legacy subscriber API  |                         |      Billing API       |
  |   XML  :8081           |                         |   REST JSON  :8082     |
  +-----------+------------+                         +-----------+------------+
              |  XML -> JSON                                     |  JSON
              v                                                  v
  +--------------------------------------------------------------------------+
  |                     Ikanos capability (capability.yaml)                  |
  |                                                                          |
  |   consumes: legacy (outputRawFormat: xml)     consumes: billing          |
  |   aggregates: legacy-adapter.get-subscriber   (XML -> clean JSON)        |
  |   steps:  get-subscriber -> list-billing -> lookup on subscriberId       |
  |   mappings -> one JSON object                                            |
  +-------------------------------------+------------------------------------+
                                        |
                                        v
                    MCP tool: get-subscriber-profile  (:3001)
                                        |
                                        v
                         AI agent / MCP client / curl
```

Secrets (API key, billing token, MCP server token) are injected with Ikanos `binds` from `secrets.yaml`, which is never committed.

## Repository layout

```
capability.yaml        the Ikanos capability (consumes, aggregates, MCP tool)
secrets.example.yaml   template for secrets.yaml (git-ignored)
mocks/mock_server.py   the two mock backends (Python standard library only)
requests/*.json        MCP request bodies used by curl
scripts/*.cmd          get-lint-files, lint, serve, test (Windows cmd)
```

## Prerequisites

- **Windows 10/11** (the commands are for `cmd`).
- **curl**: built into Windows 10/11 as `curl.exe`.
- **Python 3**: only to run the mock backends.
- **Java**: nothing to install. The Ikanos Windows `.zip` bundles its own Java runtime.

## Install

Pick a tools folder, for example `C:\tools\ikanos`, and run these in **cmd**. The commands use only the official GitHub releases.

**1. Ikanos 1.0.0-beta8, Windows `.zip` (JAR + runtime).** Release page: <https://github.com/naftiko/ikanos/releases/tag/v1.0.0-beta8>

```bat
mkdir C:\tools\ikanos\bin
cd /d C:\tools\ikanos
curl.exe -L -o ikanos.zip https://github.com/naftiko/ikanos/releases/download/v1.0.0-beta8/ikanos-cli-windows-amd64.zip
curl.exe -L https://github.com/naftiko/ikanos/releases/download/v1.0.0-beta8/ikanos-cli-windows-amd64.zip.sha256
certutil -hashfile ikanos.zip SHA256
mkdir ikanos-1.0.0-beta8
tar -xf ikanos.zip -C ikanos-1.0.0-beta8
```

Compare the two SHA-256 values before going on. Then create `C:\tools\ikanos\bin\ikanos.cmd` with this content:

```bat
@echo off
"%~dp0..\ikanos-1.0.0-beta8\jre\bin\java.exe" -jar "%~dp0..\ikanos-1.0.0-beta8\ikanos.jar" %*
```

**2. Polychro 1.0.0-beta8 (linter).** Release page: <https://github.com/naftiko/polychro/releases/tag/v1.0.0-beta8>

```bat
curl.exe -L -o C:\tools\ikanos\bin\polychro.exe https://github.com/naftiko/polychro/releases/download/v1.0.0-beta8/polychro-cli-windows-amd64.exe
curl.exe -L https://github.com/naftiko/polychro/releases/download/v1.0.0-beta8/polychro-cli-windows-amd64.exe.sha256
certutil -hashfile C:\tools\ikanos\bin\polychro.exe SHA256
```

**3. Add `C:\tools\ikanos\bin` to your PATH**, open a new cmd and check:

```bat
ikanos --version
polychro --version
```

Both must print `1.0.0-beta8`.

**4. Clone this repo and create your secrets file:**

```bat
git clone https://github.com/saiflayouni/ikanos-telecom-poc.git
cd ikanos-telecom-poc
copy secrets.example.yaml secrets.yaml
```

Any values work, because the mocks and Ikanos both read the same `secrets.yaml`.

## Run

Use three cmd windows, all opened in the repo folder.

**Window 1: start the mock backends**

```bat
python mocks\mock_server.py
```

**Window 2: lint, then serve**

```bat
scripts\lint.cmd
scripts\serve.cmd
```

`lint.cmd` downloads the official beta8 JSON Schema and Polychro ruleset from the Ikanos repo into `lint\` (first run only). It then runs Polychro and `ikanos validate`. Expected output: `No issues found.` and `Validation successful!`. Polychro also prints three `SLF4J(W)` lines, which are harmless.

`serve.cmd` runs `ikanos serve capability.yaml`. Wait for:

```
MCP Server started on localhost:3001 (namespace: telecom-tools)
```

## Tests

`scripts\test.cmd` runs the calls below against the running capability: the tool list, the fused tool for SUB-1001 and SUB-1002, the unknown SUB-9999 (an error is expected), and the missing-header and wrong-token checks. Start the mocks and `scripts\serve.cmd` first.

**Window 3:** `scripts\test.cmd` runs every call below and reads the token from `secrets.yaml` for you. To run them by hand, use these one-line cmd commands, replacing `change-me-mcp-token` with your `mcp-server-token`.

Ikanos beta8 uses the stateless MCP `2026-07-28` transport, with no `initialize` call. Every request needs these headers, and each one must match the JSON body exactly:

| Header | Must equal (in the body) |
|---|---|
| `Mcp-Method` | `method` |
| `Mcp-Name` (for `tools/call`) | `params.name` |
| `MCP-Protocol-Version: 2026-07-28` | `params._meta["io.modelcontextprotocol/protocolVersion"]` |

The bodies are in `requests\`, so cmd doesn't need any JSON escaping. For example, `requests\get-profile-SUB-1001.json`:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "get-subscriber-profile",
    "arguments": { "subscriberId": "SUB-1001" },
    "_meta": { "io.modelcontextprotocol/protocolVersion": "2026-07-28" }
  }
}
```

**List the tools:**

```bat
curl.exe -s http://localhost:3001/mcp -H "Content-Type: application/json" -H "Authorization: Bearer change-me-mcp-token" -H "MCP-Protocol-Version: 2026-07-28" -H "Mcp-Method: tools/list" --data @requests\tools-list.json
```

**Call the fused tool:**

```bat
curl.exe -s http://localhost:3001/mcp -H "Content-Type: application/json" -H "Authorization: Bearer change-me-mcp-token" -H "MCP-Protocol-Version: 2026-07-28" -H "Mcp-Method: tools/call" -H "Mcp-Name: get-subscriber-profile" --data @requests\get-profile-SUB-1001.json
```

Expected output:

```json
{"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"{\"id\":\"SUB-1001\",\"name\":\"Alice Example\",\"plan\":\"Fiber 1G\",\"status\":\"active\",\"billing\":{\"balance\":0.0,\"lastInvoice\":{\"invoiceId\":\"INV-88001\",\"amount\":49.99,\"currency\":\"EUR\",\"date\":\"2026-10-31\"}}}"}],"isError":false,"structuredContent":{"id":"SUB-1001","name":"Alice Example","plan":"Fiber 1G","status":"active","billing":{"balance":0.0,"lastInvoice":{"invoiceId":"INV-88001","amount":49.99,"currency":"EUR","date":"2026-10-31"}}},"resultType":"complete","_meta":{"io.modelcontextprotocol/serverInfo":{"name":"telecom-tools","version":"unspecified"}}}}
```

**Other checks:**

| Request | Expected |
|---|---|
| `requests\get-profile-SUB-1002.json` | Bob Example, `suspended`, balance `120.5` |
| `requests\get-profile-unknown.json` (SUB-9999) | HTTP 200 with `"isError": true` |
| Same call without the `Mcp-Name` header | HTTP 400, `Missing mandatory header: Mcp-Name` |
| `Authorization: Bearer wrong` | HTTP 401, `Unauthorized` |

## Demo

Claude Code connected to the MCP tool (through a local `.mcp.json`, which isn't committed), asked three questions in order. Each answer comes from one `get-subscriber-profile` call.

**1. "Give me the full profile of subscriber SUB-1001 and tell me if their billing situation is a risk."**

> Alice Example, Fiber 1G, active. Balance €0, last invoice INV-88001 (€49.99, 2026-10-31). **Not a risk:** nothing is owed and billing is current.

**2. "Now check SUB-1002 and tell me if their billing situation is a risk."**

> Bob Example, Mobile 5G Unlimited, **suspended**. Balance **€120.50**, last invoice INV-88002 (€35.00, 2026-10-31). **A risk:** the balance is about 3.4 times the monthly invoice, which suggests roughly three to four unpaid bills, and the account is already suspended.

The "three to four unpaid bills" figure is Claude's **estimate from the amounts**, not a fact from the data. The billing API only returns the current balance and the last invoice, with no payment history or due dates, and Claude said so in its answer.

**3. "Now check SUB-9999."**

> SUB-9999 doesn't exist, so there's no profile or billing data to assess.

The tool returned only a generic error with a reference code (`Error during consumed call (reference: …)`). Claude worked out that the subscriber doesn't exist by reading the mock data in this repo, not from the error itself.

**Open question for the Ikanos maintainers:** from the error alone, an agent can't tell "subscriber not found" apart from a backend outage. Can a capability return a clearer message for a 404 from a consumed API (for example `Subscriber SUB-9999 not found`) using only YAML, or does that need a change in Ikanos?

## Known issues found in beta8 (with workarounds)

**1. The Windows native `.exe` crashes on `serve` when the capability uses `binds`.**
`ikanos-cli-windows-amd64.exe serve` fails with `Cannot construct instance of io.ikanos.spec.util.InlineBindingSpec … this appears to be a native image`. The official Playground Step 5 file fails the same way. Tracked in [naftiko/ikanos#890](https://github.com/naftiko/ikanos/issues/890), which is open at the time of writing; its author expects it to be resolved when [#914](https://github.com/naftiko/ikanos/issues/914) (dropping the native images) lands.
*Workaround:* use the `ikanos-cli-windows-amd64.zip` asset from the same release (JAR + bundled runtime), as in [Install](#install).

**2. An XML operation called directly from `steps:` silently drops its output.**
With `outputRawFormat: xml`, the XML is converted to JSON when the operation is used as a single `call:` with mapped `outputParameters`. When the same operation is called from `steps:`, its output is lost, so every `$.step-name.*` mapping and `lookup` returns `null`.
*Workaround:* wrap the XML call in an **aggregate flow** (single `call:` + mapped `outputParameters`), and call that flow from the step. The beta8 schema documents that a step `call` may reference "a consumed operation, or another aggregate flow". See `aggregates` → `legacy-adapter.get-subscriber` in `capability.yaml`.

**3. `binds` cannot read a secrets file from a parent folder.**
`location: "file:///../secrets.yaml"` fails at startup with `File not found`.
*Workaround:* keep the secrets file in the same folder as the capability (or below it) and use `file:///./secrets.yaml`.

## Next steps

- Return a clear "subscriber not found" message for unknown IDs (see the open question in [Demo](#demo)).
- Add payment history to the billing source, so risk answers rest on data rather than estimates from amounts.
- Replace the mocks with real staging endpoints by changing only the `baseUri` values and the secrets.
- Add more tools on the same sources (for example, list subscribers with an overdue balance).

## Credits

Built with [Ikanos](https://github.com/naftiko/ikanos) by [Naftiko](https://github.com/naftiko), linted with [Polychro](https://github.com/naftiko/polychro).
The lint schema and ruleset downloaded by `scripts\get-lint-files.cmd` belong to Naftiko and are licensed under Apache-2.0.

This is an independent community proof of concept, not an official Naftiko project.

## License

[MIT](LICENSE) © Saif Eddine Layouni
